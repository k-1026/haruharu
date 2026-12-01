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
# ②(12/01 사용자 결정): 23:28 실측에서 A·B를 한 번에 보완하라고 하자 AI가 B안을 '대안불가'로 비워 보냈다.
# B안은 이미 있는 안이니 빈 구간만 채우고 꼭 함께 내게 한다(AI 추가 호출 없음).
B안유지규칙=('초안주문서에 B안이 있으면 B안은 이미 정한 안이다. B안을 만들지 말지 다시 판단하지 말고 "대안불가이유"를 쓰지 않는다. '
           'B안도 낮구성보완의 B 구간만 가까운 후보로 채워 A안과 함께 반드시 낸다. 채울 후보가 없으면 B안 초안을 그대로 낸다.')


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


def 이동기록있음(a,b):
    """두 장소 사이 실제 이동 기록(수기·ODsay·TMAP 보행)이 있는지. 있으면 직선 추정 '이동 주의'를 붙이지 않는다.
    12/01 실측: 이동 기록(TMAP 24분)이 있는데도 '직선 1.1km 15~20분 예상' 주의가 남아 검증이 '서로 어긋남'으로 반려했다.
    기록이 있는 구간은 이동 판정(C4 상한·자동 조회 안내)이 실제 값으로 따로 본다."""
    from app.단계3_코스검토.장소정보 import 이동안내
    try:
        found=이동안내(a,b)
    except Exception:
        return False
    return bool(found and (found.get('도보분') or found.get('대중교통분')))


def 새구간_주의(course,candidate):
    """가까움m(약 15분)은 넘고 주의m(약 20분) 안인 새 구간. 채택하되 직원 화면에 '이동 주의'로 남긴다.
    실제 이동 기록이 있는 구간은 빼고(직선 추정과 실제 값이 어긋나지 않게) 기록이 없는 구간만 남긴다."""
    return [(a,b,d) for a,b,d in _새구간거리(course,candidate)
            if d is not None and 가까움m<d<=주의m and not 이동기록있음(a,b)]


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
    # 이어받을 때도 그 사이 이동 기록이 생긴 구간은 넘기지 않는다(12/01 TMAP 자동 수집 뒤 예전 주의가 남던 문제).
    segments={(_짧게(a),_짧게(b)):b for a,b in _구간들(course) if not 이동기록있음(a,b)}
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


def _부족점수(rows):
    return sum((2 if not r['방문수'] else 1) for r in rows if r['보완필요'])


def 구성유지안내(이전):
    """⑤(11/30 사용자 결정): 고쳐 쓸 때 AI에게 '지금 시간대별 관광 수'를 숫자로 알려 줄이지 않게 한다(AI 추가 호출 없음).
    23:28 실측: 총괄이 A안을 고쳐 쓰며 1일차 오후 관광 2곳을 1곳으로 줄였다(고쳐 쓰기에는 낮 구성 검사가 없음)."""
    return [f"{r['일차']}일차 {r['시간대']} 관광 {r['방문수']}곳" for r in 구성점검(이전 or {}) if r['방문수']]


구성유지규칙=('구성유지의 시간대별 관광 수를 줄이지 않는다. 고칠 문제 때문에 관광을 빼야 하면 같은 시간대에 '
           '앞뒤 장소와 가까운 다른 관광으로 바꾼다.')


def _주문서로(course,후보표):
    """완성 코스 → 주문서. 점심 칸은 이름이 앞 관광지로 바뀌어 있으니(216744d) AI가 고른 원래 번호로 되돌리고,
    장소 이유도 함께 옮긴다. 다시 조립해도 점심이 관광지와 같은 장소로 잡히지 않게 하기 위함이다."""
    from app.단계3_코스검토.코스조립 import 이전_주문서
    order=이전_주문서(course or {},후보표)
    바뀜=(course or {}).get('점심기준변경') or {}
    이유=(course or {}).get('장소이유') or {}
    for c in order['칸']:
        b=바뀜.get(c['칸ID']) or {}
        p=후보표['장소'].get(b.get('AI선택번호')) or {}
        if b and p.get('장소명')==b.get('AI선택장소'):c['장소']=b['AI선택번호']
        if 이유.get(c['칸ID']):c['이유']=이유[c['칸ID']]
    for m in order['식사']:
        m['권역']=next((c['장소'] for c in order['칸'] if c['칸ID']==m['칸ID']),m['권역'])
    return order


