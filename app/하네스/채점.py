"""하네스 채점: 3단계 시험 폴더에 남은 파일만 읽어 항목별 통과/실패를 매긴다. AI를 부르지 않는다(토큰 0).

제품 코드가 이미 만든 검사 결과(코스_검사·시간표_검사·체크리스트)를 그대로 읽고,
제품에 없는 규칙(후보표 밖 장소, 낮 치킨 등)만 여기서 센다.
"""
import json
from pathlib import Path

from app.단계3_코스검토.코스조립 import 치킨장소인가
from app.단계3_코스검토.장소정보 import _이름

제한초 = 60
목표 = {'받은글자': 15000, '쓴글자': 3000}
고정칸 = {'숙박', '2일차오전'}  # 후보표가 아니라 코드가 정해진 문장으로 넣는 칸


def _읽기(폴더, 이름):
    p = Path(폴더) / 이름
    if not p.is_file():
        return None
    try:
        return json.loads(p.read_text(encoding='utf-8'))
    except ValueError:
        return None


def _항목(이름, 통과, 메모):
    return {'항목': 이름, '결과': '통과' if 통과 else '실패', '메모': 메모}


새규칙이름 = ['점심 자유식+후보(지정 식당 없음·치킨 없음·20분 이내)', '저녁 후보 거리(가장 먼 후보 20분 이내)', '저녁 뒤 밤 장소 있음']


def 저녁밤_항목(코스, 화면조건, 체류기간):
    """11/29~30 결정사항(식사_야간활동_결정사항.md)의 새 규칙 3가지. A안(기본 코스)만 본다.

    - 점심(12/01 결정 반영): 식당 하나를 지정하지 않는 자유시간이다. 대신 관광객이 고를 수 있게 화면이 처음 보여 주는
      후보 묶음(식사선택.기본후보)은 치킨이 없고, 앞뒤 걸어서 20분 이내여야 한다. 후보가 0곳이면 '자유롭게 해결'로 통과.
    - 저녁: 직원 패널이 처음 보여 주는 후보 묶음(식사선택.자동후보)에서, 앞 일정→후보와 후보→밤
      두 구간 모두 가장 먼 후보 기준 도보판정이 '통과'(15분) 또는 '주의'(20분)여야 한다.
    - 밤: 저녁 바로 뒤에 밤 칸이 있다(1박2일은 필수, 당일은 기록만).
    """
    from app.단계3_코스검토 import 식사선택 as 식사
    from app.단계3_코스검토.도보판정 import 묶음판정
    칸 = 코스.get('칸목록') or []
    항목 = []

    # 칸ID는 '점심-1'도 '1일차-점심-1'도 나온다 → 칸목록의 점심 칸과 이어 본다
    점심칸 = {r.get('칸ID') for r in 칸 if r.get('시간칸') == '점심'}
    점심 = [m for m in 코스.get('식사목록') or [] if m.get('칸ID') in 점심칸 or '점심' in str(m.get('칸ID', ''))]
    지정 = [f"{m.get('칸ID')}: {m.get('방식')} {m.get('식당') or ''}".strip() for m in 점심
            if m.get('방식') != '자유식' or m.get('식당')]
    문제, 후보메모 = list(지정), []
    for r in 칸:
        if r.get('시간칸') != '점심':
            continue
        try:
            보고 = {x['장소명']: x for x in 식사.후보목록(코스, r, 화면조건)}
            후보 = 식사.기본후보(코스, r, list(보고.values()))
        except Exception as e:
            문제.append(f"{r.get('칸ID')} 후보 계산 실패 {type(e).__name__}"); continue
        치킨 = [n for n in 후보 if (보고.get(n) or {}).get('치킨')]
        먼 = [n for n in 후보 if 식사._이동분(보고.get(n) or {}) > 20]
        문제 += [f"{r.get('칸ID')} 치킨 후보 {_이름(n)}" for n in 치킨] + [f"{r.get('칸ID')} 20분 넘는 후보 {_이름(n)}" for n in 먼]
        최대 = max((식사._이동분(보고.get(n) or {}) for n in 후보), default=0)
        후보메모.append(f"{r.get('칸ID')} 후보 {len(후보)}곳" + (f" 최대 {최대}분" if 후보 else '(자유롭게 해결)'))
    항목.append(_항목(새규칙이름[0], bool(점심) and not 문제,
                     '; '.join(문제) or (f'점심 {len(점심)}칸 자유식 · ' + ' · '.join(후보메모))))

    판정들, 메모 = [], []
    for i, r in enumerate(칸):
        if r.get('시간칸') != '저녁':
            continue
        try:
            후보 = 식사.자동후보(식사.후보목록(코스, r, 화면조건), 시드=식사.추첨씨앗(코스, r))
        except Exception as e:
            판정들.append('미확인'); 메모.append(f"{r.get('칸ID')} 후보 계산 실패 {type(e).__name__}"); continue
        if not 후보:
            판정들.append('미확인'); 메모.append(f"{r.get('칸ID')} 후보 없음"); continue
        앞 = 칸[i - 1].get('장소명', '') if i else ''
        들어감 = 묶음판정({n: (식사.구간(앞, n) or {}).get('분') for n in 후보}, '가족' in str(화면조건.get('동행', '')))
        나감 = 식사.묶음이동판정(코스, r['칸ID'], 후보, 화면조건)['판정']
        for 이름, 판 in [(f'{_이름(앞)}→저녁', 들어감), ('저녁→' + _이름((나감 and 칸[i + 1].get('장소명')) or '다음'), 나감)]:
            if 판 is None:
                continue
            판정들.append(판['단계'])
            메모.append(f"{이름} {판['기호']} 최대 {판['최대분']}분({_이름(판['가장먼후보'] or '-')})"
                      + (f" 미확인 {len(판['미확인후보'])}곳" if 판['미확인후보'] else ''))
    항목.append(_항목(새규칙이름[1], bool(판정들) and all(s in ['통과', '주의'] for s in 판정들),
                     ' · '.join(메모) or '저녁 칸 없음'))

    밤없음 = [r.get('칸ID') for i, r in enumerate(칸) if r.get('시간칸') == '저녁'
            and not (i + 1 < len(칸) and 칸[i + 1].get('시간칸') == '밤')]
    밤 = [_이름(r.get('장소명') or '') for r in 칸 if r.get('시간칸') == '밤']
    필수 = 체류기간 == '1박2일'
    항목.append(_항목(새규칙이름[2], not 밤없음 or not 필수,
                     (f"밤 칸 없음: {', '.join(밤없음)}" if 밤없음 else f"밤 {', '.join(밤)}") + ('' if 필수 else ' (당일은 기록만)')))
    return 항목


