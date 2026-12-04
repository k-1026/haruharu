"""식사 후보 비교와 한 칸 반영. 장소별 임시 코드·AI 재작성·조회 시 저장 없음."""
from copy import deepcopy
from datetime import date, timedelta
from functools import lru_cache
from pathlib import Path
import hashlib
import json
import math
import random
import re

from app.단계3_코스검토.장소정보 import 장소목록, 장소찾기, 좌표, 대표위치, 이동안내, 영업구간, _이름, 요청기억
from app.단계3_코스검토.도로경로 import 키, 거리
from app.단계3_코스검토.운영검토 import 휴무요일
from app.단계3_코스검토.도보판정 import 도보판정, 묶음판정
from app.단계3_코스검토 import 이동캐시

시장안내='구체 식당 미수집: 현장 선택'
경로파일=Path(__file__).resolve().parents[1]/'담당자화면/road-routes.json'
추가경로={}


@lru_cache(maxsize=2)
def _캐시(path,mtime):
    return json.loads(Path(path).read_text(encoding='utf-8')).get('routes',{})


def 위치(name):
    return 좌표(name) or (대표위치(name) or {}).get('중심')


@요청기억
def 구간(a,b):
    pa,pb=위치(a),위치(b)
    if not pa or not pb:return None
    if _이름(a)==_이름(b):
        return {'출발':a,'도착':b,'분':0,'경로':[list(pa),list(pb)],'출처':'같은 장소','확인일':''}
    try:route=추가경로.get(키(pa,pb)) or _캐시(str(경로파일),경로파일.stat().st_mtime_ns).get(키(pa,pb),{})
    except (OSError,ValueError):route={}
    table=이동안내(a,b) or {}
    tmap=table if table.get('상태')=='API수집' and 'TMAP' in str(table.get('출처','')) else {}
    # 사람 확인 전 ODsay 수집·직선거리 추정값은 화면 참고용이라 판정에는 수기 이동표('확인')만 쓴다.
    if table.get('상태')!='확인':table={}
    seconds=route.get('durationSeconds');meters=route.get('distance')
    def ok(v):return isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v) and v>0
    minutes=table.get('도보분');근거='보유 이동표·도보';확인=False
    if not ok(minutes):
        # 결정사항 2차 2항: 자동값은 거리÷4km/h×1.2. 판정 경계(13~22분)·도로 접점 25m 이상은 사람 확인.
        if ok(meters):
            minutes=math.ceil(meters/(4000/60)*1.2);근거='자동 계산(OSM 거리×1.2)'
            snaps=[s for s in route.get('snapDistances') or [] if ok(s)]
            확인=13<=minutes<=22 or max(snaps,default=0)>=25
        elif ok(seconds):minutes=math.ceil(seconds/60);근거='OSRM 도보 예상';확인=True
        else:
            # 경로 모양이 없어도 저장 창구에 남은 자동 계산 값(90일 이내)은 쓴다.
            # 코스에는 '대구광역시 중구 ○○'처럼 긴 이름이 올 수 있어, 저장 창구의 장소 목록 이름으로도 찾는다.
            정식=lambda n:(장소찾기(n) or {}).get('장소명') or n
            saved=이동캐시.읽기(a,b,파일=이동캐시.기본파일) or 이동캐시.읽기(정식(a),정식(b),파일=이동캐시.기본파일)
            minutes=saved.get('도보분') if saved else None
            if minutes:근거='자동 계산(OSM 거리×1.2)';확인=13<=minutes<=22
            # 12/01: 다른 자동 값이 없으면 TMAP 자동 걷는 시간(사람 확인 전, 4km/h)을 쓴다. 새로 넣은 점심 식당처럼
            # 길 모양 캐시가 아직 없는 구간이 '이동시간 자료 필요'로만 막히지 않게 한다. 판정 경계(13~22분)는 사람 확인.
            elif ok(tmap.get('도보분')):
                minutes=tmap['도보분'];근거='TMAP 자동(사람 확인 전)';확인=13<=minutes<=22
                table={'출처':tmap.get('출처'),'확인일':tmap.get('확인일')}
    if minutes is None:return None
    return {'출발':a,'도착':b,'분':minutes,'경로':route.get('points'),
            '출처':table.get('출처') or route.get('source',''),'확인일':table.get('확인일') or route.get('fetchedAt',''),
            '시간근거':근거,'사람확인':확인,
            '주의':'대표 위치 기준 예상 이동시간 · 실제 방문일 재확인'}


