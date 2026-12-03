"""SNS 카드뉴스 'B 여행계정형' 틀(12/03 사용자 선택 배포용 시안 B). 기준 그림 = 홍보물/선택시안_배포용/B_여행계정형_카드뉴스.

닮게 할 점: 화면 가득한 실제 사진(표지·밤은 또렷하게, 나머지는 흐리고 어둡게 깔기) · 맨 위 '대구 ○○ 여행'과 쪽수 ·
파란 알약 꼬리표 + 세로 막대 + 큰 흰 제목 · 흰 부제와 파란 붓 밑줄 · 작은 흰 반짝 곡선 ·
기울인 흰 테두리 사진 카드(번호 원 알약 + 짧은 설명) · 저녁은 세로 긴 사진 타일 3개 + 흰 알약 이름 ·
맨 아래 흰 테두리 알약 줄에 파란 번호 원으로 코스 잇기.
사용자 디자인 기준(md파일/ㅎ오보 디자인.md): 저녁 제목 '치킨도 고를 수 있는 저녁'(필수처럼 보이지 않게), 점심은 선택권을 분명히,
일러스트·스티커(캐릭터) 넣지 않음, 장소 장은 사진 한두 장 + 이름 + 왜 가는지 한두 줄. 제목 글꼴 = 검은고딕.
시안의 음식 사진(AI)은 쓰지 않는다: 실제 메뉴를 단정하지 않게 저녁 타일은 동성로 밤 사진을 칸마다 다르게 잘라 쓴다.
배경이 사진이라 단색 바탕이 아님(팀장 규칙). 내용 규칙은 테마_공통 · 디자인.py SNS와 같음(식당 이름·QR·주소 없음).
"""
import math
import sys
import xml.etree.ElementTree as ET

from app.단계4_홍보검토 import 디자인 as D
from app.단계4_홍보검토 import 테마_공통 as 공통

W, H = 1080, 1350
BLUE, BLUE2, INK, NIGHT = '#2f6fe8', '#5b93ff', '#121826', '#0d1424'


def _한글제목(c):
    return c['code'] == 'ko' and bool(공통.흑체())


def _큰글(root, c, x, y, text, size, fill='#fff', anchor='start'):
    """제목 글씨(한국어 = 검은고딕)."""
    if _한글제목(c):
        t = D._추가(root, 'text', x=f'{x:.0f}', y=f'{y:.0f}', fill=fill,
                    style=f"font-family:'Black Han Sans','Malgun Gothic',sans-serif;font-size:{size}px;font-weight:400;letter-spacing:{-size * .01:.1f}px")
        if anchor != 'start':
            t.set('text-anchor', anchor)
        t.text = str(text)
    else:
        t = D._d글(root, x, y, text, size, fill, '800', anchor, ';letter-spacing:-2px')
    t.set('filter', 'url(#글그림자)')
    return t


def _큰폭(c, text, size):
    return 공통.흑체폭(text, size) if _한글제목(c) else D._폭(text, size)


def _판(c, href=None, 흐림=True):
    """사진을 화면 가득 깔고(흐림이면 흐리게) 위·아래를 어둡게 덮는다. 사진이 없으면 밤색 그라데이션."""
    root = ET.Element(D._tag('svg'), {'width': str(W), 'height': str(H), 'viewBox': f'0 0 {W} {H}'})
    defs = D._추가(root, 'defs')
    if _한글제목(c):
        공통.흑체넣기(defs, D._추가)
    g = D._추가(defs, 'linearGradient', id='바탕', x1='0', y1='0', x2='0', y2='1')
    for off, col in (('0', '#1b2a4a'), ('1', NIGHT)):
        D._추가(g, 'stop', offset=off, **{'stop-color': col})
    D._추가(root, 'rect', x=0, y=0, width=W, height=H, fill='url(#바탕)')
    if href:
        if 흐림:
            f = D._추가(defs, 'filter', id='흐림', x='-5%', y='-5%', width='110%', height='110%')
            D._추가(f, 'feGaussianBlur', stdDeviation='14')
        D._추가(root, 'image', href=href, x=-40, y=-40, width=W + 80, height=H + 80,
                preserveAspectRatio='xMidYMid slice', **({'filter': 'url(#흐림)'} if 흐림 else {}))
    덮개 = D._추가(defs, 'linearGradient', id='덮개', x1='0', y1='0', x2='0', y2='1')
    진함 = ('.78', '.35', '.45', '.86') if 흐림 else ('.72', '.12', '.18', '.82')
    for off, op in zip(('0', '.32', '.62', '1'), 진함):
        D._추가(덮개, 'stop', offset=off, **{'stop-color': NIGHT, 'stop-opacity': op})
    D._추가(root, 'rect', x=0, y=0, width=W, height=H, fill='url(#덮개)')
    sh = D._추가(defs, 'filter', id='그림자', x='-10%', y='-10%', width='120%', height='130%')
    D._추가(sh, 'feDropShadow', dx='0', dy='12', stdDeviation='14', **{'flood-color': '#000', 'flood-opacity': '.45'})
    gs = D._추가(defs, 'filter', id='글그림자', x='-5%', y='-20%', width='110%', height='160%')
    D._추가(gs, 'feDropShadow', dx='0', dy='3', stdDeviation='5', **{'flood-color': '#000', 'flood-opacity': '.55'})
    return root


