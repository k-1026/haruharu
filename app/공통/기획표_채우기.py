"""run_files(파일 그대로 복사한 기획 기록)를 읽어 기획 표들(plans·course_versions…)에 나눠 담는다. 12/03 ERD 제출용 결정.

- 표 만들기: app/공통/기획표_supabase표.sql
- 실행: python -m app.공통.기획표_채우기          (Supabase run_files에 있는 기획 전부)
        python -m app.공통.기획표_채우기 --확인   (넣지 않고 몇 줄이 들어갈지만 센다)
- 같은 기획은 지운 뒤 다시 넣는다(표끼리 cascade). 여러 번 돌려도 결과가 같다.
- 앱은 지금처럼 run_files를 쓴다. 이 표들은 run_files에서 만든 정리본이라 앱 동작과 무관하다.
- 비밀값·내용은 출력하지 않고 개수만 보여 준다.
"""
import hashlib
import json
import re
import sys
import time
import urllib.error
import urllib.parse

from app.공통 import 원격보관

기획파일 = re.compile(r'^기획/([^/]+)/기획기록\.json$')
홍보파일 = re.compile(r'^(.+/홍보_[^/]+)/홍보_진행\.json$')
단계번호 = re.compile(r'^(\d)단계')


def _준비():
    conf = 원격보관._설정()
    if not conf:
        raise SystemExit('HARUHARU_STORE=supabase, SUPABASE_URL, SUPABASE_SECRET_KEY를 .env에 넣어 주세요.')
    원격보관._상태.update({'url': conf[0], 'key': conf[1]})


def _내용들(경로들, 묶음=40):
    out = {}
    for i in range(0, len(경로들), 묶음):
        조각 = 경로들[i:i + 묶음]
        안 = ','.join(json.dumps(k, ensure_ascii=False) for k in 조각)
        주소 = 'run_files?select=path,encoding,content&path=in.(' + urllib.parse.quote(안, safe='') + ')'
        for r in _다시시도(lambda: 원격보관._요청('GET', 주소, 시간=120)) or []:
            if r.get('encoding') == 'utf8':
                out[r['path']] = r['content']
    return out


def _시각(v):
    return v or None


