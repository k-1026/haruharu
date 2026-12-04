"""TMAP 보행자 경로안내로 두 장소 사이 걷는 길 모양을 받는다(12/01, 카카오 지도와 길이 맞게).

- 기준 문서: https://tmapapi.tmapmobility.com/main.html#webservice/docs/tmapRoutePedestrianDoc
  POST https://apis.openapi.sk.com/tmap/routes/pedestrian?version=1, 머리말 appKey, 좌표 WGS84GEO(경도=X, 위도=Y).
- 보내는 것은 두 장소의 좌표뿐이다. 장소 이름·일정·사용자 문장은 보내지 않는다(이름 칸은 '출발'·'도착'으로 고정).
- 받은 길은 이 컴퓨터의 app/.cache/tmap-routes.json에 저장해 같은 구간을 다시 묻지 않는다(Git에 올리지 않음).
- 배포 서버는 다시 켜질 때 그 파일이 사라지므로 Supabase 표 tmap_routes에도 둔다(12/03).
  켜기: HARUHARU_STORE=supabase + SUPABASE_URL + SUPABASE_SECRET_KEY(서버 전용). 하나라도 없으면 파일만 쓴다.
  파일에 없는 길은 표 전체를 10분에 한 번 읽어 찾고, TMAP에 새로 물은 길은 뒤에서 표에 올린다. 실패해도 앱은 멈추지 않는다.
  표 만들기: 보행경로_supabase표.sql · 모아 둔 길 올리기: python -m app.단계3_코스검토.보행경로 --올리기
- 지도 선을 그리는 데만 쓴다. 일정의 이동 시간 숫자(이동시간 CSV·검사)는 바꾸지 않는다.
"""
import json
import math
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

from app.공통.설정 import 설정_읽기
from app.공통.파일쓰기 import 바꿔쓰기

주소 = 'https://apis.openapi.sk.com/tmap/routes/pedestrian?version=1'
출처 = 'TMAP 보행자 경로안내'
저장파일_기본 = Path(__file__).resolve().parents[1] / '.cache' / 'tmap-routes.json'
대구범위 = ((35.55, 36.05), (128.35, 128.80))
_잠금 = threading.Lock()


def 좌표읽기(글):
    """'35.86,128.59' → (35.86, 128.59). 대구 밖이거나 형식이 틀리면 ValueError."""
    try:
        위도, 경도 = (float(x) for x in str(글).split(','))
    except (TypeError, ValueError):
        raise ValueError('좌표는 "위도,경도" 형식으로 보내 주세요.') from None
    (la, lb), (oa, ob) = 대구범위
    if not (math.isfinite(위도) and math.isfinite(경도) and la <= 위도 <= lb and oa <= 경도 <= ob):
        raise ValueError('대구 안의 좌표만 길을 찾을 수 있어요.')
    return round(위도, 6), round(경도, 6)


def 열쇠(a, b):
    return '{:.6f},{:.6f};{:.6f},{:.6f}'.format(*a, *b)


def _읽기(path):
    try:
        return json.loads(Path(path).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}


def _쓰기(path, data):
    from app.공통 import 저장창구
    저장창구.쓰기_글(path, json.dumps(data, ensure_ascii=False))


def TMAP묻기(a, b):
    키 = 설정_읽기().get('TMAP_APP_KEY', '')
    if not 키:
        raise ValueError('TMAP 키(TMAP_APP_KEY)를 .env에 넣으세요.')
    본문 = urllib.parse.urlencode({'startX': a[1], 'startY': a[0], 'endX': b[1], 'endY': b[0],
                                 'startName': '출발', 'endName': '도착', 'reqCoordType': 'WGS84GEO',
                                 'resCoordType': 'WGS84GEO', 'searchOption': 0}).encode('utf-8')
    요청 = urllib.request.Request(주소, data=본문, method='POST', headers={
        'appKey': 키, 'Accept': 'application/json', 'Content-Type': 'application/x-www-form-urlencoded'})
    with urllib.request.urlopen(요청, timeout=8) as 응답:
        return json.loads(응답.read().decode('utf-8'))


