"""12/03 사용자 선택 테마(탑승권 · 에디토리얼 · 여행계정)의 포스터 · 리플릿.

사용자: "남길 톤은 탑승권, 에디토리얼, 여행계정. 리플릿·포스터까지". 디자인 기준(md파일/ㅎ오보 디자인.md):
한 테마를 고르면 카드뉴스 · 포스터 · 리플릿이 같은 색 · 글꼴 · 사진 처리 · 장식으로 한 캠페인처럼 보여야 한다.
→ 그 테마의 SNS 카드(실제 코스 · 사진 · 문구로 만든 것)를 그대로 재료로 써서 판만 키운다. 코스가 바뀌면 카드가 바뀌고 포스터 · 리플릿도 같이 바뀐다.

- 포스터(A3 세로): 표지 카드를 크게 + 아래 띠에 하루 흐름(낮 → 저녁 → 밤)과 식사 안내. QR · 주소 없음(CLAUDE.md).
- 리플릿(A4 가로 3단 접이, 두 면): 바깥 = 이용 안내+마무리 카드 | 코스 카드 | 표지 카드,
  안쪽 = 나머지 카드를 순서대로 두 장씩(낮 → 식사 선택 → 밤 · 둘째 날).
카드 SVG를 한 문서에 여러 장 넣으므로 카드마다 id 앞에 머리글을 붙여 서로 섞이지 않게 한다.
"""
import re
import xml.etree.ElementTree as ET

from app.단계4_홍보검토 import 디자인 as D
from app.단계4_홍보검토 import 테마_공통 as 공통

# 테마별 인쇄 색: (바탕, 띠, 띠 글씨, 강조, 본문 글씨)
색 = {
    '탑승권': ('#0f1b33', '#f3d34a', '#0f1b33', '#f3d34a', '#ffffff'),
    '에디토리얼': ('#f6f0e4', '#1f3f86', '#ffffff', '#ffd24a', '#17181c'),
    '여행계정': ('#0d1424', '#2f6fe8', '#ffffff', '#5b93ff', '#ffffff'),
    # 12/04 4톤도 한 벌로(톤별_홍보물_통일안 안 가): SNS 톤 틀 색을 그대로
    'A': ('#fbefe6', '#ffd86b', '#3b3a3a', '#d4622a', '#3b3a3a'),       # 여행 일기장 · 낮
    'B': ('#191846', '#FED665', '#273251', '#FED665', '#ffffff'),       # 밤 미술관 액자
    'C': ('#5aa83c', '#ffe14d', '#273251', '#e98c19', '#273251'),       # 안내판
    'A+B': ('#1c1c4c', '#f7d6e2', '#26305a', '#d9406e', '#ffffff'),     # 하루 시간줄
}
톤4 = ('A', 'B', 'C', 'A+B')
PW, PH = 1080, 1527            # 포스터(A3 비율)
LW, LH = 2970, 2100            # 리플릿 한 면(A4 가로), 3단 = 990 폭


def 카드(tone, b, language, scenes, rows):
    if tone in 톤4:
        return D._SNS카드뉴스(b, language, scenes, rows)
    if tone == '탑승권':
        from app.단계4_홍보검토.테마_탑승권 import SNS
    elif tone == '에디토리얼':
        from app.단계4_홍보검토.테마_에디토리얼 import SNS
    else:
        from app.단계4_홍보검토.테마_여행계정 import SNS
    return SNS(b, language, scenes, rows)


def _넣기(parent, card, k, x, y, w, h):
    """카드 SVG를 (x, y, w, h)에 넣는다. id · url(#..) · href="#.." 앞에 머리글 c{k}_를 붙인다."""
    s = ET.tostring(card, encoding='unicode')
    ids = set(re.findall(r'\sid="([^"]+)"', s))
    for i in sorted(ids, key=len, reverse=True):
        s = s.replace(f'id="{i}"', f'id="c{k}_{i}"').replace(f'url(#{i})', f'url(#c{k}_{i})').replace(f'href="#{i}"', f'href="#c{k}_{i}"')
    el = ET.fromstring(s)
    # 카드 쪽 번호('03 / 09', '3/10')는 인쇄물에선 뺀다
    for parent_el in el.iter():
        for t in list(parent_el):
            if t.tag == D._tag('text') and re.fullmatch(r'\s*\d{1,2}\s*/\s*\d{1,2}\s*', t.text or ''):
                parent_el.remove(t)
    el.set('x', f'{x:.0f}'); el.set('y', f'{y:.0f}'); el.set('width', f'{w:.0f}'); el.set('height', f'{h:.0f}')
    parent.append(el)
    return el


def _판(w, h, bg):
    root = ET.Element(D._tag('svg'), {'width': str(w), 'height': str(h), 'viewBox': f'0 0 {w} {h}'})
    D._추가(root, 'rect', x=0, y=0, width=w, height=h, fill=bg)
    return root


def _흐름(c, scenes, rows):
    """첫날 낮 장소 · 저녁 선택 · 밤 장소(점심 · 숙박 뺌) + 둘째 날 표시."""
    L = c['L']
    out, 둘째 = [], False
    for s, r in zip(scenes, rows):
        k = 공통.칸이름(s, r or {})
        if ((r or {}).get('일차') or 1) > 1:
            둘째 = True
            continue
        if k == '저녁':
            out.append(L('저녁 선택'))
        elif k in ('낮', '밤'):
            out.append(D._d이름(c, s['장소']))
    if len(out) > 5:
        out = out[:3] + out[-2:]
    return out + ([L('둘째 날')] if 둘째 else [])


def 포스터(tone, b, language, scenes, rows):
    bg, 띠, 띠글, 강조, 글 = 색[tone]
    c = D._d조건(b, language)
    L = c['L']
    cards = 카드(tone, b, language, scenes, rows)
    root = _판(PW, PH, bg)
    top = 1350
    if tone in 톤4:
        # 12/04 4톤 포스터: 표지 카드를 조금 줄이고, 띠에 예전 기본 포스터의 글(코스 이름 · AI 큰/작은문장 · 첫 장면 제목 · 본문)을 남긴다
        top = 1100
        _넣기(root, cards[0], 0, (PW - 840) / 2, 24, 840, 1050)
        D._추가(root, 'rect', x=0, y=top, width=PW, height=PH - top, fill=띠)
        title = D.낱말코스이름(D._코스명(b), language)
        D._d글(root, 60, top + 64, title, D._d맞춤(title, 44, PW - 120, 26), 띠글, '900')
        기본 = L('대구의 골목도 함께') if tone == 'A' else L('대구의 밤도 함께')   # A = 낮(지침 2-6)
        큰 = str(D._짧은글(b, '포스터', '큰문장', language, 기본))
        D._d글(root, 60, top + 120, 큰, D._d맞춤(큰, 32, PW - 120, 20), 띠글, '800')
        y = top + 160
        for t in str(D._짧은글(b, '포스터', '작은문장', language, '')).split('\n')[:2]:
            if t:
                D._d글(root, 60, y, t, D._d맞춤(t, 24, PW - 120, 18), 띠글, '600')
                y += 34
        if scenes:
            head, body = D._원문(scenes[0], language)
            D._d글(root, 60, y + 14, head, D._d맞춤(head, 26, PW - 120, 18), 띠글, '800')
            for t in D._단어줄(body, PW - 120, 22)[:1]:
                D._d글(root, 60, y + 48, t, 22, 띠글, '500')
        top = 1350   # 아래 두 줄(흐름 · 식사 안내)은 테마와 같은 자리
    else:
        _넣기(root, cards[0], 0, 0, 0, PW, 1350)
        # 아래 띠: 하루 흐름 + 식사 안내(표지 카드의 색을 이어 받음)
        D._추가(root, 'rect', x=0, y=1350, width=PW, height=PH - 1350, fill=띠)
    흐름 = ' → '.join(_흐름(c, scenes, rows))
    size = 34
    while size > 20 and D._폭(흐름, size) > PW - 120:
        size -= 1
    D._d글(root, 60, top + 70, 흐름, size, 띠글, '800')
    if 공통.치킨후보(b):   # 12/03 검토: 치킨 한 줄을 앞에, 결제 안내는 한 번만 짧게
        D._d글(root, 60, 1482, L(공통.치킨줄), 34, 띠글, '900')
    else:
        D._d글(root, 60, 1478, L('식사는 각자 결제 · 메뉴와 영업은 방문 전에 확인'), 24, 띠글, '600')
    return [root]


