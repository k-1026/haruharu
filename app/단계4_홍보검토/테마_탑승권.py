"""SNS 카드뉴스 '여행 탑승권' 틀(12/03 사용자 확정 테마). 시안 = 정리본/시안_SNS_탑승권_v3_1203.html.

카드 전체가 한 장의 긴 표: 남색 바탕 · 노란 노선 줄이 1장부터 끝 장까지 이어지고 · 오른쪽 절취선.
내용 규칙(디자인.py SNS와 같음): 장소 설명은 4단계 AI 원문만, 사진은 출처 확인된 것만(사진 없는 장소는 카드 없음 · 안내판 목록엔 남음),
저녁은 식당 이름 없이 '골라요'(팀장 12/1), 점심은 식당 지정 없는 자유시간, 숙박은 권역만(업체·가격 없음), QR·주소 없음.
"""
import re
import xml.etree.ElementTree as ET

from app.단계4_홍보검토 import 디자인 as D
from app.단계4_홍보검토 import 테마_공통 as 공통

W, H = 1080, 1350
INK, TEAL, LAMP, BRICK, PAPER = '#0f1b33', '#2c5c68', '#f3d34a', '#9b3b2a', '#efe6d4'
F = "font-family:'Black Han Sans','Malgun Gothic','Noto Sans KR',sans-serif"
최대 = 10  # 인스타 캐러셀 한도


def _판(bg=INK):
    root = ET.Element(D._tag('svg'), {'width': str(W), 'height': str(H), 'viewBox': f'0 0 {W} {H}'})
    D._추가(root, 'rect', x=0, y=0, width=W, height=H, fill=bg)
    return root


def _글(root, x, y, text, size, fill='#fff', weight='700', anchor='start', font=None):
    t = D._추가(root, 'text', x=x, y=y, fill=fill, style=f"{font or D._V3F};font-size:{size}px;font-weight:{weight}")
    if anchor != 'start':
        t.set('text-anchor', anchor)
    t.text = str(text)
    return t


def _큰글(root, x, y, text, size, fill='#fff', anchor='start'):
    # 12/03: 외국어판 큰 글씨가 판 밖으로 잘리지 않게, 넘칠 때만 줄인다(한국어는 그대로 들어가 크기 변화 없음)
    폭 = {'start': W - x - 40, 'end': x - 40}.get(anchor, 2 * min(x, W - x) - 40)
    size = _맞춤(str(text), size, 폭, min(size, 40))
    return _글(root, x, y, text, size, fill, '900', anchor, F)


def _맞춤(text, size, width, least=40):
    while size > least and D._폭(text, size) > width:
        size -= 4
    return size


def _여러줄(root, x, y, text, size, width, fill='#fff', 줄=3, weight='500', gap=1.5):
    lines = D._단어줄(text, width, size)
    if len(lines) > 줄:
        lines = lines[:줄]
        lines[-1] = lines[-1].rstrip(' .,') + '…'
    for i, line in enumerate(lines):
        _글(root, x, y + i * size * gap, line, size, fill, weight)
    return y + len(lines) * size * gap


def _사진(root, href, x, y, w, h, 어둡게=True):
    D._추가(root, 'image', href=href, x=x, y=y, width=w, height=h, preserveAspectRatio='xMidYMid slice')
    if 어둡게:  # 탑승권 사진 색: 조금 차갑고 어둡게(시안 v3)
        D._추가(root, 'rect', x=x, y=y, width=w, height=h, fill='#0f1b33', opacity='.18')


def _그라데이션(root, gid, stops, x, y, w, h):
    defs = D._추가(root, 'defs')
    g = D._추가(defs, 'linearGradient', id=gid, x1='0', y1='0', x2='0', y2='1')
    for off, color, op in stops:
        D._추가(g, 'stop', offset=off, **{'stop-color': color, 'stop-opacity': op})
    D._추가(root, 'rect', x=x, y=y, width=w, height=h, fill=f'url(#{gid})')


def _절취선(root, 밝음=False):
    for yy in range(20, H, 40):
        D._추가(root, 'circle', cx=W, cy=yy, r=10, fill='#2a2f3a', opacity='.9')