글지적종류={'수치','표현'}  # 12/01 사용자 결정: 설명 글(숫자·표현)만 겨눈 지적은 장소를 빼라는 뜻이 아니다


def _지적대상(칸ID,이름,지적글):
    """검증 지적이 이 칸을 겨눴는지와 그 종류. 반환: None(안 겨눔) · '글'(숫자·표현 지적만) · '장소'(그 밖).
    '[종류] 칸ID: 내용' 모양이면 앞머리(':' 앞)만 본다. 23:28 실측: 저녁 칸 지적 본문에 '직전 칸은 약령시 한의약박물관'처럼
    이름이 언급만 된 것을 대상으로 잘못 보지 않게 한다. 모양 없는 자유 글은 전체에서 칸ID·이름을 찾고 '장소'로 본다(조심하는 쪽)."""
    def 있음(t):
        return bool(re.search(rf'(?<![\w-]){re.escape(칸ID)}(?![\w-])',t)) or bool(이름 and 이름 in t)
    종류=set()
    for 줄 in ([지적글] if isinstance(지적글,str) else list(지적글 or [])):
        m=re.match(r'\s*\[([^\]]+)\]\s*([^:]+):',줄 or '')
        if 있음(m.group(2) if m else 줄 or ''):종류.add(m.group(1).strip() if m else '자유글')
    if not 종류:return None
    return '글' if 종류<=글지적종류 else '장소'


def 빠진관광_되살리기(이전,course,후보표,조립함수,지적글='',장소이유=None):
    """④(11/30 사용자 결정): 고쳐 쓴 판에서 오전·오후 관광이 줄었으면 이전 판에서 빠진 관광 칸을 코드가 다시 넣는다(0초, AI 없음).
    - 이전 판 방문(장소 번호·머무는 시간·근거·이유)을 그대로 되돌리며 새 장소를 만들지 않는다.
    - 검증 지적이 그 칸의 장소 자체(운영·출처 등, 모양 없는 자유 글 포함)를 겨눴으면 AI가 일부러 뺀 것으로 보고 되살리지 않는다.
      숫자·표현 지적만 받았으면(12/01 사용자 결정) 되살리되 설명 글은 기본 문구로 바꾼다. 지적글은 문자열이나 목록.
    - 넣은 뒤에도 낮 구성 보완과 같은 채택 검사(운영 위험·걸어서 20분·식사칸 유지·부족점수 감소)를 통과해야 한다.
    되살린 것이 없으면 (원래 코스, 기록 또는 None)."""
    import copy
    from app.단계3_코스검토.장소정보 import _이름
    if _부족점수(구성점검(course))<=_부족점수(구성점검(이전 or {})):return course,None
    old,new=_주문서로(이전,후보표),_주문서로(course,후보표)
    있는번호={c['장소'] for c in new['칸']}
    빠진=[c for c in old['칸'] if c.get('시간칸') in ['낮','낮오후','2일차오전'] and c['장소'] not in 있는번호]
    if not 빠진:return course,None
    이름={c['칸ID']:_짧게((후보표['장소'].get(c['장소']) or {}).get('장소명','')) for c in 빠진}
    현재,주문,되살림,못함,글지적=course,new,[],[],[]
    for c in 빠진:
        n=이름[c['칸ID']];n짧=_이름(n)
        if _부족점수(구성점검(현재))<=_부족점수(구성점검(이전 or {})):break  # 이전 판만큼 채워졌으면 더 넣지 않는다
        대상=_지적대상(c['칸ID'],n짧,지적글)
        if 대상=='장소':
            못함.append(f'{n}: 장소 자체(운영·출처 등)가 검증 지적 대상이라 되살리지 않음');continue
        olds=old['칸'];i=olds.index(c)
        앞번호=[x['장소'] for x in reversed(olds[:i]) if x['일차']==c['일차']]
        시험=copy.deepcopy(주문);칸=시험['칸']
        pos=next((max(k for k,x in enumerate(칸) if x['장소']==p and x['일차']==c['일차'])+1
                  for p in 앞번호 if any(x['장소']==p and x['일차']==c['일차'] for x in 칸)),None)
        if pos is None:pos=next((k for k,x in enumerate(칸) if x['일차']==c['일차']),len(칸))
        쓴id={x['칸ID'] for x in 칸};새id=c['칸ID'] if c['칸ID'] not in 쓴id else c['칸ID']+'-되살림'
        기본이유='이전 판에 있던 방문을 되살림(오전·오후 구성 유지)'
        # 숫자·표현 지적을 받은 칸은 지적받은 설명 글을 다시 쓰지 않고 기본 문구로 바꾼다
        이유=기본이유 if 대상=='글' else (장소이유 or {}).get(c['칸ID']) or c.get('이유') or 기본이유
        칸.insert(pos,{**c,'칸ID':새id,'이유':이유})
        후보,문제=조립함수({'안':시험})
        if 문제 or not isinstance(후보,dict):
            못함.append(f'{n}: 다시 넣으면 코스 검사를 통과하지 못함');continue
        # 주문서로 다시 조립하면 AI가 쓴 기록(희망반영·대안설명·장소이유 등)이 빠지므로 고쳐 쓴 판 것을 이어 붙인다
        후보={**{k:v for k,v in 현재.items() if k not in 후보},**후보,
             '장소이유':{**(현재.get('장소이유') or {}),**(후보.get('장소이유') or {})}}
        결과,기록=구성보완(현재,lambda _:후보)
        if not 기록.get('반영'):
            못함.append(f'{n}: 다시 넣으면 운영·이동(걸어서 20분)·구성 조건을 지키지 못함');continue
        현재,주문=결과,시험;되살림.append(n)
        if 대상=='글':글지적.append(n)
    기록={'되살림':되살림,'못함':못함,**({'글지적_되살림':글지적} if 글지적 else {}),
         '안내':(f"고쳐 쓰며 빠진 관광 {len(되살림)}곳({', '.join(되살림)})을 이전 판에서 되살렸습니다." if 되살림 else
                '고쳐 쓰며 줄어든 오전·오후 관광을 되살리지 못했습니다. 남은 구간은 구성 보완이 필요합니다.')}
    return 현재,기록


