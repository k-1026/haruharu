"""새 코스의 저녁 동선 점검과 1회 보완.

2026-11-30 사용자 승인(B안): AI 지침 규칙 + 코드 검사 + 자동 1회 보완. 그래도 경고가 남으면 더 나은 쪽을 쓰고,
원인은 직원 저녁 패널의 원인 설명·'일정 시간 조정 요청' 버튼으로 안내한다.
판정은 도보판정의 3단계(15분 통과·20분 주의·초과 대중교통 확인)와 '가장 먼 후보' 기준을 그대로 쓴다.
"""
from app.단계3_코스검토.도보판정 import 묶음판정, 통과분

동선원칙=('저녁 직전 관광지와 저녁 뒤 밤 장소는 저녁 식당 후보가 모인 곳에서 걸어서 15분 안쪽이 되게 순서를 고른다. '
        '20분을 넘으면 대중교통 확인이 필요하다. 개수를 채우려고 먼 곳을 끼우지 않으며 확정 방문·필수 조건은 바꾸지 않는다.')
_문제단계={'대중교통 확인 필요','경고'}
다음행동='직원 저녁 패널에서 원인을 확인하고 필요하면 ‘일정 시간 조정 요청’을 보내 주세요.'


def _실제측정(course,row,conditions):
    """보여 줄 저녁 후보(자동 구성, 오류 후보 제외)의 앞·뒤 도보 분."""
    from app.단계3_코스검토.식사선택 import 후보목록, 자동후보, _행, 위치
    _,meal,prev,nxt=_행(course,row['칸ID'])
    # 저녁 기준 위치를 모르면 후보 거리를 잴 수 없다. AI 보완으로 풀 수 없는 자료 문제라 '측정 못 함'으로 둔다.
    if not 위치(meal.get('식사기준장소') or row.get('장소명','')):raise ValueError('저녁 기준 위치 확인 필요')
    reports=후보목록(course,row,conditions)
    names=set(자동후보(reports))
    shown=[r for r in reports if r['장소명'] in names and not r.get('오류')
           and r.get('분류')!='불가' and not r.get('구역형')]
    def legs(r,key):
        return next((l.get('분') for l in r.get('후보이동',[]) if l.get(key)==r['장소명']),None)
    before={r['이름']:legs(r,'도착') for r in shown} if prev else {}
    after={r['이름']:legs(r,'출발') for r in shown} if nxt else {}
    return {'앞장소':(prev or {}).get('장소명'),'뒤장소':(nxt or {}).get('장소명'),'앞':before,'뒤':after,'후보수':len(shown)}


def _이름(name):
    from app.단계3_코스검토.장소정보 import _이름 as 짧은이름
    try:return 짧은이름(name or '')
    except Exception:return name or ''


def 점검(course,conditions,측정=None):
    측정=측정 or _실제측정
    family='가족' in str((conditions or {}).get('동행') or '')
    result=[]
    for row in course.get('칸목록',[]):
        if row.get('시간칸')!='저녁':continue
        base={'칸ID':row.get('칸ID'),'일차':row.get('일차'),'앞':None,'뒤':None,'보완필요':False,'원인':''}
        try:m=측정(course,row,conditions)
        except Exception:
            result.append({**base,'원인':'저녁 후보 이동을 계산하지 못했습니다.'});continue
        if not m.get('후보수'):
            result.append({**base,'보완필요':True,'원인':'이 저녁 칸에서 보여 줄 수 있는 식당 후보가 없습니다.'});continue
        front=묶음판정(m['앞'],family) if m.get('앞') else None
        back=묶음판정(m['뒤'],family) if m.get('뒤') else None
        reasons=[]
        if front and front['단계'] in _문제단계:
            reasons.append(f"저녁 앞 ‘{_이름(m.get('앞장소'))}’에서 가장 먼 후보 ‘{front['가장먼후보']}’까지 걸어서 {front['최대분']}분")
        if back and back['단계'] in _문제단계:
            reasons.append(f"가장 먼 후보 ‘{back['가장먼후보']}’에서 저녁 뒤 ‘{_이름(m.get('뒤장소'))}’까지 걸어서 {back['최대분']}분")
        result.append({**base,'앞':front,'뒤':back,'보완필요':bool(reasons),'원인':' · '.join(reasons)})
    return result


def 점수(results):
    """작을수록 좋다: (경고 칸 수, 15분을 넘긴 분 합계, 후보 없는 칸 수)."""
    over=0
    for r in results:
        for judged in [r.get('앞'),r.get('뒤')]:
            if judged and judged.get('최대분') is not None:over+=max(0,judged['최대분']-통과분)
    return (sum(r['보완필요'] for r in results),over,sum('후보가 없습니다' in r['원인'] for r in results))


def _지켜야할것을_지켰나(course,candidate):
    fixed=[r for r in course.get('칸목록',[]) if any((r.get(k) or {}).get('종류')=='확정' for k in ['시각','종료시각'])]
    lookup={r.get('칸ID'):r for r in candidate.get('칸목록',[])}
    preserved=all(all(lookup.get(r.get('칸ID'),{}).get(k)==r.get(k) for k in ['장소명','일차']+
                      [k for k in ['시각','종료시각'] if (r.get(k) or {}).get('종류')=='확정']) for r in fixed)
    meals={r.get('칸ID') for r in course.get('칸목록',[]) if r.get('시간칸') in ['점심','저녁','숙박']}
    return preserved and meals.issubset(lookup)


def _위험(c):
    return sum(r.get('종류') in ['운영 충돌','이동 상한 초과','이동 시간 미확인'] for r in c.get('미확인사항',[]))