def _수(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _정수(v, 기본=None):
    try:
        return int(v)
    except (TypeError, ValueError):
        return 기본


def _글목록(v):
    if isinstance(v, (list, tuple)):
        return [str(x) for x in v]
    return [str(v)] if v else []


def 기획행(기록, 경로):
    """기획기록 하나 → 표별 줄 목록."""
    pid = 기록['기록id']
    조건 = 기록.get('조건') or {}
    표 = {k: [] for k in ('plans', 'plan_options', 'course_versions', 'course_stops', 'course_meals',
                          'course_confirmations', 'evidence', 'warnings', 'decision_log', 'agent_runs')}
    표['plans'].append({
        'id': pid, 'season': 조건.get('계절'), 'regions': _글목록(조건.get('지역')),
        'languages': _글목록(조건.get('언어권')), 'stay': 조건.get('체류기간'), 'goal': 기록.get('목표') or None,
        'conditions': 조건, 'wishes': 기록.get('희망') or [], 'policy': 기록.get('실행정책') or {},
        'limits': 기록.get('한도') or {}, 'alt_status': 기록.get('대안상태') or {},
        'record_format': _정수(기록.get('버전'), 1), 'source_path': 경로, 'created_at': _시각(기록.get('생성시각'))})
    안들 = {}
    for x in 기록.get('안') or []:
        안들[x['안id']] = {'plan_id': pid, 'option_id': x['안id'], 'description': x.get('설명'),
                         'changed_conditions': x.get('바꾼조건') or {}, 'changed_wishes': x.get('바꾼희망') or {},
                         'author': x.get('작성자'), 'created_at': _시각(x.get('시각'))}
    버전들 = set()
    for x in 기록.get('코스안') or []:
        aid, ver = x.get('안id') or 'A', _정수(x.get('버전'), 1)
        cid = f'{pid}:{aid}:{ver}'
        if cid in 버전들:
            continue
        버전들.add(cid)
        안들.setdefault(aid, {'plan_id': pid, 'option_id': aid, 'description': None, 'changed_conditions': {},
                            'changed_wishes': {}, 'author': None, 'created_at': None})
        코스 = x.get('코스') or {}
        표['course_versions'].append({'id': cid, 'plan_id': pid, 'option_id': aid, 'version': ver,
                                      'source_run': x.get('출처시험id'), 'author': x.get('작성자'),
                                      'course': 코스, 'created_at': _시각(x.get('시각'))})
        본칸 = set()
        for 칸 in 코스.get('칸목록') or []:
            sid = 칸.get('칸ID')
            if not sid or sid in 본칸:
                continue
            본칸.add(sid)
            시각 = 칸.get('시각') or {}
            표['course_stops'].append({'course_version_id': cid, 'slot_id': sid, 'day': _정수(칸.get('일차')),
                                       'time_slot': 칸.get('시간칸'), 'place_name': 칸.get('장소명'),
                                       'start_time': 시각.get('값') if isinstance(시각, dict) else 시각,
                                       'time_kind': 시각.get('종류') if isinstance(시각, dict) else None,
                                       'stay_min': _정수(칸.get('머무는시간')), 'evidence_codes': _글목록(칸.get('근거ID'))})
        본식사 = set()
        for 끼 in 코스.get('식사목록') or []:
            sid = 끼.get('칸ID')
            if not sid or sid in 본식사:
                continue
            본식사.add(sid)
            시각 = 끼.get('시각') or {}
            표['course_meals'].append({'course_version_id': cid, 'slot_id': sid, 'method': 끼.get('방식'),
                                       'area': 끼.get('권역') or None,
                                       'start_time': 시각.get('값') if isinstance(시각, dict) else 시각,
                                       'candidates': 끼.get('추천후보') or 끼.get('후보') or [],
                                       'meal_cost': 끼.get('식비포함')})
    표['plan_options'] = list(안들.values())
    최신 = 기록.get('홍보코스확정') or {}
    이력 = 기록.get('홍보코스확정이력') or ([최신] if 최신 else [])
    for i, x in enumerate(이력):
        cid = f"{pid}:{x.get('안id')}:{_정수(x.get('버전'), 1)}"
        표['course_confirmations'].append({
            'plan_id': pid, 'course_version_id': cid if cid in 버전들 else None, 'option_id': x.get('안id'),
            'version': _정수(x.get('버전'), 1), 'course_name': x.get('코스이름'), 'scope': x.get('범위'),
            'confirmed_at': _시각(x.get('확인시각')), 'is_latest': i == len(이력) - 1})
    for x in 기록.get('근거') or []:
        표['evidence'].append({'plan_id': pid, 'local_id': x.get('id') or x.get('근거ID'), 'evidence_code': x.get('근거ID'),
                               'item': x.get('항목'), 'raw_item': x.get('원자료항목명'), 'raw_value_text': x.get('수치_원문'),
                               'value': _수(x.get('수치')), 'source': x.get('출처'), 'year': str(x.get('연도') or '') or None,
                               'sample': x.get('표본_대상'), 'limits_note': x.get('한계'), 'warning': x.get('경고'),
                               'file_row': x.get('파일_행위치')})
    for x in 기록.get('경고') or []:
        cid = f"{pid}:{x.get('안id')}:{_정수(x.get('버전'), 1)}" if x.get('안id') else None
        표['warnings'].append({'plan_id': pid, 'local_id': x.get('id') or x.get('경고ID'), 'warning_code': x.get('경고ID'),
                               'kind': x.get('종류'), 'message': x.get('문구'),
                               'course_version_id': cid if cid in 버전들 else None,
                               'evidence_codes': _글목록(x.get('적용근거ID'))})
    for i, x in enumerate(기록.get('결정이력') or []):
        표['decision_log'].append({'plan_id': pid, 'seq': i + 1, 'at': _시각(x.get('시각')), 'actor': x.get('작성자'),
                                   'action': x.get('행동'), 'area': x.get('영역'), 'target_id': x.get('대상id') or None,
                                   'basis': x.get('근거') or None, 'summary': x.get('요약') or None})
    for i, x in enumerate(기록.get('실행') or []):
        표['agent_runs'].append({'plan_id': pid, 'local_id': x.get('id') or f'실행-{i + 1}', 'at': _시각(x.get('시각')),
                                 'agent': x.get('에이전트'), 'action': x.get('행동'), 'target': x.get('대상'),
                                 'reason': x.get('이유'), 'result': x.get('결과'), 'ai_calls': _정수(x.get('AI호출'), 0) or 0,
                                 'cost_note': x.get('비용메모') or None})
    # 같은 local_id가 겹치면 뒤의 것을 버린다(기본키 충돌 방지)
    for 이름, 키 in (('evidence', 'local_id'), ('warnings', 'local_id'), ('agent_runs', 'local_id')):
        본, 남김 = set(), []
        for r in 표[이름]:
            if r[키] and r[키] not in 본:
                본.add(r[키]); 남김.append(r)
        표[이름] = 남김
    실행폴더 = {'/'.join(str(x.get('출처시험id') or '').split('/')[:2]) for x in 기록.get('코스안') or []} - {''}
    return 표, 버전들, 실행폴더


def 홍보행(홍보, 경로, 기획들):
    hid = 홍보.get('홍보id') or 경로.rsplit('/', 1)[0]
    시험 = str(홍보.get('시험id') or '')
    pid = 시험.rsplit('/', 1)[-1] if 시험 else None
    if pid not in 기획들:
        return None
    cid = f"{pid}:{홍보.get('안id')}:{_정수(홍보.get('버전'), 1)}"
    return {'id': hid, 'public_id': hashlib.sha256(hid.encode('utf-8')).hexdigest()[:20], 'plan_id': pid,
            'course_version_id': cid if cid in 기획들[pid] else None, 'course_name': 홍보.get('코스이름'),
            'status': 홍보.get('상태'), 'languages': _글목록(홍보.get('언어')),
            'started_at': _시각(홍보.get('시작시각')), 'completed_at': _시각(홍보.get('완료시각')), 'source_path': 경로}


# 12/03: 300줄씩 보내다 연결이 끊김(URLError 10054). 큰 표는 작게 나누고, 끊기면 잠시 쉬었다 다시 보낸다.
묶음크기 = {'course_versions': 5, 'plans': 20, 'stage_outputs': 100}
기본묶음 = 150


def _다시시도(일, 횟수=4):
    for n in range(횟수):
        try:
            return 일()
        except urllib.error.HTTPError:
            raise  # 표 모양·값 문제는 다시 보내도 같으므로 바로 알린다
        except (urllib.error.URLError, ConnectionError, TimeoutError, OSError) as e:
            if n == 횟수 - 1:
                raise
            print(f'  연결 끊김({type(e).__name__}) → {2 + n * 3}초 쉬고 다시 시도', flush=True)
            time.sleep(2 + n * 3)


def _넣기(표이름, 줄들, 묶음=None, 덮어쓰기=False):
    묶음 = 묶음 or 묶음크기.get(표이름, 기본묶음)
    머리 = {'Prefer': 'return=minimal' + (',resolution=merge-duplicates' if 덮어쓰기 else '')}
    for i in range(0, len(줄들), 묶음):
        조각 = 줄들[i:i + 묶음]
        _다시시도(lambda: 원격보관._요청('POST', 표이름, 조각, 머리, 시간=180))


def _기획넣기(pid, 표):
    """기획 하나를 지우고 다시 넣는다. 중간에 끊겨도 처음부터 다시 하면 같은 결과(중복 없음)."""
    _다시시도(lambda: 원격보관._요청('DELETE', 'plans?id=eq.' + urllib.parse.quote(pid, safe=''), 머리={'Prefer': 'return=minimal'}))
    for 이름 in ('plans', 'plan_options', 'course_versions', 'course_stops', 'course_meals', 'course_confirmations',
                 'evidence', 'warnings', 'decision_log', 'agent_runs'):
        _넣기(이름, 표[이름])


def 채우기(확인만=False):
    _준비()
    전부 = list(원격보관._목록())
    기획경로 = [p for p in 전부 if 기획파일.match(p)]
    홍보경로 = [p for p in 전부 if 홍보파일.match(p)]
    내용 = _내용들(기획경로 + 홍보경로)
    합계 = {}
    기획들, 폴더주인, 모든표 = {}, {}, []
    for 경로 in 기획경로:
        if 경로 not in 내용:
            continue
        표, 버전들, 실행폴더 = 기획행(json.loads(내용[경로]), 경로)
        pid = 표['plans'][0]['id']
        기획들[pid] = 버전들
        for f in 실행폴더:
            폴더주인.setdefault(f, pid)
        모든표.append((pid, 표))
    홍보들 = []
    for 경로 in 홍보경로:
        if 경로 in 내용:
            r = 홍보행(json.loads(내용[경로]), 경로, 기획들)
            if r:
                홍보들.append(r)
    홍보폴더 = {r['id']: r for r in 홍보들}
    결과파일 = []
    for p in 전부:
        if p.startswith('기획/'):
            continue
        조각 = p.split('/')
        폴더 = '/'.join(조각[:2])
        if 폴더 not in 폴더주인:
            continue
        hid = next((h for h in 홍보폴더 if p.startswith(h + '/')), None)
        m = 단계번호.match(조각[-1])
        결과파일.append({'path': p, 'plan_id': None if hid else 폴더주인[폴더], 'promotion_id': hid, 'run_id': 폴더,
                         'stage': int(m.group(1)) if m else (4 if hid else None), 'name': 조각[-1]})
    for _, 표 in 모든표:
        for k, v in 표.items():
            합계[k] = 합계.get(k, 0) + len(v)
    합계['promotions'], 합계['stage_outputs'] = len(홍보들), len(결과파일)
    if 확인만:
        return 합계
    for n, (pid, 표) in enumerate(모든표, 1):
        for 번 in range(3):
            try:
                _기획넣기(pid, 표)
                break
            except (urllib.error.URLError, ConnectionError, TimeoutError, OSError):
                if isinstance(sys.exc_info()[1], urllib.error.HTTPError) or 번 == 2:
                    raise
                print(f'  기획 {n} 처음부터 다시', flush=True)
        print(f'기획 {n}/{len(모든표)} 넣음', flush=True)
    _넣기('promotions', 홍보들, 덮어쓰기=True)
    _넣기('stage_outputs', 결과파일, 덮어쓰기=True)
    print('홍보·단계 결과 넣음', flush=True)
    return 합계


if __name__ == '__main__':
    print(채우기(확인만='--확인' in sys.argv))
