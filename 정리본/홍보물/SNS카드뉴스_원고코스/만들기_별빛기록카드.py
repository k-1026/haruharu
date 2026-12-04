# 카드뉴스 09 별빛 탐험 기록 — 결정 2(별빛 기록 카드 유지, 11/30) · 12/1 사용자: "별 모으기만"(프로필 · 링크 안내 없음), 11/30 확정 코스
# 별은 밤 칸에서만(앱 stampEligible). 11/30 코스의 밤 칸 = 동성로 밤 산책 1곳. 앱은 밤 칸 수만큼 별 칸을 그리면 된다
# 색 3가지(남색 · 크림 · 노랑), 안전 여백 64px, 본문 32px 이상 (2-5). 포롱이 말풍선 = 4단계 검증 문구(감탄)
# 사용: python 만들기_별빛기록카드.py → 09_별빛기록.svg
import base64, pathlib

DIR = pathlib.Path(__file__).parent
HONG = DIR.parent
NAVY, CREAM, YELLOW = '#273251', '#fff8ea', '#ffc93c'
F = "font-family:'Malgun Gothic','Noto Sans KR',sans-serif"
M = 64
밤칸 = ['동성로 밤 산책']   # 확정 코스의 밤 칸 이름


def data(path, kind):
    return f'data:{kind};base64,' + base64.b64encode(path.read_bytes()).decode()


def text(x, y, s, size, fill, weight=700, anchor='start'):
    return f'<text x="{x}" y="{y}" text-anchor="{anchor}" style="{F};font-size:{size}px;font-weight:{weight}" fill="{fill}">{s}</text>'


def star(cx, cy, r, fill):
    import math
    pts = ' '.join(f'{cx + (r if i % 2 == 0 else r * .45) * math.sin(i * math.pi / 5):.1f},'
                   f'{cy - (r if i % 2 == 0 else r * .45) * math.cos(i * math.pi / 5):.1f}' for i in range(10))
    return f'<polygon points="{pts}" fill="{fill}"/>'


s = ['<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="1350" viewBox="0 0 1080 1350" role="img"><title>별빛 탐험 기록</title>',
     '<defs><filter id="sh" x="-10%" y="-10%" width="120%" height="130%"><feDropShadow dx="0" dy="8" stdDeviation="10" flood-color="#0b1022" flood-opacity=".45"/></filter>',
     f'<radialGradient id="glow"><stop offset="0" stop-color="{YELLOW}" stop-opacity=".35"/><stop offset="1" stop-color="{YELLOW}" stop-opacity="0"/></radialGradient></defs>',
     f'<rect width="1080" height="1350" fill="{NAVY}"/>',
     *[star(x, y, r, CREAM) for x, y, r in [(150, 330, 9), (930, 300, 12), (880, 760, 8), (190, 720, 7), (980, 560, 6), (110, 520, 6)]],
     f'<rect x="{M}" y="{M}" width="560" height="104" rx="14" fill="{YELLOW}" filter="url(#sh)"/>',
     text(M + 32, M + 76, '별빛 탐험 기록', 64, NAVY),
     text(M, 250, '밤 산책을 하면 별을 하나 모아요', 40, CREAM, 400)]

# 별 칸: 밤 칸 수만큼 가운데 정렬 (지금은 1칸)
n = len(밤칸)
r = 170 if n == 1 else 120
gap = (1080 - 2 * M) / n
for i, name in enumerate(밤칸):
    cx, cy = M + gap * (i + .5), 540
    s += [f'<circle cx="{cx}" cy="{cy}" r="{r + 90}" fill="url(#glow)"/>',
          f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{YELLOW}" stroke-width="6" stroke-dasharray="18 14"/>',
          star(cx, cy, r * .62, YELLOW),
          text(cx, cy + r + 66, name, 44, YELLOW, anchor='middle')]

for i, rule in enumerate(['밤 일정에서만 모아요', '식당 이용 · 구매와 상관없어요', '나만의 기록이에요 · 인증은 아니에요']):
    y = 860 + i * 84
    s += [f'<rect x="{M}" y="{y}" width="{1080 - 2 * M}" height="68" rx="34" fill="{CREAM}"/>',
          star(M + 46, y + 34, 18, YELLOW), text(M + 84, y + 46, rule, 32, NAVY, 400)]

face = data(HONG.parent / '랜딩_이미지' / '얼굴_포롱이.webp', 'image/webp')
by = 1128
s += [f'<image href="{face}" x="{M}" y="{by - 10}" width="120" height="120"/>',
      f'<g filter="url(#sh)"><path d="M{M + 136} {by + 46} L{M + 160} {by + 32} L{M + 160} {by + 60} Z" fill="{CREAM}"/>'
      f'<rect x="{M + 158}" y="{by}" width="680" height="96" rx="40" fill="{CREAM}"/></g>',
      text(M + 498, by + 60, '불빛이 반짝반짝! 어디부터 걸어 볼까?', 34, NAVY, anchor='middle'),
      '</svg>']

out = DIR / '09_별빛기록.svg'
out.write_text(''.join(s), encoding='utf-8')
print(out)