def 점심권역(course,row):
    from app.단계3_코스검토.장소정보 import 좌표, 대표위치, _이름
    daily=[r for r in course.get('칸목록',[]) if r.get('일차')==row.get('일차')]
    index=next((i for i,r in enumerate(daily) if r.get('칸ID')==row.get('칸ID')),None)
    neighbors=[] if index is None else list(reversed(daily[:index]))+daily[index+1:]
    # 12/01: 점심 칸이 시장·관광 권역(서문시장 등, 식당 아님)이면 그 칸 자체를 권역 기준으로 쓴다.
    # 이웃 관광지 기준만 쓰면 '칸=서문시장, 권역=근대골목 주변'이 어긋나 검증이 매번 반려했다.
    from app.단계3_코스검토.장소정보 import 장소찾기
    자기=장소찾기(row.get('장소명','')) or {}
    if 자기 and 자기.get('장소유형') not in ['식당','식당가']:neighbors=[{**row,'시간칸':'낮'}]+neighbors
    for nearby in neighbors:
        if nearby.get('시간칸') not in ['낮','낮오후']:continue
        name=nearby.get('장소명','');area=대표위치(name) or {};point=좌표(name) or area.get('중심')
        if not point:continue
        return {'이름':_이름(name)+' 주변','중심':list(point),'반경m':500,'기준장소':name,
                '설명':'관광 동선 주변의 점심 권역 · 이 주변 식당 후보 중 고르거나 다른 곳 자유 · 재집결 장소 없음',
                '위치주의':'보유 관광지/권역 대표 위치 기준 · 실제 식당과 보행 경로는 선택에 따라 달라집니다.'}
    return {'이름':'주변 자유 권역','중심':None,'반경m':None,'기준장소':'',
            '설명':'점심은 식당 후보 중 고르거나 다른 곳에서 자유롭게 먹습니다. 권역 위치 자료 보완 필요','위치주의':''}


# 12/01 ①(사용자 결정): 오전·오후 빈 구간 채우기를 AI(약 40초) 대신 코드로 한다.
# 후보표의 관광지 중 앞뒤 장소와 직선 1km(걸어서 약 15분) 안인 곳을 가까운 순으로 하나씩 넣어 보고,
# 기존 채택 판정(구성보완: 확정 시각·식사 칸 유지, 운영 충돌·이동 문제 늘지 않음, 부족 점수 줄어듦)을 통과한 것만 남긴다.
# 근거·운영주체 번호는 지어내지 않고 비워 둔다(코드가 후보표에서 사실 값만 조립).
채우기이유='오전·오후가 짧아 앞뒤 관광 동선에 이어 더한 관광입니다.'
채우기분=60


