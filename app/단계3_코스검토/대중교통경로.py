"""명시적으로 실행할 때만 ODsay 대중교통 길찾기로 구간 시간을 모은다. 화면 조회·AI 실행과 분리한 수집 기록.

- 좌표는 이미 검토를 통과한 값(장소 CSV 시설대표점 · 지도_대표위치 권역대표점)만 쓴다. 좌표가 없으면 묻지 않는다.
- 결과는 수기 이동표와 섞지 않고 별도 CSV에 '상태=API수집'으로 쌓는다. 사람이 확인하면 수기 이동표로 옮긴다.
- API 키는 .env의 ODSAY_API_KEY에서 읽고 출력·기록하지 않는다.

사용:
  python app/대중교통경로.py --기록id <기획기록 id> [--안 A]
"""
import argparse
import csv
import json
import math
import time
from datetime import date
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from app.공통.설정 import 설정_읽기, 자료_파일

서버='https://api.odsay.com/v1/api/searchPubTransPathT'
기본파일='이동시간_API수집_중구동구_2026.csv'
열=['출발장소','도착장소','구간','도보_분','대중교통_분','이용노선','기준요일','기준출발시각','도구','확인일','상태','비고',
   '출발좌표','도착좌표','좌표기준','환승횟수','API도보_m','직선거리_m','도보권장']
# 도보 추정: 직선거리 × 우회계수 ÷ 걷는 속도(분당 67m ≈ 시속 4km). 길을 따라 잰 값이 아니라 추정이다.
우회계수=1.3;분당보행m=67;권장거리m=1000


class 가까운구간(ValueError):
    """ODsay가 출발·도착이 너무 가깝다고 답한 구간. 도보 안내 대상이다."""


def 대구범위(p):
    return (isinstance(p,(list,tuple)) and len(p)==2 and all(isinstance(v,(int,float)) for v in p)
            and 35.6<=p[0]<=36.1 and 128.3<=p[1]<=128.9)


def _점(stop):
    """한 일정의 대표점과 기준. 검토된 좌표만 받는다."""
    if 대구범위(stop.get('좌표')):return list(stop['좌표']),stop.get('위치유형') or '시설대표점'
    center=(stop.get('권역표시') or {}).get('중심')
    if 대구범위(center):return list(center),'권역대표점'
    return None,''


def _끝점들(stop):
    """저녁·점심처럼 식당 후보가 있으면 좌표가 확인된 후보마다, 아니면 일정 대표점 하나."""
    if stop.get('식사권역'):
        found=[(c['이름'],list(c['좌표']),'시설대표점') for c in stop.get('식당후보') or [] if 대구범위(c.get('좌표'))]
        if found:return found
    point,basis=_점(stop)
    return [(stop.get('장소명',''),point,basis)] if point else []


def 구간목록(stops):
    legs=[];seen=set()
    for 앞,뒤 in zip(stops,stops[1:]):
        if 앞.get('일차')!=뒤.get('일차'):continue
        for a_name,a,a_basis in _끝점들(앞):
            for b_name,b,b_basis in _끝점들(뒤):
                key=(a_name,b_name)
                if key in seen or a==b:continue
                seen.add(key)
                legs.append({'출발장소':a_name,'도착장소':b_name,'구간':f"{앞.get('시간칸','')}→{뒤.get('시간칸','')}",
                             '출발좌표':a,'도착좌표':b,'좌표기준':f'{a_basis} → {b_basis}'})
    return legs


def 직선거리(a,b):
    """두 [위도, 경도] 사이 거리(m). 하버사인 공식."""
    r=6371000;la1,lo1,la2,lo2=map(math.radians,[a[0],a[1],b[0],b[1]])
    h=math.sin((la2-la1)/2)**2+math.cos(la1)*math.cos(la2)*math.sin((lo2-lo1)/2)**2
    return 2*r*math.asin(math.sqrt(h))


def 도보추정(a,b):
    m=직선거리(a,b);return round(m),max(1,round(m*우회계수/분당보행m))


def 도보권장(거리m,도보분,대중교통분):
    """걷는 편이 버스·지하철보다 빠르거나 같거나, 1km 미만이면 도보 권장."""
    return 거리m<권장거리m or (bool(대중교통분) and 도보분<=대중교통분)