def _안내판(c, b, bg, 띠, 띠글, 강조, 글, x, root):
    """바깥 첫 면 위쪽: 여행 전 확인(식사 선택 · 개별 결제 · 운영 확인). 숫자 · 업체 · 가격 없음."""
    L = c['L']
    D._추가(root, 'rect', x=x + 60, y=90, width=870, height=86, rx=43, fill=띠)
    D._d글(root, x + 495, 148, L('여행 전 확인해요'), 40, 띠글, '800', 'middle')
    줄 = [L('점심은 후보를 골라도, 다른 곳에서 먹어도 돼요.'), L('저녁은 치킨을 포함한 후보 중에서 골라요. 다른 식당도 자유롭게.'),
         L('식사는 각자 결제예요.'), L('운영시간 · 휴무 · 이동 조건은 방문 전에 확인하세요.')]
    y = 260
    for t in 줄:
        D._추가(root, 'circle', cx=x + 84, cy=y - 12, r=10, fill=강조)
        for k, line in enumerate(D._단어줄(t, 790, 34)[:2]):
            D._d글(root, x + 112, y + k * 48, line, 34, 글, '600')
        y += 48 * min(2, len(D._단어줄(t, 790, 34))) + 34


def _칸들(c, scenes, rows):
    rows = [(r or {}) for r in rows] + [{}] * max(0, len(scenes) - len(rows))
    여러날 = len({r.get('일차') or 1 for r in rows}) > 1
    낮, 점심, 저녁, 밤, 숙박, 둘째 = [], None, None, None, '', []
    for s, r in zip(scenes, rows):
        k = 공통.칸이름(s, r)
        day = r.get('일차') or 1
        if k == '점심':
            점심 = 점심 or (s, r)
        elif k == '저녁':
            저녁 = 저녁 or (s, r)
        elif k == '숙박':
            숙박 = re.sub(r'^숙박\s*·\s*', '', str(s.get('장소', '')))
        elif day > 1 and 여러날:
            if D._v3장소사진(s['장소'])[0]:
                둘째.append((s, r))
        elif k == '밤':
            밤 = 밤 or (s, r)
        elif D._v3장소사진(s['장소'])[0]:
            낮.append((s, r))
    return 낮, 점심, 저녁, 밤, 숙박, 둘째



# ───────── 리플릿: 테마마다 자기 SNS 카드의 장식 함수로 면(990×2100)을 그린다 ─────────
# 면 하나 = 가로 1080 좌표의 세로로 긴 판(1080×2291). 테마 모듈의 그리기 함수(W=1080 기준)를 그대로 쓰려고.
FW, FH = 1080, 2291


def _늘이기(root, H0):
    """테마 _판(1080×1350)을 리플릿 한 면 높이로 늘인다(바탕 사각형 · 바탕 사진 높이도 함께)."""
    root.set('height', str(FH)); root.set('viewBox', f'0 0 {FW} {FH}')
    for el in list(root):
        if el.tag in (D._tag('rect'), D._tag('image')) and el.get('height') in (str(H0), str(H0 + 80)):
            el.set('height', str(FH + (80 if el.get('height') == str(H0 + 80) else 0)))
    return root


여백배 = .92      # 글 · 사진을 면 가운데로 8% 모아 접는 선 · 재단선에서 약 9mm 띄운다(바탕은 끝까지)
최소글 = 34       # 인쇄 최소 글자(면 좌표 34 ≈ 실제 8.5pt). 사진 출처(20 이하)는 그대로


def _인쇄정리(면):
    """리플릿 한 면 인쇄 다듬기(12/03 검토): ① 바탕(면 폭 전체를 덮는 사각형 · 사진)은 두고 나머지를 가운데로 모아 안전 여백,
    ② 너무 작은 글씨를 최소 크기로, ③ 제목 글꼴(검은고딕)을 파일에 넣어 다른 컴퓨터에서도 같은 모양."""
    defs = 면.find(D._tag('defs'))
    if defs is None:
        defs = ET.Element(D._tag('defs')); 면.insert(0, defs)
    if 공통.흑체() and 'Black Han Sans' not in ''.join(t.text or '' for t in defs.iter(D._tag('style'))):
        공통.흑체넣기(defs, D._추가)
    카드글 = {id(t) for sv in 면.iter(D._tag('svg')) if sv is not 면 for t in sv.iter(D._tag('text'))}
    for t in 면.iter(D._tag('text')):
        if id(t) in 카드글:
            continue
        m = re.search(r'font-size:([\d.]+)px', t.get('style') or '')
        if m and 20 < float(m[1]) < 최소글 and t.get('text-anchor') != 'middle':   # 가운데 맞춤 = 알약 · 칸 안 글(폭에 맞춰 둠)
            t.set('style', t.get('style').replace(m[0], f'font-size:{최소글}px'))
    g = ET.Element(D._tag('g'), {'transform': f'translate({FW * (1 - 여백배) / 2:.1f} {FH * (1 - 여백배) / 2:.1f}) scale({여백배})'})
    for el in list(면):
        if el.tag == D._tag('defs'):
            continue
        바탕 = el.tag in (D._tag('rect'), D._tag('image')) and float(el.get('width') or 0) >= FW and float(el.get('x') or 0) <= 0
        if 바탕:
            continue
        면.remove(el); g.append(el)
    면.append(g)
    return 면


def _묶기(면들, bg):
    sheet = _판(LW, LH, bg)
    for k, 면 in enumerate(면들):
        _인쇄정리(면)
        _넣기(sheet, 면, 20 + k, k * 990, 0, 990, LH)
    for x in (990, 1980):
        D._추가(sheet, 'line', x1=x, y1=0, x2=x, y2=LH, stroke='#888', opacity='.25', **{'stroke-width': '2', 'stroke-dasharray': '10 14'})
    return sheet


def _치킨있음(b, 저녁):
    return bool(저녁) and any(m.get('치킨') for m in 공통.저녁후보(b, 저녁[1]))


def _치킨줄(L):
    """표지에 한 줄(12/03 검토: 치킨 연상을 앞면에서). 후보에 치킨이 있을 때만, 먹기를 강요하지 않는 말."""
    return L('저녁엔 대구 치킨도 골라 볼 수 있어요')


def _첫문장(text):
    """장소 설명의 첫 문장만(줄 중간에서 잘리지 않게)."""
    t = re.sub(r'\s+', ' ', str(text or '')).strip()
    m = re.match(r'(.+?[.!?。])(\s|$)', t)
    return m[1] if m else t