def _머리(root, c, b):
    L = c['L']
    지역 = 공통.지역글(b, c)
    D._d글(root, 60, 78, f"{L('대구')} {지역} {L('여행')}" if 지역 else f"{L('대구')} {L('여행')}", 30, '#fff', '800')


def _반짝(root, x, y, s=1, fill='#fff'):
    """시안의 작은 흰 곡선 세 줄(손으로 그은 강조 표시)."""
    for k in range(3):
        xx = x + k * 22 * s
        D._추가(root, 'path', d=f'M{xx} {y + 30 * s} q{6 * s} {-16 * s} {2 * s} {-30 * s}', fill='none', stroke=fill,
                **{'stroke-width': str(5 * s), 'stroke-linecap': 'round'})


def _밑줄(root, x, w, y):
    D._추가(root, 'path', d=f'M{x} {y + 6} Q{x + w * .5} {y - 10} {x + w} {y - 4}', fill='none', stroke=BLUE2,
            **{'stroke-width': '7', 'stroke-linecap': 'round'})


def _맞춤(text, size, width, least=40):
    while size > least and D._폭(text, size) > width:
        size -= 4
    return size


def _알약(root, x, y, text, size=34, fill=BLUE, ink='#fff', anchor='start', 테두리=None):
    w = D._폭(text, size) + size * 1.4
    x0 = x - w / 2 if anchor == 'middle' else x
    D._추가(root, 'rect', x=x0, y=y, width=w, height=size * 1.75, rx=size * .875, fill=fill,
            **({'stroke': 테두리, 'stroke-width': '3'} if 테두리 else {}))
    D._d글(root, x0 + w / 2, y + size * 1.22, text, size, ink, '800', 'middle')
    return w


def _제목줄(root, c, y, 꼬리, 제목, 부제='', size=76):
    """파란 알약 꼬리표 | 큰 흰 제목 (+ 흰 부제와 파란 밑줄). 표지가 아닌 장의 머리."""
    x = 60
    pw = _알약(root, x, y - size * .78, 꼬리, int(size * .5)) if 꼬리 else 0
    tx = x + pw + (28 if 꼬리 else 0)
    if 꼬리:
        D._추가(root, 'line', x1=tx - 2, y1=y - size * .62, x2=tx - 2, y2=y + size * .02, stroke='#fff', **{'stroke-width': '4'})
        tx += 22
    s = size
    while s > 40 and _큰폭(c, 제목, s) > W - 60 - tx:
        s -= 4
    _큰글(root, c, tx, y, 제목, s)
    끝 = tx + _큰폭(c, 제목, s)
    if 끝 + 110 < W:
        _반짝(root, 끝 + 18, y - s * 1.25, .9)
    if 부제:
        ss = _맞춤(부제, 40, W - 160, 28)
        t = D._d글(root, W / 2, y + 86, 부제, ss, '#fff', '700', 'middle')
        t.set('filter', 'url(#글그림자)')
        bw = D._폭(부제, ss)
        _밑줄(root, W / 2 + bw * .1, bw * .38, y + 104)
    return y + (120 if 부제 else 40)


