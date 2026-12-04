"""SNS 카드뉴스 'A 에디토리얼' 틀(12/03 사용자 선택 배포용 시안 A). 기준 그림 = 홍보물/선택시안_배포용/A_에디토리얼_카드뉴스.

닮게 할 점(12/03 사용자 "디자인 너무 달라졌다" → 시안과 나란히 놓고 다시 맞춤):
아주 크고 굵은 제목(검은고딕) · 제목 아랫부분에 노란 형광펜 · 카드를 거의 채우는 흰 테두리 덩어리 사진(두 곳이면 두 덩어리 겹침) ·
뒤에 노란 덩어리 무늬 · 반짝 선 세 줄 · 작은 동그라미가 달린 점선 길(끝에 캐릭터 얼굴, 시안의 닭 자리) ·
맨 아래 '근대골목 → 계산성당' 캡션과 가는 밑줄 · 저녁은 노란 장에 동그란 사진 셋 + 흰 알약 이름 + 흰 붓 밑줄.
장소 설명 문단은 넣지 않는다(시안처럼 사진과 캡션만). 사용자 디자인 기준(md파일/ㅎ오보 디자인.md): 만화풍 캐릭터 넣지 않음 →
시안의 AI 인물 자리는 실제 장소 사진으로, 닭 자리는 길 끝 동그라미로. 점심·저녁은 크기가 같은 선택 칸(점심엔 치킨 없음, 저녁은 치킨 먼저).
배경은 단색이 아니게(팀장 규칙) 그라데이션 + 덩어리 무늬. 내용 규칙은 테마_공통 · 디자인.py SNS와 같음.
"""
import math
import sys
import xml.etree.ElementTree as ET

from app.단계4_홍보검토 import 디자인 as D
from app.단계4_홍보검토 import 테마_공통 as 공통

W, H = 1080, 1350
NAVY, YEL, INK = '#1f3f86', '#ffd24a', '#17181c'


def _한글제목(c):
    return c['code'] == 'ko' and bool(공통.흑체())


def _제목글꼴(c):
    return "font-family:'Black Han Sans','Malgun Gothic',sans-serif" if _한글제목(c) else D._d글꼴(c)


def _폭(c, text, size):
    return 공통.흑체폭(text, size) if _한글제목(c) else D._폭(text, size)


def _판(c, bg='cream'):
    root = ET.Element(D._tag('svg'), {'width': str(W), 'height': str(H), 'viewBox': f'0 0 {W} {H}'})
    defs = D._추가(root, 'defs')
    if _한글제목(c):
        공통.흑체넣기(defs, D._추가)
    g = D._추가(defs, 'linearGradient', id='바탕', x1='0', y1='0', x2='0', y2='1')
    cols = {'cream': ('#f8f4ec', '#f0e9dc'), 'navy': ('#244a95', '#183470'), 'yellow': ('#ffe58a', '#ffd34f')}[bg]
    for off, col in zip(('0', '1'), cols):
        D._추가(g, 'stop', offset=off, **{'stop-color': col})
    D._추가(root, 'rect', x=0, y=0, width=W, height=H, fill='url(#바탕)')
    sh = D._추가(defs, 'filter', id='그림자', x='-10%', y='-10%', width='120%', height='130%')
    D._추가(sh, 'feDropShadow', dx='0', dy='10', stdDeviation='12', **{'flood-color': '#000', 'flood-opacity': '.18'})
    root.set('data-bg', bg)
    return root


def _덩어리길(cx, cy, rx, ry, seed=0, n=8):
    """둥글게 일렁이는 덩어리 모양(시안의 사진 창·노란 무늬)."""
    pts = []
    for k in range(n):
        a = 2 * math.pi * k / n
        f = 1 + .08 * math.sin(3 * a + seed) + .05 * math.cos(2 * a + seed * 1.7)
        pts.append((cx + rx * f * math.cos(a), cy + ry * f * math.sin(a)))
    d = ''
    for k in range(n):
        p1 = pts[k]
        m0 = ((pts[k - 1][0] + p1[0]) / 2, (pts[k - 1][1] + p1[1]) / 2)
        if k == 0:
            d += f'M{m0[0]:.1f} {m0[1]:.1f}'
        nx = pts[(k + 1) % n]
        d += f' Q{p1[0]:.1f} {p1[1]:.1f} {(p1[0] + nx[0]) / 2:.1f} {(p1[1] + nx[1]) / 2:.1f}'
    return d + ' Z'


