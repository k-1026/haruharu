# 카드뉴스 02 소개 · 03 하루 흐름 카드 (1080×1350, 만들기_저녁엔딩카드.py와 같은 색 · 글꼴 · 여백)
# 사용: python 만들기_소개코스카드.py <저장소 루트>
# - 코스 순서 · 장소 · 일차는 넣지 않는다: 코스는 앱 결과로 정해짐 (2026-11-30 사용자)
# - 02 = '이런 여행이에요'(11/30 사용자, 1안 + 3안): 고르기(저녁 · 밤 산책) + "저녁은 정해 주지 않아요, 후보 중에 골라요".
#   '누구와'(대상)는 앱 결과마다 달라 넣지 않음, '미리 보기'(구매자 지도)는 판매 조건 전이라 뺌. 숙소 · 가격 · 포함 혜택도 미정이라 넣지 않음
# - 03 = 하루 흐름 4칸(낮 관광 → 점심 자유 → 저녁 고르기 → 밤 산책), 사용자 선택 11/30
import base64, io, sys
from pathlib import Path
from PIL import Image

ROOT = Path(sys.argv[1])
DIR = ROOT / '정리본/홍보물/SNS카드뉴스_원고코스'
CH = ROOT / '홍보물/캐릭터_이미지'
NAVY, CREAM, YELLOW = '#273251', '#fff8ea', '#ffc93c'
F = "font-family:'Malgun Gothic','Noto Sans KR',sans-serif"
M = 64


def b64(path, width):
    im = Image.open(path)
    if im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    buf = io.BytesIO(); im.save(buf, 'WEBP', quality=88)
    return 'data:image/webp;base64,' + base64.b64encode(buf.getvalue()).decode(), im.size


def text(x, y, s, size, fill, weight=700, anchor='start'):
    return f'<text x="{x}" y="{y}" text-anchor="{anchor}" style="{F};font-size:{size}px;font-weight:{weight}" fill="{fill}">{s}</text>'


HEAD = '''<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="1350" viewBox="0 0 1080 1350" role="img"><title>{title}</title>
<defs><filter id="sh" x="-10%" y="-10%" width="120%" height="130%"><feDropShadow dx="0" dy="8" stdDeviation="10" flood-color="#0b1022" flood-opacity=".45"/></filter></defs>
<rect width="1080" height="1350" fill="{NAVY}"/>'''


def pill(x, y, label):
    """줄 이름표(노랑 바탕 남색 글씨, 08 저녁 카드의 '어디 · 무엇' 라벨과 같은 모양)"""
    w = 40 + 30 * len(label)
    return (f'<rect x="{x}" y="{y}" width="{w}" height="52" rx="26" fill="{YELLOW}"/>'
            + text(x + w / 2, y + 37, label, 30, NAVY, anchor='middle'))


def intro():
    ch, (cw, chh) = b64(CH / 'A_둘_낮.png', 900)
    w = 1080 - 2 * M
    s = [HEAD.format(title='대구 하루 여행', NAVY=NAVY),
         f'<rect x="{M}" y="{M}" width="500" height="104" rx="14" fill="{YELLOW}" filter="url(#sh)"/>',
         text(M + 32, M + 76, '대구 하루 여행', 64, NAVY),
         text(M, 300, '이런 여행이에요', 68, CREAM),
         # 정보 한 줄 = 08 카드처럼 크림 상자 + 남색 라벨. '미리 보기'(구매자 지도)는 판매 조건 전이라 뺌 (11/30 사용자)
         f'<rect x="{M}" y="350" width="{w}" height="112" rx="24" fill="{CREAM}" filter="url(#sh)"/>',
         f'<rect x="{M+32}" y="378" width="132" height="56" rx="28" fill="{NAVY}"/>',
         text(M + 98, 417, '고르기', 30, '#fff', anchor='middle'),
         text(M + 196, 422, '저녁 · 밤 산책', 44, NAVY),
         text(M, 572, '저녁은 정해 주지 않아요,', 52, YELLOW),
         text(M, 642, '후보 중에 골라요', 52, YELLOW),
         f'<image href="{ch}" x="{M}" y="700" width="{w}" height="586" preserveAspectRatio="xMidYMid meet"/>',
         '</svg>']
    return ''.join(s)