def _안내줄(L):
    return [L('점심은 후보 식당을 골라도, 다른 곳에서 먹어도 돼요.'), L('저녁은 치킨을 포함한 후보 중에서 고르거나, 다른 식당도 자유롭게.'),
            L('식사는 각자 결제예요.'), L('길찾기는 휴대폰 지도 앱으로 확인하세요.'), L('운영시간 · 휴무는 방문 전에 확인하세요.')]


def _코스줄들(c, 낮, 점심, 저녁, 밤, 숙박, 둘째):
    """(일차, 칸 말, 이름, 강조?) 목록. 코스 순서: 낮 앞 두 곳 → 점심 → 나머지 낮 → 저녁 → 밤 → 숙박 → 둘째 날."""
    L = c['L']
    줄 = [(1, L('낮'), D._d이름(c, s['장소']), False) for s, _ in 낮]
    if 점심:
        줄.insert(min(2, len(줄)), (1, L('점심'), 점심[1].get('식사권역') or L('자유'), True))
    if 저녁:
        줄.append((1, L('저녁'), L('후보 중 골라요'), True))
    if 밤:
        줄.append((1, L('밤'), D._d이름(c, 밤[0]['장소']), False))
    if 숙박:
        줄.append((1, L('숙박'), 숙박, False))
    줄 += [(2, L('낮'), D._d이름(c, s['장소']), False) for s, _ in 둘째]
    return 줄[:11]


def _크레딧(root, 목록, x, y, w, fill, size=20, code='ko'):
    # 12/03: 일본어판 리플릿에 사진 출처가 한글로 남던 문제 — SNS 카드처럼 고른 언어로 바꾼다.
    글 = D._d출처(' / '.join(dict.fromkeys(t for t in 목록 if t)), code)
    for k, line in enumerate(D._단어줄(글, w, size)[:8]):
        D._d글(root, x, y + k * size * 1.45, line, size, fill, '500', extra=';opacity:.65')