def _무늬(root, cx, cy, rx, ry, seed=0, fill=YEL, op='.9'):
    D._추가(root, 'path', d=_덩어리길(cx, cy, rx, ry, seed), fill=fill, opacity=op)


def _사진창(root, href, cx, cy, rx, ry, seed=0):
    cid = f'덩{len(root.findall(".//" + D._tag("clipPath")))}'
    clip = D._추가(root.find(D._tag('defs')), 'clipPath', id=cid)
    d = _덩어리길(cx, cy, rx, ry, seed)
    D._추가(clip, 'path', d=d)
    D._추가(root, 'path', d=d, fill='#fff', stroke='#fff', filter='url(#그림자)', **{'stroke-width': '24', 'stroke-linejoin': 'round'})
    D._추가(root, 'image', href=href, x=cx - rx * 1.15, y=cy - ry * 1.15, width=rx * 2.3, height=ry * 2.3,
            preserveAspectRatio='xMidYMid slice', **{'clip-path': f'url(#{cid})'})


def _제목(root, c, x, y, 줄들, size=176, fill=INK, 강조색=YEL, 형광펜=True):
    """왼쪽 맞춤 아주 큰 제목. 줄 = [(글, 강조?)...]. 강조 = 글자 아랫부분 노란 형광펜(남색 바탕이면 노란 글씨).
    반짝 선 자리(가장 긴 줄 끝 오른쪽 위)를 root에 적어 둔다."""
    font = _제목글꼴(c)
    한 = _한글제목(c)
    끝, 첫줄끝 = 0, 0
    s = size
    for 줄 in 줄들:   # 모든 줄을 같은 크기로(가장 긴 줄에 맞춤)
        while s > 60 and _폭(c, ''.join(t for t, _ in 줄), s) > W - x - 60:
            s -= 6
    for i, 줄 in enumerate(줄들):
        yy = y + i * s * 1.08
        xx = x
        for t, 강조 in 줄:
            w = _폭(c, t.rstrip(), s)
            if 강조 and 형광펜 and t.strip():
                D._추가(root, 'path', d=f'M{xx - 14} {yy - s * .40} L{xx + w + 18} {yy - s * .46} L{xx + w + 14} {yy + s * .10} L{xx - 10} {yy + s * .12} Z',
                        fill=강조색)
            tt = D._추가(root, 'text', x=f'{xx:.0f}', y=f'{yy:.0f}', fill=(강조색 if 강조 and not 형광펜 else fill),
                         style=f"{font};font-size:{s}px;font-weight:{'400' if 한 else '900'};letter-spacing:{-s * .02:.1f}px")
            tt.text = t.rstrip()
            xx += _폭(c, t, s)
        끝 = max(끝, xx)
        if i == 0:
            첫줄끝 = xx
    # 반짝 선: 첫 줄이 짧으면 첫 줄 끝 오른쪽, 아니면 가장 긴 줄 끝 오른쪽(자리가 없으면 오른쪽 위 모서리)
    if 첫줄끝 + 150 < W and len(줄들) > 1:
        자리 = (첫줄끝 + 60, y - s * .45)
    elif 끝 + 150 < W:
        자리 = (끝 + 60, y + (len(줄들) - 1) * s * 1.08 - s * .45)
    else:
        자리 = (W - 110, y - s * 1.0)
    root.set('data-반짝', f'{자리[0]:.0f},{자리[1]:.0f}')
    return y + (len(줄들) - 1) * s * 1.08


def _자리(root):
    x, y = root.attrib.pop('data-반짝').split(',')
    return float(x), float(y)


