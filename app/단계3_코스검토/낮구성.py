"""낮 일정의 여유 점검과 자유 점심 권역 제안. 기존 코스·좌표를 새로 쓰지 않는다."""
import re

구성원칙=('오전·오후에 핵심 관광과 가까운 가벼운 방문을 조합한다. 짧은 관광 한 곳만으로 반나절을 비우지 않는다. '
          '다만 120분 이상 충분한 관람/체험, 명시한 휴식·자유시간, 실제 확정된 늦은 시작/이른 종료는 존중한다. '
          '개수를 채우려고 먼 곳을 끼우거나 운영·이동시간을 지어내지 않는다. 점심은 식당 지정/후보 없이 '
          '앞뒤 관광 동선 주변의 자유 권역으로 둔다. 부분 수정은 선택한 범위 밖을 변경하지 않는다.')


def _minutes(value):
    value=(value or {}).get('값','') if isinstance(value,dict) else str(value or '')
    m=re.fullmatch(r'(\d{1,2}):(\d{2})',value)
    return int(m[1])*60+int(m[2]) if m else None


def 구성점검(course):
    rows=course.get('칸목록',[]);result=[]
    for day in dict.fromkeys(r.get('일차',1) for r in rows):
        daily=[r for r in rows if r.get('일차',1)==day]
        lunch=next((i for i,r in enumerate(daily) if r.get('시간칸')=='점심'),None)
        if lunch is None:continue
        end=next((i for i in range(lunch+1,len(daily)) if daily[i].get('시간칸') in ['저녁','밤','숙박']),len(daily))
        segments=[('오전',daily[:lunch])]
        if end>lunch+1 or end<len(daily) and daily[end].get('시간칸')=='저녁':segments.append(('오후',daily[lunch+1:end]))
        for period,segment in segments:
            visits=[r for r in segment if r.get('시간칸') in ['낮','낮오후','2일차오전'] and not re.search('자유시간|휴식',r.get('장소명',''))]
            duration=sum(r.get('머무는시간') or 0 for r in visits if type(r.get('머무는시간')) in (int,float))
            rest=any(re.search('자유시간|휴식',r.get('장소명','')) for r in segment)
            fixed=next((r for r in visits if (r.get('시각') or {}).get('종류')=='확정'),{})
            late=period=='오전' and (_minutes(fixed.get('시각')) or 0)>=11*60
            ending=course.get('코스시작종료') or {}
            limit=_minutes(ending.get('종료시각'));start=_minutes(visits[0].get('시각')) if visits else None
            short=period=='오후' and str(ending.get('종료일차'))==str(day) and limit is not None and start is not None and 0<=limit-start<120
            sparse=len(visits)<2 and duration<120 and not rest and not late and not short
            reason=('명시된 휴식·자유시간 유지' if rest else '확정된 늦은 시작 유지' if late else '확정된 이른 종료 유지' if short else
                    '충분한 관람·체험 시간' if duration>=120 else '가까운 관광·산책 보완 검토' if sparse else '여러 방문으로 구성')
            result.append({'일차':day,'시간대':period,'방문수':len(visits),'관람분':duration,'보완필요':sparse,'설명':reason})
    return result


def 구성보완(course,callback,enabled=True):
    """새 전체 코스에 한 번만 보완 기회를 준다. 실패/퇴보 결과와 확정 방문 변경은 채택하지 않는다."""
    before=구성점검(course);needs=[r for r in before if r['보완필요']]
    if not needs or not enabled:return course,{'시도':False,'반영':False,'점검':before}
    candidate=callback(needs)
    if not isinstance(candidate,dict):return course,{'시도':True,'반영':False,'점검':before,'안내':'후보 자료 안에서 보완하지 못해 원래 초안을 유지합니다.'}
    fixed=[r for r in course.get('칸목록',[]) if any((r.get(k) or {}).get('종류')=='확정' for k in ['시각','종료시각'])]
    lookup={r.get('칸ID'):r for r in candidate.get('칸목록',[])}
    preserved=all(all(lookup.get(r.get('칸ID'),{}).get(k)==r.get(k) for k in ['장소명','일차']+
                    [k for k in ['시각','종료시각'] if (r.get(k) or {}).get('종류')=='확정']) for r in fixed)
    after=구성점검(candidate)
    periods={(r['일차'],r['시간대']) for r in before}
    covered=periods.issubset({(r['일차'],r['시간대']) for r in after})
    original_ids={r.get('칸ID') for r in course.get('칸목록',[]) if r.get('시간칸') in ['점심','저녁','숙박','밤']}
    retained=original_ids.issubset(lookup)
    def risks(c):
        return sum(r.get('종류') in ['운영 충돌','이동 상한 초과','이동 시간 미확인'] for r in c.get('미확인사항',[]))
    def travel_issues(c):
        return {(r.get('C번호'),r.get('결과'),r.get('메모')) for r in c.get('체크리스트',[])
                if r.get('C번호')=='C4' and r.get('결과')!='통과'}
    improved=(preserved and covered and retained and risks(candidate)<=risks(course)
              and travel_issues(candidate).issubset(travel_issues(course))
              and sum(r['보완필요'] for r in after)<len(needs))
    return (candidate if improved else course),{'시도':True,'반영':improved,'점검':after if improved else before,
            '안내':'낮 구성 보완을 반영했습니다.' if improved else '무리한 추가 없이 초안을 유지합니다. 남은 구간은 구성 보완이 필요합니다.'}


def 점심권역(course,row):
    from app.단계3_코스검토.장소정보 import 좌표, 대표위치, _이름
    daily=[r for r in course.get('칸목록',[]) if r.get('일차')==row.get('일차')]
    index=next((i for i,r in enumerate(daily) if r.get('칸ID')==row.get('칸ID')),None)
    neighbors=[] if index is None else list(reversed(daily[:index]))+daily[index+1:]
    for nearby in neighbors:
        if nearby.get('시간칸') not in ['낮','낮오후']:continue
        name=nearby.get('장소명','');area=대표위치(name) or {};point=좌표(name) or area.get('중심')
        if not point:continue
        return {'이름':_이름(name)+' 주변','중심':list(point),'반경m':500,'기준장소':name,
                '설명':'관광 동선 주변의 점심 자유 권역 제안 · 식당·재집결 장소 지정 없음',
                '위치주의':'보유 관광지/권역 대표 위치 기준 · 실제 식당과 보행 경로는 선택에 따라 달라집니다.'}
    return {'이름':'주변 자유 권역','중심':None,'반경m':None,'기준장소':'',
            '설명':'점심은 식당 지정 없이 자유롭게 이용합니다. 권역 위치 자료 보완 필요','위치주의':''}