def 경로보완(course,id,name,conditions):
    """명시적인 후보 비교 요청 때만 부족한 방향의 도보 경로를 조회한다. 원본 코스·자료 파일에 쓰지 않는다."""
    from app.단계3_코스검토 import 도로경로
    from app.단계3_코스검토.장소정보 import 설정_읽기
    # 배포판(Vercel)은 요청마다 외부 길찾기를 부르지 않는다. 미리 계산한 저장 창구 값만 읽는다.
    if not 이동캐시.자동계산(설정_읽기()):return
    report=비교(course,id,name,conditions)
    for leg in report['후보이동']:
        if leg.get('분') is not None and leg.get('경로'):continue
        a,b=위치(leg['출발']),위치(leg['도착'])
        if not a or not b:continue
        result=도로경로.경로수집([{'일차':1,'좌표':list(a)},{'일차':1,'좌표':list(b)}],{'routes':추가경로},쉬기=0,시간보완=True)
        if len(추가경로)>1000:추가경로.clear()
        추가경로.update(result['routes'])
        route=result['routes'].get(키(a,b)) or {}
        meters=route.get('distance')
        if isinstance(meters,(int,float)) and meters>0:
            이동캐시.쓰기(leg['출발'],leg['도착'],math.ceil(meters/(4000/60)*1.2),meters,파일=이동캐시.기본파일)


def _분(value):
    if not isinstance(value,str) or not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',value):return None
    h,m=map(int,value.split(':'));return h*60+m


def _시각(row,key):
    value=row.get(key) or {}
    return _분(value.get('값')) if isinstance(value,dict) else None


def _행(course,id):
    rows=course.get('칸목록',[])
    matches=[(i,r) for i,r in enumerate(rows) if r.get('칸ID')==id]
    if len(matches)!=1 or matches[0][1].get('시간칸') not in ['점심','저녁']:raise ValueError('식사 일정을 다시 선택하세요.')
    i,row=matches[0]
    meal=next((m for m in course.get('식사목록',[]) if (m.get('안','공통'),m.get('칸ID'))==(row.get('안','공통'),id)),{})
    prev=rows[i-1] if i>0 and rows[i-1].get('일차')==row.get('일차') else None
    nxt=rows[i+1] if i+1<len(rows) and rows[i+1].get('일차')==row.get('일차') else None
    # 12/2: 점심은 장소가 아닌 자유시간이다. 저녁 바로 앞이 점심이면(오후 관광이 없는 예전 저장본) 그 앞의 마지막 관광지에서 걷는 시간을 잰다.
    j=i-1
    while row.get('시간칸')=='저녁' and prev and prev.get('시간칸')=='점심' and j>0 and rows[j-1].get('일차')==row.get('일차'):
        j-=1;prev=rows[j]
    return row,meal,prev,nxt


def _등록후보(course,row,conditions):
    _,meal,_,_=_행(course,row['칸ID'])
    anchor=meal.get('식사기준장소') or row.get('장소명','')
    gu=(장소찾기(anchor) or {}).get('구')
    regions=conditions.get('지역') or ([gu] if gu else [])
    excluded={_이름(x.get('대상명','')) for x in (course.get('운영검토기록') or {}).get('운영확인',[])
              if x.get('칸ID')==row['칸ID'] and x.get('처리')=='제외'}
    return [p for p in 장소목록() if p.get('장소유형') in ['식당','식당가','시장']
            and _이름(p.get('장소명','')) not in excluded
            and row['시간칸'] in p.get('코스칸','') and (not regions or p.get('구') in regions)
            and (not gu or p.get('구')==gu)
            and (row['시간칸']=='저녁' or '(치킨 옵션)' not in p.get('장소명',''))]