def _반짝(root, x, y, fill=INK, s=1):
    """시안의 반짝 선(오른쪽 위로 뻗는 세 줄)."""
    for a in (-60, -20, 20):
        r = math.radians(a - 90 + 40)
        D._추가(root, 'line', x1=x + 20 * s * math.cos(r), y1=y + 20 * s * math.sin(r), x2=x + 62 * s * math.cos(r), y2=y + 62 * s * math.sin(r),
                stroke=fill, **{'stroke-width': str(7 * s), 'stroke-linecap': 'round'})


def _길(root, d, 점들, fill=INK, 얼굴=None):
    """작은 동그라미가 달린 점선 길. 끝에 캐릭터 얼굴(시안의 닭 자리)."""
    D._추가(root, 'path', d=d, fill='none', stroke=fill, **{'stroke-width': '4', 'stroke-dasharray': '14 11', 'stroke-linecap': 'round'})
    for x, y in 점들:
        D._추가(root, 'circle', cx=x, cy=y, r=11, fill='#fff', stroke=fill, **{'stroke-width': '4'})
    if 얼굴:   # 길 끝 표시(캐릭터는 넣지 않음)
        x, y = 얼굴
        D._추가(root, 'circle', cx=x, cy=y, r=22, fill=YEL, stroke=fill, **{'stroke-width': '5'})


def _캡션(root, c, y, parts, size=60, fill=INK, x=70):
    """'근대골목 → 계산성당' 꼴. 사이에 노란 화살표, 아래 가는 밑줄."""
    font = _제목글꼴(c)
    한 = _한글제목(c)
    전체 = sum(_폭(c, t, size) for t in parts) + (len(parts) - 1) * size * 1.3
    while size > 30 and 전체 > W - 2 * x:
        size -= 2
        전체 = sum(_폭(c, t, size) for t in parts) + (len(parts) - 1) * size * 1.3
    xx = x
    for k, t in enumerate(parts):
        if k:
            D._추가(root, 'path', d=f'M{xx + size * .2:.0f} {y - size * .33:.0f}h{size * .8:.0f}m-{size * .32:.0f} -{size * .26:.0f}l{size * .32:.0f} {size * .26:.0f}l-{size * .32:.0f} {size * .26:.0f}',
                    fill='none', stroke='#f5b800', **{'stroke-width': '11', 'stroke-linecap': 'round', 'stroke-linejoin': 'round'})
            xx += size * 1.3
        tt = D._추가(root, 'text', x=f'{xx:.0f}', y=y, fill=fill, style=f"{font};font-size:{size}px;font-weight:{'400' if 한 else '900'}")
        tt.text = t
        xx += _폭(c, t, size)
    D._추가(root, 'line', x1=x, y1=y + 30, x2=W - x, y2=y + 30, stroke=fill, opacity='.55', **{'stroke-width': '3'})


def _알약(root, x, y, text, size=36, fill='#fff', ink=INK, anchor='middle'):
    w = D._폭(text, size) + 60
    x0 = x - w / 2 if anchor == 'middle' else x
    D._추가(root, 'rect', x=x0, y=y, width=w, height=size * 1.75, rx=size * .875, fill=fill, filter='url(#그림자)')
    D._d글(root, x0 + w / 2, y + size * 1.2, text, size, ink, '800', 'middle')
    return w


def _짧게(c, place):
    return D._d이름(c, place)


def _사진(place):
    return D._v3장소사진(place)


def _저녁사진():
    return _사진('스파크') if _사진('스파크')[0] else _사진('동성로')