def 길정리(응답):
    """TMAP GeoJSON → {'points': [[위도,경도],...], 'distance': m, 'durationSeconds': 초}. 선이 없으면 ValueError."""
    points, distance, seconds = [], None, None
    for f in (응답 or {}).get('features') or []:
        g, p = f.get('geometry') or {}, f.get('properties') or {}
        if p.get('pointType') == 'SP':
            distance, seconds = p.get('totalDistance'), p.get('totalTime')
        if g.get('type') == 'LineString':
            for 경도, 위도 in g.get('coordinates') or []:
                점 = [round(float(위도), 6), round(float(경도), 6)]
                if not points or points[-1] != 점:
                    points.append(점)
    if len(points) < 2:
        raise ValueError('TMAP이 걷는 길을 돌려주지 않았어요.')
    return {'points': points, 'distance': distance, 'durationSeconds': seconds}


원격표 = 'tmap_routes'
원격보관초 = 600
_원격 = {'시각': 0.0, '길': {}}
_원격잠금 = threading.Lock()


def _원격설정():
    """(주소, 비밀 키) 또는 None. 표에 공개 키 규칙이 없어 서버 전용 비밀 키만 쓴다."""
    s = 설정_읽기()
    if str(s.get('HARUHARU_STORE', '')).strip().lower() != 'supabase':
        return None
    url = str(s.get('SUPABASE_URL', '')).strip().rstrip('/')
    key = str(s.get('SUPABASE_SECRET_KEY', '')).strip()
    return (url, key) if url.startswith('https://') and key else None


def _원격요청(conf, 방법, 주소2, 본문=None, 머리=None, 시간=15):
    url, key = conf
    h = {'apikey': key, 'Authorization': 'Bearer ' + key, 'Accept': 'application/json'}
    h.update(머리 or {})
    data = None if 본문 is None else json.dumps(본문, ensure_ascii=False).encode('utf-8')
    if data is not None:
        h['Content-Type'] = 'application/json'
    req = urllib.request.Request(url + '/rest/v1/' + 주소2, data=data, method=방법, headers=h)
    with urllib.request.urlopen(req, timeout=시간) as res:
        글 = res.read().decode('utf-8')
    return json.loads(글) if 글.strip() else None


def _행에서길(r):
    return {'points': r.get('points'), 'distance': r.get('distance_m'), 'durationSeconds': r.get('duration_s'),
            'profile': 'foot', 'from': [r.get('from_lat'), r.get('from_lng')], 'to': [r.get('to_lat'), r.get('to_lng')],
            'source': r.get('source') or 출처, 'fetchedAt': r.get('fetched_at') or ''}


def _길에서행(key, 길):
    a, b = 길.get('from') or [None, None], 길.get('to') or [None, None]
    return {'route_key': key, 'from_lat': a[0], 'from_lng': a[1], 'to_lat': b[0], 'to_lng': b[1],
            'points': 길.get('points'), 'distance_m': 길.get('distance'), 'duration_s': 길.get('durationSeconds'),
            'source': 길.get('source') or 출처, 'fetched_at': 길.get('fetchedAt') or None,
            'updated_at': datetime.now().astimezone().isoformat(timespec='seconds')}


