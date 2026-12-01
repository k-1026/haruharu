# 리플릿 A4 3단 접지 v4 — 11/30 확정 코스 · 겉면(날개 · 뒷면 · 앞면) / 안쪽(DAY 1 · DAY 2 · 저녁) · QR · 제작 메모 없음
# 실행: python 만들기_리플렛_v3.py → 리플렛_A4_3단접지_시안_v4.svg (위 = 겉면, 아래 = 안쪽 펼침면)
from 코스_1130 import *

K = 4                       # 1mm = 4px. 한 면 99×210mm = 396×840px
PW, PH = 99 * K, 210 * K
S = 10 * K                  # 안전 여백 10mm
TOP, GAP = 84, 90
W, H = PW * 3 + 80, TOP + PH * 2 + GAP + 30
CW = PW - 2 * S             # 본문 폭 316


def panel(i, row, fill, label):
    x, y = 40 + i * PW, TOP + row * (PH + GAP)
    return x, y, [f'<rect x="{x}" y="{y}" width="{PW}" height="{PH}" fill="{fill}"/>', t(x + 4, y - 12, label, 15, GRAY)]


def stops(x, y, items, gap):
    """세로 시간표. 아이콘 원을 선으로 잇는다(밤 구간은 남색)."""
    out = []
    for i, (_, tm, name, sub, ic, kind) in enumerate(items):
        cy = y + i * gap
        if i < len(items) - 1:
            out.append(f'<line x1="{x + 30}" y1="{cy + 30}" x2="{x + 30}" y2="{cy + gap}" stroke="{NAVY if items[i + 1][5] == "밤" else ORANGE}" stroke-width="4"/>')
        ring = stop_color(kind)
        dash = ' stroke-dasharray="5 4"' if kind == "자유" else ""
        out += [f'<circle cx="{x + 30}" cy="{cy}" r="30" fill="#fff" stroke="{ring if ring != "#fff" else ORANGE}" stroke-width="3"{dash}/>',
                icon(ic, x + 6, cy - 24, 48),
                t(x + 76, cy - 14, tm, 13, NAVY if kind == "밤" else ORANGE, 700),
                t(x + 76, cy + 8, name, 19 if len(name) < 9 else 17, INK, 700),
                t(x + 76, cy + 30, sub, 13, GRAY)]
    return out


s = [t(40, 34, "리플릿 A4 3단 접지 · 위: 겉면(날개 · 뒷면 · 앞면) / 아래: 안쪽 펼침면", 18, INK, 700)]

# ── 겉면 1 · 접는 날개: 두 친구 + 여행 팁
x, y, p = panel(0, 0, CREAM, "겉면 1 · 접는 날개")
s += p + [t(x + S, y + 80, "함께 걷는 두 친구", 26, INK, 700)]
for i, (who, name, tag, c) in enumerate([("y", "여울이", "길 · 이야기 탐험가", NAVY), ("p", "포롱이", "맛 · 발견 탐험가", ORANGE)]):
    yy = y + 120 + i * 130
    s += [f'<image href="{FACE[who]}" x="{x + S}" y="{yy}" width="100" height="100"/>',
          t(x + S + 116, yy + 42, name, 22, INK, 700),
          f'<rect x="{x + S + 116}" y="{yy + 56}" width="160" height="30" rx="15" fill="#fff" stroke="{c}" stroke-width="2"/>',
          t(x + S + 196, yy + 76, tag, 13, INK, 700, "middle")]
s.append(t(x + S, y + 450, "여행 팁", 22, INK, 700))
for i, tip in enumerate(["편한 신발을 신어요.", "점심은 후보 중 골라요.", "식사는 각자 고르고 각자 결제해요.",
                         "운영시간 · 휴무는 방문 전에 확인해요.", "저녁은 후보 말고 다른 곳도 좋아요."]):
    s += [f'<circle cx="{x + S + 6}" cy="{y + 490 + i * 38}" r="4" fill="{ORANGE}"/>', t(x + S + 20, y + 496 + i * 38, tip, 16)]

# ── 겉면 2 · 뒷면: 밤 산책 (큰 캐릭터 없이 별 · 아이콘)
x, y, p = panel(1, 0, NAVY, "겉면 2 · 뒷면")
s += p + [f'<circle cx="{x + cx}" cy="{y + cy}" r="{r}" fill="{YEL}" opacity=".8"/>' for cx, cy, r in
          [(300, 70, 4), (340, 130, 2), (60, 300, 3), (330, 420, 3), (90, 470, 2), (250, 260, 2)]]
s += [t(x + S, y + 100, "저녁 다음,", 30, "#fff", 700), t(x + S, y + 142, "동성로 밤 산책", 30, "#fff", 700),
      t(x + S, y + 182, "불빛 거리를 천천히 걸으며", 17, "#e4e7f1"), t(x + S, y + 208, "하루를 마무리해요", 17, "#e4e7f1"),
      icon("night", x + PW / 2 - 80, y + 250, 160),
      say(x + S, y + 450, "p", ["불빛이 반짝반짝!", "어디부터 걸어 볼까?"], 16, dark=False),
      t(x + S, y + 580, "숙소는 중구 도심에서 직접 골라요", 16, YEL),
      f'<line x1="{x + S}" y1="{y + 720}" x2="{x + PW - S}" y2="{y + 720}" stroke="#4a5577"/>',
      t(x + S, y + 750, 안내.split(" · ")[0], 12, "#cfd3e2"), t(x + S, y + 770, 안내.split(" · ")[1], 12, "#cfd3e2"),
      t(x + S, y + 790, 치킨출처, 12, "#cfd3e2")]