def _표지(b, c, scenes, rows):
    root = _판(c, 'navy')
    L = c['L']
    지역 = 공통.지역글(b, c)
    기간 = L('당일') if c['당일'] else L('1박 2일')
    D._d글(root, 70, 118, f"{L('대구')} {지역} · {기간}" if 지역 else f"{L('대구')} · {기간}", 42, '#fff', '800')
    D._추가(root, 'line', x1=480, y1=104, x2=W - 70, y2=104, stroke='#fff', opacity='.75', **{'stroke-width': '3'})
    _제목(root, c, 66, 330, [[(L('낮엔 걷고,'), False)], [(L('밤엔 '), False), (L('대구'), True)]], 190, '#fff', YEL, False)
    _반짝(root, *_자리(root), YEL, 1.25)
    if 공통.치킨후보(b):   # 12/03 검토: 치킨 연상을 앞면에서(강요하지 않는 말)
        _알약(root, 70, 575, L(공통.치킨줄), 34, YEL, INK, 'start')
    밤 = next((s for s in reversed(scenes) if s.get('시간칸') == '밤' and _사진(s['장소'])[0]), None)
    낮 = next((s for s, r in zip(scenes, rows) if 공통.칸이름(s, r or {}) == '낮' and _사진(s['장소'])[0]), None)
    href, credit = _사진(낮['장소']) if 낮 else (D._표지배경(), '사진: 대구광역시 남구 · 공공누리 제1유형')
    _사진창(root, href, 430, 960, 400, 320, 1)
    _길(root, 'M640 690 C 730 640, 800 730, 890 670 S 1000 600, 1040 610', [(700, 664), (890, 670)], '#ffe9a8', (1040, 610))
    if 밤:
        h2, c2 = _사진(밤['장소'])
        D._추가(root, 'circle', cx=900, cy=1150, r=200, fill=YEL)
        cid = '표지원'
        D._추가(D._추가(root.find(D._tag('defs')), 'clipPath', id=cid), 'circle', cx=900, cy=1150, r=168)
        D._추가(root, 'image', href=h2, x=720, y=970, width=360, height=360, preserveAspectRatio='xMidYMid slice', **{'clip-path': f'url(#{cid})'})
        credit = ' · '.join(dict.fromkeys([credit, c2]))
    return root, credit


def _코스(b, c, scenes, rows):
    root = _판(c)
    L = c['L']
    _무늬(root, 990, 220, 220, 180, 3)
    _제목(root, c, 66, 230, [[(L('하루 '), False), (L('코스'), True)]], 160)
    _반짝(root, *_자리(root))
    y = 340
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
    h = min(92, (1270 - y) / max(1, len(줄)))
    지난 = None
    for i, (day, slot, name) in enumerate(줄):
        yy = y + i * h
        if day != 지난 and len({d for d, _, _ in 줄}) > 1:
            D._d글(root, 70, yy + h * .62, f'DAY {day}', 30, NAVY, '900')
            지난 = day
        강조 = slot in (L('점심'), L('저녁'))
        D._추가(root, 'circle', cx=230, cy=yy + h / 2, r=h * .36, fill=YEL if 강조 else NAVY)
        D._d글(root, 230, yy + h / 2 + 11, str(i + 1), 30, INK if 강조 else '#fff', '900', 'middle')
        D._d글(root, 300, yy + h / 2 + 14, slot, 32, '#6b6457', '700')
        D._d글(root, 420, yy + h / 2 + 15, name, min(44, int(h * .5)), INK, '900')
        if i < len(줄) - 1:
            D._추가(root, 'line', x1=230, y1=yy + h / 2 + h * .36, x2=230, y2=yy + h * 1.5 - h * .36, stroke=NAVY, opacity='.5',
                    **{'stroke-width': '3', 'stroke-dasharray': '2 8', 'stroke-linecap': 'round'})
    return root, ''


def _머리말(c, 번째, 다음날=False):
    L = c['L']
    if 다음날:
        return [[(L('다음 날은'), False)], [(L('천천히'), True)]]
    return [[[(L('골목에서'), False)], [(L('시작'), True)]],
            [[(L('이어서'), False)], [(L('걷기'), True)]],
            [[(L('한 곳'), False)], [(L('더'), True)]]][min(번째, 3) - 1]


def _두곳(root, c, 둘, 캡션y=1215):
    """시안 2장: 두 덩어리 사진이 겹쳐 놓이고 맨 아래 'A → B'."""
    사진들 = [_사진(s['장소']) for s, _ in 둘]
    _무늬(root, 860, 760, 230, 260, 4)
    _무늬(root, 250, 1010, 200, 120, 6)
    _사진창(root, 사진들[0][0], 330, 660, 280, 230, 2)
    _사진창(root, 사진들[1][0], 700, 900, 300, 250, 5)
    _길(root, 'M60 1090 C 160 1040, 220 1130, 330 1080', [(200, 1084)], INK)
    _길(root, 'M760 520 C 860 470, 900 380, 1000 360', [(860, 470)], INK, (1000, 360))
    _캡션(root, c, 캡션y, [_짧게(c, s['장소']) for s, _ in 둘])
    return ' · '.join(dict.fromkeys(cr for _, cr in 사진들))


