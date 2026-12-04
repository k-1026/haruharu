"""3단계 코스: AI는 짧은 주문서만 쓰고, 코드가 후보표를 만들고 완성 코스로 조립한다.

① 후보표_만들기 — 장소·이동·근거·운영주체를 상한 안에서 고른다 (데이터가 커져도 크기 일정)
② (AI) 주문서 — `.claude/agents/코스주문.md`
③ 주문서_검사 — 없는 번호·중복 등은 고치지 않고 문제로 돌려준다
④ 조립 — 사실 값(장소명·운영·이동·시각)은 코드만 쓴다
"""
import csv
import re
from pathlib import Path

from app.단계3_코스검토.장소정보 import _이름, 장소_기본파일, 이동_기본파일, 영업구간
from app.단계3_코스검토.운영검토 import 휴무요일

저장소 = Path(__file__).resolve().parents[2]
주문지침 = '.claude/agents/코스주문.md'
기본상한 = 30
근거상한 = 40
운영주체파일 = 저장소 / '지침/3_코스검토/11_운영주체_후보.md'


def _설정():
    from app.공통.설정 import 설정_읽기
    return 설정_읽기(저장소)


def _csv(이름, 기본):
    from app.공통.설정 import 자료_파일
    path = 자료_파일(_설정(), 이름, 기본, 저장소)
    with path.open(encoding='utf-8-sig', newline='') as f:
        return [dict(r) for r in csv.DictReader(f)]


def _상한(상한):
    if 상한 is not None:
        return 상한
    값 = (_설정().get('HARUHARU_COURSE_CANDIDATES') or '').strip()
    return int(값) if 값.isdigit() and int(값) > 0 else 기본상한


def _분(v):
    v = str(v or '').strip()
    return int(v) if v.isdigit() and int(v) > 0 else None


def 치킨장소인가(장소명):
    return '(치킨 옵션)' in (장소명 or '')


def _매일휴무(r):
    closed, _ = 휴무요일(r.get('정기휴무'))
    return closed is not None and len(closed) == 7


저녁최소분 = 60  # 저녁은 가장 이른 18:00(식사시작)에 와도 적어도 1시간은 먹을 수 있어야 한다


def 저녁전에_닫는가(r):
    """저녁 칸 식당인데 18:00에 와서 1시간을 못 채우고 닫으면 True(예: 뉴욕통닭 18:30 마감).

    12/02 사용자 결정: AI가 이런 가게를 저녁으로 고르면 '마감 뒤까지 식사'로 검증 반려 → 고쳐 쓰기가 생기므로
    후보표에 처음부터 넣지 않는다. 영업시간이 한 구간으로 읽히지 않으면 판단하지 않는다(False).
    """
    if '저녁' not in (r.get('코스칸') or '') or r.get('장소유형') not in ('식당', '식당가'):
        return False
    구간 = 영업구간(r.get('운영시간'))
    if len(구간) != 1 or 구간[0][2]:
        return False
    시, 분 = map(int, 구간[0][1].split(':'))
    return 시 * 60 + 분 < 식사시작['저녁'] + 저녁최소분


def _이전장소이름(이전코스):
    return {_이름(r.get('장소명') or '') for r in (이전코스 or {}).get('칸목록') or [] if r.get('장소명')}


def _장소고르기(입력, 이전코스, 장소행, 상한):
    지역 = set((입력.get('조건') or {}).get('지역') or [])
    치킨 = (입력.get('코스작성조건') or {}).get('치킨선택') == '선택'
    남은 = [r for r in 장소행
            if (not 지역 or r.get('구') in 지역) and (치킨 or not 치킨장소인가(r.get('장소명')))]
    이전 = _이전장소이름(이전코스)
    먼저 = [r for r in 남은 if _이름(r['장소명']) in 이전]
    나머지 = sorted([r for r in 남은 if r not in 먼저], key=_매일휴무)  # 안정 정렬: 원래 순서 유지
    묶음 = {}
    for r in 나머지:
        묶음.setdefault(r.get('코스칸') or '', []).append(r)
    고른 = 먼저[:상한]
    줄들 = list(묶음.values())
    while len(고른) < 상한 and any(줄들):
        for 줄 in 줄들:
            if 줄 and len(고른) < 상한:
                고른.append(줄.pop(0))
    return 고른


def _근거고르기(입력, 장소이름들):
    목록 = [r for r in 입력.get('근거목록') or [] if isinstance(r, dict) and r.get('근거ID')]
    우선 = ((입력.get('코드근거추출') or {}).get('AI전달근거ID')) or []
    순서 = {id: i for i, id in enumerate(우선)}
    def 점수(r):
        if r['근거ID'] in 순서:
            return (0, 순서[r['근거ID']])
        글 = ' '.join(str(r.get(k) or '') for k in ['항목', '원자료항목명'])
        return (1 if any(n and n in 글 for n in 장소이름들) else 2, 0)
    고른 = sorted(목록, key=점수)[:근거상한]
    return [{'근거ID': r['근거ID'], '항목': r.get('항목', ''),
             '요약': f"{r.get('원자료항목명', '')} {r.get('수치_원문', '')} ({r.get('표본_대상', '')})"[:80]}
            for r in 고른]


def 운영주체표_읽기(path=운영주체파일):
    """`| O번호 | 기관 | 역할 | ...` 행. 같은 O번호는 첫 행만, 설명은 기관 + 역할 앞 40자."""
    out, 본 = [], set()
    for 줄 in Path(path).read_text(encoding='utf-8').splitlines():
        칸 = [x.strip() for x in 줄.strip().strip('|').split('|')]
        if len(칸) < 3 or not re.fullmatch(r'O\d+', 칸[0]) or 칸[0] in 본:
            continue
        본.add(칸[0])
        out.append({'O번호': 칸[0], '설명': f'{칸[1]} — {칸[2][:40]}'})
    return out


def _자동이동행():
    """TMAP 보행 자동 조회(사람 확인 전). 파일이 없으면 빈 목록."""
    from app.단계3_코스검토.보행시간수집 import 기본파일
    try:
        return _csv('HARUHARU_TMAP_WALK_FILE', 기본파일)
    except OSError:
        return []


def 후보표_만들기(입력, 이전코스=None, 장소행=None, 이동행=None, 상한=None, 자동이동행=None):
    장소행 = _csv('HARUHARU_PLACES_FILE', 장소_기본파일) if 장소행 is None else 장소행
    # 12/01: 점심 전용 식당(코스칸=점심)은 AI 주문서에 넣지 않는다. 점심은 자유시간 칸이고, 식당 후보는
    # 식사선택(점심후보)이 장소 목록에서 따로 랜덤으로 뽑는다. 넣으면 요청 글만 길어진다(15000자 상한).
    장소행 = [r for r in 장소행 if not (r.get('장소유형') == '식당' and (r.get('코스칸') or '').strip() == '점심')]
    # 12/02: 저녁 전에 닫는 식당은 빼되, 이미 저장된 코스에 있던 곳은 남긴다(다시 조립할 때 번호가 사라지지 않게).
    이전 = _이전장소이름(이전코스)
    장소행 = [r for r in 장소행 if not 저녁전에_닫는가(r) or _이름(r.get('장소명') or '') in 이전]
    if 자동이동행 is None:
        # 12/01 사용자 결정: 수기 이동표에 없는 구간은 TMAP 자동 걷는 시간으로 채운다(수기 값 우선). 직접 넘긴 이동행(시험)에는 섞지 않는다.
        자동이동행 = _자동이동행() if 이동행 is None else []
    이동행 = _csv('HARUHARU_TRAVEL_FILE', 이동_기본파일) if 이동행 is None else 이동행
    고른 = _장소고르기(입력, 이전코스, 장소행, _상한(상한))
    장소 = {}
    for i, r in enumerate(고른, 1):
        키 = f"P{r.get('순번') or i}"
        while 키 in 장소:
            키 += "'"
        장소[키] = r
    이름별 = {}
    for k, r in 장소.items():
        이름별.setdefault(_이름(r['장소명']), []).append(k)
    모호 = sorted(n for n, ks in 이름별.items() if len(ks) > 1)
    이동 = []
    for r in 이동행:
        if r.get('상태') != '확인':
            continue
        a, b = 이름별.get(_이름(r.get('출발장소') or '')), 이름별.get(_이름(r.get('도착장소') or ''))
        if not a or not b or len(a) > 1 or len(b) > 1:
            continue
        이동.append({'출발': a[0], '도착': b[0], '도보분': _분(r.get('도보_분')),
                   '대중교통분': _분(r.get('대중교통_분')), '행': r})
    있는 = {(x['출발'], x['도착']) for x in 이동}
    for r in 자동이동행:
        if r.get('상태') != 'API수집':
            continue
        a, b = 이름별.get(_이름(r.get('출발장소') or '')), 이름별.get(_이름(r.get('도착장소') or ''))
        if not a or not b or len(a) > 1 or len(b) > 1 or (a[0], b[0]) in 있는 or not _분(r.get('도보_분')):
            continue
        있는.add((a[0], b[0]))
        이동.append({'출발': a[0], '도착': b[0], '도보분': _분(r.get('도보_분')), '대중교통분': None, '행': r, '자동': True})
    return {'장소': 장소, '이동': 이동, '근거': _근거고르기(입력, [_이름(r['장소명']) for r in 고른]),
            '운영주체': 운영주체표_읽기(), '이름대응불명확': 모호}