def 요청URL(a,b,key):
    if not 대구범위(a) or not 대구범위(b):raise ValueError('대구 범위를 벗어난 좌표입니다. 위도·경도 순서를 확인하세요.')
    # ODsay는 X=경도, Y=위도. 우리 자료는 [위도, 경도] 순서라 뒤집어 넣는다.
    return 서버+'?'+urlencode({'SX':a[1],'SY':a[0],'EX':b[1],'EY':b[0],'apiKey':key})


def 응답해석(data):
    error=data.get('error')
    if error:
        first=error[0] if isinstance(error,list) and error else error if isinstance(error,dict) else {}
        code=str(first.get('code',''));message=str(first.get('message') or first.get('msg') or '')
        if code=='-98':raise 가까운구간('출발·도착이 700m 이내라 대중교통 경로 없음(도보 안내 대상)')
        raise ValueError(f'ODsay 오류 {code} {message}'.strip())
    paths=(data.get('result') or {}).get('path') or []
    valid=[p for p in paths if isinstance((p.get('info') or {}).get('totalTime'),(int,float)) and p['info']['totalTime']>0]
    if not valid:raise ValueError('대중교통 경로 없음')
    best=min(valid,key=lambda p:p['info']['totalTime']);info=best['info']
    lanes=[]
    for sub in best.get('subPath') or []:
        if sub.get('trafficType') in (1,2):
            lane=(sub.get('lane') or [{}])[0]
            name=lane.get('busNo') or lane.get('name')
            if name:lanes.append(str(name))
    return {'대중교통분':round(info['totalTime']),'이용노선':' → '.join(lanes),
            '환승횟수':int(info.get('busTransitCount',0))+int(info.get('subwayTransitCount',0))-1 if lanes else 0,
            'API도보_m':info.get('totalWalk','')}


def 요청(url):
    with urlopen(Request(url,headers={'User-Agent':'haruharu-course-planner/0.1'}),timeout=20) as response:
        return json.load(response)


def _키(row):
    return (row['출발장소'],row['도착장소'],str(row['출발좌표']),str(row['도착좌표']))


def 수집(legs,existing,묻기=요청,key='',쉬기=1.0):
    rows=[dict(r) for r in existing];have={_키(r) for r in rows};fails={};asked=False
    for leg in legs:
        if _키(leg) in have:continue
        if asked and 쉬기:time.sleep(쉬기)
        asked=True;name=f"{leg['출발장소']} → {leg['도착장소']}"
        거리,걸음=도보추정(leg['출발좌표'],leg['도착좌표'])
        try:found=응답해석(묻기(요청URL(leg['출발좌표'],leg['도착좌표'],key)))
        except 가까운구간 as error:
            # 대중교통 길이 없는 가까운 구간은 도보 추정값으로 남긴다.
            fails[name]=str(error)+' → 도보 추정으로 기록'
            row={'출발장소':leg['출발장소'],'도착장소':leg['도착장소'],'구간':leg['구간'],'도보_분':걸음,'대중교통_분':'',
                 '이용노선':'','기준요일':'','기준출발시각':'','도구':'직선거리 추정','확인일':date.today().isoformat(),
                 '상태':'도보추정','비고':f'700m 이내라 대중교통 경로 없음. 직선 {거리}m × {우회계수} ÷ 분당 {분당보행m}m 추정. 사람 확인 전',
                 '출발좌표':leg['출발좌표'],'도착좌표':leg['도착좌표'],'좌표기준':leg['좌표기준'],'환승횟수':'','API도보_m':'',
                 '직선거리_m':거리,'도보권장':'O'}
            rows.append(row);have.add(_키(row));continue
        except (ValueError,KeyError,TypeError,OSError) as error:
            # 실패 메시지에 요청 URL(키 포함)이 섞일 수 있어 키를 지운다.
            fails[name]=f'{type(error).__name__}: {error}'.replace(key,'***') if key else f'{type(error).__name__}: {error}'
            continue
        row={'출발장소':leg['출발장소'],'도착장소':leg['도착장소'],'구간':leg['구간'],'도보_분':'',
             '대중교통_분':found['대중교통분'],'이용노선':found['이용노선'],'기준요일':'','기준출발시각':'',
             '도구':'ODsay API','확인일':date.today().isoformat(),'상태':'API수집',
             '비고':'ODsay 길찾기 최단시간 경로. 출발 시각 미지정(배차 시간대 반영 안 됨). 도보_분은 직선거리 추정. 사람 확인 전',
             '출발좌표':leg['출발좌표'],'도착좌표':leg['도착좌표'],'좌표기준':leg['좌표기준'],
             '환승횟수':found['환승횟수'],'API도보_m':found['API도보_m'],'직선거리_m':거리,
             '도보권장':'O' if 도보권장(거리,걸음,found['대중교통분']) else ''}
        row['도보_분']=걸음
        rows.append(row);have.add(_키(row))
    return rows,fails