def _장소둘(b, c, 둘, 번째):
    root = _판(c)
    _제목(root, c, 66, 230, _머리말(c, 번째), 176)
    _반짝(root, *_자리(root))
    return root, _두곳(root, c, 둘)


def _장소(b, c, s, r, 번째):
    root = _판(c)
    _제목(root, c, 66, 230, _머리말(c, 번째, (r.get('일차') or 1) > 1), 176)
    _반짝(root, *_자리(root))
    href, credit = _사진(s['장소'])
    _무늬(root, 900, 700, 220, 260, 4)
    _사진창(root, href, 545, 820, 430, 320, 2)
    _길(root, 'M60 1110 C 160 1060, 220 1150, 330 1100', [(200, 1102)], INK, (330, 1100))
    _캡션(root, c, 1215, [_짧게(c, s['장소'])])
    return root, credit


def _점심(b, c, s, r):
    root = _판(c)
    L = c['L']
    _제목(root, c, 66, 230, [[(L('점심은'), False)], [(L('자유롭게'), True)]], 176)
    _반짝(root, *_자리(root))
    권역 = r.get('식사권역') or ''
    href, credit = _사진('서문시장') if '서문시장' in str(권역) else (None, '')
    _무늬(root, 880, 760, 230, 260, 5)
    if href:
        _사진창(root, href, 545, 770, 430, 290, 3)
    # 크기가 같은 선택 칸 둘(점심 후보 · 자유 선택. 식당 이름 없음, 점심엔 치킨 칸 없음)
    칸 = [L('후보 식당 고르기'), L('다른 곳도 좋아요')]   # 12/03 사용자: 점심도 후보를 줌(이름은 SNS에 넣지 않음)
    for k, t in enumerate(칸):
        x = 70 + k * 480
        D._추가(root, 'rect', x=x, y=1130, width=460, height=96, rx=48, fill='#fff', stroke=INK, filter='url(#그림자)', **{'stroke-width': '3'})
        size = 38
        while size > 24 and D._폭(t, size) > 400:
            size -= 2
        D._d글(root, x + 230, 1130 + 48 + size * .36, t, size, INK, '800', 'middle')
    D._d글(root, 70, 1280, L('후보는 고르지 않아도 돼요.'), 30, '#4a463e', '700')
    return root, credit


def _저녁(b, c, s, r):
    root = _판(c, 'yellow')
    L = c['L']
    _제목(root, c, 66, 250, [[(L('저녁은'), False)], [(L('내가 고른다'), False)]], 176)
    _반짝(root, *_자리(root))
    # 흰 붓 밑줄(시안)
    D._추가(root, 'path', d='M190 520 Q 520 470 860 488', fill='none', stroke='#fff', **{'stroke-width': '16', 'stroke-linecap': 'round'})
    후보 = 공통.저녁후보(b, r)
    치킨 = any(x.get('치킨') for x in 후보)
    href, credit = _저녁사진()
    칸 = ([L('치킨')] if 치킨 else []) + [L('다른 대구 음식'), L('다른 곳도 좋아요')]
    n = len(칸)
    rr = 140 if n == 3 else 170
    cy = 790
    for k, 이름 in enumerate(칸):
        cx = W / 2 + (k - (n - 1) / 2) * (2 * rr + 40)
        cid = f'원{k}'
        clip = D._추가(root.find(D._tag('defs')), 'clipPath', id=cid)
        D._추가(clip, 'circle', cx=cx, cy=cy, r=rr)
        D._추가(root, 'circle', cx=cx, cy=cy, r=rr + 10, fill='#fff', filter='url(#그림자)')
        if href:
            # 한 장의 밤 사진을 세 창으로 나눠 봄(칸마다 다른 부분)
            D._추가(root, 'image', href=href, x=60, y=cy - rr - 60, width=W - 120, height=2 * rr + 120,
                    preserveAspectRatio='xMidYMid slice', **{'clip-path': f'url(#{cid})'})
        _반짝(root, cx - 40, cy - rr - 30, INK, .6)
        size = 32 if n == 3 else 36
        while size > 22 and D._폭(이름, size) + 60 > 2 * rr + 30:
            size -= 2
        _알약(root, cx, cy + rr + 34, 이름, size)
    _길(root, 'M70 1170 C 250 1110, 380 1210, 560 1160 S 860 1110, 1010 1150', [(170, 1140), (560, 1160), (900, 1128)], INK, (760, 1160))
    D._d글(root, W / 2, 1275, L('다른 식당도 자유롭게 골라요'), 38, INK, '900', 'middle')
    return root, credit