def 비교(course,id,name,conditions):
    row,meal,prev,nxt=_행(course,id)
    candidate=next((p for p in _등록후보(course,row,conditions) if p.get('장소명')==name),None)
    if candidate is None:raise ValueError('선택한 지역·식사 시간대의 등록 후보를 고르세요.')
    errors=[];warnings=[]
    start,end=_시각(row,'시각'),_시각(row,'종료시각')
    anchor=meal.get('식사기준장소') or row.get('장소명','')
    ap,cp=위치(anchor),위치(name)
    if not cp:errors.append('후보 위치 확인 필요: 지도 경로를 비교할 수 없습니다.')
    radius=meal.get('권역반경m',1500)
    if not isinstance(radius,(int,float)) or isinstance(radius,bool) or not 100<=radius<=5000:radius=1500
    meters=round(거리(ap,cp)) if ap and cp else None
    if not ap:errors.append('식사 권역 기준 위치 확인 필요')
    if meters is not None and meters>radius:errors.append(f'기존 식사 권역 밖: 기준점에서 {meters}m (반경 {radius}m)')
    hours=candidate.get('운영시간','')
    spans=영업구간(hours)
    if start is None or end is None:warnings.append('식사 시각 미정: 방문일·시각 확정 후 영업과 이동 재확인')
    if len(spans)==1 and start is not None and end is not None:
        opening,closing=map(_분,spans[0][:2]);s,e=start,end
        if opening is not None and closing is not None:
            if closing<=opening:
                closing+=1440
                if s<opening:s+=1440
            if e<s:e+=1440
            if s<opening or e>closing:errors.append('식사 시간과 영업시간 충돌')
    elif len(spans)!=1 and '상시' not in hours:warnings.append('영업시간 상세 확인 필요')
    deadline=_분(candidate.get('마지막입장',''))
    if deadline is not None and start is not None and start>deadline:errors.append('주문 마감 이후 도착')
    if not candidate.get('마지막입장'):warnings.append('주문 마감 확인 필요')
    closed,extra=휴무요일(candidate.get('정기휴무',''))
    if closed is None:warnings.append('정기휴무 상세 확인 필요')
    visit=conditions.get('방문시작일') or (course.get('운영검토기록') or {}).get('방문시작일')
    if visit:
        try:
            day=date.fromisoformat(visit)+timedelta(days=int(row['일차'])-1)
            if closed is not None and day.weekday() in closed:errors.append('방문일 정기휴무')
        except (ValueError,TypeError):warnings.append('방문일 확인 필요')
    else:warnings.append('방문일 미정: 정기휴무 '+(candidate.get('정기휴무') or '확인 필요'))
    warnings.extend(extra)
    if not str(candidate.get('출처URL','')).startswith(('https://','http://')):warnings.append('운영정보 원문 링크 보완 필요')
    basis={'시각':row.get('시각'),'종료시각':row.get('종료시각'),'일차':row.get('일차'),'방문시작일':visit,
           '영업시간':hours,'휴무':candidate.get('정기휴무'),'후보좌표':list(cp) if cp else None,'권역반경m':radius,
           '인접일정':[{k:r.get(k) for k in ['장소명','시각','종료시각']} if r else None for r in [prev,nxt]]}
    market=candidate.get('장소유형')=='시장'
    if market:warnings.append(시장안내)
    savedreports=(meal.get('후보묶음') or {}).get('검토',[])+[meal.get('선택검토') or {}]
    stored=next((r for r in savedreports if r.get('장소명')==name and r.get('비교기준')==basis),{})
    def savedleg(a,b):
        for l in stored.get('후보이동',[]):
            if l.get('출발')!=a or l.get('도착')!=b:continue
            minutes=l.get('분');points=l.get('경로')
            if isinstance(minutes,(int,float)) and not isinstance(minutes,bool) and math.isfinite(minutes) and minutes>=0 and isinstance(points,list) and len(points)>=2:
                return deepcopy(l)
    before=[];after=[]
    for neighbor,incoming in [(prev,True),(nxt,False)]:
        if neighbor is None:continue
        if neighbor.get('시간칸') in ['숙박','2일차오전'] and not 위치(neighbor.get('장소명','')):
            warnings.append('인접 숙소·자유시간 위치 미정: 해당 이동은 위치 지정 후 재확인');continue
        a,b=(neighbor.get('장소명',''),name) if incoming else (name,neighbor.get('장소명',''))
        leg=구간(a,b);archived=savedleg(a,b)
        if archived:
            if leg is None:leg=archived
            elif not leg.get('경로'):leg={**archived,**leg,'경로':archived['경로']}
        old=구간(neighbor.get('장소명',''),row.get('장소명','')) if incoming else 구간(row.get('장소명',''),neighbor.get('장소명',''))
        before.append(old or {'출발':neighbor.get('장소명','') if incoming else row.get('장소명',''),'도착':row.get('장소명','') if incoming else neighbor.get('장소명',''),'분':None})
        after.append(leg or {'출발':a,'도착':b,'분':None})
        if leg is None:errors.append('앞뒤 이동시간 자료 필요: '+a+' → '+b);continue
        if not leg.get('경로'):warnings.append('도로 경로 미확인: '+a+' → '+b)
        t=_시각(neighbor,'종료시각' if incoming else '시각')
        if t is None:warnings.append(('이전' if incoming else '다음')+' 일정 시각 미정: 이동 여유 재확인')
        # 확정 시각만 지켜야 할 약속이다. '가정'(앱이 계산한) 시각은 뒤로 밀 수 있으므로 오류 대신 안내한다.
        확정=lambda r,k:((r or {}).get(k) or {}).get('종류')=='확정'
        if incoming and t is not None and start is not None and t+leg['분']>start:
            if 확정(row,'시각'):errors.append('이전 일정 종료 후 식사 시작까지 이동시간 부족')
            else:warnings.append(f"저녁 시작이 약 {t+leg['분']-start}분 늦어져요(계산 시각이라 뒤로 밀림)")
        if not incoming and t is not None and end is not None and end+leg['분']>t:
            if 확정(neighbor,'시각'):errors.append('다음 일정 시작까지 이동시간 부족')
            else:
                arrive=end+leg['분'];spans=영업구간((장소찾기(neighbor.get('장소명','')) or {}).get('운영시간',''))
                close=None
                if len(spans)==1:
                    o,c,nextday=spans[0];close=_분(c)
                    if close is not None and (nextday or close<=(_분(o) or 0)):close+=1440
                if close is not None and arrive>close:errors.append('다음 일정 운영 종료 후 도착')
                else:warnings.append(f"다음 일정이 약 {arrive-t}분 늦게 시작돼요(계산 시각이라 뒤로 밀림)")
    가족=_가족(conditions)
    for leg in after:leg['판정']=도보판정(leg.get('분'),가족)
    selected=meal.get('경로선택후보')==name and (meal.get('선택검토') or {}).get('비교기준')==basis
    return {'장소명':name,'이름':_이름(name),'치킨':'(치킨 옵션)' in name,'좌표':list(cp) if cp else None,
            '칸ID':id,'시간칸':row['시간칸'],'반영가능':not errors,'오류':errors,'확인필요':list(dict.fromkeys(warnings)),
            '기존이동':before,'후보이동':after,'권역거리m':meters,'권역반경m':radius,
            '권역':meal.get('권역') or anchor,'운영시간':hours,'휴무':candidate.get('정기휴무',''),
            '운영출처':candidate.get('출처URL',''),'자료확인일':candidate.get('확인일',''),
            '경로선택됨':selected,'비교기준':basis,'구역형':market,
            '분류':'불가' if errors else '확인후' if warnings else '바로',
            '상태':('비교 시 이동 조회' if all('앞뒤 이동시간 자료' in e for e in errors) else '선택 불가') if errors else '확인 후 선택' if warnings else '선택 가능'}