def _노선(root, i, n, 이름, 밝음=False):
    """맨 아래 노란 노선: 장마다 같은 물결이 이어지고, 가운데 정류장 점 + 이름."""
    y = 1268
    band = PAPER if 밝음 else INK
    D._추가(root, 'rect', x=0, y=1180, width=W, height=170, fill=band, opacity='.0' if 밝음 else '0')
    d = f'M0 {y}' + ''.join(f' Q {x - 67.5} {y + (26 if (k % 2) else -26)} {x} {y}' for k, x in enumerate(range(135, W + 1, 135)))
    D._추가(root, 'path', d=d, fill='none', stroke=INK if 밝음 else LAMP, **{'stroke-width': '7', 'stroke-linecap': 'round'})
    D._추가(root, 'circle', cx=540, cy=y, r=22, fill=PAPER if not 밝음 else '#fff', stroke=INK if 밝음 else LAMP, **{'stroke-width': '7'})
    _글(root, 540, 1330, 이름, 28, INK if 밝음 else LAMP, '800', 'middle')
    _글(root, W - 64, 82, f'{i}/{n}', 30, INK if 밝음 else '#fff', '700', 'end')


def _머리(root, text, fill='#fff', x=64):
    _글(root, x, 82, text, 30, fill, '800')


def _짧게(c, place):
    return D._d이름(c, place)


def _시간칸말(c, s, r):
    slot = s.get('시간칸') or ''
    L = c['L']
    return {'낮': L('낮'), '점심': L('점심'), '저녁': L('저녁'), '밤': L('밤'), '숙박': L('숙박')}.get(slot, slot)


def _카드목록(scenes):
    """사진 있는 낮·밤 장소 + 점심 · 저녁 · (밤 카드에 숙박 한 줄). 순서는 코스 그대로."""
    out = []
    for i, s in enumerate(scenes):
        slot, place = s.get('시간칸'), str(s.get('장소', ''))
        if slot == '점심' or place.startswith('점심 자유시간'):
            if not any(k == '점심' and scenes[j].get('일차') == s.get('일차') for k, j in out):
                out.append(('점심', i))
        elif slot == '저녁' or place.startswith('저녁 고르기'):
            out.append(('저녁', i))
        elif slot == '숙박':
            continue
        elif D._v3장소사진(place)[0]:
            out.append(('장소', i))
    return out


def _표지(b, c, scenes, rows):
    root = _판()
    밤 = next((s for s in reversed(scenes) if s.get('시간칸') == '밤' and D._v3장소사진(s['장소'])[0]), None)
    href, credit = D._v3장소사진(밤['장소']) if 밤 else (D._표지배경(), '사진: 대구광역시 남구 · 공공누리 제1유형')
    _사진(root, href, 0, 0, W, H)
    _그라데이션(root, 'cv', [(0, INK, '.4'), ('.25', INK, '0'), ('.5', INK, '.55'), ('.78', INK, '.95')], 0, 0, W, H)
    _머리(root, c['L']('포롱이·여울이의 여행표'))
    # 12/03: 외국어판('One night' 등)은 한국어보다 길어 잘렸다 → 두 줄 모두 가장 긴 줄이 판 안에 들어가는 크기로
    둘째 = c['L']('하룻밤') if not c['당일'] else c['L']('하루')
    크기 = min(D._d맞춤(c['L']('대구'), 230, W - 128, 120), D._d맞춤(둘째, 230, W - 128, 120))
    _큰글(root, 64, 760, c['L']('대구'), 크기)
    _큰글(root, 64, 990, 둘째, 크기)
    첫 = next((_짧게(c, s['장소']) for s in scenes if s.get('시간칸') == '낮'), '')
    끝 = _짧게(c, 밤['장소']) if 밤 else ''
    기간 = c['L']('대구 하루 여행') if c['당일'] else c['L']('1박 2일 여행표')
    _글(root, 70, 1090, f"{첫} → {끝} · {기간}" if 첫 and 끝 else 기간, 40, '#fff', '700')
    if 공통.치킨후보(b):  # 저녁 후보에 치킨이 있을 때만 한 줄
        _글(root, 70, 1150, c['L'](공통.치킨줄), 34, LAMP, '800')
    _글(root, W - 64, 120, D._d출처(credit, c['code']), 18, '#fff', '500', 'end')
    return root, c['L']('출발')