def 도보채우기(rows):
    """예전에 모은 행에 도보 추정·도보 권장을 채운다. API는 다시 부르지 않는다."""
    for r in rows:
        if r.get('직선거리_m') not in (None,'') or not (대구범위(r.get('출발좌표')) and 대구범위(r.get('도착좌표'))):continue
        거리,걸음=도보추정(r['출발좌표'],r['도착좌표']);transit=int(r['대중교통_분']) if str(r.get('대중교통_분','')).isdigit() else 0
        r.update({'도보_분':걸음,'직선거리_m':거리,'도보권장':'O' if 도보권장(거리,걸음,transit) else ''})
        if '직선거리 추정' not in r.get('비고',''):r['비고']=r.get('비고','').replace('. 사람 확인 전','. 도보_분은 직선거리 추정. 사람 확인 전')
    return rows


def 파일():
    return 자료_파일(설정_읽기(),'HARUHARU_TRANSIT_API_FILE',기본파일)


def 읽기(path):
    if not path.exists():return []
    with path.open(encoding='utf-8-sig',newline='') as f:
        rows=list(csv.DictReader(f))
    for r in rows:
        for k in ['출발좌표','도착좌표']:r[k]=json.loads(r[k]) if r.get(k) else None
    return rows


def 쓰기(path,rows):
    temp=path.with_suffix(path.suffix+'.tmp')
    with temp.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=열);w.writeheader()
        for r in rows:w.writerow({k:json.dumps(v) if k in ['출발좌표','도착좌표'] else v for k,v in r.items() if k in 열})
    temp.replace(path)


def main():
    parser=argparse.ArgumentParser(description='저장 코스의 구간별 대중교통 시간을 ODsay로 수집. AI 호출 없음')
    parser.add_argument('--기록id');parser.add_argument('--안',default='A')
    parser.add_argument('--기록폴더',help='기획 기록이 있는 runs 폴더 (기본: app/runs)')
    parser.add_argument('--구간만',action='store_true',help='API를 부르지 않고 물을 구간만 보여 줌')
    parser.add_argument('--도보채우기',action='store_true',help='API 없이 기존 수집 행에 도보 추정만 채움')
    args=parser.parse_args()
    if args.도보채우기:
        path=파일();rows=도보채우기(읽기(path));쓰기(path,rows);print(f'도보 추정 채움 · {len(rows)}행 · API 호출 없음');return
    if not args.기록id:parser.error('--기록id가 필요합니다.')
    from pathlib import Path
    from app.공통 import 기획기록
    from app.서버.담당자요약 import 코스요약
    record=기획기록.읽기(Path(args.기록폴더) if args.기록폴더 else Path(__file__).resolve().parents[1]/'runs',args.기록id)
    plans=[r for r in record['코스안'] if r.get('안id')==args.안]
    if not plans:raise SystemExit(f'{args.안}안이 없습니다.')
    course=max(plans,key=lambda r:r.get('버전',1))['코스']
    legs=구간목록(코스요약(course,{})['일정'])
    if args.구간만:
        for leg in legs:print(f"{leg['구간']:<10} {leg['출발장소']} → {leg['도착장소']}  ({leg['좌표기준']})")
        print(f'구간 {len(legs)}개 · API 호출 없음');return
    key=설정_읽기().get('ODSAY_API_KEY','').strip()
    if not key:raise SystemExit('.env에 ODSAY_API_KEY가 없습니다. 키를 넣은 뒤 다시 실행하세요.')
    path=파일();rows,fails=수집(legs,읽기(path),key=key);쓰기(path,rows)
    print(json.dumps({'저장경로':str(path),'구간':len(legs),'누적기록':len(rows),'실패·도보대상':fails},ensure_ascii=False,indent=1))


if __name__=='__main__':main()