def _가족(conditions):
    return '가족' in str((conditions or {}).get('동행') or '')


def 묶음이동판정(course,id,names,conditions):
    """후보 묶음 → 다음 일정 이동을 가장 먼 후보 기준으로 판정한다. 저장하지 않는다."""
    _,_,_,nxt=_행(course,id)
    if nxt is None or not 위치(nxt.get('장소명','')):return {'다음일정':None,'판정':None}
    target=nxt.get('장소명','')
    minutes={n:(구간(n,target) or {}).get('분') for n in names}
    return {'다음일정':target,'판정':묶음판정(minutes,_가족(conditions))}


def 후보목록(course,row,conditions):
    rows=[비교(course,row['칸ID'],p['장소명'],conditions) for p in _등록후보(course,row,conditions)]
    return sorted(rows,key=lambda x:(not x['반영가능'],not x['경로선택됨'],x['치킨'],x['권역거리m'] if x['권역거리m'] is not None else float('inf')))


이야기치킨='원주통닭'


def 추첨씨앗(course,row):
    """12/01 사용자 결정: 식사 후보는 랜덤으로 뽑되, 같은 코스를 다시 열면 같은 후보가 보이게 한다.
    씨앗 = 칸ID·안·그날 장소들·추첨번호. 조회만으로는 바뀌지 않고, 직원이 '다시 뽑기'(추첨번호+1)를 누르거나
    그날 일정이 바뀔 때만 다른 후보가 나온다. 저장하지 않는다."""
    meal=next((m for m in course.get('식사목록',[]) if m.get('칸ID')==row.get('칸ID')),{})
    day=[str(r.get('장소명','')) for r in course.get('칸목록',[]) if r.get('일차')==row.get('일차')]
    number=meal.get('추첨번호',0)
    if not isinstance(number,int) or isinstance(number,bool):number=0
    text='|'.join([str(row.get('칸ID')),str(row.get('안','공통')),*day,str(number)])
    return int(hashlib.sha256(text.encode('utf-8')).hexdigest()[:12],16)


def _이동분(r):
    times=[l['분'] for l in r.get('후보이동',[]) if isinstance(l.get('분'),(int,float))]
    return max(times,default=0)


추천음식파일=Path(__file__).resolve().parents[2]/'research/data/외국인/대구_외국인추천음식상위20_2024.csv'
# 설문 음식 이름 → 식당 대표메뉴에서 찾을 말. 치킨은 점심 후보에서 빠지므로 넣지 않는다.
추천음식말={'불고기':['불고기'],'비빔밥':['비빔밥'],'김밥':['김밥'],'찜갈비':['찜갈비','갈비찜'],'잡채':['잡채'],
        '김치찌개':['김치찌개'],'삼겹살/오겹살':['삼겹살','오겹살'],'라면':['라면'],'떡볶이':['떡볶이'],'떡갈비':['떡갈비'],
        '국밥(돼지,소고기)':['국밥'],'냉면':['냉면'],'국수':['국수','칼국수'],'곱창,막창(구이,전골)':['곱창','막창'],
        '만두(납작만두,삼각만두,잎새만두 등)':['만두'],'우동':['우동']}