def _안내판(b, c, scenes, rows):
    root = _판()
    _머리(root, c['L']('오늘의 노선'))
    _큰글(root, 64, 250, c['L']('어디서 내릴까'), 110)
    줄 = []
    for s, r in zip(scenes, rows):
        slot, place = s.get('시간칸'), str(s.get('장소', ''))
        if slot == '점심' or place.startswith('점심 자유시간'):
            줄.append((c['L']('점심'), (r.get('식사권역') or '') + ' ' + c['L']('주변') if r.get('식사권역') and '주변' not in r.get('식사권역') else (r.get('식사권역') or c['L']('자유')), c['L']('자유'), True))
        elif place.startswith('저녁 고르기'):
            줄.append((c['L']('저녁'), c['L']('후보 중 골라요'), c['L']('골라요'), True))
        elif slot == '숙박':
            줄.append((c['L']('숙박'), re.sub(r'^숙박\s*·\s*', '', place), c['L']('하룻밤'), True))
        else:
            줄.append((_시간칸말(c, s, r), _짧게(c, place), c['L']('산책') if slot == '밤' else c['L']('정차'), False))
    여러날 = len({(r or {}).get('일차') or 1 for r in rows}) > 1
    if 여러날:  # 둘째 날 이후 줄은 '다음 날' 한 줄로 묶어 표 높이를 지킨다
        첫날 = [z for z, r in zip(줄, rows) if (r.get('일차') or 1) == 1]
        다음 = [_짧게(c, s['장소']) for s, r in zip(scenes, rows) if (r.get('일차') or 1) > 1 and s.get('시간칸') == '낮']
        줄 = 첫날 + ([(c['L']('다음 날'), ' · '.join(다음), c['L']('도착'), False)] if 다음 else [])
    줄 = 줄[:9]
    tile = min(96, int((1150 - 320) / max(1, len(줄))) - 10)
    for k, (a, name, tag, 강조) in enumerate(줄):
        y = 320 + k * (tile + 10)
        for x, w, text, cls in [(64, 170, a, 'c'), (244, 592, name, 'n'), (846, 170, tag, 'c')]:
            D._추가(root, 'rect', x=x, y=y, width=w, height=tile, rx=8, fill='#18284a')
            D._추가(root, 'line', x1=x, y1=y + tile / 2, x2=x + w, y2=y + tile / 2, stroke=INK, opacity='.4')
            size = _맞춤(text, 40 if cls == 'n' else 32, w - 40, 20)
            fill = LAMP if (cls == 'c' and x == 846 and 강조) else ('#8d97b0' if cls == 'c' and x == 846 else '#fff')
            _글(root, x + (w / 2 if cls == 'c' else 24), y + tile / 2 + size * .36, text, size, fill, '800', 'middle' if cls == 'c' else 'start')
    return root, c['L']('노선 안내')


def _장소카드(b, c, s, r, 번째):
    root = _판()
    root.set('data-light', '1')
    href, credit = D._v3장소사진(s['장소'])
    _사진(root, href, 0, 0, W, 800)
    D._추가(root, 'rect', x=0, y=800, width=W, height=H - 800, fill=PAPER)
    for xx in range(0, W, 28):  # 절취 점선
        D._추가(root, 'rect', x=xx, y=798, width=14, height=4, fill=INK, opacity='.5')
    slot = s.get('시간칸')
    머리 = (c['L']('밤 도착') if slot == '밤' else c['L']('다음 날, {n}번째 정차', n=번째) if (r.get('일차') or 1) > 1 else c['L']('낮, {n}번째 정차', n=번째))
    _글(root, 64, 880, 머리, 32, BRICK, '800')
    name = _짧게(c, s['장소'])
    _큰글(root, 64, 1000, name, _맞춤(name, 130, W - 140), INK)
    head, body = D._원문(s, c['language'])
    _여러줄(root, 64, 1070, body or head, 34, W - 150, INK, 2)
    _글(root, W - 64, 770, D._d출처(credit, c['code']), 18, '#fff', '500', 'end')
    return root, name


def _점심카드(b, c, s, r):
    root = _판(LAMP)
    href, credit = D._v3장소사진('서문시장') if '서문시장' in str(r.get('식사권역')) else (None, '')
    if href:
        _사진(root, href, 0, 0, W, 760)
        _글(root, W - 64, 730, D._d출처(credit, c['code']), 18, '#fff', '500', 'end')
    else:
        D._추가(root, 'rect', x=0, y=0, width=W, height=760, fill=TEAL)
        _큰글(root, 64, 460, c['L']('점심 자유'), 150, LAMP)
    _글(root, 64, 840, c['L']('점심'), 32, INK, '800')
    _큰글(root, 64, 960, c['L']('내리고 싶은 곳에서'), 110, INK)
    권역 = r.get('식사권역') or ''
    _여러줄(root, 64, 1040, (권역 + c['L']('에서 자유롭게.') if 권역 else c['L']('자유롭게 골라요.')) + ' ' + c['L']('후보 식당을 골라도, 다른 곳에서 먹어도 돼요.'), 36, W - 150, INK, 2)
    return root, c['L']('점심 자유')


