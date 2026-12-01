# 스탬프북 A5 v3 (구매자 물품) — 11/30 확정 코스 · 왼쪽: 걷는 길 / 오른쪽: 다녀온 곳 체크(낮) + 밤 스탬프(밤 칸만) + 내가 고른 저녁 · 밤
# 스탬프는 밤 칸만(앱 stampEligible · 야간스탬프_운영검토 11/29). 인증 방법 미정이지만 손님용엔 "정해지면 안내"도 안 씀(12/1, 09 카드와 같게). QR · 판매 · 혜택 문구 없음
# 실행: python 만들기_스탬프북_v2.py → 스탬프북_A5_구매자용_시안_v3.svg (A5 펼침 2면)
from 코스_1130 import *

K = 4                        # 1mm = 4px. A5 한 면 148×210mm = 592×840px
PW, PH, S = 148 * K, 210 * K, 8 * K   # 안전 여백 8mm
TOP = 60
W, H = PW * 2 + 80, TOP + PH + 40


두줄 = {"국채보상운동기념관": ("국채보상운동", "기념관"), "약령시 한의약박물관": ("약령시", "한의약박물관"), "동성로 밤 산책": ("동성로", "밤 산책")}


def box(x, y, label, size=17):
    return [f'<rect x="{x}" y="{y - 18}" width="22" height="22" rx="5" fill="#fff" stroke="{NAVY}" stroke-width="2"/>',
            t(x + 32, y, label, size)]


s = [t(40, 36, "스탬프북 A5 · 펼친 면 (왼쪽 · 오른쪽)", 18, INK, 700)]

# ── 왼쪽 면: 제목 + 걷는 길(포스터와 같은 ㄹ자) + DAY 2
x, y = 40, TOP
s += [f'<rect x="{x}" y="{y}" width="{PW}" height="{PH}" fill="{CREAM}"/>',
      t(x + S, y + 70, "포롱이와 여울이의", 22, INK, 700),
      t(x + S, y + 112, "대구 탐험 스탬프북", 34, INK, 700),
      say(x + S, y + 140, "y", ["지도는 내가 챙길게. 순서대로 가 보자!"], 16)]
day1 = [c for c in 코스 if c[0] == 1 and c[5] != "숙박"]
c1, c2, c3 = x + 100, x + PW / 2, x + PW - 100
r1, r2 = y + 320, y + 510
s += [f'<path d="M{c1} {r1} H{c3} C{c3 + 70} {r1} {c3 + 70} {r2} {c3} {r2} H{c2}" fill="none" stroke="{ORANGE}" stroke-width="5" stroke-linecap="round"/>',
      f'<path d="M{c2} {r2} H{c1}" stroke="{NAVY}" stroke-width="5" stroke-linecap="round"/>']
for (cx, cy), (_, tm, name, sub, ic, kind) in zip([(c1, r1), (c2, r1), (c3, r1), (c3, r2), (c2, r2), (c1, r2)], day1):
    ring = stop_color(kind)
    dash = ' stroke-dasharray="5 4"' if kind == "자유" else ""
    s += [f'<circle cx="{cx}" cy="{cy}" r="38" fill="#fff" stroke="{ring if ring != "#fff" else ORANGE}" stroke-width="3"{dash}/>',
          icon(ic, cx - 30, cy - 30, 60),
          t(cx, cy - 50, tm, 14, NAVY if kind == "밤" else ORANGE, 700, "middle"),
          *[t(cx, cy + 64 + j * 20, ln, 17, INK, 700, "middle") for j, ln in enumerate(두줄.get(name, (name,)))]]
s += [f'<line x1="{x + S}" y1="{r2 + 130}" x2="{x + PW - S}" y2="{r2 + 130}" stroke="{LINE}" stroke-width="2"/>',
      t(x + S, r2 + 172, "DAY 2", 18, ORANGE, 700)]
xx = x + S + 76
for _, tm, name, sub, ic, kind in [c for c in 코스 if c[5] == "숙박"] + [c for c in 코스 if c[0] == 2]:
    s += [icon(ic, xx, r2 + 146, 40), t(xx + 46, r2 + 172, name if len(name) < 8 else "약령시 박물관", 14, INK, 700)]
    xx += 152