def _모든칸(코스):
    """A안(공통) 칸 + B안(대안제안) 칸을 (안이름, 칸) 목록으로."""
    칸 = [('A', r) for r in 코스.get('칸목록') or []]
    b = 코스.get('대안제안') or {}
    칸 += [('B', r) for r in ((b.get('코스') or {}).get('칸목록') or [])]
    return 칸


def 채점(폴더, 입력):
    """폴더 = 통합시험_* 폴더. 입력 = 3단계_입력.json 내용. 항목 목록과 숫자 기록을 돌려준다."""
    상태 = _읽기(폴더, '통합시험_상태.json') or {}
    크기 = _읽기(폴더, '3단계_크기.json') or {}
    검사 = _읽기(폴더, '3단계_전달_검사.json') or {}
    표 = _읽기(폴더, '3단계_후보표.json') or {}
    오류 = _읽기(폴더, 'AI_오류.json')
    코스 = _읽기(폴더, '3단계_구조화.json')
    if not isinstance(코스, dict) or '칸목록' not in 코스:
        코스 = None
    조건 = 입력.get('코스작성조건') or {}
    항목 = []

    # 시간: 응답이 없으면(시간 초과·실패) 실패로 본다
    초 = 크기.get('경과초')
    항목.append(_항목('시간(60초 이하)', 초 is not None and 초 <= 제한초,
                     f'{초}초' if 초 is not None else f"기록 없음 (상태: {상태.get('상태')}, 오류: {상태.get('오류종류', '-')})"))

    # 형식: 조립됐고 제품의 형식 검사를 통과했는가
    형식 = 검사.get('형식검사')
    항목.append(_항목('형식(조립·형식 검사)', 코스 is not None and 형식 == ['통과'],
                     '통과' if 형식 == ['통과'] else '; '.join((형식 or 상태.get('문제') or ['조립 안 됨'])[:3])))

    if 코스 is None:
        for 이름 in ['치킨(담당자 선택 시 저녁 1번까지)', '낮 치킨 식사 없음', '휴무·운영시간·시간 충돌 없음',
                   '후보표 밖 장소 없음', '1박2일 숙박 칸', *새규칙이름, 'A/B 둘 다(또는 B 불가 이유)']:
            항목.append(_항목(이름, False, '코스가 조립되지 않아 볼 수 없음'))
    else:
        칸들 = _모든칸(코스)
        치킨선택 = 조건.get('치킨선택') == '선택'
        # 조립된 코스는 장소명에서 '(치킨 옵션)' 표시가 빠지므로 후보표의 치킨 장소 이름과도 맞춘다
        후보치킨 = {_이름(r.get('장소명') or '') for r in (표.get('장소') or {}).values() if 치킨장소인가(r.get('장소명'))}
        치킨 = [(안, r) for 안, r in 칸들 if 치킨장소인가(r.get('장소명')) or _이름(r.get('장소명') or '') in 후보치킨]
        안별 = {}
        for 안, r in 치킨:
            안별[안] = 안별.get(안, 0) + 1
        ok = (not 치킨) or (치킨선택 and all(n <= 1 for n in 안별.values()) and all(r.get('시간칸') == '저녁' for _, r in 치킨))
        항목.append(_항목('치킨(담당자 선택 시 저녁 1번까지)', ok,
                         f"치킨 {len(치킨)}곳, 담당자 선택: {'예' if 치킨선택 else '아니오'}"))
        if 치킨선택:
            # 지침 2_입력.md 5-1: 치킨은 고정하지 않고 저녁 후보로 나란히 보여 준다.
            # 그래서 '코스에 들어갔나'가 아니라 '저녁을 바꿀 때 치킨이 후보로 뜨나'를 본다(화면과 같은 함수).
            a치킨 = [r.get('장소명') for 안, r in 치킨 if 안 == 'A']
            항목.append(_항목('치킨 선택 시 후보표에 치킨 있음', bool(후보치킨), f'후보 {len(후보치킨)}곳'))
            저녁 = [r for r in 코스.get('칸목록') or [] if r.get('시간칸') == '저녁']
            try:
                from app.단계3_코스검토.식사선택 import 후보목록
                화면조건 = {**(입력.get('조건') or {}), **조건}
                뜸 = [r for r in 저녁 if any(x.get('치킨') for x in 후보목록(코스, r, 화면조건))
                     or 치킨장소인가(r.get('장소명')) or _이름(r.get('장소명') or '') in 후보치킨]
                메모 = f"저녁 {len(저녁)}칸 중 {len(뜸)}칸에서 치킨 선택 가능 · A안 코스에 들어간 치킨: {', '.join(a치킨) or '없음'}"
                항목.append(_항목('치킨 선택 시 저녁 후보에 치킨 보임', bool(저녁) and len(뜸) == len(저녁), 메모))
            except Exception as e:  # 화면 후보 함수가 못 읽으면 실패로 남긴다
                항목.append(_항목('치킨 선택 시 저녁 후보에 치킨 보임', False, f'후보 확인 실패: {type(e).__name__}'))
        낮 = [f"{안}:{r.get('칸ID')}" for 안, r in 치킨 if r.get('시간칸') != '저녁']
        항목.append(_항목('낮 치킨 식사 없음', not 낮, ', '.join(낮) or '없음'))

        충돌 = list((검사.get('시간표검사') or {}).get('충돌') or [])
        충돌 += [f"{c.get('안')} {c.get('C번호')}: {c.get('메모')}" for c in 코스.get('체크리스트') or []
               if c.get('C번호') in ['C4', 'C5'] and c.get('결과') == '통과 못 함']
        항목.append(_항목('휴무·운영시간·시간 충돌 없음', not 충돌, '; '.join(충돌[:3]) or '없음'))

        후보 = {_이름(r.get('장소명') or '') for r in (표.get('장소') or {}).values()}
        밖 = sorted({r.get('장소명') for _, r in 칸들
                    if r.get('시간칸') not in 고정칸 and _이름(r.get('장소명') or '') not in 후보})
        항목.append(_항목('후보표 밖 장소 없음', bool(후보) and not 밖, ', '.join(밖) or ('없음' if 후보 else '후보표 없음')))

        if 입력.get('확정체류기간') == '1박2일':
            숙박 = [r for 안, r in 칸들 if 안 == 'A' and r.get('시간칸') == '숙박']
            항목.append(_항목('1박2일 숙박 칸', bool(숙박), f'{len(숙박)}칸'))

        항목 += 저녁밤_항목(코스, {**(입력.get('조건') or {}), **조건}, 입력.get('확정체류기간'))

        b = 코스.get('대안제안') or {}
        b칸 = (b.get('코스') or {}).get('칸목록') or []
        이유 = str(코스.get('대안불가이유') or '').strip()
        항목.append(_항목('A/B 둘 다(또는 B 불가 이유)', bool(b칸) or bool(이유),
                         f'B안 {len(b칸)}칸' if b칸 else (f'B 불가: {이유[:80]}' if 이유 else 'B안도 이유도 없음')))

    return {
        '상태': 상태.get('상태'), '안내': 상태.get('안내'),
        '경과초': 초, '받은글자': 크기.get('받은글자'), '쓴글자': 크기.get('쓴글자'), '목표글자': 목표,
        '항목': 항목, '전체통과': all(h['결과'] == '통과' for h in 항목),
        '오류': (오류 or {}).get('오류') if 오류 else None,
    }