# ── A 에디토리얼: 크림 바탕 · 아주 큰 검은고딕 제목 + 노란 형광펜 · 흰 테두리 덩어리 사진 · 점선 길 · 노란 저녁 장 ──
def _리플릿_A(b, c, 칸, 크레딧):
    from app.단계4_홍보검토 import 테마_에디토리얼 as A
    L = c['L']
    낮, 점심, 저녁, 밤, 숙박, 둘째 = 칸
    def 판(bg='cream'):
        return _늘이기(A._판(c, bg), A.H)
    def 사진(place):
        h, cr = A._사진(place); 크레딧.append(cr); return h

    # 바깥 1: 남색 · 내 취향으로 완성하는 대구 + 알약 + 여행 전 확인
    o1 = 판('navy')
    A._제목(o1, c, 70, 250, [[(L('내 취향으로'), False)], [(L('완성하는 '), False), (L('대구'), True)]], 140, '#fff', A.YEL, False)
    A._반짝(o1, *A._자리(o1), fill='#fff')
    for k, t in enumerate([L('낮에는 걷기'), L('저녁에는 선택'), L('밤에는 산책')]):
        A._알약(o1, 70, 520 + k * 110, t, 40, A.YEL if k == 1 else '#fff', A.INK, 'start')
    D._d글(o1, 70, 1000, L('여행 전 확인해요'), 52, A.YEL, '900')
    y = 1100
    for t in _안내줄(L):
        D._추가(o1, 'circle', cx=86, cy=y - 13, r=11, fill=A.YEL)
        for q, line in enumerate(D._단어줄(t, 880, 38)[:2]):
            D._d글(o1, 120, y + q * 54, line, 38, '#fff', '700')
        y += 54 * min(2, len(D._단어줄(t, 880, 38))) + 44
    h밤, cr = A._저녁사진(); 크레딧.append(cr)   # 12/03 검토: 밤 장소 사진은 안쪽 밤 면에만(반복 줄임)
    if h밤:
        A._무늬(o1, 820, 2010, 230, 200, 3)
        A._사진창(o1, h밤, 760, 1980, 230, 190, 1)
    A._길(o1, 'M70 2050 C 200 1990, 300 2110, 450 2040', [(260, 2050)], '#fff', (450, 2040))

    # 바깥 2: 하루 코스(번호 동그라미 목록)
    o2 = 판()
    A._무늬(o2, 990, 220, 220, 180, 3)
    A._제목(o2, c, 66, 230, [[(L('하루 '), False), (L('코스'), True)]], 160)
    A._반짝(o2, *A._자리(o2))
    줄 = _코스줄들(c, 낮, 점심, 저녁, 밤, 숙박, 둘째)
    y, h, 지난 = 400, min(175, 1650 / max(1, len(줄))), None
    for i, (day, slot, name, 강조) in enumerate(줄):
        yy = y + i * h
        if day != 지난 and len({d for d, *_ in 줄}) > 1:
            D._d글(o2, 70, yy + h * .6, f'DAY {day}', 32, A.NAVY, '900'); 지난 = day
        D._추가(o2, 'circle', cx=240, cy=yy + h / 2, r=h * .3, fill=A.YEL if 강조 else A.NAVY)
        D._d글(o2, 240, yy + h / 2 + 12, str(i + 1), 34, A.INK if 강조 else '#fff', '900', 'middle')
        D._d글(o2, 310, yy + h / 2 + 14, slot, 34, '#6b6457', '700')
        D._d글(o2, 430, yy + h / 2 + 16, name, D._d맞춤(name, 48, 600, 30), A.INK, '900')
        if i < len(줄) - 1:
            D._추가(o2, 'line', x1=240, y1=yy + h * .8, x2=240, y2=yy + h * 1.2, stroke=A.NAVY, opacity='.5', **{'stroke-width': '3', 'stroke-dasharray': '2 8', 'stroke-linecap': 'round'})

    # 바깥 3(표지): 남색 · 낮엔 걷고, 밤엔 대구 · 큰 덩어리 사진 + 노란 원 속 밤 사진
    o3 = 판('navy')
    지역 = 공통.지역글(b, c)
    D._d글(o3, 70, 110, f"{L('대구')} {지역} · {L('당일') if c['당일'] else L('1박 2일')}", 36, '#fff', '800')
    D._추가(o3, 'line', x1=70, y1=140, x2=1010, y2=140, stroke='#fff', opacity='.5', **{'stroke-width': '2'})
    A._제목(o3, c, 70, 340, [[(L('낮엔 걷고,'), False)], [(L('밤엔 '), False), (L('대구'), True)]], 190, '#fff', A.YEL, False)
    A._반짝(o3, *A._자리(o3), fill=A.YEL)
    if 낮:
        A._사진창(o3, 사진(낮[0][0]['장소']), 470, 1150, 420, 380, 2)
    if h밤:
        D._추가(o3, 'circle', cx=790, cy=1640, r=250, fill=A.YEL)
        A._사진창(o3, h밤, 790, 1640, 215, 215, 4)
    A._길(o3, 'M80 1820 C 220 1740, 330 1900, 500 1800', [(300, 1820)], '#fff', (500, 1800))
    if _치킨있음(b, 저녁):
        A._알약(o3, 70, 1920, _치킨줄(L), 40, A.YEL, A.INK, 'start')
    D._d글(o3, 70, 2050, L('낮부터 밤까지, 하룻밤 머무는 대구'), 46, '#fff', '900')

    # 안쪽 1: 골목에서 시작(두 덩어리 겹침) + 이어서 걷기
    i1 = 판()
    A._제목(i1, c, 66, 230, [[(L('골목에서'), False)], [(L('시작'), True)]], 176)
    A._반짝(i1, *A._자리(i1))
    if len(낮) >= 2:
        A._무늬(i1, 860, 760, 230, 260, 4)
        A._사진창(i1, 사진(낮[0][0]['장소']), 330, 660, 280, 230, 2)
        A._사진창(i1, 사진(낮[1][0]['장소']), 700, 900, 300, 250, 5)
        A._길(i1, 'M60 1090 C 160 1040, 220 1130, 330 1080', [(200, 1084)])
        A._캡션(i1, c, 1230, [D._d이름(c, s['장소']) for s, _ in 낮[:2]])
    rest = 낮[2:4]
    if rest:
        A._제목(i1, c, 66, 1450, [[(L('이어서 '), False), (L('걷기'), True)]], 130)
        A._무늬(i1, 200, 1820, 200, 160, 6)
        for q, (s_, _) in enumerate(rest):
            A._사진창(i1, 사진(s_['장소']), 330 + q * 400 if len(rest) > 1 else 545, 1800 + q * 60, 240 if len(rest) > 1 else 400, 210, 2 + q)
        A._캡션(i1, c, 2180, [D._d이름(c, s_['장소']) for s_, _ in rest])

    # 안쪽 2: 점심은 자유롭게(같은 크기 두 칸) + 노란 장 '저녁은 내가 고른다'(동그란 사진 셋)
    i2 = 판()
    A._제목(i2, c, 66, 230, [[(L('점심은'), False)], [(L('자유롭게'), True)]], 176)
    A._반짝(i2, *A._자리(i2))
    권역 = (점심[1].get('식사권역') if 점심 else '') or ''
    if '서문시장' in 권역:
        A._무늬(i2, 880, 640, 200, 200, 5)
        A._사진창(i2, 사진('서문시장'), 560, 650, 400, 230, 3)
    for q, t in enumerate([L('후보 식당 고르기'), L('다른 곳도 좋아요')]):
        x = 70 + q * 480
        D._추가(i2, 'rect', x=x, y=940, width=460, height=96, rx=48, fill='#fff', stroke=A.INK, filter='url(#그림자)', **{'stroke-width': '3'})
        D._d글(i2, x + 230, 1002, t, D._d맞춤(t, 38, 400, 24), A.INK, '800', 'middle')
    if 권역:
        D._d글(i2, 70, 1110, 권역 + ' · ' + L('후보는 고르지 않아도 돼요'), 34, '#6b6457', '700')
    D._추가(i2, 'rect', x=0, y=1200, width=FW, height=FH - 1200, fill=A.YEL)
    후보 = sorted(공통.저녁후보(b, 저녁[1]) if 저녁 else [], key=lambda m: not m.get('치킨'))
    치킨 = any(m.get('치킨') for m in 후보)
    A._제목(i2, c, 66, 1400, [[(L('저녁은'), False)], [(L('내가 고른다'), False)]], 150, A.INK, '#fff')
    A._반짝(i2, *A._자리(i2))
    D._추가(i2, 'path', d='M70 1600 Q 400 1570 760 1592', fill='none', stroke='#fff', **{'stroke-width': '14', 'stroke-linecap': 'round'})
    h저녁, cr = A._저녁사진(); 크레딧.append(cr)
    칸들 = ([L('치킨')] if 치킨 else []) + [L('다른 대구 음식'), L('다른 곳도 좋아요')]
    for q, t in enumerate(칸들):
        cx = 540 + (q - (len(칸들) - 1) / 2) * 330
        A._사진창(i2, h저녁, cx, 1820, 140, 140, q + 1)
        A._알약(i2, cx, 1990, t, D._d맞춤(t, 32, 250, 22))
    A._길(i2, 'M80 2150 C 300 2100, 600 2190, 980 2130', [(400, 2150), (700, 2160)])
    D._d글(i2, 540, 2250, L('다른 식당도 자유롭게 골라요'), 36, A.INK, '800', 'middle')

    # 안쪽 3: 밤까지 걷는 여행 + 다음 날은 천천히
    i3 = 판()
    A._제목(i3, c, 66, 230, [[(L('밤까지'), False)], [(L('걷는 여행'), True)]], 176)
    A._반짝(i3, *A._자리(i3))
    if 밤:
        A._무늬(i3, 900, 620, 200, 220, 2)
        A._사진창(i3, 사진(밤[0]['장소']), 540, 720, 440, 300, 1)
        A._캡션(i3, c, 1110, [D._d이름(c, 밤[0]['장소'])], 56)
        _, 본 = D._원문(밤[0], c['language'])   # 12/03 검토: 하룻밤 머무를 이유를 크게
        for q, line in enumerate(D._단어줄(_첫문장(본), 940, 38)[:2]):
            D._d글(i3, 70, 1190 + q * 54, line, 38, A.INK, '800')
        if 숙박:
            D._d글(i3, 70, 1320, L('오늘 밤은 {곳}에서 하룻밤', 곳=숙박), 36, A.NAVY, '900')
    if 둘째:
        A._제목(i3, c, 66, 1500, [[(L('다음 날은 '), False), (L('천천히'), True)]], 110)
        A._무늬(i3, 880, 1820, 200, 220, 5)
        for q, (s_, _) in enumerate(둘째[:2]):
            A._사진창(i3, 사진(s_['장소']), 330 + q * 380, 1760 + q * 90, 250, 230, 3 + q)
        A._캡션(i3, c, 2190, [D._d이름(c, s_['장소']) for s_, _ in 둘째[:2]], 52)
    _크레딧(o2, 크레딧, 70, 2080, 940, A.INK, code=c['code'])   # 안쪽 면 사진까지 모은 뒤 출처를 적는다
    return [o1, o2, o3], [i1, i2, i3]