자동글상한분 = 20  # 도보 판정 '주의' 상한. 더 먼 자동 걷기값은 AI가 쓸 일이 없다(대중교통 값도 없음).


def _글용이동(이동):
    """AI에게 보낼 이동 줄만 줄인다(12/03). 12/01부터 TMAP 자동 걷기값이 모든 장소 쌍을 채워 이동 줄이 43→449개,
    요청 글이 약 1만→1.5만 자로 늘고 AI가 60초를 넘기는 일이 생겼다. 수기 값은 그대로 두고, 자동 값은 20분 이내만,
    반대 방향 값이 ±1분이면 한 줄만 보낸다. 후보표['이동'] 자체는 그대로라 시각 계산·검사는 모든 값을 쓴다."""
    있는 = {(x['출발'], x['도착']): x for x in 이동}
    out, 보냄 = [], set()
    for x in 이동:
        if x.get('자동'):
            if (x['도보분'] or 0) > 자동글상한분:
                continue
            반대 = 있는.get((x['도착'], x['출발']))
            if 반대 and (x['도착'], x['출발']) in 보냄 and abs((반대['도보분'] or 0) - (x['도보분'] or 0)) <= 1:
                continue
        out.append(x); 보냄.add((x['출발'], x['도착']))
    return out


def 후보표_글(후보표):
    """AI에게 넘길 줄 단위 표. 사실 값은 여기서만 보고, 주문서에는 번호만 쓴다."""
    줄 = ['# 장소 (번호|이름|구|칸|유형|운영시간|정기휴무|상태)']
    for k, r in 후보표['장소'].items():
        줄.append('|'.join([k] + [str(r.get(c) or '') for c in ['장소명', '구', '코스칸', '장소유형', '운영시간', '정기휴무', '상태']]))
    줄.append('# 이동 (출발>도착|도보분|대중교통분) · 자동 걷기값은 20분 이내만, 반대 방향이 같으면(±1분) 한 줄')
    줄 += [f"{x['출발']}>{x['도착']}|{x['도보분'] or ''}|{x['대중교통분'] or ''}" for x in _글용이동(후보표['이동'])]
    줄.append('# 근거 (ID|항목|요약)')
    줄 += [f"{x['근거ID']}|{x['항목']}|{x['요약']}" for x in 후보표['근거']]
    줄.append('# 운영주체 (번호|설명)')
    줄 += [f"{x['O번호']}|{x['설명']}" for x in 후보표['운영주체']]
    return '\n'.join(줄)


def 주문요청(후보표, 입력, 한안, 추가=None):
    """AI에게 보낼 사용자 글: 짧은 조건 JSON + 후보표. 근거 원문·지침 전문은 보내지 않는다."""
    import json
    조건 = {k: v for k, v in (입력.get('코스작성조건') or {}).items() if k != '결정기록'}
    짧은 = {'조건': 입력.get('조건'), '확정체류기간': 체류기간(입력), '기획모드': 입력.get('기획모드'),
          '담당자선택': 조건, '목표희망': 입력.get('담당자목표희망') or 입력.get('희망'),
          '2단계요약': str(입력.get('요약') or '')[:800]}
    짧은.update(추가 or {})
    from app.단계3_코스검토.낮구성 import 구성원칙
    짧은['낮구성원칙']=구성원칙
    from app.단계3_코스검토.저녁동선 import 동선원칙
    짧은['저녁동선원칙']=동선원칙
    형식 =('한 안 주문서 {"안":{...}} 하나로 답한다.' if 한안 else
          'A/B 주문서 {"A":{...},"B":{...바뀐 칸만...}} 하나로 답한다.')
    return (형식 + ' 후보표의 P·R·O 번호만 쓴다.\n입력 JSON:\n'
            + json.dumps(짧은, ensure_ascii=False, separators=(',', ':')) + '\n\n' + 후보표_글(후보표))


술표현 = re.compile(r'맥주|치맥|술|주점')


def 주문서_읽기(원문):
    from app.공통.에이전트실행 import JSON_꺼내기
    return JSON_꺼내기(원문)


def _가족인가(입력):
    return '가족' in str((입력.get('조건') or {}).get('동행') or '')


def 체류기간(입력):
    return 입력.get('확정체류기간') or (입력.get('조건') or {}).get('체류기간')


def _칸검사(이름, 칸들, 후보표, 입력, 근거들, 운영들):
    문제, 본 = [], set()
    당일 = 체류기간(입력) == '당일'
    for r in 칸들:
        if not isinstance(r, dict):
            문제.append(f'{이름}: 칸 형식 오류'); continue
        id = r.get('칸ID') or '?'
        if id in 본:
            문제.append(f'{이름}: 칸ID 중복 {id}')
        본.add(id)
        if r.get('장소') not in 후보표['장소']:
            문제.append(f"{이름} {id}: 후보표에 없는 장소 {r.get('장소')}")
        for x in r.get('근거') or []:
            if x not in 근거들:
                문제.append(f'{이름} {id}: 없는 근거ID {x}')
        for x in r.get('운영') or []:
            if x not in 운영들:
                문제.append(f'{이름} {id}: 없는 운영주체 {x}')
        if 당일 and r.get('일차') == 2:
            문제.append(f'{이름} {id}: 당일 코스에 2일차')
        if r.get('일차') not in [1, 2]:
            문제.append(f'{이름} {id}: 일차 오류')
        if _가족인가(입력) and 술표현.search(str(r.get('이유') or '')):
            문제.append(f'{이름} {id}: 가족 코스에 술 표현')
    return 문제, 본


식사칸 = {'점심', '저녁'}


def _같은장소(이름, 칸들, 볼칸=None):
    """식사 칸이 아닌 칸에 같은 장소가 두 번 나오면 문제. 볼칸이 있으면 그 칸ID만 문제로 적는다(B안 바꾼 칸)."""
    문제, 본 = [], {}
    관광 = [r for r in 칸들 if isinstance(r, dict) and r.get('시간칸') not in 식사칸 and r.get('장소')]
    for r in 관광:
        다른 = [x for x in 관광 if x is not r and x.get('장소') == r.get('장소')]
        if not 다른:
            continue
        if 볼칸 is None and r['장소'] not in 본:
            본[r['장소']] = r; continue   # 처음 나온 칸은 두고, 다시 나온 칸을 문제로 적는다
        if 볼칸 is None or r.get('칸ID') in 볼칸:
            문제.append(f"{이름} {r.get('칸ID')}: 같은 장소 두 번 {r['장소']}")
    return 문제


def _식사반복(이름, 칸들, 입력):
    """저녁 식당 반복만 본다. 점심은 늘 식당 없는 자유 권역(_식사행)이라 이틀 같은 권역이어도 반복이 아니다.
    12/01: 점심 권역 P2를 이틀 쓴 주문서가 이 검사에 걸려 조립 없이 통째로 버려지고 고쳐 쓰기를 불렀다."""
    수정 = 입력.get('부분수정') or {}
    if 수정.get('재방문허용') or not (입력.get('식사중복회피') or '바꿀칸ID' in 수정):
        return []
    본, 문제 = {}, []
    대상 = set(수정.get('바꿀칸ID') or [])
    for r in 칸들:
        if r.get('시간칸') not in 식사칸 or r.get('시간칸') == '점심':
            continue
        p = r.get('장소')
        if p in 본 and (not 수정 or r['칸ID'] in 대상 or 본[p]['칸ID'] in 대상 or r['칸ID'] not in 수정.get('유지칸ID', [])):
            문제.append(f"{이름} {r['칸ID']}: 식사 장소 반복 {p}. 다른 후보를 고르거나 재방문 허용을 선택해 주세요.")
        본[p] = r
    return 문제