def _원격길들():
    """Supabase tmap_routes 전체를 10분에 한 번 읽어 둔다(1000줄씩). 실패해도 10분은 다시 묻지 않는다."""
    conf = _원격설정()
    if not conf:
        return {}
    with _원격잠금:
        if time.time() - _원격['시각'] < 원격보관초:
            return _원격['길']
        out, 시작 = {}, 0
        try:
            while True:
                rows = _원격요청(conf, 'GET', f'{원격표}?select=*&order=route_key&limit=1000&offset={시작}', 시간=20)
                for r in rows or []:
                    if isinstance(r, dict) and r.get('route_key') and isinstance(r.get('points'), list):
                        out[r['route_key']] = _행에서길(r)
                if not rows or len(rows) < 1000:
                    break
                시작 += 1000
            _원격['길'] = out
        except (OSError, ValueError, urllib.error.URLError):
            pass  # 표가 없거나 연결이 안 되면 그동안 읽은 것(없으면 빈 값)을 그대로 쓴다
        _원격['시각'] = time.time()
        return _원격['길']


def _원격올리기(rows, conf=None):
    """여러 길을 표에 넣거나 덮어쓴다. 실패하면 예외를 그대로 올린다(뒤에서 부를 때는 감싼다)."""
    conf = conf or _원격설정()
    if not conf or not rows:
        return 0
    _원격요청(conf, 'POST', 원격표 + '?on_conflict=route_key', rows,
              {'Prefer': 'resolution=merge-duplicates,return=minimal'}, 시간=60)
    return len(rows)


def _뒤에서올리기(key, 길):
    conf = _원격설정()
    if not conf:
        return
    with _원격잠금:
        _원격['길'][key] = 길

    def 일():
        try:
            _원격올리기([_길에서행(key, 길)], conf)
        except (OSError, ValueError, urllib.error.URLError):
            pass  # 다음에 '--올리기'로 다시 올릴 수 있다. 앱은 멈추지 않는다.
    threading.Thread(target=일, name='보행경로-올리기', daemon=True).start()


def 저장된길(a, b, 저장파일=None):
    """이미 저장된 길만 돌려준다(없으면 None). 밖(TMAP)에 새로 묻지 않는다.
    기본 파일을 쓸 때만 파일에 없는 길을 Supabase 표에서 찾는다(시험용 파일은 원격을 보지 않음)."""
    key = 열쇠(a, b)
    with _잠금:
        있음 = _읽기(Path(저장파일 or 저장파일_기본)).get(key)
    if 있음 or 저장파일:
        return 있음
    return _원격길들().get(key)


def 보행경로(a, b, 묻기=None, 저장파일=None):
    """두 좌표 사이 걷는 길. 저장된 것이 있으면 그대로, 없으면 TMAP에 한 번 묻고 저장한다."""
    path = Path(저장파일 or 저장파일_기본)
    key = 열쇠(a, b)
    있음 = 저장된길(a, b, 저장파일)
    if 있음:
        return 있음
    길 = {**길정리((묻기 or TMAP묻기)(a, b)), 'profile': 'foot', 'from': list(a), 'to': list(b),
         'source': 출처, 'fetchedAt': datetime.now().astimezone().isoformat(timespec='seconds')}
    with _잠금:
        data = _읽기(path)
        data[key] = 길
        _쓰기(path, data)
    if not 저장파일:
        _뒤에서올리기(key, 길)
    return 길


def 모두올리기(저장파일=None, 묶음=100):
    """이 컴퓨터에 모아 둔 길을 전부 표에 올린다(같은 열쇠는 덮어씀). 올린 수를 돌려준다."""
    conf = _원격설정()
    if not conf:
        raise SystemExit('HARUHARU_STORE=supabase, SUPABASE_URL, SUPABASE_SECRET_KEY를 .env에 넣어 주세요.')
    data = _읽기(Path(저장파일 or 저장파일_기본))
    rows = [_길에서행(k, v) for k, v in data.items() if isinstance(v, dict) and isinstance(v.get('points'), list)]
    수 = 0
    for i in range(0, len(rows), 묶음):
        수 += _원격올리기(rows[i:i + 묶음], conf)
    return 수


if __name__ == '__main__':
    if '--올리기' in sys.argv:
        print(f'걷는 길 {모두올리기()}개를 Supabase {원격표} 표에 올렸어요.')
    else:
        print(__doc__)