# ── B 여행계정형: 흐린 사진 바탕 · 파란 알약 | 큰 흰 제목 · 기울인 흰 테두리 사진 카드 · 번호 알약 · 코스 줄 ──
def _리플릿_B(b, c, 칸, 크레딧):
    from app.단계4_홍보검토 import 테마_여행계정 as B
    L = c['L']
    낮, 점심, 저녁, 밤, 숙박, 둘째 = 칸
    def 사진(place):
        h, cr = B._사진(place); 크레딧.append(cr); return h
    def 판(href, 흐림=True):
        root = _늘이기(B._판(c, href, 흐림), B.H)
        B._머리(root, c, b)
        return root
    첫 = 낮[0][0]['장소'] if 낮 else None
    밤곳 = 밤[0]['장소'] if 밤 else 첫

    # 바깥 1: 대구 | 여행 전 확인해요 + 번호 알약 줄
    o1 = 판(사진(낮[1][0]['장소']) if len(낮) > 1 else None)
    y = B._제목줄(o1, c, 230, L('대구'), L('여행 전 확인'), L('식사는 고르고, 길은 지도 앱으로'))
    for q, t in enumerate([L('낮에는 걷기'), L('저녁에는 선택'), L('밤에는 산책')]):
        B._번호알약(o1, 70, y + 60 + q * 100, q + 1, t, 38)
    y += 470
    for q, t in enumerate(_안내줄(L)):
        D._추가(o1, 'rect', x=60, y=y, width=960, height=200, rx=30, fill=B.NIGHT, **{'fill-opacity': '.55', 'stroke': '#fff', 'stroke-opacity': '.6', 'stroke-width': '2'})
        D._추가(o1, 'circle', cx=125, cy=y + 100, r=34, fill=B.BLUE)
        D._d글(o1, 125, y + 114, str(q + 1), 38, '#fff', '800', 'middle')
        for k2, line in enumerate(D._단어줄(t, 800, 38)[:2]):
            D._d글(o1, 190, y + 88 + k2 * 54 - (27 if len(D._단어줄(t, 800, 38)) == 1 else 0) + 12, line, 38, '#fff', '700')
        y += 230
    B._반짝(o1, 940, y + 20, 1)

    # 바깥 2: 코스 | 이렇게 돌아요(테두리 알약 줄)
    o2 = 판(사진(낮[-1][0]['장소']) if 낮 else None)   # 밤 장소 사진은 안쪽 밤 면에만
    y = B._제목줄(o2, c, 230, L('코스'), L('이렇게 돌아요'), L('하루 흐름을 한눈에'))
    줄 = _코스줄들(c, 낮, 점심, 저녁, 밤, 숙박, 둘째)
    h = min(150, 1650 / max(1, len(줄)))
    지난 = None
    for i, (day, slot, name, 강조) in enumerate(줄):
        yy = y + 60 + i * h
        if day != 지난 and len({d for d, *_ in 줄}) > 1:
            B._알약(o2, 60, yy + h * .5 - 28, f'DAY {day}', 26); 지난 = day
        D._추가(o2, 'rect', x=220, y=yy + h * .12, width=800, height=h * .76, rx=h * .38, fill=B.NIGHT, **{'fill-opacity': '.45', 'stroke': '#fff', 'stroke-width': '3'})
        D._추가(o2, 'circle', cx=220 + h * .45, cy=yy + h / 2, r=h * .26, fill=B.BLUE2 if 강조 else B.BLUE)
        D._d글(o2, 220 + h * .45, yy + h / 2 + 12, str(i + 1), 34, '#fff', '800', 'middle')
        D._d글(o2, 220 + h * .95, yy + h / 2 + 12, slot, 30, B.BLUE2, '800')
        D._d글(o2, 220 + h * .95 + 100, yy + h / 2 + 14, name, D._d맞춤(name, 42, 560, 26), '#fff', '800')

    # 바깥 3(표지): 또렷한 사진 가득 · 알약 · 큰 두 줄 제목 · 코스 줄
    o3 = 판(사진(첫) if 첫 else None, False)
    지역 = 공통.지역글(b, c)
    기간 = L('당일') if c['당일'] else L('1박 2일')
    꼬리 = f"{L('대구')} {지역} {기간}" if 지역 else f"{L('대구')} {기간}"
    B._알약(o3, 80, 1300, 꼬리, 40)
    B._반짝(o3, 80 + D._폭(꼬리, 40) + 76, 1280, 1.1)
    for q, line in enumerate([f"{L('대구')} {기간},", L('이렇게 걸어 봐')]):
        B._큰글(o3, c, 74, 1520 + q * 170, line, D._d맞춤(line, 160, 930, 60) if not B._한글제목(c) else min(160, int(160 * 930 / max(1, B._큰폭(c, line, 160)))))
    for q, line in enumerate([L('낮 골목부터 저녁 선택, 밤 산책까지'), L('대구 도심을 한 바퀴로')]):
        D._d글(o3, 80, 1800 + q * 60, line, 42, '#fff', '700').set('filter', 'url(#글그림자)')
    B._밑줄(o3, 300, 220, 1880)
    if _치킨있음(b, 저녁):
        B._알약(o3, 80, 1930, _치킨줄(L), 38, '#fff', B.INK)
    이름들 = [D._d이름(c, s['장소']) for s, _ in 낮[:3]] + ([L('저녁 선택')] if 저녁 else []) + ([D._d이름(c, 밤[0]['장소'])] if 밤 else [])
    B._코스줄(o3, c, 2100, 이름들[:3], L('추천 코스'))

    # 안쪽 1: 낮 | A → B · 기울인 사진 카드 셋
    i1 = 판(사진(첫) if 첫 else None)
    제 = ' → '.join(D._d이름(c, s['장소']) for s, _ in 낮[:2])
    B._제목줄(i1, c, 230, L('낮'), 제 or L('낮'), L('걸어서 잇는 골목'))
    for q, (s_, _) in enumerate(낮[:3]):
        head, body = D._원문(s_, c['language'])
        B._사진카드(i1, 사진(s_['장소']), 70, 460 + q * 600, 940, 540, [-3, 2.5, -2][q], q + 1, D._d이름(c, s_['장소']), head or body)

    # 안쪽 2: 점심 | 점심은 자유롭게 + 저녁 | 치킨도 고를 수 있는 저녁(세로 타일 셋)
    h저녁, cr = B._저녁사진(); 크레딧.append(cr)
    i2 = 판(h저녁)
    y = B._제목줄(i2, c, 230, L('점심'), L('점심은 자유롭게'), L('후보를 골라도, 다른 곳에서 먹어도 돼요'))
    for q, t in enumerate([L('후보 식당 고르기'), L('다른 곳도 좋아요')]):
        x = 60 + q * 490
        D._추가(i2, 'rect', x=x, y=y + 50, width=470, height=110, rx=55, fill=B.NIGHT, **{'fill-opacity': '.45', 'stroke': '#fff', 'stroke-width': '3'})
        D._추가(i2, 'circle', cx=x + 58, cy=y + 105, r=28, fill=B.BLUE)
        D._d글(i2, x + 58, y + 117, str(q + 1), 32, '#fff', '800', 'middle')
        D._d글(i2, x + 105, y + 118, t, D._d맞춤(t, 36, 340, 24), '#fff', '800')
    후보 = 공통.저녁후보(b, 저녁[1]) if 저녁 else []
    치킨 = any(m.get('치킨') for m in 후보)
    y = B._제목줄(i2, c, 820, L('저녁'), L('치킨도 고를 수 있는 저녁') if 치킨 else L('오늘 뭐 먹지?'), L('먹고 싶은 곳으로 자유롭게'))
    칸들 = ([L('치킨')] if 치킨 else []) + [L('다른 대구 음식'), L('다른 곳도 좋아요')]
    n, gap, top, th = len(칸들), 22, y + 60, 900
    tw = (FW - 100 - gap * (n - 1)) / n
    for q, t in enumerate(칸들):
        x = 50 + q * (tw + gap)
        clip = D._추가(i2.find(D._tag('defs')), 'clipPath', id=f'리칸{q}')
        D._추가(clip, 'rect', x=x, y=top, width=tw, height=th, rx=26)
        if h저녁:
            D._추가(i2, 'image', href=h저녁, x=50, y=top - 80, width=FW - 100, height=th + 160, preserveAspectRatio='xMidYMid slice', **{'clip-path': f'url(#리칸{q})'})
        D._추가(i2, 'rect', x=x, y=top, width=tw, height=th, rx=26, fill='none', stroke='#fff', **{'stroke-width': '4'})
        B._알약(i2, x + tw / 2, top + th - 100, t, B._맞춤(t, 32, tw - 60, 22), '#fff', B.INK, 'middle')
    D._d글(i2, 540, top + th + 110, L('다른 식당도 자유롭게 골라요'), 38, '#fff', '800', 'middle')

    # 안쪽 3: 밤 | 이름(또렷한 밤 사진) + 다음 날 카드 둘
    i3 = 판(사진(밤곳) if 밤곳 else None, False)
    if 밤:
        head, body = D._원문(밤[0], c['language'])
        B._제목줄(i3, c, 230, L('밤'), D._d이름(c, 밤[0]['장소']), head or L('밤 산책으로 하루를 마무리'))
        _, 본 = D._원문(밤[0], c['language'])   # 12/03 검토: 하룻밤 머무를 이유를 크게
        for q, line in enumerate(D._단어줄(_첫문장(본), 900, 42)[:2]):
            D._d글(i3, 540, 940 + q * 60, line, 42, '#fff', '800', 'middle').set('filter', 'url(#글그림자)')
        if 숙박:
            B._알약(i3, 540, 1120, L('오늘 밤은 {곳}에서 하룻밤', 곳=숙박), 34, '#fff', B.INK, 'middle')
    if 둘째:
        D._추가(i3, 'rect', x=0, y=1260, width=FW, height=FH - 1260, fill=B.NIGHT, opacity='.82')
        B._제목줄(i3, c, 1400, L('다음 날'), ' → '.join(D._d이름(c, s_['장소']) for s_, _ in 둘째[:2]), L('천천히 한 곳 더'), 64)
        for q, (s_, _) in enumerate(둘째[:2]):
            B._사진카드(i3, 사진(s_['장소']), 70 + q * 480, 1600, 460, 560, [-3, 3][q], q + 1, D._d이름(c, s_['장소']))
    _크레딧(o2, 크레딧, 60, 2170, 960, '#fff', code=c['code'])
    return [o1, o2, o3], [i1, i2, i3]