def 주문서_검사(주문서, 후보표, 입력, 한안=False):
    """틀린 곳을 고치지 않고 문제 문장으로 돌려준다. 빈 목록이면 통과."""
    if not isinstance(주문서, dict):
        return ['주문서 JSON을 읽지 못함']
    근거들 = {r.get('근거ID') for r in 입력.get('근거목록') or [] if isinstance(r, dict)}
    운영들 = {x['O번호'] for x in 후보표.get('운영주체') or []}
    키 = '안' if 한안 else 'A'
    안 = 주문서.get(키)
    if not isinstance(안, dict) or not isinstance(안.get('칸'), list):
        return ['주문서에 안이 없음']
    문제, a칸 = _칸검사(키, 안['칸'], 후보표, 입력, 근거들, 운영들)
    if not (입력.get('부분수정') or {}).get('재방문허용'):
        문제 += _같은장소(키, 안['칸'])
    문제 += _식사반복(키, 안['칸'], 입력)
    for m in 안.get('식사') or []:
        if not isinstance(m, dict):
            문제.append(f'{키}: 식사 형식 오류'); continue
        if m.get('권역') not in 후보표['장소']:
            문제.append(f"{키} {m.get('칸ID')}: 후보표에 없는 식사 권역 {m.get('권역')}")
        for x in m.get('후보') or []:
            if x not in 후보표['장소']:
                문제.append(f"{키} {m.get('칸ID')}: 후보표에 없는 식사 후보 {x}")
    if 한안 or 'B' not in 주문서:  # B 키 누락은 문제 아님: B안 보완 단계가 다시 요청한다
        return 문제
    b = 주문서.get('B')
    if b is None:
        if not str(주문서.get('대안불가이유') or '').strip():
            문제.append('B: 대안불가이유 필요')
        else:   # 12/03: 바꿀 낮 관광 후보가 있으면 비울 수 없다 → B안만 빼고 보완 단계가 다시 요청
            남은 = 안쓴낮후보(안['칸'], 후보표)
            if len(남은) >= 2:
                문제.append(f'B: 후보표에 A안이 안 쓴 낮 관광 후보가 {len(남은)}곳 있어 다른 볼거리 B안을 비울 수 없음')
        return 문제
    if not isinstance(b, dict):
        return 문제 + ['B: 형식 오류']
    바꾼 = b.get('바꾼칸') or []
    b문제, _ = _칸검사('B', 바꾼, 후보표, 입력, 근거들, 운영들)
    문제 += b문제
    for id in [r.get('칸ID') for r in 바꾼 if isinstance(r, dict)] + list(b.get('뺀칸') or []):
        if id not in a칸:
            문제.append(f'B: A안에 없는 칸 {id}')
    if not 문제:
        b안 = _B주문(안, b)['칸']
        if not (입력.get('부분수정') or {}).get('재방문허용'):
            문제 += _같은장소('B', b안, {r.get('칸ID') for r in 바꾼 if isinstance(r, dict)})
        문제 += _식사반복('B', b안, 입력)
        문제 += 다른볼거리_문제(안['칸'], b안, 후보표)
    return 문제


# 12/03 사용자 결정: B안은 '다른 볼거리 코스'. 낮 관광 칸(낮·낮오후·둘째 날 오전)의 장소 절반 이상이 A안에 없는 곳이어야 한다.
# 전에는 "이동·운영 부담을 줄이는 방향"이라 A안이 이미 짧으면 AI가 B안을 비웠다(같은 조건에서 나왔다 안 나왔다 함).
낮시간칸 = {'낮', '낮오후', '2일차오전'}


def 휴게곳(v):
    """12/03 사용자 결정: 쉬는 곳(장소유형에 '휴게', 예: 더현대 공용 휴게공간·도서관 열람실)은 '다른 볼거리'로 세지 않는다."""
    return isinstance(v, dict) and '휴게' in str(v.get('장소유형') or '')


def 안쓴낮후보(a칸, 후보표):
    """후보표에서 낮 관광 칸에 쓸 수 있는 볼거리인데 A안에는 없는 장소 P번호(쉬는 곳 제외)."""
    a장소 = {r.get('장소') for r in a칸 or [] if isinstance(r, dict)}
    return [p for p, v in (후보표.get('장소') or {}).items()
            if isinstance(v, dict) and any(k in str(v.get('코스칸') or '') for k in ('낮', '대체')) and p not in a장소   # 실내 대체도 낮 칸에 쓴다
            and not 휴게곳(v)]


def 다른볼거리_셈(a칸, b칸, 후보표):
    """(B안 낮 칸 중 A안에 없는 볼거리 수, B안 낮 칸 수). 쉬는 곳으로 바꾼 건 세지 않는다."""
    a장소 = {r.get('장소') for r in a칸 or [] if isinstance(r, dict)}
    b낮 = [r.get('장소') for r in b칸 or [] if isinstance(r, dict) and r.get('시간칸') in 낮시간칸 and r.get('장소')]
    새 = sum(1 for p in b낮 if p not in a장소 and not 휴게곳((후보표.get('장소') or {}).get(p)))
    return 새, len(b낮)


def 다른볼거리_문제(a칸, b칸, 후보표):
    """B안 낮 관광 장소의 절반 이상이 A안에 없는 곳인지. 바꿀 후보가 2곳 미만이면 검사하지 않는다."""
    남은 = 안쓴낮후보(a칸, 후보표)
    if len(남은) < 2:
        return []
    새, 전체 = 다른볼거리_셈(a칸, b칸, 후보표)
    if not 전체 or 새 * 2 < 전체:
        return [f'B: 다른 볼거리 코스는 낮 관광 장소의 절반 이상을 A안에 없는 곳으로 바꿔야 함'
                f'(지금 {전체}곳 중 {새}곳 · A안이 안 쓴 낮 관광 후보 {len(남은)}곳)']
    return []


미정 = {'값': '', '종류': '미정'}
기본시작 = '10:00'
식사시작 = {'점심': 11 * 60 + 30, '저녁': 18 * 60}  # 2_입력.md 5장 설정값(가정): 점심 11:30~, 저녁 18:00
오전구성값 = ['후보일정추가', '자유시간', '종료장소로바로']
운영방식값 = ['단체동행형', '개별이동형', '미정']


def _시각글(분):
    return f'{분 // 60 % 24:02d}:{분 % 60:02d}'


def _시각분(t):
    v = t.get('값') if isinstance(t, dict) else None
    if not isinstance(v, str) or not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d', v):
        return None
    h, m = map(int, v.split(':'))
    return h * 60 + m


def 이동찾기(후보표, a, b):
    """(분, 수단, 이동행) — 대중교통 우선, 없으면 도보. 없으면 None."""
    for x in 후보표['이동']:
        if x['출발'] == a and x['도착'] == b:
            if x['대중교통분']:
                return x['대중교통분'], '대중교통', x['행']
            if x['도보분']:
                return x['도보분'], '도보', x['행']
    return None


def 시각_계산(칸들, 후보표, 시작, 고정=None):
    """칸 순서대로 시각·종료시각을 붙인다. 이동 기록이 없으면 그 뒤는 미정(지어내지 않음)."""
    고정 = 고정 or {}
    out, 현재, 종류, 이전, 일차 = [], None, None, None, None
    for r in 칸들:
        r = dict(r)
        if r.get('일차') != 일차:
            일차 = r.get('일차')
            시작값 = 시작 if 일차 == 1 else {'값': 기본시작, '종류': '가정'}
            현재, 종류, 이전 = _시각분(시작값), 시작값.get('종류'), None
        elif 이전 is not None and 현재 is not None:
            # 12/01 실측: 관광 뒤 같은 곳 주변 점심(점심 권역 = 앞 관광지)은 이동 0분이다. 이동 판정(C4)과 같은 기준.
            이동 = ((0, '같은 곳', {}) if r.get('장소') == 이전 else
                    이동찾기(후보표, 이전, r.get('장소'))) if r.get('장소') else None
            현재 = 현재 + 이동[0] if 이동 else None
            종류 = '가정'
        elif 이전 is None and 현재 is not None and out:
            현재 = None  # 앞 칸이 CSV 밖 장소면 이동 시간을 알 수 없다
        if r.get('칸ID') in 고정:
            g = 고정[r['칸ID']]
            r['시각'], r['종료시각'] = g.get('시각', dict(미정)), g.get('종료시각', dict(미정))
            현재, 종류 = _시각분(r['종료시각']), '가정'
        else:
            머무는 = r.get('머무는시간')
            if 현재 is not None and 현재 < 식사시작.get(r.get('시간칸'), -1):
                현재, 종류 = 식사시작[r['시간칸']], '가정'  # 식사 칸은 식사 시간까지 기다린다
            r['시각'] = {'값': _시각글(현재), '종류': 종류} if 현재 is not None else dict(미정)
            if 현재 is not None and type(머무는) is int:
                현재 += 머무는
                r['종료시각'] = {'값': _시각글(현재), '종류': '가정'}
            else:
                현재, r['종료시각'] = None, dict(미정)
        이전 = r.get('장소')
        out.append(r)
    return out