s += [t(x + S, r2 + 225, "숙소는 중구 도심에서 직접 골라요 · 점심은 후보 중 골라요", 14, GRAY),
      t(x + S, y + PH - 28, "그림 길이에요 · 실제 거리 · 방향과 달라요 · 실제 길은 지도 앱에서 확인해요", 12, GRAY)]

# ── 오른쪽 면
x = 40 + PW
s += [f'<rect x="{x}" y="{y}" width="{PW}" height="{PH}" fill="#fff"/>',
      f'<line x1="{x}" y1="{y}" x2="{x}" y2="{y + PH}" stroke="#e5d9c4" stroke-width="2" stroke-dasharray="6 6"/>',
      t(x + S, y + 60, "다녀온 곳 체크", 26, INK, 700),
      t(x + S, y + 86, "낮에 들른 곳을 표시하는 내 메모예요", 14, GRAY)]
for i, (_, tm, name, sub, ic, kind) in enumerate([c for c in 코스 if c[5] == "장소"]):
    bx, by = x + S + (i % 2) * 264, y + 110 + (i // 2) * 80
    s += [f'<rect x="{bx}" y="{by}" width="250" height="66" rx="14" fill="{CREAM}" stroke="{LINE}" stroke-width="2"/>',
          icon(ic, bx + 10, by + 9, 48),
          *[t(bx + 66, by + 30 + j * 20, ln, 16, INK, 700) for j, ln in enumerate(두줄.get(name, (name,)))],
          t(bx + 66, by + 52, f"DAY {_} · {tm}", 13, GRAY) if name not in 두줄 else "",
          f'<rect x="{bx + 214}" y="{by + 22}" width="24" height="24" rx="5" fill="#fff" stroke="{NAVY}" stroke-width="2"/>']

# 밤 스탬프 (밤 칸 = 동성로)
ny = y + 290
s += [f'<rect x="{x + S}" y="{ny}" width="{PW - 2 * S}" height="190" rx="22" fill="{NAVY}"/>',
      icon("night", x + S + 22, ny + 24, 56),
      t(x + S + 92, ny + 50, "밤 스탬프", 24, YEL, 700),
      t(x + S + 92, ny + 76, "동성로 밤 산책", 16, "#fff"),
      t(x + S + 22, ny + 120, "밤 일정에서만 찍어요", 15, "#fff"),
      t(x + S + 22, ny + 146, "식당 이용 · 구매와 상관없어요", 15, "#fff"),
      f'<circle cx="{x + PW - S - 90}" cy="{ny + 95}" r="68" fill="none" stroke="{YEL}" stroke-width="3" stroke-dasharray="8 7"/>']

# 내가 고른 저녁 · 밤
dy = y + 505
s += [f'<rect x="{x + S}" y="{dy}" width="{PW - 2 * S}" height="290" rx="22" fill="{CREAM}" stroke="{ORANGE}" stroke-width="2"/>',
      t(x + S + 22, dy + 42, "내가 고른 저녁 · 밤", 22, INK, 700),
      t(x + S + 22, dy + 80, "저녁", 16, ORANGE, 700)]
for i, (name, *_ ) in enumerate(저녁):
    s += box(x + S + 22 + (i % 2) * 250, dy + 112 + (i // 2) * 36, name, 16) + [t(x + S + 54 + (i % 2) * 250, dy + 128 + (i // 2) * 36, roman(name), 11, GRAY)]
s += box(x + S + 272, dy + 148, "다른 곳 :", 16)
s += [f'<line x1="{x + S + 412}" y1="{dy + 150}" x2="{x + PW - S - 22}" y2="{dy + 150}" stroke="#b9b2a5"/>',
      t(x + S + 22, dy + 196, "밤", 16, NAVY, 700)]
s += box(x + S + 22, dy + 228, "동성로", 16) + box(x + S + 160, dy + 228, "다른 곳 :", 16)
s += [f'<line x1="{x + S + 300}" y1="{dy + 230}" x2="{x + PW - S - 22}" y2="{dy + 230}" stroke="#b9b2a5"/>',
      t(x + S + 22, dy + 270, "고른 곳을 적어 두는 칸이에요 · 예약이나 스탬프가 아니에요", 13, GRAY),
      t(x + S, y + PH - 28, 안내, 12, GRAY)]

out = HERE / f"스탬프북_A5_구매자용_시안_v3{SUF}.svg"
out.write_text(svg(W, H, s, "#ece8df"), encoding="utf-8")
print(out, W, H)