def _밤(b, c, s, r, 숙박):
    root = _판(c)
    L = c['L']
    _제목(root, c, 66, 230, [[(L('밤까지'), False)], [(L('걷는 여행'), True)]], 176)
    _반짝(root, *_자리(root))
    href, credit = _사진(s['장소'])
    head, _ = D._원문(s, c['language'])   # 12/03 검토: 하룻밤 머무를 이유를 한 줄로(4단계 AI 원문 제목)
    if head:
        D._d글(root, 70, 490, head, D._d맞춤(head, 42, W - 140, 30), NAVY, '900')
    _무늬(root, 960, 840, 150, 290, 6)
    _사진창(root, href, 540, 820, 470, 270, 4)
    _길(root, 'M760 1240 C 860 1200, 920 1260, 1010 1200', [(860, 1214)], INK, (1010, 1200))
    _캡션(root, c, 1190, [_짧게(c, s['장소'])], 58)
    if 숙박:
        D._d글(root, 70, 1284, L('오늘 밤은 {곳}에서 하룻밤', 곳=숙박), 34, NAVY, '900')
    return root, credit


def _다음날(b, c, 줄):
    root = _판(c)
    사진있는 = [(s, r) for s, r in 줄 if _사진(s['장소'])[0]][:2]
    _제목(root, c, 66, 230, _머리말(c, 1, True), 176)
    _반짝(root, *_자리(root))
    if len(사진있는) == 2:
        return root, _두곳(root, c, 사진있는)
    s = 사진있는[0][0]
    href, credit = _사진(s['장소'])
    _무늬(root, 900, 700, 220, 260, 7)
    _사진창(root, href, 545, 820, 430, 320, 5)
    _캡션(root, c, 1215, [_짧게(c, x['장소']) for x, _ in 줄[:3]])
    return root, credit


def _끝(b, c):
    root = _판(c, 'navy')
    L = c['L']
    _제목(root, c, 66, 250, [[(L('내 취향으로'), False)], [(L('완성하는 '), False), (L('대구'), True)]], 160, '#fff', YEL, False)
    _반짝(root, *_자리(root), YEL)
    for k, t in enumerate([L('낮에는 걷기'), L('저녁에는 선택'), L('밤에는 산책')]):
        _알약(root, 70, 560 + k * 120, t, 44, YEL if k == 1 else '#fff', INK, 'start')
    href, credit = _저녁사진()
    if href:
        _무늬(root, 760, 1000, 300, 240, 3, YEL, '.95')
        _사진창(root, href, 700, 960, 330, 260, 6)
    D._d글(root, W / 2, 1290, L('식사는 각자 결제 · 메뉴와 영업은 방문 전에 확인'), 30, '#dfe6f7', '600', 'middle')
    return root, credit


def _마감(root, c, 장, 총, credit=''):
    어두움 = root.get('data-bg') == 'navy'
    root.attrib.pop('data-bg', None)
    root.attrib.pop('data-반짝', None)
    if 장 > 1:
        D._d글(root, W - 60, 70, f'{장:02d} / {총:02d}', 26, '#fff' if 어두움 else '#6b6457', '700', 'end')
    if credit:
        D._d글(root, W - 60, H - 22, D._d출처(credit, c['code']), 17, '#cdd6ee' if 어두움 else '#7a7364', '500', 'end')


def SNS(b, language, scenes, rows):
    return 공통.카드들(sys.modules[__name__], b, language, scenes, rows)