def _운영주체(행, 주문값):
    csv값 = [x for x in re.split(r'[;,·\s]+', 행.get('운영주체후보') or '') if re.fullmatch(r'O\d+', x)]
    return csv값 or list(주문값 or [])


def _장소명(행):
    return ' '.join(x for x in ['대구광역시', 행.get('구', ''), _이름(행['장소명'])] if x)


def _담당자식사(입력, 일차, 시간칸):
    return next((m for m in (입력.get('코스작성조건') or {}).get('식사목록') or []
                 if m.get('일차') == 일차 and m.get('시간칸') == 시간칸), {})


def _시작(입력):
    t = (입력.get('코스작성조건') or {}).get('시작시각')
    return {'값': t, '종류': '확정'} if _시각분({'값': t}) is not None else {'값': 기본시작, '종류': '가정'}


def _빈칸(id, 일차, 시간칸, 이름):
    return {'칸ID': id, '일차': 일차, '시간칸': 시간칸, '장소': None, '장소명': 이름,
            '머무는시간': None, '근거ID': [], '운영주체후보': []}


def _고정칸추가(행들, 입력):
    """CSV에 없는 칸(숙박·2일차 오전 자유시간)은 코드가 정해진 문장으로 넣는다."""
    if 체류기간(입력) != '1박2일':
        return 행들
    구 = '·'.join((입력.get('조건') or {}).get('지역') or []) or '대구'
    첫날 = [r for r in 행들 if r.get('일차') == 1]
    둘째 = [r for r in 행들 if r.get('일차') == 2]
    숙박 = [_빈칸('숙박-1', 1, '숙박', f'숙소 ({구} 도심, 업체 미고정)')]
    if (입력.get('코스작성조건') or {}).get('2일차오전구성') == '자유시간':
        둘째 = [_빈칸('2일차오전-1', 2, '2일차오전', '자유시간 (담당자 선택)')] + 둘째
    return 첫날 + 숙박 + 둘째


def _식사행(m, 행들, 위치, 후보표, 입력, 안이름):
    i = 위치[m['칸ID']]
    r, 다음 = 행들[i], (행들[i + 1] if i + 1 < len(행들) else None)
    if r['시간칸']=='점심':
        from app.단계3_코스검토.낮구성 import 점심권역
        zone=점심권역({'칸목록':행들},r)
        return {'칸ID':r['칸ID'],'안':안이름,'방식':'자유식','제안방식':'자유식','시각':r['시각'],
                '권역':zone['이름'],'자유권역':zone,'식당':'','추천후보':[],'식비포함':'불포함',
                '이동시간':{'분':None,'적용조건':'점심 자유시간 · 식당 지정 없음 · 주변 자유 권역'},'이후연결':''}
    담당 = _담당자식사(입력, r['일차'], r['시간칸'])
    제안 = m.get('방식', '미선택')
    # 담당자가 정한 방식을 따르고, 담당자가 '미선택'으로 둔 칸은 바꾸지 않는다(AI 제안은 제안방식으로만)
    방식 = 담당.get('방식') if 담당.get('방식') not in [None, ''] else 제안
    수정 = 입력.get('부분수정') or {}
    if 수정.get('작업') == '식사' and r['칸ID'] in 수정.get('바꿀칸ID', []) and 제안 in {'자유식', '지정식'}:
        방식 = 제안
    이동 = 이동찾기(후보표, r.get('장소'), 다음.get('장소')) if 다음 and r.get('장소') and 다음.get('장소') else None
    if 이동:
        분, 수단, 행 = 이동
        적용 = (f"{_이름(r['장소명'])} → {_이름(다음['장소명'])} {수단} {분}분 ({행.get('도구', '')}, "
              f"{행.get('기준요일', '')} {행.get('기준출발시각', '')} 조회, {행.get('확인일', '')}). "
              f"{_이름(r['장소명'])} 이용 시 참고값")
    else:
        분, 적용 = None, '이동 시간 미확인'
    권역 = (f"자유식 · {r['장소명']} 권역" if 방식 == '자유식' else
           f"식사 방식 미선택 · 권역 후보: {r['장소명']}" if 방식 == '미선택' else r['장소명'])
    return {'칸ID': r['칸ID'], '안': 안이름, '방식': 방식, '제안방식': 제안, '시각': r['시각'], '권역': 권역,
            '식당': r['장소명'] if 방식 == '지정식' else '',
            '추천후보': [_장소명(후보표['장소'][p]) for p in m.get('후보') or [] if p in 후보표['장소']],
            '식비포함': 담당.get('식비포함') if 담당.get('식비포함') in ['포함', '불포함', '미정'] else '불포함',
            '이동시간': {'분': 분, '적용조건': 적용}, '이후연결': 다음['장소명'] if 다음 else ''}


def _점심기준_맞추기(행들, 후보표):
    """11/30 사용자 결정 ①: 점심은 식당 지정 없는 자유 권역이다. AI가 점심 칸에 '식당'을 골라도 칸 이름은
    같은 날 바로 앞(없으면 뒤) 관광 칸 이름으로 맞춘다. 그래야 직원 목록·거리 판정·이동 주의 문구에
    식당 이름이 '정한 식당'처럼 끼지 않는다. 시각 계산용 장소 번호(장소)와 근거는 그대로 둔다
    (번호까지 바꾸면 이동 기록이 없어 뒤 시각이 미정이 되고, 직원의 점심 교체 기능과 부딪친다).
    시장(서문시장 등)은 관광 권역이기도 해서 바꾸지 않는다. AI가 고른 원래 식당은 {칸ID: {...}}로 보존한다."""
    바뀜 = {}
    for r in 행들:
        if r.get('시간칸') != '점심':
            continue
        if (후보표['장소'].get(r.get('장소')) or {}).get('장소유형') not in ['식당', '식당가']:
            continue
        같은날 = [x for x in 행들 if x.get('일차') == r.get('일차')]
        j = 같은날.index(r)
        낮 = lambda x: x.get('시간칸') in ['낮', '낮오후']  # 점심권역과 같은 기준
        이웃 = [x for x in reversed(같은날[:j]) if 낮(x)] + [x for x in 같은날[j + 1:] if 낮(x)]
        if not 이웃:
            continue
        바뀜[r['칸ID']] = {'AI선택장소': r.get('장소명'), 'AI선택번호': r.get('장소'), '기준장소': 이웃[0].get('장소명')}
        r.update({'장소명': 이웃[0].get('장소명'), '운영주체후보': []})
    return 바뀜


# 12/01 ③ 첫판 실수 줄이기: 검증이 '근거 없는 수치·표현'으로 반려해 고쳐 쓰기(약 55초)를 부르던 문장 조각.
# 이동 분·거리·가깝다/짧다 판단은 코드가 후보표 이동값으로 따로 보여 주고, 비율·순위는 근거 R번호로만 잇는다.
_이동주장 = re.compile(r'(도보|걸어서|대중교통|버스|지하철|택시|차로)[^,.;·]{0,12}?\d+\s*분|\d+\s*분\s*(거리|이내|안쪽|안에|만에|정도)'
                   r'|이동(이|시간이|거리가)?\s*(짧|길|가깝|멀)|가까(운|워|움|이|운데)|가깝|인접|바로\s*옆|P\d+')
# 12/01 17:52 실측: '일본어권 방문객이 좋아하는' 같은 대상 선호 단정이 [표현] 반려 → 고쳐 쓰기. 코드도 그 조각을 뺀다.
_대상주장 = re.compile(r'(일본|일본어권|외국인|해외)[^,.;]{0,8}?(방문객|관광객|여행자|여행객|손님)[^,.;]{0,24}?'
                   r'(좋아|선호|어울|즐기|즐길|많이\s*찾|인기|사랑받|맞는|맞습|딱|제격)')