def 보완(course,conditions,callback,enabled=True,측정=None):
    """한 번만 보완을 요청한다. 나아진 결과만 채택하며, 남은 경고는 원인과 다음 행동을 기록에 남긴다."""
    from app.단계3_코스검토.낮구성 import 구성점검
    before=점검(course,conditions,측정);needs=[r for r in before if r['보완필요']]
    if not needs or not enabled:return course,{'시도':False,'반영':False,'점검':before}
    candidate=callback(needs)
    improved=False
    if isinstance(candidate,dict) and candidate.get('칸목록'):
        after=점검(candidate,conditions,측정)
        day=lambda c:sum(r['보완필요'] for r in 구성점검(c))
        improved=(_지켜야할것을_지켰나(course,candidate) and _위험(candidate)<=_위험(course)
                  and day(candidate)<=day(course) and len(after)>=len(before) and 점수(after)<점수(before))
    if improved:
        left=[r for r in after if r['보완필요']]
        guide='저녁 앞뒤 이동을 줄인 순서를 반영했습니다.'+(f' 남은 경고: {left[0]["원인"]}. {다음행동}' if left else '')
        return candidate,{'시도':True,'반영':True,'점검':after,'안내':guide}
    return course,{'시도':True,'반영':False,'점검':before,
                   '안내':f'더 가까운 순서를 찾지 못해 초안을 유지합니다. {needs[0]["원인"]}. {다음행동}'}


# 12/01 ②(사용자 결정): 저녁 앞뒤 동선 다듬기를 AI 재요청(약 40초) 대신 코드로 한다.
# 바꿔 볼 수 있는 한 곳 고치기 안을 모두 만들어(오후 방문 순서 바꾸기 · 저녁 앞 관광지 바꾸기 · 밤 장소 바꾸기)
# 조립·점검한 뒤 가장 나은 안 하나를 고른다. 채택 판정은 기존 보완()을 그대로 쓴다(나아진 안만).
다듬기이유='저녁 식당 후보 쪽 동선에 맞춰 코드가 고른 방문입니다.'
최대시도=24


def _밤후보(후보표,쓴이름):
    out=[]
    for p,r in 후보표.get('장소',{}).items():
        if str(r.get('코스칸',''))!='밤' or r.get('상태')!='확인' or _이름(r.get('장소명','')) in 쓴이름:continue
        out.append(p)
    return out


def _한곳고치기안(order,후보표,need_ids,제외=()):
    """주문서 → 저녁 칸마다 (설명, 고친 주문서) 후보들."""
    from copy import deepcopy
    from app.단계3_코스검토.낮구성 import _채울후보
    칸=order['칸'];이름=lambda p:(후보표['장소'].get(p) or {}).get('장소명','')
    쓴={_이름(이름(c['장소'])) for c in 칸}|set(제외)
    out=[]
    for i,c in enumerate(칸):
        if c.get('시간칸')!='저녁' or c.get('칸ID') not in need_ids:continue
        day=c.get('일차');같은날=[j for j,x in enumerate(칸) if x.get('일차')==day]
        lunch=next((j for j in 같은날 if 칸[j].get('시간칸')=='점심'),-1)
        오후=[j for j in 같은날 if lunch<j<i and 칸[j].get('시간칸') in ['낮','낮오후']]
        앞=i-1 if i-1 in 오후 else None
        if 앞 is not None:
            for j in 오후[:-1]:          # 오후 방문 중 다른 곳을 저녁 바로 앞으로
                o=deepcopy(order);o['칸'][j],o['칸'][앞]=o['칸'][앞],o['칸'][j]
                out.append((f"순서 {c['칸ID']} 앞 ↔ {o['칸'][앞]['칸ID']}",o))
            for p,_n in _채울후보(후보표,쓴):
                o=deepcopy(order);o['칸'][앞]={**o['칸'][앞],'장소':p,'근거':[],'운영':[],'이유':다듬기이유}
                out.append((f"{c['칸ID']} 앞 관광지 → {p}",o))
        뒤=i+1 if i+1<len(칸) and 칸[i+1].get('일차')==day and 칸[i+1].get('시간칸')=='밤' else None
        if 뒤 is not None:
            for p in _밤후보(후보표,쓴):
                o=deepcopy(order);o['칸'][뒤]={**o['칸'][뒤],'장소':p,'근거':[],'운영':[],'이유':다듬기이유}
                out.append((f"{c['칸ID']} 뒤 밤 장소 → {p}",o))
    return out


def 코드로_다듬기(course,후보표,입력,conditions,측정=None,제외=()):
    """완성 코스 한 안 → 저녁 앞뒤가 가장 많이 나아진 새 코스(조립 결과). 나아진 안이 없으면 None.
    제외: 새로 넣지 않을 장소 이름. B안에서 일부러 뺀 곳을 다시 넣지 않게 한다(12/02)."""
    from app.단계3_코스검토.코스조립 import 조립
    from app.단계3_코스검토.낮구성 import _주문서로
    if not isinstance(course,dict) or not course.get('칸목록'):return None
    before=점검(course,conditions,측정);need_ids={r['칸ID'] for r in before if r['보완필요']}
    if not need_ids:return None
    order=_주문서로(course,후보표);best=None
    for 설명,o in _한곳고치기안(order,후보표,need_ids,제외)[:최대시도]:
        cand,문제=조립({'안':o},후보표,입력)
        if 문제 or not cand:continue
        _c,기록=보완(course,conditions,lambda _:cand,측정=측정)
        if not 기록.get('반영'):continue
        key=점수(기록['점검'])
        if best is None or key<best[0]:best=(key,cand,설명)
    if best is None:return None
    return {**best[1],'저녁동선코드수정':best[2]}
