"""낮 일정의 여유 점검과 자유 점심 권역 제안. 기존 코스·좌표를 새로 쓰지 않는다."""
import re

구성원칙=('오전·오후에 핵심 관광과 가까운 가벼운 방문을 조합한다. 짧은 관광 한 곳만으로 반나절을 비우지 않는다. '
          '다만 120분 이상 충분한 관람/체험, 명시한 휴식·자유시간, 실제 확정된 늦은 시작/이른 종료는 존중한다. '
          '개수를 채우려고 먼 곳을 끼우거나 운영·이동시간을 지어내지 않는다. 점심은 식당 지정/후보 없이 '
          '앞뒤 관광 동선 주변의 자유 권역으로 둔다. 부분 수정은 선택한 범위 밖을 변경하지 않는다.')
# 4-F4(11/30): '가까운'의 기준을 숫자로 알려 준다. 채택 판정(새구간_가까움)과 같은 기준이다.
# 11/30 저녁(17:35 실측 뒤 사용자 결정): 저녁 동선 기준(도보 15분 통과·20분까지 주의)과 맞춘다.
# 1km(약 15분)까지 통과, 1.3km(약 20분)까지는 '이동 주의'로 직원 화면에 남기고 채택, 그보다 멀면 채택하지 않는다.
가까움m=1000
주의m=1300
가까움규칙=('더하는 관광·산책은 앞뒤 장소와 직선 1km(걸어서 약 15분) 안인 곳을 먼저 고른다. 길어도 직선 1.3km(걸어서 약 20분)를 넘지 않게 하고, '
           '후보표 이동이 20분을 넘거나 위치가 먼 곳은 넣지 않는다.')
구성원칙+=' '+가까움규칙
# 4-F6(11/30 사용자 결정): 하룻밤 숙박이 핵심이라 마지막 날은 '오전 관광 → 점심'으로 마무리가 기본이다(귀가 부담을 줄임).
# 15:59 실측에서 AI가 2일차 오전을 비우고 점심부터 시작한 적이 있어, 오전을 비우지 말라고 함께 알린다.
마지막날규칙='여러 날 코스에서 마지막 날도 반드시 오전 관광 1곳 이상 → 점심으로 마무리한다. 점심 한 칸만으로 마지막 날을 짜지 않는다. 담당자가 마지막 날 종료 시각을 늦게 정했을 때만 점심 뒤 오후 관광을 넣는다.'
구성원칙+=' '+마지막날규칙


def _minutes(value):
    value=(value or {}).get('값','') if isinstance(value,dict) else str(value or '')
    m=re.fullmatch(r'(\d{1,2}):(\d{2})',value)
    return int(m[1])*60+int(m[2]) if m else None


def 구성점검(course):
    rows=course.get('칸목록',[]);result=[]
    ending=course.get('코스시작종료') or {}
    for day in dict.fromkeys(r.get('일차',1) for r in rows):
        daily=[r for r in rows if r.get('일차',1)==day]
        lunch=next((i for i,r in enumerate(daily) if r.get('시간칸')=='점심'),None)
        if lunch is None:continue
        end=next((i for i in range(lunch+1,len(daily)) if daily[i].get('시간칸') in ['저녁','밤','숙박']),len(daily))
        segments=[('오전',daily[:lunch])]  # 4-F6: 오전이 비면(점심부터 시작) 방문 0으로 보완필요가 된다
        if end>lunch+1 or end<len(daily) and daily[end].get('시간칸')=='저녁':segments.append(('오후',daily[lunch+1:end]))
        for period,segment in segments:
            visits=[r for r in segment if r.get('시간칸') in ['낮','낮오후','2일차오전'] and not re.search('자유시간|휴식',r.get('장소명',''))]
            duration=sum(r.get('머무는시간') or 0 for r in visits if type(r.get('머무는시간')) in (int,float))
            rest=any(re.search('자유시간|휴식',r.get('장소명','')) for r in segment)
            fixed=next((r for r in visits if (r.get('시각') or {}).get('종류')=='확정'),{})
            late=period=='오전' and (_minutes(fixed.get('시각')) or 0)>=11*60
            limit=_minutes(ending.get('종료시각'));start=_minutes(visits[0].get('시각')) if visits else None
            short=period=='오후' and str(ending.get('종료일차'))==str(day) and limit is not None and start is not None and 0<=limit-start<120
            sparse=len(visits)<2 and duration<120 and not rest and not late and not short
            reason=('명시된 휴식·자유시간 유지' if rest else '확정된 늦은 시작 유지' if late else '확정된 이른 종료 유지' if short else
                    '충분한 관람·체험 시간' if duration>=120 else
                    f'{period} 일정 없음 · 가까운 관광·산책 보완 검토' if sparse and not segment else
                    '가까운 관광·산책 보완 검토' if sparse else '여러 방문으로 구성')
            result.append({'일차':day,'시간대':period,'방문수':len(visits),'관람분':duration,'보완필요':sparse,'설명':reason})
    return result