_수치주장 = re.compile(r'\d+(\.\d+)?\s*%|\d+\s*위\b|1위|최다|가장\s*(많|높)|비중이\s*높|n\s*=\s*\d+')


def 이유_다듬기(글, 수치도=True):
    """문장을 쉼표·마침표 단위로 나눠 이동·수치 주장이 든 조각만 뺀다. (남은 글, 뺀 조각들)"""
    글 = str(글 or '').strip()
    if not 글:
        return '', []
    조각 = [x for x in re.split(r'(?<=[,;])\s*|(?<=\.)\s+|\s+·\s+', 글) if x and x.strip(' ,.;')]
    남김, 뺌 = [], []
    for x in 조각:
        (뺌 if _이동주장.search(x) or _대상주장.search(x) or (수치도 and _수치주장.search(x)) else 남김).append(x)
    if not 뺌:
        return 글, []
    남은 = ' '.join(s.strip() for s in 남김).strip(' ,;')
    남은 = 남은.rstrip(',; ')
    if 남은 and 뺌 and 남은.endswith(('고', '며', '서', '해')):   # '…이어 걷고'처럼 끊긴 연결어미
        남은 += ' 다음 일정으로 이어집니다'
    if 남은 and not 남은.endswith(('.', '다', '요')):
        남은 += '.'
    return 남은, 뺌


def _첫판_다듬기(행들):
    """장소 이유의 이동·수치 주장을 빼고, 자유시간인 점심 칸의 운영주체 연결을 비운다(점심은 식당·시장 이용이 아님).
    점심 근거는 시장 점심처럼 관광 권역 근거일 수 있어 그대로 두고, AI 지침으로만 범주 혼동을 막는다."""
    기록 = {}
    for r in 행들:
        남은, 뺌 = 이유_다듬기(r.get('이유'))
        if 뺌:
            기록[r['칸ID']] = {'뺀문장': 뺌}
            r['이유'] = 남은 or '조건과 근거에 맞춰 고른 방문입니다.'
        if r.get('시간칸') == '점심' and r.get('운영주체후보'):
            기록.setdefault(r['칸ID'], {})['점심운영비움'] = r['운영주체후보']
            r['운영주체후보'] = []
    return 기록


def _대안설명_다듬기(out, 기록):
    설명 = out.get('대안설명')
    if isinstance(설명, dict):
        for k, v in list(설명.items()):
            if isinstance(v, str):
                남은, 뺌 = 이유_다듬기(v, 수치도=False)
                if 뺌:
                    설명[k] = 남은
                    기록.setdefault('대안설명', {})[k] = 뺌
    if 기록:
        out['첫판다듬기기록'] = 기록


def 안_조립(안, 후보표, 입력, 안이름='공통', 고정=None):
    """주문서 한 안 → 칸목록·식사목록·시작종료·확정조건. 사실 값은 후보표에서만 가져온다."""
    조건 = 입력.get('코스작성조건') or {}
    체류 = 체류기간(입력)
    행들 = []
    for r in 안.get('칸') or []:
        p = 후보표['장소'][r['장소']]
        행들.append({'칸ID': r['칸ID'], '일차': r['일차'], '시간칸': r['시간칸'], '장소': r['장소'],
                   '장소명': _장소명(p), '머무는시간': r.get('머무는분'), '근거ID': list(r.get('근거') or []),
                   '운영주체후보': _운영주체(p, r.get('운영')), '이유': r.get('이유', '')})
    점심기준 = _점심기준_맞추기(행들, 후보표)
    다듬기록 = _첫판_다듬기(행들)
    행들 = 시각_계산(_고정칸추가(행들, 입력), 후보표, _시작(입력), 고정)
    칸목록 = [{'칸ID': r['칸ID'], '일차': r['일차'], '시간칸': r['시간칸'], '안': 안이름, '장소명': r['장소명'],
             '시각': r['시각'], '머무는시간': r.get('머무는시간'), '근거ID': r.get('근거ID') or [],
             '운영주체후보': r.get('운영주체후보') or [], '종료일차': r['일차'], '종료시각': r['종료시각']}
            for r in 행들]
    위치 = {r['칸ID']: i for i, r in enumerate(행들)}
    식사목록 = [_식사행(m, 행들, 위치, 후보표, 입력, 안이름) for m in 안.get('식사') or [] if m.get('칸ID') in 위치]
    시작종료 = {k: 조건.get(k, '미확인') for k in ['시작지점', '시작시각', '종료지점', '종료시각', '시작일차', '종료일차']}
    오전 = 조건.get('2일차오전구성', '미선택') if 체류 == '1박2일' else '해당없음'
    out = {'칸목록': 칸목록, '식사목록': 식사목록, '코스시작종료': 시작종료,
           '확정조건': {'시작종료확정': all(시작종료.get(k) not in [None, '', '미확인', '미정']
                                       for k in ['시작지점', '시작시각', '종료지점', '종료시각']),
                    '겹침처리': False, '2일차오전선택': 체류 != '1박2일' or 오전 in 오전구성값},
           '운영방식': 조건.get('운영방식') if 조건.get('운영방식') in 운영방식값 else '미정',
           '2일차오전구성': 오전, '담당자결정': [],
           '장소이유': {r['칸ID']: r['이유'] for r in 행들 if r.get('이유')},
           '_장소번호': {r['칸ID']: r['장소'] for r in 행들 if r.get('장소')}}
    if 점심기준:
        out['점심기준변경'] = 점심기준
    for k in ['희망반영', '대안설명']:
        if 안.get(k):
            out[k] = 안[k]
    _대안설명_다듬기(out, 다듬기록)
    return out


기존상품파일 = 저장소 / '지침/3_코스검토/9_기존_상품_목록.md'
이동상한분 = 30  # 2_입력.md 5장 (가정)
노선겹침기준 = 3  # 8_기존_상품_겹침.md 1장 (임시 기준)


def _표행(글, 제목):
    """`## n. 제목` 아래 첫 표의 데이터 행(머리·구분선 제외)."""
    out, 안쪽 = [], False
    for 줄 in 글.splitlines():
        if 줄.startswith('## '):
            안쪽 = 제목 in 줄
            continue
        if 안쪽 and 줄.startswith('|') and not re.fullmatch(r'[|\s:-]+', 줄):
            out.append([x.strip() for x in 줄.strip().strip('|').split('|')])
    return out[1:]


def 기존상품_읽기(path=기존상품파일):
    글 = Path(path).read_text(encoding='utf-8')
    별칭 = {}
    for 행 in _표행(글, '같은 장소로 보는 이름'):
        for 표기 in re.split(r',\s*', re.sub(r'\s*\(\d{4}-.*$', '', 행[1])):
            표기 = re.sub(r'\s*\([^)]*출발점\)', '', 표기).strip()
            if 표기:
                별칭[표기] = 행[0]
    경유 = {}
    for 행 in _표행(글, '상품별 경유 장소'):
        이름들 = re.split(r',|/', re.sub(r'`[^`]*`', '', 행[1]))
        경유[행[0]] = [_대표(이름.strip(' …'), 별칭) for 이름 in 이름들 if 이름.strip(' …')]
    return {'경유': 경유, '별칭': 별칭}


def _대표(이름, 별칭):
    이름 = re.sub(r'^\d코스:\s*', '', 이름.strip())
    return _이름(별칭.get(이름, 이름))


def _분범위(운영시간):
    m = re.search(r'(\d{1,2}:\d{2})\s*[-~–]\s*(\d{1,2}:\d{2})', 운영시간 or '')
    if not m:
        return None
    a, b = (_시각분({'값': x.zfill(5)}) for x in m.groups())
    return (a, b) if a is not None and b is not None else None


def _운영충돌(행, 칸행):
    """운영시간 표기가 있고 도착 시각이 그 밖이면 True. 표기·시각이 없으면 판단하지 않는다(None)."""
    if _매일휴무(행):
        return True
    범위, 시각 = _분범위(행.get('운영시간')), _시각분(칸행.get('시각'))
    if 범위 is None or 시각 is None:
        return None
    return not (범위[0] <= 시각 < 범위[1])