# ── 겉면 3 · 앞면: 제목 + 큰 캐릭터(리플릿에서 한 번만)
x, y, p = panel(2, 0, CREAM, "겉면 3 · 앞면")
s += p + [f'<rect x="{x}" y="{y}" width="{PW}" height="14" fill="{ORANGE}"/>',
          f'<rect x="{x + S}" y="{y + 60}" width="180" height="38" rx="19" fill="{ORANGE}"/>',
          t(x + S + 90, y + 86, "대구 중구 · 1박 2일", 17, "#fff", 700, "middle"),
          t(x + S, y + 170, "포롱이와", 44, INK, 700), t(x + S, y + 226, "여울이의", 44, INK, 700),
          t(x + S, y + 282, "대구 탐험", 44, INK, 700),
          t(x + S, y + 330, "골목과 성당, 기념관을 걷고", 17), t(x + S, y + 356, "저녁은 골라 먹고, 밤엔 동성로 산책", 17),
          f'<image href="{img("캐릭터_낮_크로스백.webp")}" x="{x + 20}" y="{y + 420}" width="{PW - 40}" height="380" preserveAspectRatio="xMidYMid meet"/>']

# ── 안쪽 1 · DAY 1
x, y, p = panel(0, 1, "#fff", "안쪽 1 · DAY 1")
s += p + [t(x + S, y + 70, "첫째 날", 26, INK, 700), t(x + S + 110, y + 70, "DAY 1", 18, ORANGE, 700)]
s += stops(x + S, y + 150, [c for c in 코스 if c[0] == 1 and c[5] != "숙박"], 112)
s.append(t(x + S, y + PH - 30, "시간대는 예시예요 · 그날 상황에 맞춰 걸어요", 12, GRAY))

# ── 안쪽 2 · DAY 2 + 두 친구 한마디
x, y, p = panel(1, 1, CREAM, "안쪽 2 · DAY 2")
s += p + [t(x + S, y + 70, "둘째 날", 26, INK, 700), t(x + S + 110, y + 70, "DAY 2", 18, ORANGE, 700)]
s += stops(x + S, y + 150, [c for c in 코스 if c[5] == "숙박"] + [c for c in 코스 if c[0] == 2], 112)
s += [f'<line x1="{x + S}" y1="{y + 450}" x2="{x + PW - S}" y2="{y + 450}" stroke="{LINE}" stroke-width="2"/>',
      t(x + S, y + 494, "걷다가 한마디", 20, INK, 700),
      say(x + S, y + 520, "p", ["와, 이 건물 멋있다!", "안에는 뭐가 있을까?"], 15, dark=False),
      say(x + S, y + 610, "y", ["계산성당은 중구", "근대골목 안에 있어."], 15),
      say(x + S, y + 700, "y", ["점심도 식당 후보 중에서", "고르는 일정이야."], 15)]

# ── 안쪽 3 · 저녁 고르기 + 치킨 이야기(치킨집이 후보에 있을 때만)
x, y, p = panel(2, 1, "#fff", "안쪽 3 · 저녁 고르기")
s += p + [t(x + S, y + 70, "저녁은 골라요", 26, INK, 700), t(x + S, y + 98, "후보 중 하나, 다른 곳도 좋아요", 15, GRAY),
          say(x + S, y + 122, "p", ["배고파! 오늘 저녁은 뭘 먹지?"], 15, w=250, dark=False)]
for i, (name, food, ic, walk) in enumerate(저녁):
    cy = y + 200 + i * 112
    s += [f'<rect x="{x + S}" y="{cy}" width="{CW}" height="96" rx="18" fill="{CREAM}" stroke="{ORANGE if ic == "chicken" else LINE}" stroke-width="2"/>',
          icon(ic, x + S + 14, cy + 18, 60),
          t(x + S + 88, cy + (34 if roman(name) else 42), name, 19, INK, 700), t(x + S + 88, cy + 56, roman(name), 13, GRAY),
          t(x + S + 88, cy + (78 if roman(name) else 68), f"동성로까지 걸어서 약 {walk}분", 14, GRAY)]
s += [say(x + S, y + 550, "y", list(치킨이야기), 15, w=250),
      t(x + S, y + 712, "다른 식당에서 먹어도 괜찮아요.", 15), t(x + S, y + 738, "영업시간 · 휴무는 방문 전에 확인해요.", 15),
      t(x + S, y + PH - 30, "걸어서 걸리는 시간은 지도 앱 조회값이에요", 12, GRAY)]

out = HERE / f"리플렛_A4_3단접지_시안_v4{SUF}.svg"
out.write_text(svg(W, H, s, "#ece8df"), encoding="utf-8")
print(out, W, H)