def icon(kind, x, y):
    """남색 단색 도형 아이콘(지름 약 50px), 노란 원 위에 얹는다"""
    if kind == 'sun':
        rays = ''.join(f'<line x1="{x}" y1="{y-20}" x2="{x}" y2="{y-29}" transform="rotate({d} {x} {y})"/>' for d in range(0, 360, 45))
        return f'<g stroke="{NAVY}" stroke-width="5" stroke-linecap="round">{rays}</g><circle cx="{x}" cy="{y}" r="13" fill="{NAVY}"/>'
    if kind == 'bowl':
        return (f'<path d="M{x-26} {y-2} H{x+26} A26 24 0 0 1 {x-26} {y-2} Z" fill="{NAVY}"/>'
                f'<g stroke="{NAVY}" stroke-width="5" stroke-linecap="round"><line x1="{x-2}" y1="{y-8}" x2="{x+16}" y2="{y-30}"/><line x1="{x+8}" y1="{y-8}" x2="{x+26}" y2="{y-30}"/></g>')
    if kind == 'leg':
        return (f'<g transform="rotate(-45 {x} {y})"><ellipse cx="{x}" cy="{y-8}" rx="17" ry="20" fill="{NAVY}"/>'
                f'<rect x="{x-4}" y="{y+6}" width="8" height="18" fill="{NAVY}"/>'
                f'<circle cx="{x-6}" cy="{y+26}" r="6" fill="{NAVY}"/><circle cx="{x+6}" cy="{y+26}" r="6" fill="{NAVY}"/></g>')
    return f'<circle cx="{x-2}" cy="{y}" r="22" fill="{NAVY}"/><circle cx="{x+9}" cy="{y-8}" r="19" fill="{YELLOW}"/>'  # moon


def flow():
    rows = [('sun', '낮 관광', '대구 관광을 충분히 즐겨요'),
            ('bowl', '점심', '자유시간 · 주변에서 골라요'),
            ('leg', '저녁 고르기', '치킨 포함 후보 중 골라요 · 다른 곳도 좋아요'),
            ('moon', '밤 산책', '별랜턴을 켜고 밤 산책도 골라요')]
    s = [HEAD.format(title='하루 흐름', NAVY=NAVY),
         f'<rect x="{M}" y="{M}" width="760" height="104" rx="14" fill="{YELLOW}" filter="url(#sh)"/>',
         text(M + 32, M + 76, '하루는 이렇게 흘러가요', 64, NAVY)]
    # 세로 타임라인 1줄로 4칸을 잇는다(순서 = 시간대, 장소 순서 아님). 이모지 대신 남색 · 노랑 도형 아이콘 (11/30 디자인 점검)
    X, Y0, GAP = M + 46, 290, 170
    s.append(f'<line x1="{X}" y1="{Y0}" x2="{X}" y2="{Y0 + 3*GAP}" stroke="{YELLOW}" stroke-width="6"/>')
    for i, (ico, name, what) in enumerate(rows):
        y = Y0 + i * GAP
        s += [f'<circle cx="{X}" cy="{y}" r="46" fill="{YELLOW}" stroke="{NAVY}" stroke-width="8"/>', icon(ico, X, y),
              text(X + 86, y - 6, name, 48, CREAM),
              text(X + 86, y + 42, what, 32, CREAM, 400)]
    # 여울이 = 사실 말풍선(남색 바탕 흰 글씨, 크림 테두리)
    ch, (cw, chh) = b64(CH / 'E_여울이_낮.png', 480)
    cw, chh = cw * 0.5, chh * 0.5
    cx, cy = 1080 - M - cw, 1350 - 120 - chh
    bw, bh = 400, 128
    bx, by = cx - bw - 20, cy + chh / 2 - bh / 2
    ty = by + bh / 2
    s += [f'<image href="{ch}" x="{cx:.0f}" y="{cy:.0f}" width="{cw:.0f}" height="{chh:.0f}"/>',
          f'<g filter="url(#sh)"><rect x="{bx:.0f}" y="{by:.0f}" width="{bw}" height="{bh}" rx="34" fill="{NAVY}" stroke="{CREAM}" stroke-width="5"/>'
          f'<path d="M{bx+bw-2:.0f} {ty-18:.0f} L{bx+bw+32:.0f} {ty+6:.0f} L{bx+bw-2:.0f} {ty+20:.0f} Z" fill="{NAVY}" stroke="{CREAM}" stroke-width="5" stroke-linejoin="round"/>'
          f'<rect x="{bx+bw-8:.0f}" y="{ty-16:.0f}" width="8" height="34" fill="{NAVY}"/>'
          + text(bx + bw / 2, by + 56, '장소와 순서는', 34, '#fff', anchor='middle')
          + text(bx + bw / 2, by + 100, '상품마다 달라.', 34, '#fff', anchor='middle') + '</g>',
          text(M, 1350 - 104, '점심 · 저녁은 각자 골라 결제해요', 34, CREAM, 400),
          text(M, 1350 - M, '하루 흐름: 앱 코스 구성 원칙(점심 자유시간 · 저녁 선택형 후보)', 24, CREAM, 400),
          '</svg>']
    return ''.join(s)


for name, fn in (('02_소개_v2', intro), ('03_하루흐름', flow)):
    out = DIR / f'{name}.svg'
    out.write_text(fn(), encoding='utf-8')
    print(out)
