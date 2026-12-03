"""자동 계산한 도보 이동시간의 저장 창구. 결정사항 2차 결정 2항.

- 출발→도착 한 쌍에 한 줄만 두고 다시 계산하면 덮어쓴다. 90일이 지난 값은 없는 것으로 본다.
- 사람이 확인한 공식 이동표(CSV)를 대신하지 않는다. 공식 값이 없을 때만 쓰는 임시 값이다.
- 로컬은 JSON 파일(git 제외)에 쓰고 읽는다. 배포(Vercel)는 파일을 남길 수 없어 Supabase 표 travel_auto를 읽기만 한다.
  HARUHARU_STORE=supabase(저장창구·원격저장과 같은 스위치)와 SUPABASE_URL, 키(SUPABASE_ANON_KEY 또는 서버 전용
  SUPABASE_SECRET_KEY)가 모두 있을 때만 원격을 읽는다(쓰기 없음).
- 배포판은 요청마다 외부 길찾기를 부르지 않도록 HARUHARU_TRAVEL_AUTOCALC=off로 두고 미리 계산한 값만 읽는다.
- 원격 표 만들기: 이동캐시_supabase표.sql · 올릴 자료: python -m app.단계3_코스검토.이동캐시 --내보내기
"""
import csv
import json
import math
import os
import sys
import time
import urllib.request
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


확인권장=(13,22)  # 결정사항 2차 2항: 판정 경계라 사람 확인 권장
_원격={'시각':0.0,'행':{}}
원격보관초=600


def _원격설정():
    from app.공통.설정 import 설정_읽기
    s=설정_읽기()
    if str(s.get('HARUHARU_STORE','')).strip().lower()!='supabase':return None
    # 읽기만 하므로 공개 키가 있으면 그것을, 없으면 원격저장이 쓰는 서버 전용 키를 쓴다(브라우저로 보내지 않음).
    url=s.get('SUPABASE_URL','').strip().rstrip('/')
    key=(s.get('SUPABASE_ANON_KEY','') or s.get('SUPABASE_SECRET_KEY','')).strip()
    return (url,key) if url.startswith('https://') and key else None


def _원격행들():
    """Supabase travel_auto 전체(수백 줄)를 10분에 한 번 읽어 둔다. 실패하면 빈 값(=미확인)으로 두고 멈추지 않는다."""
    conf=_원격설정()
    if not conf:return {}
    if time.time()-_원격['시각']<원격보관초:return _원격['행']
    url,key=conf
    req=urllib.request.Request(url+'/rest/v1/travel_auto?select=*&limit=5000',
                               headers={'apikey':key,'Authorization':'Bearer '+key,'Accept':'application/json'})
    try:
        with urllib.request.urlopen(req,timeout=4) as res:rows=json.loads(res.read().decode('utf-8'))
    except (OSError,ValueError):rows=None
    if isinstance(rows,list):
        _원격['행']={_키(r.get('from_place'),r.get('to_place')):{
            '출발':r.get('from_place'),'도착':r.get('to_place'),'도보분':r.get('walk_min'),'거리m':r.get('distance_m'),
            '계산방식':r.get('method') or 계산방식,'계산일':r.get('computed_at') or '','확인상태':r.get('check_status') or ''}
            for r in rows if isinstance(r,dict)}
    _원격['시각']=time.time()
    return _원격['행']


def 읽기(출발,도착,파일=기본파일):
    row=_읽기전체(파일).get(_키(출발,도착)) or _원격행들().get(_키(출발,도착))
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
        from app.공통 import 저장창구
        저장창구.쓰기_글(path,json.dumps({'구간':rows},ensure_ascii=False,indent=1))
        return True
    except OSError:return False


머리=['from_place','to_place','walk_min','distance_m','method','computed_at','check_status']


def 내보내기(경로,파일=기본파일):
    """Supabase travel_auto에 'CSV 가져오기'로 올릴 표. 칸 이름은 원격 표와 같다."""
    rows=sorted(_읽기전체(파일).values(),key=lambda r:(r.get('출발',''),r.get('도착','')))
    with Path(경로).open('w',encoding='utf-8',newline='') as f:
        w=csv.writer(f);w.writerow(머리)
        for r in rows:
            m=r.get('도보분')
            w.writerow([r.get('출발'),r.get('도착'),m,r.get('거리m') or '',r.get('계산방식') or 계산방식,r.get('계산일',''),
                        '확인 권장' if isinstance(m,int) and 확인권장[0]<=m<=확인권장[1] else '자동'])
    return len(rows)


if __name__=='__main__':
    if '--내보내기' in sys.argv:
        from app.공통.설정 import 자료_경로, 설정_읽기
        out=자료_경로(설정_읽기())/'이동시간_자동계산_중구동구_2026.csv'
        print(f'{내보내기(out)}구간 → {out}')
