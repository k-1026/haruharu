"""기획 기록(runs 폴더)을 Supabase 표 run_files에 그대로 복사해 두는 곳. 12/03 '파일 그대로 복사' 결정.

왜: 인터넷 서버(Vercel)는 쓴 파일이 곧 사라진다. 그래서 파일은 지금처럼 쓰고, 같은 내용을 Supabase에도 둔다.
- 켜기: HARUHARU_STORE=supabase + SUPABASE_URL + SUPABASE_SECRET_KEY(서버 전용 비밀 키). 하나라도 없으면 아무것도 안 한다.
- 서버가 켜질 때(연결) runs 폴더에 없는 파일만 Supabase에서 되살린다. 있는 파일은 건드리지 않는다.
- 그 뒤 저장창구로 쓴 파일은 바로, 다른 방법으로 쓰거나 지운 파일은 15초마다 둘러보며 Supabase에 따라 반영한다.
- 켜기 전부터 있던 옛 기록은 올리지 않는다(12/02 결정: 시연용 몇 건만). 올릴 기록은 명령으로 고른다:
    python -m app.공통.원격보관 --올리기 기획/통합시험_… 20261202_104144
- 표 만들기: app/공통/기록복사_supabase표.sql
- 실패해도 앱을 멈추지 않는다. 못 올린 파일은 다음 둘러보기 때 다시 올리고, 오류 수만 센다(비밀값·내용은 출력하지 않음).
"""
import base64
import json
import os
import queue
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

표 = 'run_files'
둘러보기초 = 15
제외 = ('.tmp',)  # 저장창구가 쓰는 중인 임시 파일

_상태 = {'루트': None, 'url': '', 'key': '', '본것': {}, '오류': 0, '올림': 0, '되살림': 0}
_잠금 = threading.Lock()
_줄 = queue.Queue()
_일꾼 = {'시작': False}


def _설정():
    from app.공통.설정 import 설정_읽기
    s = 설정_읽기()
    방식 = str(s.get('HARUHARU_STORE') or os.environ.get('HARUHARU_STORE') or '').strip().lower()
    url = str(s.get('SUPABASE_URL') or '').strip().rstrip('/')
    key = str(s.get('SUPABASE_SECRET_KEY') or '').strip()
    if 방식 != 'supabase' or not url.startswith('https://') or not key:
        return None
    return url, key


def 꺼진이유():
    """복사가 꺼진 까닭을 이름으로만 알려 준다(값은 보여 주지 않음). 아무 설정도 없으면 빈 목록."""
    from app.공통.설정 import 설정_읽기
    s = 설정_읽기()
    방식 = str(s.get('HARUHARU_STORE') or '').strip()
    url = str(s.get('SUPABASE_URL') or '').strip()
    key = str(s.get('SUPABASE_SECRET_KEY') or '').strip()
    if not (방식 or url or key):
        return []
    이유 = []
    if 방식.lower() != 'supabase':
        이유.append('HARUHARU_STORE가 supabase가 아님' if 방식 else 'HARUHARU_STORE 없음')
    if not url:
        이유.append('SUPABASE_URL 없음')
    elif not url.startswith('https://'):
        이유.append(f'SUPABASE_URL이 https://로 시작하지 않음(앞 글자: {url[:8]!r})')
    if not key:
        이유.append('SUPABASE_SECRET_KEY 없음')
    elif not key.startswith('sb_secret_') and not key.startswith('eyJ'):
        이유.append('SUPABASE_SECRET_KEY가 비밀 키 모양이 아님(sb_secret_로 시작해야 함)')
    return 이유


def 켜짐():
    return _상태['루트'] is not None


def _요청(방법, 주소, 본문=None, 머리=None, 시간=60):
    h = {'apikey': _상태['key'], 'Authorization': 'Bearer ' + _상태['key'], 'Accept': 'application/json'}
    h.update(머리 or {})
    data = None if 본문 is None else json.dumps(본문, ensure_ascii=False).encode('utf-8')
    if data is not None:
        h['Content-Type'] = 'application/json'
    req = urllib.request.Request(_상태['url'] + '/rest/v1/' + 주소, data=data, method=방법, headers=h)
    with urllib.request.urlopen(req, timeout=시간) as res:
        글 = res.read().decode('utf-8')
    return json.loads(글) if 글.strip() else None


