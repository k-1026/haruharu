"""배포용 시안 테마(A 에디토리얼 · B 여행계정형 · 탑승권) SNS 카드 순서 공통부(12/03).

순서 = 표지 · 코스 · (첫날) 낮 장소 · 점심 · 저녁 · 밤(+숙박 한 줄) · 다음 날 · 끝. 인스타 캐러셀 10장 이내.
사진 없는 낮·밤 장소는 카드를 만들지 않는다(장소 모습을 지어내지 않음, 디자인.py SNS와 같음).
각 테마 모듈은 _판 · _마감 · _표지 · _코스 · _장소 · _점심 · _저녁 · _밤 · _다음날 · _끝 을 갖는다.
"""
import base64
import re
from functools import lru_cache
from pathlib import Path

from app.단계4_홍보검토 import 디자인 as D

최대 = 10
_글꼴폴더 = Path(__file__).resolve().parents[2] / '홍보물' / '글꼴'


@lru_cache(maxsize=1)
def 흑체():
    """굵은 제목 글꼴 검은고딕(Black Han Sans, OFL)을 한글 2,350자 · 영문만 남겨 줄인 woff(256KB). 없으면 ''."""
    p = _글꼴폴더 / 'BlackHanSans-KS2350.woff'
    return base64.b64encode(p.read_bytes()).decode() if p.exists() else ''


def 흑체넣기(defs, add):
    if 흑체():
        add(defs, 'style').text = f"@font-face{{font-family:'Black Han Sans';src:url(data:font/woff;base64,{흑체()})}}"


def 흑체폭(text, size):
    """검은고딕 글자 폭 어림(한글 .84em · 띄어쓰기 .3 · 문장부호 .3 · 그 밖 .66)."""
    w = 0
    for ch in str(text):
        if '가' <= ch <= '힣':
            w += .84
        elif ch == ' ' or ch in ',.·!?':
            w += .3
        else:
            w += .66 if ord(ch) < 0x2e80 else .95
    return w * size


def 칸이름(s, r):
    slot, place = s.get('시간칸'), str(s.get('장소', ''))
    if slot == '점심' or place.startswith('점심 자유시간'):
        return '점심'
    if slot == '저녁' or place.startswith('저녁 고르기'):
        return '저녁'
    return slot


def 지역글(b, c=None):
    """조건의 지역(예: 중구). c를 주면 고른 언어로 바꾼다(12/03: 일본어판에 '중구'가 한글로 남던 문제). 낱말표에 없으면 그대로."""
    지역 = (b.get('조건') or {}).get('지역') or ''
    글 = ' · '.join(지역) if isinstance(지역, (list, tuple)) else re.sub(r"[\[\]']", '', str(지역)).strip()
    code = (c or {}).get('code') or 'ko'
    if code == 'ko' or not 글:
        return 글
    from app.단계4_홍보검토.낱말 import 낱말
    return re.sub(r'[가-힣]+', lambda m: 낱말(m.group(), code) or m.group(), 글)


def 저녁후보(b, r):
    meal = next((m for m in b.get('저녁후보') or [] if m.get('day', 1) == ((r or {}).get('일차') or 1)), None)
    return (meal or {}).get('후보') or []


def 치킨후보(b):
    """저녁 후보에 치킨이 하나라도 있으면 True(표지의 '저녁엔 대구 치킨도 골라 볼 수 있어요' 한 줄을 낼지)."""
    return any(x.get('치킨') for m in b.get('저녁후보') or [] for x in m.get('후보') or [])


치킨줄 = '저녁엔 대구 치킨도 골라 볼 수 있어요'


def 카드들(T, b, language, scenes, rows):
    c = D._d조건(b, language)
    c['language'] = language
    rows = [(r or {}) for r in rows] + [{}] * max(0, len(scenes) - len(rows))
    c['장면'], c['시간표'] = scenes, rows   # 밤 카드의 코스 줄처럼 다른 장면을 다시 볼 때
    여러날 = len({r.get('일차') or 1 for r in rows}) > 1
    숙박s = {(r.get('일차') or 1): re.sub(r'^숙박\s*·\s*', '', str(s.get('장소', '')))
            for s, r in zip(scenes, rows) if s.get('시간칸') == '숙박'}
    pages = [T._표지(b, c, scenes, rows), T._코스(b, c, scenes, rows)]
    가운데, 둘째날, 점심본날, 번째 = [], [], set(), 0
    짝 = []   # T._장소둘이 있으면 이어진 낮 장소 두 곳을 한 장에(시안 '근대골목 → 계산성당')

    def 짝내기():
        nonlocal 번째
        while 짝:
            번째 += 1
            if len(짝) >= 2:
                가운데.append(T._장소둘(b, c, 짝[:2], 번째))
                del 짝[:2]
            else:
                가운데.append(T._장소(b, c, 짝[0][0], 짝[0][1], 번째))
                del 짝[:1]
    for i, s in enumerate(scenes):
        r = rows[i]
        k = 칸이름(s, r)
        day = r.get('일차') or 1
        낮장소 = k not in ('점심', '저녁', '숙박', '밤') and not (day > 1 and 여러날) and D._v3장소사진(s['장소'])[0]
        if 낮장소 and hasattr(T, '_장소둘'):
            짝.append((s, r))
            if len(짝) == 2:
                짝내기()
            continue
        if k in ('점심', '저녁', '밤') or (day > 1 and 여러날):
            짝내기()
        if k == '점심':
            if day == 1 and day not in 점심본날:
                점심본날.add(day)
                가운데.append(T._점심(b, c, s, r))
        elif k == '저녁':
            가운데.append(T._저녁(b, c, s, r))
        elif k == '숙박' or not D._v3장소사진(s['장소'])[0]:
            continue
        elif day > 1 and 여러날:
            if k == '낮':
                둘째날.append((s, r))
        elif k == '밤':
            가운데.append(T._밤(b, c, s, r, 숙박s.get(day) if 여러날 else ''))
        else:
            번째 += 1
            가운데.append(T._장소(b, c, s, r, 번째))
    짝내기()
    끝들 = ([T._다음날(b, c, 둘째날)] if 둘째날 else []) + [T._끝(b, c)]
    가운데 = 가운데[:max(0, 최대 - len(pages) - len(끝들))]
    pages += 가운데 + 끝들
    out = []
    for k, (root, credit) in enumerate(pages, 1):
        T._마감(root, c, k, len(pages), credit)
        out.append(root)
    return out