def _겹침(코스장소, 상품):
    이력, 노선 = [], []
    for 이름, 칸id in 코스장소:
        ids = [g for g, 경유 in 상품['경유'].items() if 이름 in 경유]
        if ids:
            이력.append({'장소': 이름, '칸ID': 칸id, '상품ID': ' · '.join(ids), '종류': '장소 겹침',
                       '선택': '미선택', '메모': '같은 장소를 지나는 기존 상품이 있음. 담당자가 피하기 / 연결하기 / 그대로 두기 중 선택'})
    for g, 경유 in 상품['경유'].items():
        연속 = 0
        for i, (이름, 칸id) in enumerate(코스장소):
            연속 = 연속 + 1 if 이름 in 경유 else 0
            if 연속 == 노선겹침기준:
                묶음 = [n for n, _ in 코스장소[i - 연속 + 1:i + 1]]
                노선.append({'장소': ' → '.join(묶음), '칸ID': 칸id, '상품ID': g, '종류': '노선 겹침', '선택': '미선택',
                           '메모': f'연속 {노선겹침기준}곳이 기존 상품 {g} 경유지와 같음(임시 기준). 선택 전에는 코스 확정 불가'})
    return 이력 + 노선


def _체크(안이름, 번호, 결과, 메모):
    return {'안': 안이름, 'C번호': 번호, '결과': 결과, '메모': 메모}


def _체크리스트(코스, 후보표, 입력, 안이름, 번호들, 이동결과, 저녁충돌):
    행들 = {id: 후보표['장소'][p] for id, p in 번호들.items()}
    칸들 = {r['칸ID']: r for r in 코스['칸목록']}
    치킨 = [id for id, r in 행들.items() if 치킨장소인가(r['장소명'])]
    치킨선택 = (입력.get('코스작성조건') or {}).get('치킨선택') == '선택'
    치킨문제 = (치킨 and not 치킨선택) or len(치킨) > 1 or any(칸들[id]['시간칸'] != '저녁' for id in 치킨)
    지역 = set((입력.get('조건') or {}).get('지역') or [])
    구밖 = [r['장소명'] for r in 행들.values() if 지역 and r.get('구') not in 지역]
    관광 = [r['장소명'] for r in 행들.values() if re.search('관광지|해설', r.get('장소유형') or '')]
    노선 = [x for x in 코스['겹침이력'] if x['종류'] == '노선 겹침']
    return [
        _체크(안이름, 'C1', '재확인 필요', f"관광지·해설 유형 {len(관광)}곳. 대표 관광지 범위는 팀 확정 전"),
        _체크(안이름, 'C2', '통과 못 함' if 치킨문제 else '통과', f"치킨 식사 {len(치킨)}곳 (담당자 치킨 선택: {'예' if 치킨선택 else '아니오'})"),
        _체크(안이름, 'C3', '재확인 필요', '같은 음식 단위는 팀 확정 전'),
        _체크(안이름, 'C4', 이동결과[0], 이동결과[1]),
        _체크(안이름, 'C5', 저녁충돌[0], 저녁충돌[1]),
        _체크(안이름, 'C6', '통과 못 함' if 노선 else '통과', '노선 겹침 미선택: ' + ', '.join(x['상품ID'] for x in 노선) if 노선 else '노선 겹침 없음'),
        _체크(안이름, 'C7', '통과' if 코스['확정조건']['시작종료확정'] else '확인 불가', '시작·종료는 담당자 입력값만 씀'),
        _체크(안이름, 'C8', '통과 못 함' if 구밖 else '통과', '고른 구 밖: ' + ', '.join(구밖) if 구밖 else '모든 장소가 고른 구 안'),
        _체크(안이름, 'C9', '통과', '운영 주체 후보 또는 "운영 주체 미확인" 표시'),
        _체크(안이름, 'C10', '통과', '시각은 확정/가정/미정, 운영정보는 확인/미확인으로 코드가 표시')]


def 근거표현_보완(코스, 근거목록):
    """연결된 설문 원문과 장소 자체의 측정치를 혼동하지 않도록 분리한다. 일정·원문 수치 불변."""
    from copy import deepcopy
    결과 = deepcopy(코스)
    근거 = {r.get('근거ID') or r.get('id'): r for r in 근거목록 if isinstance(r, dict)}
    칸 = {r['칸ID']: r for r in 결과.get('칸목록') or []}
    for r in 결과.get('장소별근거') or []:
        ids = 칸.get(r.get('칸ID'), {}).get('근거ID') or []
        r['연결근거ID'] = list(ids)
        r['기획참고근거'] = []
        for id in ids:
            x = 근거.get(id)
            if not x:
                continue
            r['기획참고근거'].append({'근거ID': id,
                '문항원문': x.get('원자료항목명', ''), '수치원문': x.get('수치_원문', ''),
                '표본_대상': x.get('표본_대상', ''), '출처': x.get('출처', ''),
                '기준연도': x.get('연도', ''), '파일_행위치': x.get('파일_행위치', ''),
                '한계': x.get('한계', ''), '경고': x.get('경고', ''),
                '해석': '원문 문항·대상·기간·지역 범위의 응답값. 현재 개별 방문시설의 방문율·선호도·만족도로 환산하지 않음.'})
        r['근거수치'] = ('개별 장소 측정값으로 제시하지 않음 — 기획참고근거의 원문 범위를 확인'
                       if r['기획참고근거'] else '연결 근거 확인 필요' if ids else '없음')
        r['근거활용범위'] = '코스 선정의 기획 배경 참고. 개별 장소와 원문 응답 범주를 동일시하지 않으며 장소별·낮/밤별 수치로 바꾸지 않음.'
    return 결과