# ── 탑승권: 남색 표 · 크림 표 끝(절취 점선 + 붉은 정차 머리) · 노란 노선 물결과 정류장 점 · 노선표 ──
def _리플릿_T(b, c, 칸, 크레딧):
    from app.단계4_홍보검토 import 테마_탑승권 as T
    L = c['L']
    낮, 점심, 저녁, 밤, 숙박, 둘째 = 칸
    def 판(bg=T.INK):
        return _늘이기(T._판(bg), T.H)
    def 물결(root, y, 이름, 밝음=False, x0=0, x1=FW):
        d = f'M{x0} {y}' + ''.join(f' Q {x - 67.5} {y + (26 if (k % 2) else -26)} {x} {y}' for k, x in enumerate(range(x0 + 135, x1 + 1, 135)))
        D._추가(root, 'path', d=d, fill='none', stroke=T.INK if 밝음 else T.LAMP, **{'stroke-width': '7', 'stroke-linecap': 'round'})
        cx = (x0 + x1) / 2
        D._추가(root, 'circle', cx=cx, cy=y, r=22, fill='#fff' if 밝음 else T.PAPER, stroke=T.INK if 밝음 else T.LAMP, **{'stroke-width': '7'})
        T._글(root, cx, y + 62, 이름, 28, T.INK if 밝음 else T.LAMP, '800', 'middle')
    def 표끝(root, place, x, y, w, ph, sh, 머리, body=True):
        href, cr = D._v3장소사진(place); 크레딧.append(cr)
        T._사진(root, href, x, y, w, ph)
        D._추가(root, 'rect', x=x, y=y + ph, width=w, height=sh, fill=T.PAPER)
        for xx in range(int(x), int(x + w), 28):
            D._추가(root, 'rect', x=xx, y=y + ph - 2, width=14, height=4, fill=T.INK, opacity='.5')
        T._글(root, x + 40, y + ph + 64, 머리, 30, T.BRICK, '800')
        name = D._d이름(c, place)
        T._큰글(root, x + 40, y + ph + 160, name, T._맞춤(name, 96 if w > 700 else 64, w - 80, 36), T.INK)
        if body and sh > 260:
            head, bd = D._원문({'장소': place, **next((s for s, _ in 낮 + 둘째 + ([밤] if 밤 else []) if s['장소'] == place), {})}, c['language'])
            T._여러줄(root, x + 40, y + ph + 225, bd or head, 30, w - 90, T.INK, 2)
        물결(root, y + ph + sh - 40, '', True, int(x), int(x + w))
    def 머리띠(root, text, y=70):
        w = D._폭(text, 40) + 90
        D._추가(root, 'rect', x=60, y=y, width=w, height=78, rx=39, fill=T.LAMP)
        T._글(root, 60 + w / 2, y + 53, text, 40, T.INK, '800', 'middle')
    def 절취(root):
        for yy in range(20, FH, 40):
            D._추가(root, 'circle', cx=FW, cy=yy, r=10, fill='#2a2f3a', opacity='.9')

    # 바깥 1: 탑승 안내(번호 줄)
    o1 = 판()
    T._머리(o1, L('탑승 안내'), T.LAMP)
    T._큰글(o1, 64, 280, L('타기 전에'), 130)
    T._큰글(o1, 64, 420, L('확인해요'), 130, T.LAMP)
    y = 560
    for q, t in enumerate(_안내줄(L)):
        D._추가(o1, 'rect', x=64, y=y, width=FW - 150, height=230, rx=12, fill=T.PAPER)
        D._추가(o1, 'rect', x=64, y=y, width=150, height=230, rx=12, fill=T.BRICK if q < 2 else T.TEAL)
        T._큰글(o1, 139, y + 140, str(q + 1), 70, '#fff', 'middle')
        T._여러줄(o1, 240, y + 100, t, 38, FW - 340, T.INK, 2, '800', 1.35)
        y += 260
    물결(o1, 2150, L('출발 전 확인'))
    절취(o1)

    # 바깥 2: 오늘의 노선 · 어디서 내릴까(노선표)
    o2 = 판()
    T._머리(o2, L('오늘의 노선'), T.LAMP)
    T._큰글(o2, 64, 280, L('어디서'), 130)
    T._큰글(o2, 64, 420, L('내릴까'), 130, T.LAMP)
    줄 = _코스줄들(c, 낮, 점심, 저녁, 밤, 숙박, 둘째)
    표시 = {L('점심'): L('자유'), L('저녁'): L('골라요'), L('밤'): L('산책'), L('숙박'): L('하룻밤')}
    y, h = 540, min(140, 1450 / max(1, len(줄)))
    for i, (day, slot, name, 강조) in enumerate(줄):
        yy = y + i * h
        D._추가(o2, 'rect', x=64, y=yy, width=FW - 150, height=h - 14, rx=8, fill='#1d2b4a')
        D._추가(o2, 'rect', x=64, y=yy, width=170, height=h - 14, rx=8, fill='#26375c')
        T._글(o2, 149, yy + h / 2 + 4, (L('다음 날') if day > 1 else slot), 30, '#fff', '800', 'middle')
        T._글(o2, 264, yy + h / 2 + 6, name, D._d맞춤(name, 40, 520, 26), '#fff', '800')
        T._글(o2, FW - 110, yy + h / 2 + 4, 표시.get(slot, L('도착') if i == len(줄) - 1 else L('정차')), 30, T.LAMP if 강조 else '#9aa6bf', '800', 'end')
    물결(o2, 2150, L('노선 안내'))
    절취(o2)

    # 바깥 3(표지): 노란 바탕 위 한 장의 탑승권
    o3 = 판(T.LAMP)
    T._글(o3, 540, 120, L('대구 하룻밤 여행표') if not c['당일'] else L('대구 하루 여행표'), 44, T.INK, '900', 'middle')
    D._추가(o3, 'rect', x=60, y=180, width=960, height=1780, rx=26, fill=T.INK)
    href, cr = D._v3장소사진('스파크') if D._v3장소사진('스파크')[0] else D._v3장소사진('동성로')   # 표지 = 도심 밤 풍경, 밤 장소 사진은 안쪽에만
    if href:
        크레딧.append(cr)
        clip = D._추가(D._추가(o3, 'defs'), 'clipPath', id='표사진')
        D._추가(clip, 'rect', x=60, y=180, width=960, height=1150, rx=26)
        D._추가(o3, 'image', href=href, x=60, y=180, width=960, height=1150, preserveAspectRatio='xMidYMid slice', **{'clip-path': 'url(#표사진)'})
        T._그라데이션(o3, '표덮개', [('0', T.INK, '0'), ('1', T.INK, '.95')], 60, 800, 960, 530)
    T._큰글(o3, 110, 1150, L('대구'), 210)
    T._큰글(o3, 110, 1360, L('하룻밤') if not c['당일'] else L('하루'), 210)
    흐름 = _흐름(c, [s for s, _ in 낮 + ([밤] if 밤 else [])], [r for _, r in 낮 + ([밤] if 밤 else [])])
    시작끝 = f"{흐름[0]} → {흐름[-1]}" if 흐름 else ''
    T._글(o3, 110, 1460, f"{시작끝} · {L('1박 2일 여행표') if not c['당일'] else L('당일 여행표')}", 38, '#fff', '800')
    물결(o3, 1620, L('출발'), False, 60, 1020)
    for q, (머, 값) in enumerate([(L('출발'), 흐름[0] if 흐름 else ''), (L('도착'), D._d이름(c, 밤[0]['장소']) if 밤 else '')]):
        x = 110 + q * 330
        T._글(o3, x, 1780, 머, 34, T.LAMP, '800')
        T._글(o3, x, 1850, 값, D._d맞춤(값, 48, 560 if q else 300, 34), '#fff', '800')
    if _치킨있음(b, 저녁):
        T._글(o3, 110, 1930, L('저녁 경유') + ' · ' + _치킨줄(L), 38, T.LAMP, '800')
    T._글(o3, 540, 2200, 공통.지역글(b, c), 34, T.INK, '800', 'middle')

    # 안쪽 1: 낮부터(표 끝 셋)
    i1 = 판()
    머리띠(i1, L('낮부터'))
    보일 = 낮[:3]
    hh = (FH - 200) / max(1, len(보일))
    for q, (s_, _) in enumerate(보일):
        표끝(i1, s_['장소'], 60, 190 + q * hh, 960, hh * .44, hh * .56 - 30, L('낮, {n}번째 정차', n=q + 1))
    절취(i1)

    # 안쪽 2: 점심(노란 표: 내리고 싶은 곳에서) + 저녁 경유(골라 타요)
    i2 = 판()
    머리띠(i2, L('점심 · 저녁'))
    D._추가(i2, 'rect', x=60, y=190, width=960, height=900, fill=T.LAMP)
    권역 = (점심[1].get('식사권역') if 점심 else '') or ''
    if '서문시장' in 권역:
        href, cr = D._v3장소사진('서문시장'); 크레딧.append(cr)
        T._사진(i2, href, 60, 190, 960, 480)
    T._글(i2, 110, 740, L('점심'), 32, T.INK, '800')
    T._큰글(i2, 110, 850, L('내리고 싶은 곳에서'), 92, T.INK)
    T._여러줄(i2, 110, 930, (권역 + ' · ' if 권역 else '') + L('후보 식당을 골라도, 다른 곳에서 먹어도 돼요.'), 34, 860, T.INK, 2)
    후보 = 공통.저녁후보(b, 저녁[1]) if 저녁 else []
    치킨 = any(m.get('치킨') for m in 후보)
    T._글(i2, 64, 1200, L('저녁 경유'), 32, T.LAMP, '800')
    T._큰글(i2, 64, 1320, L('저녁은'), 110)
    T._큰글(i2, 64, 1440, L('골라 타요'), 110, T.LAMP)
    cx, cy = 860, 1300
    D._추가(i2, 'circle', cx=cx, cy=cy, r=120, fill='none', stroke=T.LAMP, **{'stroke-width': '6'})
    D._추가(i2, 'circle', cx=cx, cy=cy, r=98, fill='none', stroke=T.LAMP, **{'stroke-width': '2', 'stroke-dasharray': '6 8'})
    T._글(i2, cx, cy - 34, L('저녁 경유'), 26, T.LAMP, '800', 'middle')
    T._큰글(i2, cx, cy + 30, L('치킨') if 치킨 else L('대구'), 64, T.LAMP, 'middle')
    줄 = [L('치킨도, 다른 대구 음식도 후보에 있어요.') if 치킨 else L('대구 음식 후보 중에서 골라요.'), L('다른 곳에서 먹어도 돼요.'), L('후보는 여행 안내 화면에서 미리 골라요.')]
    y = 1530
    for q, t in enumerate(줄):
        D._추가(i2, 'rect', x=64, y=y, width=FW - 150, height=150, rx=12, fill=T.PAPER)
        D._추가(i2, 'rect', x=64, y=y, width=150, height=150, rx=12, fill=T.BRICK if q == 0 else T.TEAL)
        T._큰글(i2, 139, y + 96, str(q + 1), 64, '#fff', 'middle')
        T._여러줄(i2, 240, y + 88, t, 36, FW - 330, T.INK, 1, '800')
        y += 175
    절취(i2)

    # 안쪽 3: 밤 도착 + 숙박 + 다음 날 정차 둘
    i3 = 판()
    머리띠(i3, L('밤, 그리고 다음 날'))
    if 밤:
        표끝(i3, 밤[0]['장소'], 60, 190, 960, 640, 400, L('밤 도착'))
    y = 1290
    if 숙박:
        T._글(i3, 64, y, L('오늘 밤은 {곳}에서 하룻밤', 곳=숙박) + ' → ' + L('다음 날도 이어져요'), 34, T.LAMP, '800')
        y += 60
    for q, (s_, _) in enumerate(둘째[:2]):
        표끝(i3, s_['장소'], 60 + q * 490, y, 470, 520, 340, L('다음 날, {n}번째 정차', n=q + 1), False)
    _크레딧(o1, 크레딧, 64, 1980, 950, '#c9cfdd', 20, code=c['code'])   # 안쪽 면 사진까지 모은 뒤 출처를 적는다
    return [o1, o2, o3], [i1, i2, i3]