def _열쇠(path):
    """runs 폴더 안쪽 경로(슬래시). 밖이면 None."""
    루트 = _상태['루트']
    if 루트 is None:
        return None
    try:
        rel = Path(path).resolve().relative_to(루트)
    except (ValueError, OSError):
        return None
    if not rel.parts or rel.name.endswith(제외):
        return None
    return rel.as_posix()


def _표시(path):
    try:
        st = Path(path).stat()
        return (st.st_mtime_ns, st.st_size)
    except OSError:
        return None


def _올리기_하나(열쇠):
    path = _상태['루트'] / 열쇠
    표시 = _표시(path)
    if 표시 is None:
        return
    값 = path.read_bytes()
    try:
        글, 방식 = 값.decode('utf-8'), 'utf8'
    except UnicodeDecodeError:
        글, 방식 = base64.b64encode(값).decode('ascii'), 'base64'
    _요청('POST', 표 + '?on_conflict=path',
          {'path': 열쇠, 'encoding': 방식, 'content': 글, 'size': len(값),
           'updated_at': time.strftime('%Y-%m-%dT%H:%M:%S%z')},
          {'Prefer': 'resolution=merge-duplicates,return=minimal'})
    with _잠금:
        _상태['본것'][열쇠] = 표시
        _상태['올림'] += 1


def _지우기_하나(열쇠):
    _요청('DELETE', 표 + '?path=eq.' + urllib.parse.quote(열쇠, safe=''), 머리={'Prefer': 'return=minimal'})


def _일하기():
    while True:
        일, 열쇠 = _줄.get()
        try:
            (_올리기_하나 if 일 == '올리기' else _지우기_하나)(열쇠)
        except (OSError, ValueError, urllib.error.URLError):
            with _잠금:
                _상태['오류'] += 1
                if 일 == '올리기':
                    _상태['본것'].pop(열쇠, None)  # 다음 둘러보기 때 다시 올린다
        finally:
            _줄.task_done()


def 알림(path):
    """저장창구가 파일을 쓴 뒤 부른다. 켜져 있고 runs 안이면 올릴 줄에 세운다."""
    열쇠 = _열쇠(path)
    if 열쇠:
        _줄.put(('올리기', 열쇠))


def 둘러보기():
    """runs 폴더를 훑어 저장창구 밖에서 바뀐 파일은 올리고, 지운 파일은 Supabase에서도 지운다.
    켜기 전부터 있던 파일(본것에 처음 등록된 것)은 바뀔 때만 올린다."""
    루트 = _상태['루트']
    if 루트 is None:
        return
    지금 = {}
    for p in 루트.rglob('*'):
        if p.is_file() and not p.is_symlink():
            열쇠 = _열쇠(p)
            if 열쇠:
                지금[열쇠] = _표시(p)
    with _잠금:
        본것 = dict(_상태['본것'])
    for 열쇠, 표시 in 지금.items():
        if 본것.get(열쇠) != 표시:
            _줄.put(('올리기', 열쇠))
    for 열쇠 in 본것:
        if 열쇠 not in 지금:
            with _잠금:
                _상태['본것'].pop(열쇠, None)
            _줄.put(('지우기', 열쇠))


def _목록():
    """Supabase에 있는 경로·크기 전부(1000줄씩 나눠 읽음)."""
    out, 시작 = {}, 0
    while True:
        rows = _요청('GET', f'{표}?select=path,size&order=path&limit=1000&offset={시작}')
        for r in rows or []:
            out[r['path']] = r.get('size')
        if not rows or len(rows) < 1000:
            return out
        시작 += 1000


