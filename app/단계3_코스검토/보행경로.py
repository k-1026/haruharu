"""TMAP 보행자 경로안내로 두 장소 사이 걷는 길 모양을 받는다(12/01, 카카오 지도와 길이 맞게).

- 기준 문서: https://tmapapi.tmapmobility.com/main.html#webservice/docs/tmapRoutePedestrianDoc
  POST https://apis.openapi.sk.com/tmap/routes/pedestrian?version=1, 머리말 appKey, 좌표 WGS84GEO(경도=X, 위도=Y).
- 보내는 것은 두 장소의 좌표뿐이다. 장소 이름·일정·사용자 문장은 보내지 않는다(이름 칸은 '출발'·'도착'으로 고정).
- 받은 길은 이 컴퓨터의 app/.cache/tmap-routes.json에 저장해 같은 구간을 다시 묻지 않는다(Git에 올리지 않음).
- 지도 선을 그리는 데만 쓴다. 일정의 이동 시간 숫자(이동시간 CSV·검사)는 바꾸지 않는다.
"""
import json
import math
import threading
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
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    임시 = path.with_suffix('.tmp')
    임시.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
    바꿔쓰기(임시, path)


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


def 저장된길(a, b, 저장파일=None):
    """이미 저장된 길만 돌려준다(없으면 None). 밖(TMAP)에 새로 묻지 않는다."""
    with _잠금:
        return _읽기(Path(저장파일 or 저장파일_기본)).get(열쇠(a, b))


def 보행경로(a, b, 묻기=None, 저장파일=None):
    """두 좌표 사이 걷는 길. 저장된 것이 있으면 그대로, 없으면 TMAP에 한 번 묻고 저장한다."""
    path = Path(저장파일 or 저장파일_기본)
    key = 열쇠(a, b)
    with _잠금:
        있음 = _읽기(path).get(key)
    if 있음:
        return 있음
    길 = {**길정리((묻기 or TMAP묻기)(a, b)), 'profile': 'foot', 'from': list(a), 'to': list(b),
         'source': 출처, 'fetchedAt': datetime.now().astimezone().isoformat(timespec='seconds')}
    with _잠금:
        data = _읽기(path)
        data[key] = 길
        _쓰기(path, data)
    return 길