# ── 4톤(A · B · C · A+B): 면 바탕 = 그 톤의 SNS 판, 면 안 = 그 톤의 SNS 카드(일기 · 액자 · 안내판 · 시간줄) ──
_톤하늘 = {'A': ('A종이',) * 3, 'B': ('밤',) * 3, 'C': ('C초록',) * 3, 'A+B': ('P낮', 'P노을', 'P밤')}   # A+B = 3단이 낮 · 저녁 · 밤


def _톤면(tone, c, k):
    """리플릿 한 면 바탕: 톤 하늘 + 톤 장식(일기 테두리 · 발자국 / 밤 별 / 초록 틀 노란 면 · 언덕 / 시간줄 점)."""
    sky = _톤하늘[tone][k]
    root = _늘이기(D._h판(c, sky), D._V3['H'])
    for k2 in ('data-font', 'data-yellow', 'data-light'):
        root.attrib.pop(k2, None)
    if tone == 'A':
        D._추가(root, 'rect', x=34, y=60, width=FW - 68, height=FH - 120, rx=34, fill='none', stroke='#3b3a3a', stroke_width=4)
        D._추가(root, 'path', d=f'M90 {FH - 100} q120 -30 240 0 t240 0 t240 0', fill='none', stroke='#3b3a3a', stroke_width=4,
                stroke_dasharray='16 14', stroke_linecap='round', opacity='.6')
    elif tone == 'B':
        for x, y, r in D._D별:
            D._d별(root, x, y + 1000, r * 1.3, '#FED665', '.85')
    elif tone == 'C':
        D._추가(root, 'rect', x=22, y=60, width=FW - 44, height=FH - 82, rx=40, fill='#ffe14d')
        for ex, ey, rx, ry in [(150, FH - 40, 320, 100), (620, FH - 20, 440, 110), (1000, FH - 50, 260, 90)]:
            D._추가(root, 'ellipse', cx=ex, cy=ey, rx=rx, ry=ry, fill='#5aa83c')
    else:
        ink = '#26305a' if k < 2 else '#fff'
        D._추가(root, 'line', x1=120, y1=FH - 90, x2=960, y2=FH - 90, stroke=ink, stroke_width=5, stroke_dasharray='1 13', opacity='.55', stroke_linecap='round')
        for q in range(3):
            D._추가(root, 'circle', cx=120 + q * 420, cy=FH - 90, r=19 if q == k else 13, fill=('#d9406e', '#ffc39a', '#FED665')[q] if q == k else '#fff', stroke=ink, stroke_width=4)
    return root