def 되살리기(묶음=50):
    """Supabase에는 있는데 runs 폴더에 없는 파일만 내려받는다. 있는 파일은 그대로 둔다.
    여러 파일을 한 번에 받아(묶음) 켜지는 시간을 줄인다. 임시 파일에 쓴 뒤 이름을 바꿔 반쯤 쓴 파일이 보이지 않게 한다."""
    루트 = _상태['루트']
    필요 = [k for k in _목록() if _열쇠(루트 / k) == k and not (루트 / k).exists()]
    수 = 0
    for i in range(0, len(필요), 묶음):
        조각 = 필요[i:i + 묶음]
        안 = ','.join(json.dumps(k, ensure_ascii=False) for k in 조각)  # PostgREST in.("a","b") 모양
        rows = _요청('GET', f'{표}?select=path,encoding,content&path=in.(' + urllib.parse.quote(안, safe='') + ')', 시간=120)
        for r in rows or []:
            열쇠 = r.get('path')
            if 열쇠 not in 조각:
                continue
            path = 루트 / 열쇠
            if path.exists():
                continue
            값 = base64.b64decode(r['content']) if r.get('encoding') == 'base64' else r['content'].encode('utf-8')
            path.parent.mkdir(parents=True, exist_ok=True)
            임시 = path.with_name(path.name + '.되살림.tmp')
            임시.write_bytes(값)
            os.replace(임시, path)
            with _잠금:
                _상태['본것'][열쇠] = _표시(path)
            수 += 1
            _상태['되살림'] = 수
    _상태['되살림'] = 수
    return 수


def 연결(루트, 둘러보기켜기=True, 되살리기켜기=True, 뒤에서=False):
    """서버가 켜질 때 한 번 부른다. 설정이 없으면 False(지금처럼 파일만 씀).
    뒤에서=True면 되살리기를 따로 돌려 서버가 바로 문을 연다(배포 서버가 깨어날 때 기다리지 않게)."""
    conf = _설정()
    if not conf:
        return False
    루트 = Path(루트).resolve()
    루트.mkdir(parents=True, exist_ok=True)
    _상태.update({'루트': 루트, 'url': conf[0], 'key': conf[1], '본것': {}, '오류': 0, '올림': 0})
    for p in 루트.rglob('*'):  # 켜기 전부터 있던 옛 기록은 올리지 않고 '본 것'으로만 둔다
        열쇠 = _열쇠(p) if p.is_file() else None
        if 열쇠:
            _상태['본것'][열쇠] = _표시(p)
    def 되살리기_안전():
        try:
            되살리기()
            if 뒤에서:
                print(f"기록 복사: 되살리기 끝 ({_상태['되살림']}개)", flush=True)
        except (OSError, ValueError, KeyError, urllib.error.URLError):
            _상태['오류'] += 1
    if 되살리기켜기:
        if 뒤에서:
            threading.Thread(target=되살리기_안전, name='원격보관-되살리기', daemon=True).start()
        else:
            되살리기_안전()
    if not _일꾼['시작']:
        _일꾼['시작'] = True
        threading.Thread(target=_일하기, name='원격보관-올리기', daemon=True).start()
        if 둘러보기켜기:
            def 돌기():
                while True:
                    time.sleep(둘러보기초)
                    try:
                        둘러보기()
                    except OSError:
                        _상태['오류'] += 1
            threading.Thread(target=돌기, name='원격보관-둘러보기', daemon=True).start()
    return True


def 상태():
    return {'켜짐': 켜짐(), '올림': _상태['올림'], '되살림': _상태['되살림'], '오류': _상태['오류'], '대기': _줄.qsize()}


def 고른기록_올리기(루트, 폴더들):
    """옛 기록 중 고른 폴더(runs 안쪽 경로)만 올린다. 끝날 때까지 기다린다."""
    if not 연결(루트, 둘러보기켜기=False, 되살리기켜기=False):
        raise SystemExit('HARUHARU_STORE=supabase, SUPABASE_URL, SUPABASE_SECRET_KEY를 .env에 넣어 주세요.')
    for 폴더 in 폴더들:
        대상 = (_상태['루트'] / 폴더)
        files = [대상] if 대상.is_file() else [p for p in 대상.rglob('*') if p.is_file()]
        for p in files:
            알림(p)
    _줄.join()
    return 상태()


if __name__ == '__main__':
    기준 = Path(__file__).resolve().parents[1] / 'runs'
    if len(sys.argv) > 2 and sys.argv[1] == '--올리기':
        print(고른기록_올리기(기준, sys.argv[2:]))
    elif len(sys.argv) > 1 and sys.argv[1] == '--상태':
        if not 연결(기준, 둘러보기켜기=False, 되살리기켜기=False):
            raise SystemExit('설정이 없어 꺼져 있어요.')
        print({'Supabase에_있는_파일': len(_목록()), **상태()})
    else:
        print(__doc__)