def _구간들(course):
    rows=[r for r in course.get('칸목록',[]) if r.get('시간칸')!='숙박']
    return {(a.get('장소명',''),b.get('장소명','')) for a,b in zip(rows,rows[1:]) if a.get('일차',1)==b.get('일차',1)}


def 직선(a,b):
    """두 장소의 직선 거리(m). 근대골목·서문시장 같은 권역은 대표 위치 중심을 쓴다(점심 권역과 같은 방식). 위치를 모르면 None."""
    from app.단계3_코스검토.장소정보 import 좌표, 대표위치
    from app.단계3_코스검토.도로경로 import 거리
    def 위치(name):
        return 좌표(name) or (대표위치(name) or {}).get('중심')
    pa,pb=위치(a),위치(b)
    return 거리(pa,pb) if pa and pb else None


def 먼구간_문장(a,b,d):
    """20분(직선 1.3km)을 넘는 구간의 직원용 안내. 원인과 다음 행동을 함께 쓴다."""
    return (f"{_짧게(a)} → {_짧게(b)} 직선 약 {round(d/100)/10}km(걸어서 20분 넘게 예상). "
            "걷기에는 멀어요. 대중교통 안내를 붙이거나 가까운 장소로 순서를 바꿔 주세요.")


def _새구간거리(course,candidate):
    """후보 코스에 새로 생긴 같은 날 구간과 직선 거리(m). 위치를 모르면 None."""
    return [(a,b,직선(a,b)) for a,b in sorted(_구간들(candidate)-_구간들(course)) if a!=b]


def 새구간_가까움(course,candidate):
    """새로 생긴 같은 날 구간이 모두 직선 주의m(걸어서 약 20분) 안인지. 위치를 모르면 가깝다고 보지 않는다."""
    return all(d is not None and d<=주의m for _,_,d in _새구간거리(course,candidate))


def 새구간_주의(course,candidate):
    """가까움m(약 15분)은 넘고 주의m(약 20분) 안인 새 구간. 채택하되 직원 화면에 '이동 주의'로 남긴다."""
    return [(a,b,d) for a,b,d in _새구간거리(course,candidate) if d is not None and 가까움m<d<=주의m]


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
        return sum(r.get('종류') in ['운영 충돌','이동 상한 초과'] for r in c.get('미확인사항',[]))
    def unknown(c):
        return sum(r.get('종류')=='이동 시간 미확인' for r in c.get('미확인사항',[]))
    def travel_issues(c):
        # '확인 불가'(이동 기록 없음)는 unknown·가까운 새 구간으로 따로 본다. 상한 초과 등은 그대로 늘면 안 된다.
        return {(r.get('C번호'),r.get('결과'),r.get('메모')) for r in c.get('체크리스트',[])
                if r.get('C번호')=='C4' and r.get('결과') not in ['통과','확인 불가']}
    # 4-F4(11/30): 가까운 관광을 더하면 새 구간의 이동 기록이 없어 '이동 시간 미확인'이 늘 수밖에 없다(실측 2번 모두 이 이유로 거절).
    # 새로 생긴 구간이 모두 직선 1.3km(걸어서 약 20분) 안이면 받아들이고, 미확인 구간은 직원 화면에 '확인 필요'로 그대로 남긴다.
    # (11/30 저녁: 1km→1.3km. 1km를 넘는 구간은 아래에서 '이동 주의'로 남긴다.)
    # 16:58 실측: 빈 구간(0곳)을 관광 1곳으로 채운 보완이 '보완필요 수'가 같아 버려졌다. 빈 구간은 2점, 짧은 구간은 1점으로 센다.
    def 부족점수(rows):
        return sum((2 if not r['방문수'] else 1) for r in rows if r['보완필요'])
    unknown_ok=unknown(candidate)<=unknown(course) or 새구간_가까움(course,candidate)
    improved=(preserved and covered and retained and risks(candidate)<=risks(course) and unknown_ok
              and travel_issues(candidate).issubset(travel_issues(course))
              and 부족점수(after)<부족점수(before))
    주의=[]
    if improved:
        # 15분은 넘고 20분 안인 새 구간은 채택하되 직원이 지도에서 확인하도록 미확인 사항에 원인과 다음 행동을 남긴다.
        names={}
        for r in candidate.get('칸목록',[]):names.setdefault(r.get('장소명'),r.get('칸ID'))
        주의=[{'종류':'이동 주의','대상칸ID':names.get(b),'구간':[_짧게(a),_짧게(b)],
              '내용':f"{_짧게(a)} → {_짧게(b)} 직선 약 {round(d/100)/10}km(걸어서 15~20분 예상). 낮 구성 보완으로 새로 생긴 구간이니 지도 앱으로 실제 도보 시간을 확인하세요."}
             for a,b,d in 새구간_주의(course,candidate)]
        if 주의:
            candidate=dict(candidate);candidate['미확인사항']=list(candidate.get('미확인사항') or [])+주의
    return (candidate if improved else course),{'시도':True,'반영':improved,'점검':after if improved else before,
            **({'주의':[x['내용'] for x in 주의]} if 주의 else {}),
            '안내':('낮 구성 보완을 반영했습니다.'+(f" 걸어서 15~20분 구간 {len(주의)}곳은 '이동 주의'로 남겼습니다." if 주의 else ''))
                   if improved else '무리한 추가 없이 초안을 유지합니다. 남은 구간은 구성 보완이 필요합니다.'}