@lru_cache(maxsize=1)
def _추천음식표():
    """대구광역시관광실태조사 2024(KOSIS DT_203012_B093) 외국인이 대구 여행에서 가장 추천하고 싶은 음식, 전체·1+2순위."""
    import csv
    try:
        with open(추천음식파일,encoding='utf-8-sig') as f:
            rows=[r for r in csv.DictReader(f) if r.get('category')=='전체' and r.get('band')=='1 + 2순위']
    except OSError:
        return []
    rows.sort(key=lambda r:-float(r.get('value_pct') or 0))
    return [(r['item'],float(r['value_pct']),i+1) for i,r in enumerate(rows)]


@lru_cache(maxsize=None)
def 추천음식(장소명):
    """12/01 사용자 결정: 점심 후보에 설문 상위 음식을 파는 식당을 넣는다. 식당 대표메뉴가 설문 음식에 해당하면
    {'음식','순위','비율'}, 아니면 None. 대표메뉴가 자료에 없으면 추측하지 않는다."""
    row=장소찾기(장소명) or {}
    m=re.search(r'대표메뉴\s*([^.。]+)',str(row.get('비고') or ''))
    # 대표메뉴가 적혀 있거나, 식당 이름 자체에 음식 이름이 들어 있으면(예: 산호찜갈비) 그것으로 본다
    메뉴=re.sub(r'쌀국수|짬뽕','',(m.group(1) if m else '')+' '+str(장소명))  # 베트남 쌀국수·중식 짬뽕은 설문의 한식 국수가 아니다
    for item,pct,rank in _추천음식표():
        if any(w in 메뉴 for w in 추천음식말.get(item,[])):
            return {'음식':item.split('(')[0].split(',')[0],'순위':rank,'비율':pct}
    return None


def 점심후보(reports,시드=None,최대=3,가까움분=20):
    """12/01 사용자 결정: 점심에도 식당 후보를 둔다. 치킨은 넣지 않는다(치킨 식사는 저녁 하루 1번).
    쓸 수 있는 후보(오류·불가 아님, 앞뒤 걸어서 가까움분 이내) 중에서 시드로 최대 3곳을 랜덤으로 뽑고,
    화면에는 걷는 시간이 짧은 순으로 보여 준다. 쓸 후보가 없으면 빈 목록(관광객은 '다른 곳에서 자유롭게')."""
    pool=[r for r in reports if not r.get('구역형') and not r.get('치킨') and not r.get('오류')
          and r.get('분류')!='불가' and r.get('반영가능',True) and _이동분(r)<=가까움분]
    pool=sorted(pool,key=lambda r:(_이동분(r),r.get('권역거리m') if r.get('권역거리m') is not None else float('inf'),r['장소명']))
    if 시드 is not None:
        rnd=random.Random(시드)
        chosen=rnd.sample(pool,min(max(최대,0),len(pool)))
        # 12/01 사용자 결정: 뽑은 후보에 설문 상위 음식 식당이 하나도 없고 쓸 수 있는 곳이 있으면, 가장 먼 후보 하나를 그중 하나로 바꾼다.
        맞음=[r for r in pool if 추천음식(r['장소명'])]
        if chosen and 맞음 and not any(r in 맞음 for r in chosen):
            먼곳=max(chosen,key=pool.index);chosen[chosen.index(먼곳)]=rnd.choice(맞음)
        pool=[r for r in pool if r in chosen]
    return [r['장소명'] for r in pool[:max(최대,0)]]


def 기본후보(course,row,reports):
    """직원이 저장한 후보 묶음이 있으면 그것, 없으면 시드 랜덤 자동 후보. 점심·저녁 공통."""
    meal=next((m for m in course.get('식사목록',[]) if m.get('칸ID')==row.get('칸ID')),{})
    saved=(meal.get('후보묶음') or {}).get('후보') or []
    if saved:return list(saved)
    seed=추첨씨앗(course,row)
    return 점심후보(reports,seed) if row.get('시간칸')=='점심' else 자동후보(reports,시드=seed)