def 파생_채우기(코스, 후보표, 입력, 안이름='공통'):
    """남은경고·미확인사항·장소별근거·겹침이력·체크리스트·대체후보. 코스 칸은 바꾸지 않는다."""
    코스 = dict(코스)
    번호들 = dict(코스.get('_장소번호') or {})
    근거 = {r.get('근거ID'): r for r in 입력.get('근거목록') or [] if isinstance(r, dict)}
    운영설명 = {x['O번호']: x['설명'] for x in 후보표.get('운영주체') or []}
    칸목록 = [dict(r) for r in 코스['칸목록']]
    칸들 = {r['칸ID']: r for r in 칸목록}
    # 남은 경고: 2단계 경고는 빠짐없이 이어받는다
    경고 = []
    for w in 입력.get('경고목록') or []:
        적용 = [r['칸ID'] for r in 칸목록 if set(r['근거ID']) & set(w.get('적용근거ID') or [])]
        경고.append({**w, '코스적용': ' · '.join(적용) if 적용 else '코스 장소에는 안 붙음'})
    for r in 칸목록:
        자유 = r['시간칸'] == '2일차오전' and r['장소명'].startswith('자유시간')
        if not r['근거ID'] and r['시간칸'] not in ['점심', '저녁', '숙박'] and not 자유:
            경고.append({'경고ID': f"N-{r['칸ID']}", '안': 안이름, '칸ID': r['칸ID'], '종류': '근거 없음',
                       '문구': f"{r['장소명']}: 이 칸을 뒷받침하는 수요 근거 없음 (근거 없음)", '코스적용': r['칸ID']})
    # 미확인 사항
    미확인 = []
    def 남김(종류, id, 내용):
        미확인.append({'종류': 종류, '안': 안이름, '대상 칸ID': id, '내용': 내용})
    if 칸목록 and 칸목록[0]['시각'].get('종류') == '가정':
        남김('가정값', 칸목록[0]['칸ID'], f"시작 시각 {칸목록[0]['시각']['값']}은 기본값 가정. 담당자 시작 시각이 정해지면 다시 계산")
    for r in 칸목록:
        if r['시각'].get('종류') == '미정':
            남김('미정 시각', r['칸ID'], f"{r['장소명']}: 앞 칸에서 오는 이동 시간 기록이 없어 시각 미정")
    for id, p in 번호들.items():
        if 후보표['장소'][p].get('상태') != '확인':
            남김('운영정보 미확인', id, f"{칸들[id]['장소명']}: 운영 정보 상태 '{후보표['장소'][p].get('상태') or '없음'}'. 판매 전 공식 확인 필요")
    for 이름 in 후보표.get('이름대응불명확') or []:
        for id, p in 번호들.items():
            if _이름(후보표['장소'][p]['장소명']) == 이름:
                남김('이름 대응 불명확', id, f"'{이름}'과 같은 이름의 장소가 여럿이라 이동 시간을 맞추지 않음")
                break
    # 이동 판정 (C4)
    순서 = [r for r in 칸목록 if r['칸ID'] in 번호들]
    초과, 없음 = [], []
    for a, b in zip(순서, 순서[1:]):
        if a['일차'] != b['일차']:
            continue
        if 번호들[a['칸ID']] == 번호들[b['칸ID']] or a['장소명'] == b['장소명']:
            # 4-F4: 같은 장소에서 이어지는 구간(예: 관광 뒤 같은 곳 주변 점심)은 이동 0분이라 미확인으로 세지 않는다.
            # 11/30: 점심 식당 이름을 앞 관광지로 맞춘 칸도 같은 곳 주변 자유 점심이라 같은 장소로 본다.
            continue
        이동 = 이동찾기(후보표, 번호들[a['칸ID']], 번호들[b['칸ID']])
        if 이동 is None:
            없음.append(f"{a['칸ID']}→{b['칸ID']}")
            남김('이동 시간 미확인', b['칸ID'], f"{a['장소명']} → {b['장소명']} 이동 기록 없음")
            # 11/30 밤(사용자 요청): 이동 기록이 없는데 직선 1.3km(걸어서 약 20분)를 넘으면 '이동 멂'을 따로 남긴다.
            # 미확인만으로는 직원이 너무 먼 구간을 알아채기 어렵다(22:25 실측 서문시장→국채보상운동기념관 1.9km).
            from app.단계3_코스검토.낮구성 import 직선, 주의m, 먼구간_문장
            거리m = 직선(a['장소명'], b['장소명'])
            if 거리m is not None and 거리m > 주의m:
                남김('이동 멂', b['칸ID'], 먼구간_문장(a['장소명'], b['장소명'], 거리m))
        else:
            if 이동[2].get('상태') == 'API수집':
                # 12/01: TMAP 자동 조회값은 쓰되 사람 확인 전임을 직원 검토에 남긴다(구매자 화면에는 내보내지 않음).
                남김('이동 자동 조회', b['칸ID'], f"{a['장소명']} → {b['장소명']} {이동[1]} {이동[0]}분은 "
                                               f"{이동[2].get('도구', '자동 조회')} 자동 조회값(사람 확인 전). 출발 전에 지도 앱으로 확인")
            if 이동[0] > 이동상한분:
                초과.append(b['칸ID'])
    이동결과 = (('확인 불가', '이동 시간 미확인: ' + ', '.join(없음)) if 없음 else
             ('경고', f'{이동상한분}분 초과: ' + ', '.join(초과)) if 초과 else ('통과', f'모든 구간 {이동상한분}분 이내'))
    # 운영 충돌과 대체후보 (자동으로 바꾸지 않음)
    저녁 = []
    for r in 칸목록:
        p = 번호들.get(r['칸ID'])
        if not p:
            continue
        충돌 = _운영충돌(후보표['장소'][p], r)
        if r['시간칸'] == '저녁':
            저녁.append(충돌)
        if 충돌:
            코스칸 = 후보표['장소'][p].get('코스칸')
            쓴 = set(번호들.values())
            r['대체후보'] = [_장소명(x) for k, x in 후보표['장소'].items() if k not in 쓴 and x.get('코스칸') == 코스칸]
            남김('운영 충돌', r['칸ID'], f"{r['장소명']}: 운영시간 '{후보표['장소'][p].get('운영시간')}' 밖이거나 매일 휴무. 대체후보는 담당자 선택")
    저녁충돌 = (('확인 불가', '저녁 칸 없음') if not 저녁 else ('통과 못 함', '저녁 도착이 운영시간 밖') if any(저녁)
             else ('확인 불가', '저녁 시각 또는 운영시간 미확인') if None in 저녁 else ('통과', '저녁 도착 시각이 운영시간 안'))
    # 장소별 근거
    장소근거 = []
    for id, p in 번호들.items():
        r, 행 = 칸들[id], 후보표['장소'][p]
        ids = r['근거ID']
        장소근거.append({'장소': r['장소명'], '칸ID': id, '안': 안이름,
                     '넣은이유': f"{(코스.get('장소이유') or {}).get(id, '')} ({' · '.join(ids) or '근거 없음'})",
                     '근거수치': ' · '.join(f"{x} {근거[x].get('수치_원문', '')} ({근거[x].get('표본_대상', '')})" for x in ids if x in 근거) or '없음',
                     '운영정보': '확인' if 행.get('상태') == '확인' else '미확인',
                     '운영주체후보': ' · '.join(f"{o} {운영설명.get(o, '')}" for o in r['운영주체후보']) or '운영 주체 미확인',
                     '이어받은경고': [w['경고ID'] for w in 경고 if id in str(w.get('코스적용'))]})
    코스장소 = [(_이름(후보표['장소'][번호들[r['칸ID']]]['장소명']), r['칸ID']) for r in 순서]
    코스.update({'칸목록': 칸목록, '남은경고': 경고, '미확인사항': 미확인, '장소별근거': 장소근거,
               '겹침이력': [{**x, '안': 안이름} for x in _겹침(코스장소, 기존상품_읽기())],
               '장소스토리': [], '대체이력': []})
    코스['확정조건'] = {**코스['확정조건'], '겹침처리': not any(x['종류'] == '노선 겹침' for x in 코스['겹침이력'])}
    코스['체크리스트'] = _체크리스트(코스, 후보표, 입력, 안이름, 번호들, 이동결과, 저녁충돌)
    return 근거표현_보완(코스, 입력.get('근거목록') or [])


def 이전_주문서(이전코스, 후보표):
    """완성 코스 → 주문서 모양(P번호). 고쳐 쓰기·부분수정 입력용. CSV 밖 칸(숙박·자유시간)은 코드가 다시 넣으므로 뺀다."""
    번호 = {}
    for k, r in 후보표['장소'].items():
        번호.setdefault(_이름(r['장소명']), []).append(k)
    def p(이름):
        ks = 번호.get(_이름(이름 or ''))
        return ks[0] if ks and len(ks) == 1 else None
    칸들 = []
    for i, r in enumerate(이전코스.get('칸목록') or [], 1):
        if p(r.get('장소명')):
            칸들.append({'칸ID': r.get('칸ID') or f"{r.get('시간칸', '칸')}-{i}", '일차': r.get('일차', 1),
                       '시간칸': r.get('시간칸', ''), '장소': p(r['장소명']),
                       '머무는분': r.get('머무는시간'), '근거': list(r.get('근거ID') or []),
                       '운영': list(r.get('운영주체후보') or []), '이유': ''})
    있는 = {r['칸ID'] for r in 칸들}
    식사 = [{'칸ID': m['칸ID'], '방식': m.get('방식', '미선택'), '권역': next(r['장소'] for r in 칸들 if r['칸ID'] == m['칸ID']),
           '후보': [x for x in (p(n) for n in m.get('추천후보') or []) if x]}
          for m in 이전코스.get('식사목록') or [] if m.get('칸ID') in 있는]
    return {'칸': 칸들, '식사': 식사}


def _유지합치기(새안, 이전안, 유지시간칸):
    """유지할 시간칸은 이전 주문 그대로, 나머지 자리는 새 주문으로. 순서는 이전 코스 순서."""
    전체 = list(새안.get('칸') or [])
    새칸 = [n for n in 전체 if n.get('시간칸') not in 유지시간칸]
    되돌림 = len(전체) - len(새칸)  # AI가 유지할 칸을 건드린 수: 쓰지 않고 센다
    out, 쓴 = [], set()
    for r in 이전안['칸']:
        if r['시간칸'] in 유지시간칸:
            out.append(r)
            continue
        키 = (r['일차'], r['시간칸'])
        if 키 not in 쓴:
            out += [n for n in 새칸 if (n.get('일차'), n.get('시간칸')) == 키]
            쓴.add(키)
    out += [n for n in 새칸 if n not in out]
    유지id = {r['칸ID'] for r in out if r['시간칸'] in 유지시간칸}
    식사 = [m for m in 이전안['식사'] if m['칸ID'] in 유지id] + [m for m in 새안.get('식사') or [] if m.get('칸ID') not in 유지id]
    return {**새안, '칸': out, '식사': 식사}, 되돌림


def _B주문(a, b):
    바꾼 = {r['칸ID']: r for r in b.get('바꾼칸') or []}
    뺀 = set(b.get('뺀칸') or [])
    칸들 = [바꾼.get(r['칸ID'], r) for r in a['칸'] if r['칸ID'] not in 뺀]
    식사 = []
    for m in a.get('식사') or []:
        if m['칸ID'] in 뺀:
            continue
        식사.append({**m, '권역': 바꾼[m['칸ID']]['장소'], '후보': []} if m['칸ID'] in 바꾼 else m)
    return {'칸': 칸들, '식사': 식사}