def _사진카드(root, href, x, y, w, h, 각도=-3, 번호=None, 이름='', 설명='', 맞춤='xMidYMid slice'):
    """기울인 흰 테두리 사진 카드. 왼쪽 아래에 번호 원 알약과 짧은 설명."""
    cx, cy = x + w / 2, y + h / 2
    g = D._추가(root, 'g', transform=f'rotate({각도} {cx:.0f} {cy:.0f})')
    D._추가(g, 'rect', x=x, y=y, width=w, height=h, rx=30, fill='#fff', filter='url(#그림자)')
    cid = f'카{len(root.findall(".//" + D._tag("clipPath")))}'
    clip = D._추가(root.find(D._tag('defs')), 'clipPath', id=cid)
    D._추가(clip, 'rect', x=x + 9, y=y + 9, width=w - 18, height=h - 18, rx=23)
    if href:
        D._추가(g, 'image', href=href, x=x + 9, y=y + 9, width=w - 18, height=h - 18, preserveAspectRatio=맞춤,
                **{'clip-path': f'url(#{cid})'})
    if 이름 or 설명:
        gid = f'카덮{cid}'
        lg = D._추가(root.find(D._tag('defs')), 'linearGradient', id=gid, x1='0', y1='0', x2='1', y2='0')
        for off, op in (('0', '.78'), ('.55', '.35'), ('1', '0')):
            D._추가(lg, 'stop', offset=off, **{'stop-color': NIGHT, 'stop-opacity': op})
        D._추가(g, 'rect', x=x + 9, y=y + 9, width=w - 18, height=h - 18, rx=23, fill=f'url(#{gid})')
        yy = y + h * .36
        if 이름:
            _번호알약(g, x + 40, yy, 번호, 이름, 34)
        if 설명:
            for k, line in enumerate(D._단어줄(설명, w * .48, 30)[:2]):
                D._d글(g, x + 44, yy + 112 + k * 44, line, 30, '#fff', '700')
    return g


def _번호알약(root, x, y, 번호, 이름, size=34):
    """흰 알약 안 왼쪽에 파란 번호 원(시안 '① 근대골목')."""
    r = size * .62
    w = D._폭(이름, size) + (r * 2 + 34 if 번호 else 0) + size * 1.1
    D._추가(root, 'rect', x=x, y=y, width=w, height=size * 1.75, rx=size * .875, fill='#fff')
    tx = x + size * .55
    if 번호:
        D._추가(root, 'circle', cx=tx + r, cy=y + size * .875, r=r, fill=BLUE)
        D._d글(root, tx + r, y + size * 1.22, str(번호), size * .9, '#fff', '800', 'middle')
        tx += r * 2 + 16
    D._d글(root, tx, y + size * 1.22, 이름, size, INK, '800')
    return w


def _코스줄(root, c, y, 항목, 라벨=''):
    """맨 아래 흰 테두리 알약 줄: 파란 꼬리표 + ① 이름 → ② 이름 … (넘치면 글씨를 줄임)."""
    x0, x1 = 50, W - 50
    if 라벨:
        _알약(root, x0 + 34, y - 34, 라벨, 26)
    D._추가(root, 'rect', x=x0, y=y, width=x1 - x0, height=96, rx=48, fill=NIGHT, **{'fill-opacity': '.35', 'stroke': '#fff', 'stroke-width': '3'})
    n = len(항목)
    size = 30
    def 폭(sz):
        return sum(D._폭(t, sz) + sz * 1.3 + 10 for t in 항목) + (n - 1) * sz * 1.9
    while size > 18 and 폭(size) > x1 - x0 - 50:
        size -= 1
    x = x0 + (x1 - x0 - 폭(size)) / 2
    yc = y + 48
    for k, t in enumerate(항목):
        r = size * .62
        D._추가(root, 'circle', cx=x + r, cy=yc, r=r, fill=BLUE, stroke='#fff', **{'stroke-width': '2'})
        D._d글(root, x + r, yc + size * .34, str(k + 1), size * .85, '#fff', '800', 'middle')
        x += r * 2 + 10
        D._d글(root, x, yc + size * .36, t, size, '#fff', '700')
        x += D._폭(t, size)
        if k < n - 1:
            D._d글(root, x + size * .95, yc + size * .34, '→', size, '#fff', '700', 'middle')
            x += size * 1.9


def _짧게(c, place):
    return D._d이름(c, place)


def _사진(place):
    return D._v3장소사진(place)


def _저녁사진():
    return _사진('스파크') if _사진('스파크')[0] else _사진('동성로')


def _첫날(scenes, rows):
    return [(s, r) for s, r in zip(scenes, rows) if ((r or {}).get('일차') or 1) == 1]