def 다시뽑기(course,id):
    """직원 '다시 뽑기': 추첨번호를 올리고 저장된 후보 묶음을 지워 새 랜덤 후보가 나오게 한다. 새 코스(새 버전)를 돌려준다."""
    row,meal,_,_=_행(course,id)
    result=deepcopy(course)
    _,newmeal,_,_=_행(result,id)
    if not newmeal:
        newmeal={'칸ID':id,'안':row.get('안','공통'),'권역':row.get('장소명',''),'식비포함':'불포함','방식':'자유식'}
        result.setdefault('식사목록',[]).append(newmeal)
    number=meal.get('추첨번호',0)
    if not isinstance(number,int) or isinstance(number,bool):number=0
    newmeal['추첨번호']=number+1
    for key in ['후보묶음','경로선택후보','선택검토']:newmeal.pop(key,None)
    result['식사후보묶음기록']={'칸ID':id,'후보':[],'선택주체':'관광객','추첨번호':number+1,
        '안내':f"직원이 {row['시간칸']} 후보를 다시 뽑았습니다. 공통 일정은 그대로이고 후보만 바뀝니다."}
    return result


def 자동후보(reports,최대=4,가까움분=20,시드=None):
    """치킨 포함 소수 후보. 조회/생성에 공통 사용하며 저장·검토 판정을 바꾸지 않는다.
    4-F1(11/30): 결정사항대로 치킨 1~2곳 + 다른 대구 음식 1~2곳, 총 최대 4곳. 첫 치킨·첫 다른 음식은 가장 가까운 곳을 넣고,
    두 번째는 앞뒤 이동이 모두 가까움분(20분, 저녁 판정의 '주의' 상한) 안일 때만 넣는다. 멀리 있는 후보 하나가 저녁 전체를
    '대중교통 확인'으로 만들기 때문이다(실측: 찜갈비 2곳 21·22분). 치킨이 없으면 억지로 채우지 않는다."""
    def distance(r):return r.get('권역거리m') if r.get('권역거리m') is not None else float('inf')
    def travel(r):
        times=[l['분'] for l in r.get('후보이동',[]) if isinstance(l.get('분'),(int,float))]
        return max(times,default=0)
    nearby=[r for r in reports if not r.get('구역형') and distance(r)<=1500 and travel(r)<=30]
    # 위치 보완 전 보고서도 표시할 수 있으나, 오류 판정/선택 차단은 호출부에서 유지한다.
    if not nearby:nearby=[r for r in reports if not r.get('구역형') and r.get('권역거리m') is None and travel(r)<=30]
    nearby=[r for r in nearby if r.get('치킨') or (not r.get('오류') and r.get('분류')!='불가')]
    ranked=sorted(nearby,key=lambda r:(bool(r.get('오류')) or r.get('분류')=='불가',not r.get('치킨'),travel(r),distance(r),r['장소명']))
    rnd=random.Random(시드) if 시드 is not None else None
    def pick(group,fixed=0):
        group=[r for r in group];out=group[:max(fixed,1)] if rnd is None or fixed else []
        if rnd is None:
            out+=[r for r in group[1:] if travel(r)<=가까움분][:1]
            return out
        # 12/01 랜덤: 앞뒤 걸어서 가까움분 안인 쓸 수 있는 후보 중 시드로 뽑는다(같은 코스면 같은 결과). 없으면 가장 가까운 곳.
        near=[r for r in group if r not in out and travel(r)<=가까움분 and not r.get('오류') and r.get('분류')!='불가']
        if not out and not near:return group[:1]
        return out+rnd.sample(near,min(2-len(out),len(near)))
    # 11/30 사용자 승인: 관광객 화면 치킨 이야기 카드(원주통닭 1978·S127)와 저녁 후보를 맞춘다.
    # 이야기 가게가 쓸 수 있는 상태(오류·불가 아님)면 치킨 첫 자리에 둔다. 다른 치킨은 기존 규칙대로 두 번째로만.
    chickens=[r for r in ranked if r.get('치킨')]
    story=[r for r in chickens if 이야기치킨 in r['장소명'] and not r.get('오류') and r.get('분류')!='불가' and travel(r)<=가까움분]
    # 11/30 사용자 결정: 이야기 가게라도 걸어서 20분(가까움분)을 넘으면 앞세우지 않는다(저녁 이동 '대중교통 확인' 방지).
    chickens=story[:1]+[r for r in chickens if r not in story[:1]]
    chosen=pick(chickens,fixed=len(story[:1]))+pick([r for r in ranked if not r.get('치킨')])
    return list(dict.fromkeys(r['장소명'] for r in chosen))[:max(최대,0)]


