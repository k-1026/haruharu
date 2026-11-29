"""자동 계산한 도보 이동시간의 저장 창구. 결정사항 2차 결정 2항.

- 출발→도착 한 쌍에 한 줄만 두고 다시 계산하면 덮어쓴다. 90일이 지난 값은 없는 것으로 본다.
- 사람이 확인한 공식 이동표(CSV)를 대신하지 않는다. 공식 값이 없을 때만 쓰는 임시 값이다.
- 지금은 로컬 JSON 파일(git 제외). 배포(Vercel) 때는 이 모듈 안쪽만 Supabase 표로 바꾼다.
- 배포판은 요청마다 외부 길찾기를 부르지 않도록 HARUHARU_TRAVEL_AUTOCALC=off로 두고 미리 계산한 값만 읽는다.
"""
import json
import math
import os
from datetime import datetime, timedelta
from pathlib import Path

기본파일=Path(__file__).resolve().parents[1]/'.cache'/'자동이동시간.json'
보관일=90
계산방식='OSM 거리×1.2'


def 자동계산(settings=None):
    value=(settings or {}).get('HARUHARU_TRAVEL_AUTOCALC') or os.environ.get('HARUHARU_TRAVEL_AUTOCALC') or 'on'
    return str(value).strip().lower() not in ('off','0','false','no')


def _키(a,b):return f'{a}→{b}'


def _읽기전체(파일):
    try:return json.loads(Path(파일).read_text(encoding='utf-8')).get('구간',{})
    except (OSError,ValueError,AttributeError):return {}


def 읽기(출발,도착,파일=기본파일):
    row=_읽기전체(파일).get(_키(출발,도착))
    if not isinstance(row,dict):return None
    try:
        when=datetime.fromisoformat(row.get('계산일',''))
        if datetime.now().astimezone()-when>timedelta(days=보관일):return None
    except (TypeError,ValueError):return None
    return row


def 쓰기(출발,도착,도보분,거리m,파일=기본파일,계산일=None):
    ok=lambda v:isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v) and v>0
    if not ok(도보분) or not 출발 or not 도착:return False
    path=Path(파일);rows=_읽기전체(path)
    rows[_키(출발,도착)]={'출발':출발,'도착':도착,'도보분':int(도보분),'거리m':int(거리m) if ok(거리m) else None,
                       '계산방식':계산방식,'계산일':계산일 or datetime.now().astimezone().isoformat(timespec='seconds')}
    try:
        path.parent.mkdir(parents=True,exist_ok=True)
        tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps({'구간':rows},ensure_ascii=False,indent=1),encoding='utf-8');tmp.replace(path)
        return True
    except OSError:return False