def _코스이름들(c, scenes, rows, 최대=5):
    """첫날 흐름: 낮 장소 이름 · 저녁 · 밤 장소(시안 '근대골목 → 계산성당 → 맛집 → 국채보상공원'). 점심·숙박은 뺌."""
    L = c['L']
    out = []
    for s, r in _첫날(scenes, rows):
        k = 공통.칸이름(s, r or {})
        if k == '저녁':
            out.append(L('저녁 선택'))
        elif k in ('낮', '밤'):
            out.append(_짧게(c, s['장소']))
    if len(out) > 최대:
        out = out[:최대 - 2] + out[-2:]
    return out


def _표지(b, c, scenes, rows):
    L = c['L']
    낮 = next((s for s, r in _첫날(scenes, rows) if 공통.칸이름(s, r or {}) == '낮' and _사진(s['장소'])[0]), None)
    href, credit = _사진(낮['장소']) if 낮 else (D._표지배경(), '사진: 대구광역시 남구 · 공공누리 제1유형')
    root = _판(c, href, False)
    _머리(root, c, b)
    지역 = 공통.지역글(b, c)
    기간 = L('당일') if c['당일'] else L('1박 2일')
    꼬리 = f"{L('대구')} {지역} {기간}" if 지역 else f"{L('대구')} {기간}"
    _알약(root, 80, 210, 꼬리, 36)
    _반짝(root, 80 + D._폭(꼬리, 36) + 64, 190, 1)
    for k, 줄 in enumerate([f"{L('대구')} {기간},", L('이렇게 걸어 봐')]):
        s = 140
        while s > 60 and _큰폭(c, 줄, s) > W - 150:
            s -= 4
        _큰글(root, c, 74, 410 + k * 150, 줄, s)
    for k, 줄 in enumerate([L('낮 골목부터 저녁 선택, 밤 산책까지'), L('대구 도심을 한 바퀴로')]):
        t = D._d글(root, 80, 680 + k * 56, 줄, 40, '#fff', '700')
        t.set('filter', 'url(#글그림자)')
    _밑줄(root, 300, 200, 760)
    if 공통.치킨후보(b):   # 12/03 검토: 치킨 연상을 앞면에서(강요하지 않는 말)
        _알약(root, 80, 800, L(공통.치킨줄), 32, '#fff', INK)
    _코스줄(root, c, 1180, _코스이름들(c, scenes, rows), L('추천 코스'))
    return root, credit


def _코스(b, c, scenes, rows):
    L = c['L']
    밤 = next((s for s in reversed(scenes) if s.get('시간칸') == '밤' and _사진(s['장소'])[0]), None)
    href, credit = _사진(밤['장소']) if 밤 else (None, '')
    root = _판(c, href)
    _머리(root, c, b)
    y = _제목줄(root, c, 230, L('코스'), L('이렇게 돌아요'), L('하루 흐름을 한눈에'))
    줄 = []
    for s, r in zip(scenes, rows):
        k = 공통.칸이름(s, r or {})
        day = (r or {}).get('일차') or 1
        if k == '점심':
            줄.append((day, L('점심'), (r or {}).get('식사권역') or L('자유')))
        elif k == '저녁':
            줄.append((day, L('저녁'), L('후보 중 골라요')))
        elif k == '숙박':
            줄.append((day, L('숙박'), str(s.get('장소', '')).replace('숙박 · ', '')))
        else:
            줄.append((day, {'낮': L('낮'), '밤': L('밤')}.get(k, k or ''), _짧게(c, s['장소'])))
    줄 = 줄[:10]
    top = y + 40
    h = min(84, (1290 - top) / max(1, len(줄)))
    여러날 = len({d for d, _, _ in 줄}) > 1
    지난 = None
    for i, (day, slot, name) in enumerate(줄):
        yy = top + i * h
        if 여러날 and day != 지난:
            _알약(root, 60, yy + h * .5 - 24, f'DAY {day}', 24)
            지난 = day
        x0 = 230
        D._추가(root, 'rect', x=x0, y=yy + 6, width=W - 60 - x0, height=h - 12, rx=(h - 12) / 2, fill=NIGHT,
                **{'fill-opacity': '.42', 'stroke': '#fff', 'stroke-opacity': '.85', 'stroke-width': '2.5'})
        r = (h - 12) * .36
        강조 = slot in (L('점심'), L('저녁'))
        D._추가(root, 'circle', cx=x0 + 14 + r, cy=yy + h / 2, r=r, fill='#fff' if 강조 else BLUE)
        D._d글(root, x0 + 14 + r, yy + h / 2 + r * .45, str(i + 1), r * 1.2, BLUE if 강조 else '#fff', '800', 'middle')
        D._d글(root, x0 + 30 + 2 * r, yy + h / 2 + 10, slot, 28, '#b9cdfb', '700')
        D._d글(root, x0 + 120 + 2 * r, yy + h / 2 + 13, name, _맞춤(name, min(38, int(h * .46)), W - 60 - x0 - 150 - 2 * r, 22), '#fff', '800')
    return root, credit