def 제안(course,id,conditions,도보분=20,최대=5,rows=None):
    """직원이 고칠 수 있는 후보 세트 초안. 불가·먼 후보는 빼고 저녁은 치킨을 먼저 둔다. 저장하지 않는다."""
    row,meal,prev,_=_행(course,id)
    anchor=meal.get('식사기준장소') or row.get('장소명','')
    market=next((p['장소명'] for p in 장소목록() if p.get('장소유형')=='시장' and _이름(p['장소명'])==_이름(anchor)),None)
    keep=[];found=False
    for r in (후보목록(course,row,conditions) if rows is None else rows):
        if r.get('분류')=='불가':continue
        if market and _이름(r['장소명'])==_이름(market):
            found=True;continue
        leg=구간(prev.get('장소명',''),r['장소명']) if prev else None
        minutes=leg['분'] if leg else None
        # 치킨은 저녁 세트의 필수 요소라 멀어도 제외하지 않는다(가까운 순 정렬로 앞쪽에 둔다).
        if minutes is not None and minutes>도보분 and not (r.get('치킨') and not r.get('구역형')):continue
        distance=r.get('권역거리m')
        keep.append(((not (r.get('치킨') and not r.get('구역형'))),minutes if minutes is not None else float('inf'),
                     distance if distance is not None else float('inf'),r['장소명']))
    names=[k[3] for k in sorted(keep)]
    return ([market] if found else [])+names[:max(최대-(1 if found else 0),0)]


def 반영(course,id,name,conditions,미확인동의=False):
    if _행(course,id)[0]['시간칸']=='점심':
        raise ValueError('점심은 식당 하나를 지정하지 않고 후보 묶음을 저장하세요. 관광객이 자기 지도에서 선택합니다.')
    report=비교(course,id,name,conditions)
    if report['오류']:raise ValueError(' / '.join(report['오류']))
    if report['확인필요'] and 미확인동의 is not True:raise ValueError('남은 확인 사항을 읽고 초안 반영에 동의해 주세요.')
    row,meal,_,_=_행(course,id)
    if report['경로선택됨']:raise ValueError('이미 같은 조건에서 경로 기준으로 선택한 후보입니다.')
    result=deepcopy(course)
    newrow,newmeal,_,_=_행(result,id)
    if not newmeal:
        newmeal={'칸ID':id,'안':row.get('안','공통'),'권역':row.get('장소명',''),'식비포함':'불포함'}
        result.setdefault('식사목록',[]).append(newmeal)
    newmeal.update({'방식':'자유식','식당':'','식사기준장소':meal.get('식사기준장소') or row['장소명'],
                    '경로선택후보':name,'선택검토':deepcopy(report),
                    '추천후보':[x['장소명'] for x in 후보목록(course,row,conditions)]})
    newrow['장소명']=name
    outgoing=next((leg for leg in report['후보이동'] if leg['출발']==name),None)
    newmeal['이동시간']={'분':outgoing['분'] if outgoing else None,'적용조건':'후보 이후 도보 예상시간 · 미정 인접 장소는 위치 지정 후 재확인'}
    if outgoing:newmeal['이후연결']=outgoing['도착']
    for evidence in result.get('장소별근거',[]):
        if evidence.get('칸ID')==id:
            previous=deepcopy(evidence)
            evidence.update({'장소':name,'넣은이유':'담당자가 식사 후보와 앞뒤 이동을 비교해 경로 기준으로 선택',
                             '근거수치':'없음','운영정보':'후보 비교 자료 기준 · 방문일 재확인','이전식사근거':previous})
    for key in ['장소스토리']:
        if isinstance(result.get(key),list):result[key]=[x for x in result[key] if x.get('칸ID')!=id]
    review=result.get('운영검토기록') or {}
    if isinstance(review.get('운영확인'),list):
        review['운영확인']=[x for x in review['운영확인'] if x.get('칸ID')!=id]
    result['식사선택기록']={**report,'이전장소':row['장소명'],'미확인동의':미확인동의,
                          '안내':'식사 한 곳의 경로 기준 후보만 변경. 기존 시간·권역·다른 일정은 보존. 식당 예약·지정식 확정 아님.'}
    return result