def _리플릿_톤(tone, b, c, 칸, cards):
    """바깥 = [여행 전 확인 | 하루 코스 | 표지 카드], 안쪽 = 장소 카드(+ 소개 · 마지막 카드)를 면마다.
    카드 = 그 톤 SNS 카드 그대로라 SNS · 리플릿 · 포스터가 같은 틀(톤별 한 벌, 지침 7_시안_캐릭터 1-4)."""
    L = c['L']
    _, 띠, 띠글, 강조, _ = 색[tone]
    밝음 = tone in ('A', 'C')
    ink = '#3b3a3a' if tone == 'A' else D._V3['NAVY'] if tone == 'C' else '#26305a' if tone == 'A+B' else '#fff'
    면 = [_톤면(tone, c, k) for k in range(3)]

    def 띠글씨(root, y, text):
        w = D._폭(text, 46) + 100
        D._추가(root, 'rect', x=FW / 2 - w / 2, y=y, width=w, height=86, rx=43, fill=띠)
        D._d글(root, FW / 2, y + 60, text, 46, 띠글, '900', 'middle')

    # 바깥 1: 여행 전 확인(톤 A+B는 낮 면이라 남색 글씨)
    o1 = 면[0]
    띠글씨(o1, 200, L('여행 전 확인해요'))
    y = 420
    for t in _안내줄(L):
        D._추가(o1, 'circle', cx=110, cy=y - 13, r=12, fill=강조)
        for q, line in enumerate(D._단어줄(t, 820, 40)[:2]):
            D._d글(o1, 145, y + q * 58, line, 40, ink, '700')
        y += 58 * min(2, len(D._단어줄(t, 820, 40))) + 70
    # 바깥 2: 하루 코스(톤 표시: A 발자국 점선 · B 작은 액자 · C 번호 칩 표 · A+B 시간줄 점)
    o2 = 면[1]
    ink2 = '#26305a' if tone == 'A+B' else ink
    띠글씨(o2, 200, L('하루 코스'))
    줄 = _코스줄들(c, *칸)
    y, h = 420, min(150, 1500 / max(1, len(줄)))
    for i, (day, slot, name, 표) in enumerate(줄):
        yy = y + i * h
        if tone == 'B':
            D._추가(o2, 'rect', x=80, y=yy, width=FW - 160, height=h - 20, rx=14, fill=D._V3['CREAM'], stroke='#FED665', stroke_width=6)
            nc = D._V3['NAVY']
        elif tone == 'C':
            D._추가(o2, 'rect', x=80, y=yy, width=FW - 160, height=h - 20, rx=18, fill='#fffdf2', stroke='#5aa83c', stroke_width=4)
            D._추가(o2, 'rect', x=80, y=yy, width=150, height=h - 20, rx=18, fill='#5aa83c')
            nc = D._V3['NAVY']
        else:
            nc = ink2
            if i < len(줄) - 1:
                D._추가(o2, 'line', x1=150, y1=yy + h * .5, x2=150, y2=yy + h * 1.5, stroke=ink2, stroke_width=4, opacity='.6',
                        stroke_dasharray='14 12' if tone == 'A' else '1 13', stroke_linecap='round')
            D._추가(o2, 'circle', cx=150, cy=yy + h * .5 - 10, r=22, fill=강조 if 표 else '#fff', stroke=ink2, stroke_width=4)
        칸글 = L('다음 날') if day > 1 else slot
        if tone == 'C':
            D._d글(o2, 155, yy + h * .5 + 2, 칸글, 30, '#fff', '800', 'middle')
        else:
            D._d글(o2, 200, yy + h * .5 + 2, 칸글, 30, nc, '700')
        D._d글(o2, 260 if tone == 'C' else 300, yy + h * .5 + 4, name, D._d맞춤(name, 44, 640, 26), nc, '900')
    # 바깥 3(표지): 그 톤의 SNS 표지 카드
    o3 = 면[2]
    _넣기(o3, cards[0], 900, 0, (FH - 1350) / 2 - 40, 1080, 1350)
    if _치킨있음(b, 칸[2]):
        띠글씨(o3, FH - 300, _치킨줄(L))
    # 안쪽: 장소 카드(없으면 소개 · 마지막 카드로 채움). 면마다 카드 1장, 장소가 많으면 2장씩.
    장소 = cards[2:-1]
    # shortcut: 장소 카드는 6장까지만(3면 × 2장), 더 긴 코스의 나머지 장소는 SNS · 포스터 · 바깥 코스 줄에서 봄
    속 = 장소[:6] if len(장소) >= 3 else ([cards[1]] + 장소 + [cards[-1]])[:3]
    안 = [_톤면(tone, c, k) for k in range(3)]
    per = 1 if len(속) <= 3 else 2
    for k, card in enumerate(속[:3 * per]):
        root = 안[k // per]
        if per == 1:
            _넣기(root, card, 910 + k, 0, (FH - 1350) / 2, 1080, 1350)
        else:
            _넣기(root, card, 910 + k, 90, 40 + (k % per) * 1110, 900, 1125)
    return 면, 안


def 리플릿(tone, b, language, scenes, rows):
    """A4 가로 3단 접이 리플릿(바깥 · 안쪽 두 면). 테마마다 자기 SNS 카드의 장식 함수로 면을 따로 그린다(12/03 사용자:
    '리플릿에서 테마가 사라졌다, 틀이 다 똑같다' → 카드 붙이기도, 공통 틀도 아닌 테마별 틀).
    바깥 = [여행 전 확인 | 하루 코스 | 표지], 안쪽 = [낮 | 점심 · 저녁 | 밤 · 다음 날]."""
    c = D._d조건(b, language)
    c['language'] = language
    칸 = _칸들(c, scenes, rows)
    크레딧 = []
    if tone in 톤4:
        바깥, 안쪽 = _리플릿_톤(tone, b, c, 칸, 카드(tone, b, language, scenes, rows))
    else:
        그리기 = {'에디토리얼': _리플릿_A, '여행계정': _리플릿_B}.get(tone, _리플릿_T)
        바깥, 안쪽 = 그리기(b, c, 칸, 크레딧)
    bg = 색[tone][0]
    return [_묶기(바깥, bg), _묶기(안쪽, bg)]