def _장소(b, c, s, r, 번째):
    L = c['L']
    name = _짧게(c, s['장소'])
    href, credit = _사진(s['장소'])
    root = _판(c, href)
    _머리(root, c, b)
    head, body = D._원문(s, c['language'])
    꼬리 = L('다음 날') if (r.get('일차') or 1) > 1 else L('낮')
    _제목줄(root, c, 230, 꼬리, name, head or '')
    _사진카드(root, href, 70, 400, W - 140, 760, -3 if 번째 % 2 else 3, 번째, name, body or '')
    return root, credit


def _두카드(root, c, 둘):
    """시안 2장: 기울인 사진 카드 둘(번호 · 이름 · 왜 가는지 한 줄)."""
    자리 = [(60, 390, W - 140, 420, -3), (80, 830, W - 140, 420, 3)]
    credits = []
    for k, ((s, _), (x, y, w, h, a)) in enumerate(zip(둘, 자리), 1):
        href, cr = _사진(s['장소'])
        credits.append(cr)
        head, _ = D._원문(s, c['language'])
        _사진카드(root, href, x, y, w, h, a, k, _짧게(c, s['장소']), head or '')
    return ' · '.join(dict.fromkeys(credits))


def _장소둘(b, c, 둘, 번째):
    L = c['L']
    root = _판(c, _사진(둘[0][0]['장소'])[0])
    _머리(root, c, b)
    _제목줄(root, c, 230, L('낮'), ' → '.join(_짧게(c, s['장소']) for s, _ in 둘), L('걸어서 잇는 두 곳'))
    return root, _두카드(root, c, 둘)


def _점심(b, c, s, r):
    L = c['L']
    권역 = r.get('식사권역') or ''
    href, credit = _사진('서문시장') if '서문시장' in str(권역) else (None, '')
    root = _판(c, href)
    _머리(root, c, b)
    _제목줄(root, c, 230, L('점심'), L('점심은 자유롭게'), L('후보를 골라도, 다른 곳에서 먹어도 돼요'))
    if href:
        _사진카드(root, href, 70, 420, W - 140, 640, -3, None, 권역, L('점심 후보도 있어요'))
    # 크기가 같은 선택 칸 둘(식당 이름 없음, 점심엔 치킨 칸 없음)
    for k, t in enumerate([L('후보 식당 고르기'), L('다른 곳도 좋아요')]):
        x = 60 + k * 490
        D._추가(root, 'rect', x=x, y=1130, width=470, height=96, rx=48, fill=NIGHT, **{'fill-opacity': '.45', 'stroke': '#fff', 'stroke-width': '3'})
        D._추가(root, 'circle', cx=x + 52, cy=1178, r=22, fill=BLUE)
        D._d글(root, x + 52, 1187, str(k + 1), 24, '#fff', '800', 'middle')
        D._d글(root, x + 92, 1190, t, _맞춤(t, 34, 350, 22), '#fff', '800')
    return root, credit


