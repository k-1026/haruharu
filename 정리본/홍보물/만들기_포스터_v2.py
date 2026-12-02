# 포스터 A3 세로 v4 — 11/30 확정 코스 · 3칸(제목 / 걷는 길 / 밤 산책) · 점심 · 저녁 이야기 없음(12/2 팀 합의) · QR 없음
# 실행: python 만들기_포스터_v2.py → 포스터_A3_세로_시안_v4.svg
from 코스_1130 import *

W, H, M = 1000, 1414, 56   # A3 비율. 1mm ≈ 3.37px → 안전 여백 15mm ≈ 51px
s = []

# ① 제목 + 한 줄 약속 + 큰 캐릭터(이 포스터에서 한 번만)
s += [f'<rect x="{M}" y="56" width="210" height="44" rx="22" fill="{ORANGE}"/>',
      t(M + 105, 86, "대구 중구 · 1박 2일", 20, "#fff", 700, "middle"),
      t(M, 172, "포롱이와 여울이의", 56, INK, 700),
      t(M, 240, "대구 탐험", 56, INK, 700),
      t(M, 292, "골목과 성당, 기념관을 걷고", 24, INK),
      t(M, 326, "밤엔 동성로를 산책해요", 24, INK),
      f'<image href="{img("캐릭터_낮_크로스백.webp")}" x="600" y="40" width="345" height="290" preserveAspectRatio="xMidYMid meet"/>']

# ② 걷는 길: DAY 1 은 ㄹ자 두 줄, DAY 2 는 아래 한 줄
y0, ch = 360, 760
s += [f'<rect x="{M}" y="{y0}" width="{W - 2 * M}" height="{ch}" rx="28" fill="#fff" stroke="{LINE}" stroke-width="2"/>',
      t(M + 32, y0 + 54, "이렇게 걸어요", 30, INK, 700),
      t(M + 236, y0 + 54, "DAY 1", 22, ORANGE, 700)]
day1 = [c for c in 코스 if c[0] == 1 and c[5] != "숙박"]
r1, r2 = y0 + 200, y0 + 450
pos = [(170, r1), (480, r1), (790, r1), (790, r2), (480, r2), (170, r2)]
s.append(f'<path d="M170 {r1} H790 C925 {r1} 925 {r2} 790 {r2} H480" fill="none" stroke="{ORANGE}" stroke-width="6" stroke-linecap="round"/>')
s.append(f'<path d="M480 {r2} H170" stroke="{NAVY}" stroke-width="6" stroke-linecap="round"/>')
for (x, y), (_, tm, name, sub, ic, kind) in zip(pos, day1):
    ring = stop_color(kind)
    s += [f'<circle cx="{x}" cy="{y}" r="54" fill="#fff" stroke="{ring if ring != "#fff" else ORANGE}" stroke-width="4"/>',
          icon(ic, x - 42, y - 42, 84),
          f'<rect x="{x - 32}" y="{y - 96}" width="64" height="28" rx="14" fill="{NAVY if kind == "밤" else CREAM}"/>',
          t(x, y - 76, tm, 16, "#fff" if kind == "밤" else INK, 700, "middle"),
          t(x, y + 92, name, 24 if len(name) < 8 else 21, INK, 700, "middle"),
          t(x, y + 118, sub, 16, GRAY, 400, "middle")]
# DAY 2: 숙소 → 약령시 → 점심
yd = r2 + 230
s += [f'<line x1="{M + 32}" y1="{yd - 54}" x2="{W - M - 32}" y2="{yd - 54}" stroke="{LINE}" stroke-width="2"/>',
      t(M + 32, yd + 7, "DAY 2", 22, ORANGE, 700)]
x = M + 110
for _, tm, name, sub, ic, kind in [c for c in 코스 if c[5] == "숙박"] + [c for c in 코스 if c[0] == 2]:
    s += [icon(ic, x, yd - 26, 52), t(x + 58, yd - 2, name, 19, INK, 700), t(x + 58, yd + 22, sub, 14, GRAY)]
    x += 262
    if x < W - M - 100:
        s.append(t(x - 16, yd + 6, "›", 26, ORANGE, 700, "middle"))

# ③ 밤 산책 (남색 띠 · 큰 캐릭터 없이 별과 아이콘만)
y2 = y0 + ch + 26
s += [f'<rect x="{M}" y="{y2}" width="{W - 2 * M}" height="150" rx="28" fill="{NAVY}"/>',
      *[f'<circle cx="{cx}" cy="{y2 + cy}" r="{r}" fill="{YEL}" opacity=".8"/>' for cx, cy, r in
        [(760, 34, 3), (820, 70, 2), (880, 30, 4), (720, 116, 2), (900, 118, 3)]],
      icon("night", M + 26, y2 + 28, 94),
      t(M + 140, y2 + 62, "해가 지면, 동성로 밤 산책", 34, "#fff", 700),
      t(M + 140, y2 + 98, "불빛 거리를 천천히 걸으며 하루를 마무리해요", 20, "#e4e7f1"),
      t(M + 140, y2 + 128, "숙소는 중구 도심에서 직접 골라요", 17, YEL)]

# 손님 안내 (작게)
s += [t(M, H - 30, 안내, 15, GRAY)]

out = HERE / f"포스터_A3_세로_시안_v4{SUF}.svg"
out.write_text(svg(W, H, s), encoding="utf-8")
print(out)