def _채울후보(후보표,쓴이름):
    from app.단계3_코스검토.장소정보 import _이름
    out=[]
    for p,r in 후보표.get('장소',{}).items():
        유형=str(r.get('장소유형',''))
        if str(r.get('코스칸','')) not in ['낮','대체(실내)']:continue
        if not any(k in 유형 for k in ['관광지','시설']) or any(k in 유형 for k in ['식당','시장','야간','해설']):continue
        # 12/01 16:25 실측: 운영시간 '미입력'(이상화고택)을 넣었다가 검증 반려 → A안 고쳐 쓰기(+38초). 운영 확인된 곳만 넣는다
        if r.get('상태')!='확인':continue
        if _이름(r.get('장소명','')) in 쓴이름:continue
        out.append((p,r.get('장소명','')))
    return out


def _구간위치(order,day,period):
    """주문서 칸 목록에서 (넣을 자리, 앞 장소 번호, 뒤 장소 번호, 구간 방문 수)."""
    칸=order['칸'];idx=[i for i,c in enumerate(칸) if c.get('일차')==day]
    if not idx:return None
    lunch=next((i for i in idx if 칸[i].get('시간칸')=='점심'),None)
    if lunch is None:return None
    if period=='오전':
        seg=[i for i in idx if i<lunch];pos=lunch
    else:
        end=next((i for i in idx if i>lunch and 칸[i].get('시간칸') in ['저녁','밤','숙박']),None)
        seg=[i for i in idx if i>lunch and (end is None or i<end)];pos=end if end is not None else idx[-1]+1
    visits=[i for i in seg if 칸[i].get('시간칸') in ['낮','낮오후','2일차오전']]
    앞=칸[pos-1]['장소'] if pos-1 in idx else None
    뒤=칸[pos]['장소'] if pos<len(칸) and pos in idx else None
    return pos,앞,뒤,len(visits)


def 코드로_채우기(course,후보표,입력,제외=()):
    """완성 코스 한 안 → 빈 구간을 가까운 관광지로 채운 새 코스(조립 결과). 채운 곳이 없으면 None.
    제외: 넣지 않을 장소 이름(괄호 앞). B안에서 일부러 뺀 곳을 다시 넣지 않게 한다(12/02)."""
    from copy import deepcopy
    from app.단계3_코스검토.코스조립 import 조립
    from app.단계3_코스검토.장소정보 import _이름
    if not isinstance(course,dict) or not course.get('칸목록'):return None
    order=_주문서로(course,후보표);현재=course;넣음=0
    이름=lambda p:(후보표['장소'].get(p) or {}).get('장소명','')
    def 새id():
        n=[int(m.group(1)) for c in order['칸'] for m in [re.fullmatch(r'낮-(\d+)',str(c.get('칸ID','')))] if m]
        return f"낮-{max(n,default=0)+1}"
    for need in [r for r in 구성점검(course) if r['보완필요']]:
        for _ in range(2):   # 빈 구간은 두 곳까지(짧은 관람 둘로 반나절)
            자리=_구간위치(order,need['일차'],need['시간대'])
            if not 자리:break
            pos,앞,뒤,_n=자리
            쓴={_이름(r.get('장소명','')) for r in 현재.get('칸목록',[])}|{_이름(이름(c['장소'])) for c in order['칸']}|set(제외)
            후보=[]
            for p,name in _채울후보(후보표,쓴):
                da=직선(이름(앞),name) if 앞 else None;db=직선(name,이름(뒤)) if 뒤 else None
                if 앞 is None and 뒤 is None:continue
                if (앞 and (da is None or da>가까움m)) or (뒤 and (db is None or db>주의m)):continue
                후보.append((min(x for x in [da,db] if x is not None),p))
            채움=False
            for _d,p in sorted(후보):
                시도=deepcopy(order)
                시도['칸'].insert(pos,{'칸ID':새id(),'일차':need['일차'],'시간칸':'낮','장소':p,'머무는분':채우기분,
                                   '근거':[],'운영':[],'이유':채우기이유})
                cand,문제=조립({'안':시도},후보표,입력)
                if 문제 or not cand:continue
                _r,기록=구성보완(현재,lambda _:cand)
                if 기록.get('반영'):
                    order,현재,채움=시도,cand,True;넣음+=1;break
            if not 채움:break
            남은={(r['일차'],r['시간대']) for r in 구성점검(현재) if r['보완필요']}
            if (need['일차'],need['시간대']) not in 남은:break
    return 현재 if 넣음 else None