def _저녁(b, c, s, r):
    L = c['L']
    href, credit = _저녁사진()
    root = _판(c, href)
    _머리(root, c, b)
    후보 = 공통.저녁후보(b, r)
    치킨 = any(x.get('치킨') for x in 후보)
    y = _제목줄(root, c, 230, L('저녁'), L('치킨도 고를 수 있는 저녁') if 치킨 else L('오늘 뭐 먹지?'), L('먹고 싶은 곳으로 자유롭게'))
    칸 = ([L('치킨')] if 치킨 else []) + [L('다른 대구 음식'), L('다른 곳도 좋아요')]
    n = len(칸)
    gap, top, th = 22, y + 70, 560
    tw = (W - 100 - gap * (n - 1)) / n
    _반짝(root, 90, top - 56, .8)
    for k, 이름 in enumerate(칸):
        x = 50 + k * (tw + gap)
        cid = f'칸{k}'
        clip = D._추가(root.find(D._tag('defs')), 'clipPath', id=cid)
        D._추가(clip, 'rect', x=x, y=top, width=tw, height=th, rx=26)
        if href:
            # 한 장의 밤 사진을 세 창으로 나눠 봄(칸마다 다른 부분)
            D._추가(root, 'image', href=href, x=50, y=top - 80, width=W - 100, height=th + 160,
                    preserveAspectRatio='xMidYMid slice', **{'clip-path': f'url(#{cid})'})
        D._추가(root, 'rect', x=x, y=top, width=tw, height=th, rx=26, fill='none', stroke='#fff', **{'stroke-width': '4'})
        size = _맞춤(이름, 32, tw - 60, 22)
        _알약(root, x + tw / 2, top + th - 96, 이름, size, '#fff', INK, 'middle')
    yb = top + th + 90
    D._추가(root, 'path', d=f'M80 {yb - 34} a22 22 0 1 1 44 0 c0 18 -22 40 -22 40 s-22 -22 -22 -40z', fill='#fff')
    D._추가(root, 'circle', cx=102, cy=yb - 34, r=8, fill=NIGHT)
    pw = _알약(root, 146, yb - 50, L('저녁은'), 30)
    D._d글(root, 146 + pw + 18, yb - 4, L('다른 식당도 자유롭게 골라요'), _맞춤(L('다른 식당도 자유롭게 골라요'), 34, W - 210 - pw, 22), '#fff', '800')
    return root, credit


def _밤(b, c, s, r, 숙박):
    L = c['L']
    href, credit = _사진(s['장소'])
    root = _판(c, href, False)
    _머리(root, c, b)
    _제목줄(root, c, 230, L('밤'), _짧게(c, s['장소']), D._원문(s, c['language'])[0] or L('밤 산책으로 하루를 마무리'))   # 12/03 검토: 머무를 이유 = 장소 설명 제목
    if 숙박:
        _알약(root, W / 2, 1040, L('오늘 밤은 {곳}에서 하룻밤', 곳=숙박), 32, NIGHT, '#fff', 'middle', '#fff')
    _코스줄(root, c, 1180, _코스이름들(c, c['장면'], c['시간표']),
           L('1박 2일 핵심 코스') if not c['당일'] else L('하루 핵심 코스'))
    return root, credit


def _다음날(b, c, 줄):
    L = c['L']
    사진들 = [(s, _사진(s['장소'])) for s, _ in 줄 if _사진(s['장소'])[0]][:2]
    href0 = 사진들[0][1][0] if 사진들 else None
    root = _판(c, href0)
    _머리(root, c, b)
    이름들 = [_짧게(c, s['장소']) for s, _ in 줄[:3]]
    _제목줄(root, c, 230, L('다음 날'), ' → '.join(이름들[:2]), L('천천히 한 곳 더'))
    if len(사진들) > 1:
        return root, _두카드(root, c, [(s, None) for s, _ in 사진들])
    s0, (href, credit) = 사진들[0]
    head, _ = D._원문(s0, c['language'])
    _사진카드(root, href, 70, 420, W - 140, 760, -3, 1, _짧게(c, s0['장소']), head or '')
    return root, credit


def _끝(b, c):
    L = c['L']
    href, credit = _저녁사진()
    root = _판(c, href)
    _머리(root, c, b)
    _제목줄(root, c, 230, L('대구'), L('내 취향으로 완성'), L('낮엔 걷고, 저녁은 고르고, 밤엔 산책'))
    for k, t in enumerate([L('낮에는 걷기'), L('저녁에는 선택'), L('밤에는 산책')]):
        _번호알약(root, 70, 470 + k * 110, k + 1, t, 38)
    if href:
        _사진카드(root, href, 470, 520, 540, 600, 4)
    D._d글(root, W / 2, 1250, L('식사는 각자 결제 · 메뉴와 영업은 방문 전에 확인'), 30, '#dfe6f7', '700', 'middle')
    return root, credit


def _마감(root, c, 장, 총, credit=''):
    D._d글(root, W - 60, 78, f'{장:02d} / {총:02d}', 28, '#fff', '700', 'end')
    if credit:
        D._d글(root, W - 60, H - 24, D._d출처(credit, c['code']), 17, '#d5def2', '500', 'end')


def SNS(b, language, scenes, rows):
    return 공통.카드들(sys.modules[__name__], b, language, scenes, rows)