def _저녁카드(b, c, s, r):
    root = _판()
    _머리(root, c['L']('저녁 경유'))
    _큰글(root, 64, 260, c['L']('저녁은'), 120)
    _큰글(root, 64, 390, c['L']('골라 타요'), 120)
    meal = next((m for m in b.get('저녁후보') or [] if m.get('day', 1) == ((r or {}).get('일차') or 1)), None)
    후보 = (meal or {}).get('후보') or []
    치킨 = any(x.get('치킨') for x in 후보)
    # 도장
    cx, cy = 870, 250
    D._추가(root, 'circle', cx=cx, cy=cy, r=120, fill='none', stroke=LAMP, **{'stroke-width': '6'})
    D._추가(root, 'circle', cx=cx, cy=cy, r=98, fill='none', stroke=LAMP, **{'stroke-width': '2', 'stroke-dasharray': '6 8'})
    _글(root, cx, cy - 34, c['L']('저녁 경유'), 26, LAMP, '800', 'middle')
    _큰글(root, cx, cy + 30, c['L']('치킨') if 치킨 else c['L']('대구'), 64, LAMP, 'middle')
    _글(root, cx, cy + 74, c['L']('대구') if 치킨 else '', 24, LAMP, '700', 'middle')
    줄 = [c['L']('치킨도, 다른 대구 음식도 후보에 있어요.') if 치킨 else c['L']('대구 음식 후보 중에서 골라요.'),
          c['L']('다른 곳에서 먹어도 돼요.'),
          c['L']('후보는 여행 안내 화면에서 미리 골라요.')]
    y = 560
    for k, text in enumerate(줄):
        D._추가(root, 'rect', x=64, y=y, width=W - 150, height=150, rx=12, fill=PAPER)
        D._추가(root, 'rect', x=64, y=y, width=150, height=150, rx=12, fill=BRICK if k == 0 else TEAL)
        _큰글(root, 139, y + 96, ['1', '2', '3'][k], 64, '#fff', 'middle')
        _여러줄(root, 240, y + 70, text, 36, W - 330, INK, 2, '800', 1.35)
        y += 175
    if 후보:
        _글(root, 64, 1130, c['L']('후보 {n}곳 · 식사는 각자 결제 · 메뉴와 영업은 방문 전에 확인', n=len(후보)), 26, '#c9cfdd', '500')
    return root, c['L']('저녁 경유')


def _밤카드(b, c, s, r, 숙박):
    root, name = _장소카드(b, c, s, r, 0)
    if 숙박:
        _글(root, 64, 1160, c['L']('오늘 밤은 {곳}에서 하룻밤', 곳=숙박) + ' → ' + c['L']('다음 날도 이어져요'), 32, BRICK, '800')
    return root, c['L']('밤 도착')


def SNS(b, language, scenes, rows):
    c = D._d조건(b, language)
    c['language'] = language
    pages = [_표지(b, c, scenes, rows), _안내판(b, c, scenes, rows)]
    숙박s = {(r.get('일차') or 1): re.sub(r'^숙박\s*·\s*', '', str(s.get('장소', '')))
            for s, r in zip(scenes, rows) if s.get('시간칸') == '숙박'}
    번째, 지난날 = 0, 1
    카드 = []
    for kind, i in _카드목록(scenes):
        s, r = scenes[i], (rows[i] if i < len(rows) else {}) or {}
        if kind == '점심':
            카드.append(_점심카드(b, c, s, r))
        elif kind == '저녁':
            카드.append(_저녁카드(b, c, s, r))
        elif s.get('시간칸') == '밤':
            카드.append(_밤카드(b, c, s, r, 숙박s.get(r.get('일차') or 1)))
        else:
            if (r.get('일차') or 1) != 지난날:
                번째, 지난날 = 0, (r.get('일차') or 1)
            번째 += 1
            카드.append(_장소카드(b, c, s, r, 번째))
    pages += 카드[:최대 - 2]
    n = len(pages)
    out = []
    for k, (root, 이름) in enumerate(pages, 1):
        밝음 = root[0].get('fill') == LAMP or root.attrib.pop('data-light', None) == '1'
        _노선(root, k, n, 이름, 밝음)
        if k < n:
            _절취선(root)
        out.append(root)
    return out
