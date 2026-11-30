# 포스터 A3 세로 v3 — 11/30 확정 코스 · 4칸(제목 / 걷는 길 / 저녁 고르기 / 밤 산책) · QR · 제작 메모 없음
# 실행: python 만들기_포스터_v2.py → 포스터_A3_세로_시안_v3.svg
from 코스_1130 import *

W, H, M = 1000, 1414, 56   # A3 비율. 1mm ≈ 3.37px → 안전 여백 15mm ≈ 51px
s = []

# ① 제목 + 한 줄 약속 + 큰 캐릭터(이 포스터에서 한 번만)
s += [f'<rect x="{M}" y="56" width="210" height="44" rx="22" fill="{ORANGE}"/>',
      t(M + 105, 86, "대구 중구 · 1박 2일", 20, "#fff", 700, "middle"),
      t(M, 172, "포롱이와 여울이의", 56, INK, 700),
      t(M, 240, "대구 탐험", 56, INK, 700),
      t(M, 292, "골목과 성당, 기념관을 걷고", 24, INK),
      t(M, 326, "저녁은 골라 먹고, 밤엔 동성로를 산책해요", 24, INK),
      f'<image href="{img("캐릭터_낮_크로스백.webp")}" x="600" y="40" width="345" height="290" preserveAspectRatio="xMidYMid meet"/>']

# ② 걷는 길: DAY 1 은 ㄹ자 두 줄, DAY 2 는 아래 한 줄
y0, ch = 360, 565
s += [f'<rect x="{M}" y="{y0}" width="{W - 2 * M}" height="{ch}" rx="28" fill="#fff" stroke="{LINE}" stroke-width="2"/>',
      t(M + 32, y0 + 50, "이렇게 걸어요", 28, INK, 700),
      t(M + 222, y0 + 50, "DAY 1", 20, ORANGE, 700)]
day1 = [c for c in 코스 if c[0] == 1 and c[5] != "숙박"]
r1, r2 = y0 + 150, y0 + 350
pos = [(170, r1), (480, r1), (790, r1), (790, r2), (480, r2), (170, r2)]
s.append(f'<path d="M170 {r1} H790 C925 {r1} 925 {r2} 790 {r2} H480" fill="none" stroke="{ORANGE}" stroke-width="6" stroke-linecap="round"/>')
s.append(f'<path d="M480 {r2} H170" stroke="{NAVY}" stroke-width="6" stroke-linecap="round"/>')
for (x, y), (_, tm, name, sub, ic, kind) in zip(pos, day1):
    ring = stop_color(kind)
    dash = ' stroke-dasharray="6 5"' if kind == "자유" else ""
    s += [f'<circle cx="{x}" cy="{y}" r="46" fill="#fff" stroke="{ring if ring != "#fff" else ORANGE}" stroke-width="4"{dash}/>',
          icon(ic, x - 36, y - 36, 72),
          f'<rect x="{x - 30}" y="{y - 84}" width="60" height="26" rx="13" fill="{NAVY if kind == "밤" else CREAM}"/>',
          t(x, y - 65, tm, 15, "#fff" if kind == "밤" else INK, 700, "middle"),
          t(x, y + 76, name, 21, INK, 700, "middle"),
          t(x, y + 100, sub, 15, GRAY, 400, "middle")]
# DAY 2: 숙소 → 약령시 → 점심
yd = r2 + 172
s += [f'<line x1="{M + 32}" y1="{yd - 46}" x2="{W - M - 32}" y2="{yd - 46}" stroke="{LINE}" stroke-width="2"/>',
      t(M + 32, yd + 7, "DAY 2", 20, ORANGE, 700)]
x = M + 120
for _, tm, name, sub, ic, kind in [c for c in 코스 if c[5] == "숙박"] + [c for c in 코스 if c[0] == 2]:
    s += [icon(ic, x, yd - 24, 48), t(x + 58, yd - 2, name, 18, INK, 700), t(x + 58, yd + 20, sub, 13, GRAY)]
    x += 270
    if x < W - M - 100:
        s.append(t(x - 26, yd + 6, "›", 26, ORANGE, 700, "middle"))

# ③ 저녁 고르기 (후보 3곳은 같은 크기) + 치킨 이야기(치킨집이 후보에 있을 때만)
y1 = y0 + ch + 26
s += [t(M, y1 + 34, "저녁은 골라요", 30, INK, 700),
      t(M, y1 + 64, "후보 중 하나, 다른 곳도 좋아요", 17, GRAY),
      say(560, y1, "p", ["배고파! 오늘 저녁은 뭘 먹지?"], 17, dark=False)]
cw = (W - 2 * M - 2 * 18) / 3
for i, (name, food, ic, walk) in enumerate(저녁):
    cx, cy = M + i * (cw + 18), y1 + 86
    s += [f'<rect x="{cx}" y="{cy}" width="{cw}" height="94" rx="20" fill="#fff" stroke="{ORANGE if ic == "chicken" else LINE}" stroke-width="2"/>',
          icon(ic, cx + 16, cy + 15, 64),
          t(cx + 92, cy + (34 if roman(name) else 42), name, 19 if len(name) < 8 else 17, INK, 700),
          t(cx + 92, cy + 56, roman(name), 12, GRAY),   # 일본어판만: 상호 로마자
          t(cx + 92, cy + (78 if roman(name) else 68), f"동성로까지 걸어서 약 {walk}분", 14, GRAY)]
s.append(say(M, y1 + 194, "y", [L(x).replace("\n", "") for x in 치킨이야기], 17))  # 포스터는 폭이 넓어 두 줄

# ④ 밤 산책 (남색 띠 · 큰 캐릭터 없이 별과 아이콘만)
y2 = y1 + 282
s += [f'<rect x="{M}" y="{y2}" width="{W - 2 * M}" height="124" rx="28" fill="{NAVY}"/>',
      *[f'<circle cx="{cx}" cy="{y2 + cy}" r="{r}" fill="{YEL}" opacity=".8"/>' for cx, cy, r in
        [(760, 30, 3), (820, 62, 2), (880, 26, 4), (720, 98, 2), (900, 100, 3)]],
      icon("night", M + 26, y2 + 22, 80),
      t(M + 130, y2 + 52, "저녁 다음, 동성로 밤 산책", 32, "#fff", 700),
      t(M + 130, y2 + 86, "불빛 거리를 천천히 걸으며 하루를 마무리해요", 19, "#e4e7f1"),
      t(M + 130, y2 + 110, "숙소는 중구 도심에서 직접 골라요", 16, YEL)]

# 손님 안내 · 출처 (작게)
s += [t(M, H - 40, 안내, 14, GRAY), t(M, H - 18, 치킨출처, 12, GRAY)]

out = HERE / f"포스터_A3_세로_시안_v3{SUF}.svg"
out.write_text(svg(W, H, s), encoding="utf-8")
print(out)