def _완성(안, 후보표, 입력, 고정=None):
    코스 = 파생_채우기(안_조립(안, 후보표, 입력, '공통', 고정), 후보표, 입력)
    for k in ['_장소번호', '장소이유']:
        코스.pop(k, None)
    return 코스


def _일차ID(id, 일차):
    return f'{일차}일차-{id}'


def 칸ID_보정(주문서):
    """칸ID는 이름표일 뿐이다. 1일차·2일차에 같은 ID(낮-1…)를 쓴 주문서는 '1일차-낮-1'처럼 일차를 붙여 고친다.
    일차가 1·2로 분명한 중복만 고치고, 그 밖의 중복은 건드리지 않아 검사가 문제로 돌려준다."""
    if not isinstance(주문서, dict):
        return 주문서
    from copy import deepcopy
    새 = deepcopy(주문서)

    def 칸목록(안):
        return [r for r in (안.get('칸') or []) if isinstance(r, dict)] if isinstance(안, dict) and isinstance(안.get('칸'), list) else []

    def 보정(칸들, 식사들):
        개수 = {}
        for r in 칸들:
            개수[r.get('칸ID')] = 개수.get(r.get('칸ID'), 0) + 1
        중복 = {k for k, n in 개수.items() if k and n > 1}
        # 같은 ID가 같은 일차에 또 나오면 일차를 붙여도 못 고친다: 그대로 둔다
        if not 중복 or any(sum(1 for r in 칸들 if r.get('칸ID') == k and r.get('일차') == d) > 1 for k in 중복 for d in (1, 2)) \
                or any(r.get('일차') not in (1, 2) for r in 칸들 if r.get('칸ID') in 중복):
            return set()
        차례 = {}
        for r in 칸들:
            if r['칸ID'] in 중복:
                차례.setdefault(r['칸ID'], []).append(r['일차'])
        쓴 = {}
        for m in 식사들:   # 식사 항목은 같은 ID 칸과 나온 순서대로 짝짓는다
            id = m.get('칸ID')
            if id in 중복:
                k = 쓴.get(id, 0)
                if k < len(차례[id]):
                    m['칸ID'] = _일차ID(id, 차례[id][k])
                쓴[id] = k + 1
        for r in 칸들:
            if r['칸ID'] in 중복:
                r['칸ID'] = _일차ID(r['칸ID'], r['일차'])
        return 중복

    for 키 in ('A', '안'):
        if isinstance(새.get(키), dict):
            안 = 새[키]
            보정(칸목록(안), [m for m in (안.get('식사') or []) if isinstance(m, dict)])
    b = 새.get('B')
    if isinstance(b, dict) and isinstance(새.get('A'), dict):
        a원본 = [r.get('칸ID') for r in 칸목록(주문서['A'])]
        a중복 = {k for k in a원본 if k and a원본.count(k) > 1}
        for r in b.get('바꾼칸') or []:   # 바꾼 칸은 일차가 적혀 있어 어느 칸인지 알 수 있다
            if isinstance(r, dict) and r.get('칸ID') in a중복 and r.get('일차') in (1, 2):
                r['칸ID'] = _일차ID(r['칸ID'], r['일차'])
    return 새


def 조립(주문서, 후보표, 입력, 이전코스=None, 유지시간칸=None):
    """주문서 → (완성 코스, 문제목록). 문제가 있으면 (None, 문제): 추측해서 고치지 않는다."""
    주문서 = 칸ID_보정(주문서)
    if '바꿀칸ID' in (입력.get('부분수정') or {}) and isinstance(주문서, dict):
        응답 = 주문서.get('안')
        if isinstance(응답, dict) and isinstance(응답.get('수정불가이유'), str) and 응답['수정불가이유'].strip():
            return None, [응답['수정불가이유'].strip()[:500]]
    한안 = isinstance(주문서, dict) and '안' in 주문서
    문제 = 주문서_검사(주문서, 후보표, 입력, 한안)
    B문제 = []
    if 문제 and not 한안 and isinstance(주문서, dict) and 'B' in 주문서:
        # B안만 틀렸으면 A안은 살리고 B안은 빼서, B안 보완 단계가 한 번 다시 요청하게 한다
        a만 = {k: v for k, v in 주문서.items() if k not in ['B', '대안불가이유']}
        if not 주문서_검사(a만, 후보표, 입력):
            B문제, 문제, 주문서 = 문제, [], a만
    if 문제:
        return None, 문제
    안 = 주문서['안' if 한안 else 'A']
    고정 = None
    수정 = 입력.get('부분수정') or {}
    if '바꿀칸ID' in 수정 and 이전코스:
        from app.단계3_코스검토.코스편집 import 범위_합치기
        안, 문제 = 범위_합치기(안, 이전_주문서(이전코스, 후보표), 수정)
        if 문제:
            return None, 문제
        # 새 응답의 번호·근거는 위에서 검사했다. 과거 방문의 근거가 현 입력에 없다고 잠긴 방문까지 반려하지 않는다.
        문제 = ([] if 수정.get('재방문허용') else _같은장소('안', 안['칸'])) + _식사반복('안', 안['칸'], 입력)
        if 문제:
            return None, 문제
        고정 = {r['칸ID']: r for r in 이전코스.get('칸목록') or [] if r.get('칸ID') in 수정['유지칸ID']}
    if 유지시간칸 and 이전코스:
        안, 되돌림 = _유지합치기(안, 이전_주문서(이전코스, 후보표), set(유지시간칸))
        고정 = {r['칸ID']: r for r in 이전코스.get('칸목록') or [] if r.get('시간칸') in 유지시간칸}
    코스 = _완성(안, 후보표, 입력, 고정)
    if '바꿀칸ID' in 수정 and 이전코스:
        from copy import deepcopy
        from app.단계3_코스검토.장소정보 import _이름
        # 후보표 밖의 이전 방문도 선택하지 않았다면 원문 그대로 보존한다.
        현재 = {r['칸ID']: r for r in 코스['칸목록']}
        for i, r in enumerate(이전코스.get('칸목록') or []):
            if r['칸ID'] in 수정['유지칸ID'] and r['칸ID'] not in 현재:
                뒤 = {x['칸ID'] for x in 이전코스['칸목록'][i+1:]}
                위치 = next((j for j, x in enumerate(코스['칸목록']) if x['칸ID'] in 뒤), len(코스['칸목록']))
                코스['칸목록'].insert(위치, deepcopy(r))
        유지 = set(수정['유지칸ID'])
        if 수정['작업'] == '추가':
            유지.update(수정['바꿀칸ID'])
        이전식사 = {m['칸ID']: m for m in 이전코스.get('식사목록') or [] if m.get('칸ID') in 유지}
        선택필드 = ['방식', '제안방식', '권역', '식당', '추천후보', '식비포함']
        코스['식사목록'] = [{**m, **{k: deepcopy(이전식사.get(m['칸ID'], {})[k]) for k in 선택필드 if k in 이전식사.get(m['칸ID'], {})}}
                        for m in 코스['식사목록']]
        식사id = {m['칸ID'] for m in 코스['식사목록']}
        코스['식사목록'].extend(deepcopy(m) for id, m in 이전식사.items() if id not in 식사id)
        from app.단계3_코스검토.식사선택 import 잠근선택_보존
        잠근선택_보존(코스,이전코스,유지)
        if 수정.get('대체장소'):
            다른 = [r for r in 코스['칸목록'] if r['칸ID'] in 수정['바꿀칸ID'] and _이름(r['장소명']) != _이름(수정['대체장소'])]
            if 다른:
                return None, ['지정한 대체 장소가 수정 결과에 반영되지 않았습니다.']
    if 유지시간칸 and 이전코스:
        코스['부분수정_되돌린칸'] = 되돌림
    if 한안:
        return 코스, []
    if 'B' not in 주문서:
        if B문제:
            코스['B안문제'] = B문제
        return 코스, []
    if 유지시간칸 and 이전코스:
        from app.단계3_코스검토.식사선택 import 잠근선택_보존
        잠근선택_보존(코스,이전코스,{r['칸ID'] for r in 이전코스.get('칸목록',[]) if r.get('시간칸') in 유지시간칸})
    b = 주문서.get('B')
    if b is None:
        코스['대안제안'] = None
        코스['대안불가이유'] = 주문서.get('대안불가이유', '')
    else:
        코스['대안제안'] = {'이유': b.get('이유', ''), '무엇을': b.get('무엇을', ''), '바꾼희망': b.get('바꾼희망') or {},
                        '코스': _완성(_B주문(안, b), 후보표, 입력)}
    return 코스, []