def _짧게(name):
    return re.sub(r'^대구광역시\s*(중구|동구)\s*','',str(name or ''))


def 이동주의_이어받기(이전,course):
    """고쳐 쓴 판(2버전 이후)은 낮 구성 보완을 다시 하지 않아 '이동 주의'가 사라진다(11/30 17:48 실측 A안 2버전).
    이전 판의 이동 주의 중 새 판에도 그대로 남은 구간만 이어 붙인다. 구간이 바뀌었으면 넘기지 않는다."""
    old=[r for r in (이전 or {}).get('미확인사항') or [] if isinstance(r,dict) and r.get('종류')=='이동 주의']
    if not old:return course
    segments={(_짧게(a),_짧게(b)):b for a,b in _구간들(course)}
    names={}
    for r in course.get('칸목록',[]):names.setdefault(r.get('장소명'),r.get('칸ID'))
    have={r.get('내용') for r in course.get('미확인사항') or [] if isinstance(r,dict) and r.get('종류')=='이동 주의'}
    add=[]
    for r in old:
        found=re.match(r'(.+?) → (.+?) 직선',r.get('내용') or '')  # '구간'이 없던 예전 기록은 문장에서 읽는다
        key=tuple(r.get('구간') or ()) or ((found.group(1),found.group(2)) if found else None)
        if key in segments and r.get('내용') not in have:
            have.add(r.get('내용'))
            add.append({**{k:v for k,v in r.items() if k!='대상 칸ID'},'대상칸ID':names.get(segments[key])})
    if not add:return course
    course=dict(course);course['미확인사항']=list(course.get('미확인사항') or [])+add
    return course


def 고쳐쓴판_이동주의(이전,course):
    """고쳐 쓴 판에서 새로 생긴 같은 날 구간 중 직선 1~1.3km(걸어서 15~20분 예상)에 '이동 주의'를 붙인다.
    고쳐 쓰기는 낮 구성 보완을 다시 하지 않아 새 구간이 이 점검을 받지 않았다(11/30 22:25 실측). AI를 다시 부르지 않는 계산이다.
    이미 같은 구간의 이동 주의가 있으면(이어받은 것 포함) 다시 붙이지 않는다."""
    have={tuple(r.get('구간') or ()) for r in course.get('미확인사항') or [] if isinstance(r,dict) and r.get('종류')=='이동 주의'}
    have|={(m.group(1),m.group(2)) for r in course.get('미확인사항') or [] if isinstance(r,dict) and r.get('종류')=='이동 주의'
           for m in [re.match(r'(.+?) → (.+?) 직선',r.get('내용') or '')] if m}
    names={}
    for r in course.get('칸목록',[]):names.setdefault(r.get('장소명'),r.get('칸ID'))
    add=[{'종류':'이동 주의','대상칸ID':names.get(b),'구간':[_짧게(a),_짧게(b)],
          '내용':f"{_짧게(a)} → {_짧게(b)} 직선 약 {round(d/100)/10}km(걸어서 15~20분 예상). 코스를 고쳐 쓰며 새로 생긴 구간이니 지도 앱으로 실제 도보 시간을 확인하세요."}
         for a,b,d in 새구간_주의(이전 or {},course) if (_짧게(a),_짧게(b)) not in have]
    if not add:return course
    course=dict(course);course['미확인사항']=list(course.get('미확인사항') or [])+add
    return course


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