def 묶음반영(course,id,names,conditions,미확인동의=False):
    """직원은 후보만 구성한다. 공통 방문 행·시각·기준점은 변경하지 않는다."""
    row,meal,_,_=_행(course,id)
    slot=row['시간칸']
    least=1 if slot=='점심' else 2
    if not isinstance(names,list) or not least<=len(names)<=12 or any(not isinstance(n,str) for n in names):
        raise ValueError(f'{slot} 후보를 {least}개 이상 12개 이하로 선택하세요.')
    if len(set(names))!=len(names):raise ValueError('같은 후보를 중복 선택할 수 없습니다.')
    reports=[비교(course,id,n,conditions) for n in names]
    errors=[e for r in reports for e in r['오류']]
    # 후보 구성은 방문 확정과 다르다. 충돌을 보존한 초안도 명시 동의 후 저장한다.
    if slot=='점심' and any(r['치킨'] for r in reports):
        raise ValueError('점심 후보에는 치킨을 넣지 않습니다. 치킨 식사는 저녁 후보에서 고릅니다.')
    if slot=='저녁' and not any(r['치킨'] and not r['구역형'] for r in reports):
        raise ValueError('저녁 후보 세트에는 치킨 후보가 1곳 이상 필요합니다.')
    if (errors or any(r['확인필요'] for r in reports)) and 미확인동의 is not True:
        raise ValueError('자료 보완이 남은 초안 후보 묶음임을 확인하세요. 관광객 공개 준비 완료가 아닙니다.')
    if (meal.get('후보묶음') or {}).get('후보')==names:raise ValueError('이미 같은 후보 묶음입니다.')
    result=deepcopy(course)
    _,newmeal,_,_=_행(result,id)
    if not newmeal:
        newmeal={'칸ID':id,'안':row.get('안','공통'),'권역':row['장소명'],'식비포함':'불포함'}
        result.setdefault('식사목록',[]).append(newmeal)
    newmeal.update({'방식':'자유식','식당':'','식사기준장소':meal.get('식사기준장소') or row['장소명'],
                    '추천후보':names[:],'후보묶음':{'선택주체':'관광객','후보':names[:],'검토':reports}})
    for key in ['경로선택후보','선택검토']:newmeal.pop(key,None)
    result['식사후보묶음기록']={'칸ID':id,'후보':names[:],'선택주체':'관광객',
        '안내':f'직원이 {slot} 후보 묶음을 저장했습니다. 공통 일정은 유지하며 관광객이 개인 지도에서 선택합니다.'}
    return result


def 관광객묶음(course,conditions):
    """저장 후보만 최신 운영·경로와 대조한다. GET 조회에서 경로 수집·파일 쓰기 없음."""
    result=[]
    for meal in course.get('식사목록',[]):
        try:slot=_행(course,meal['칸ID'])[0]['시간칸']
        except ValueError:continue
        if slot!='저녁':continue
        pack=meal.get('후보묶음')
        if not isinstance(pack,dict):
            row=_행(course,meal['칸ID'])[0]
            pack={'후보':자동후보(후보목록(course,row,conditions),시드=추첨씨앗(course,row))}
        candidates=[]
        for name in pack.get('후보',[]):
            try:report=비교(course,meal['칸ID'],name,conditions)
            except ValueError:
                report={'장소명':name,'이름':_이름(name),'반영가능':False,'오류':['등록·권역 조건이 달라져 직원 재검토 필요'],
                        '확인필요':[],'좌표':None,'후보이동':[],'치킨':False,'구역형':False,'분류':'불가'}
            # 시장의 '구체 식당 미수집' 안내는 선택을 막는 확인 사항이 아니다.
            other=[w for w in report['확인필요'] if w!=시장안내]
            ready=report['반영가능'] and not other and all(l.get('경로') for l in report['후보이동'])
            candidates.append({**report,'선택가능':bool(ready)})
        try:slot=_행(course,meal['칸ID'])[0]['시간칸']
        except ValueError:slot=''
        usable=[c for c in candidates if c['선택가능']]
        if slot=='저녁':
            public=len(usable)>=2 and any(c['치킨'] and not c['구역형'] for c in usable)
        else:public=True  # 점심은 선택 사항: 후보가 없어도 '자유롭게 해결'로 공개한다.
        result.append({'칸ID':meal['칸ID'],'시간칸':slot,'선택주체':'관광객','자유해결허용':True,
                       '후보':candidates,'공개준비':public})
    return result


def 잠근선택_보존(course,old,locked):
    """일반 코스 수정에서도 원래 식사 권역·후보 선택을 보존한다. 이웃 변경 시 이전 비교 결과만 무효화한다."""
    previous={m['칸ID']:m for m in old.get('식사목록',[]) if m.get('칸ID') in locked}
    def neighbors(c,id):
        try:_,_,before,after=_행(c,id)
        except ValueError:return None
        return [{k:r.get(k) for k in ['칸ID','일차','장소명','시각','종료시각']} if r else None for r in [before,after]]
    for meal in course.get('식사목록',[]):
        original=previous.get(meal['칸ID'],{})
        for key in ['식사기준장소','권역반경m','경로선택후보','선택검토','후보묶음']:
            if key in original:meal[key]=deepcopy(original[key])
        if meal.get('선택검토') and neighbors(course,meal['칸ID'])!=neighbors(old,meal['칸ID']):
            meal['선택검토']={}
            course.setdefault('미확인사항',[]).append({'종류':'식사 이동 재확인','대상칸ID':meal['칸ID'],
                '내용':'인접 일정이 바뀌어 이전 식당 후보 비교를 다시 확인해야 합니다. 식사 권역·선택은 보존했습니다.'})
