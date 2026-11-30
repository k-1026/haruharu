# 리플렛 A4 3단 접지 v3 — 지침 4단계 7_시안_캐릭터.md 2-5 (앞면 ① / 안쪽 ②③④ / 뒷면 ⑤⑥, QR 없음)
# 실행: python 만들기_리플렛_v3.py → 리플렛_A4_3단접지_시안_v3.svg (위 = 겉면, 아래 = 안쪽 펼침면)
import base64, pathlib

HERE = pathlib.Path(__file__).parent
IMG = HERE.parent / "랜딩_이미지"
K = 4                       # 1mm = 4px. 한 면 99×210mm = 396×840px
PW, PH = 99 * K, 210 * K
S = 10 * K                  # 안전 여백 10mm. 본문 9pt ≈ 13px, 출처 7pt ≈ 10px 이상
TOP, GAP = 70, 110          # 면 위 제목 칸, 겉면과 안쪽 사이
W, H = PW * 3 + 80, TOP + PH * 2 + GAP + 40
NAVY, CREAM, ORANGE, YEL, INK, GRAY = "#273251", "#fff8ea", "#e98c19", "#ffd15c", "#202a49", "#6f7482"


def img(name):
    return "data:image/webp;base64," + base64.b64encode((IMG / name).read_bytes()).decode()


def t(x, y, s, size, fill=INK, weight=400, anchor="start"):
    return f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}">{s}</text>'


def bubble(x, y, w, s, dark, size=15):
    lines = s.split("\n")
    h = 18 + len(lines) * (size + 6)
    bg, fg = (NAVY, "#fff") if dark else ("#fff", INK)
    out = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="{bg}" stroke="{NAVY}" stroke-width="2"/>']
    out += [t(x + 14, y + 8 + (i + 1) * (size + 6) - 4, ln, size, fg) for i, ln in enumerate(lines)]
    return "".join(out)


FACE_P, FACE_Y = img("얼굴_포롱이.webp"), img("얼굴_여울이.webp")


def duo(x, y, lead, big=72):
    """2인 아이콘 컷(2-2 규칙 3). 주연 크게 앞, 보조 0.65배 뒤."""
    small = round(big * 0.65)
    a, b = (FACE_Y, FACE_P) if lead == "y" else (FACE_P, FACE_Y)
    return (f'<image href="{b}" x="{x+big-14}" y="{y+big-small}" width="{small}" height="{small}"/>'
            f'<image href="{a}" x="{x}" y="{y}" width="{big}" height="{big}"/>')


def panel(i, row, fill, label):
    x, y = 40 + i * PW, TOP + row * (PH + GAP)
    return x, y, [f'<rect x="{x}" y="{y}" width="{PW}" height="{PH}" fill="{fill}"/>',
                  t(x + 8, y - 12, label, 16, GRAY)]


s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
     f'font-family="\'Malgun Gothic\',\'Noto Sans KR\',sans-serif">',
     '<defs><linearGradient id="night" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#273251"/>'
     '<stop offset="1" stop-color="#10172f"/></linearGradient></defs>',
     f'<rect width="{W}" height="{H}" fill="#ece8df"/>',
     t(40, 36, "리플렛 A4 3단 접지 시안 v3 — 위: 겉면(날개 · 뒷면 · 앞면) / 아래: 안쪽 펼침면 · 2026-11-30", 18, INK, 700)]

# ── 겉면 1 · 접는 날개: 캐릭터 소개(관심사 이름표) + 여행 팁
x, y, p = panel(0, 0, CREAM, "겉면 1 · 접는 날개")
s += p + [t(x + S, y + S + 30, "함께 걷는 두 친구", 26, INK, 700),
          f'<image href="{FACE_Y}" x="{x+S}" y="{y+120}" width="96" height="96"/>',
          t(x + S + 110, y + 160, "여울이", 22, INK, 700),
          f'<rect x="{x+S+110}" y="{y+172}" width="190" height="28" rx="14" fill="#fff" stroke="{NAVY}" stroke-width="2"/>',
          t(x + S + 205, y + 191, "길 · 이야기 탐험가", 14, INK, 700, "middle"),
          f'<image href="{FACE_P}" x="{x+S}" y="{y+250}" width="96" height="96"/>',
          t(x + S + 110, y + 290, "포롱이", 22, INK, 700),
          f'<rect x="{x+S+110}" y="{y+302}" width="190" height="28" rx="14" fill="#fff" stroke="{ORANGE}" stroke-width="2"/>',
          t(x + S + 205, y + 321, "맛 · 발견 탐험가", 14, INK, 700, "middle"),
          t(x + S, y + 420, "여행 팁", 22, INK, 700)]
tips = ["편한 신발을 준비해요.", "점심은 자유시간이에요.", "가까운 곳에서 쉬며 골라 드세요.",
        "운영시간 · 휴무는 방문 전 확인해요.", "저녁은 후보 중에서 골라도,", "다른 식당에서 먹어도 좋아요."]
s += [t(x + S + (0 if i in (0, 1, 3, 4) else 11), y + 460 + i * 30, ("• " if i in (0, 1, 3, 4) else "") + tip, 15, INK)
      for i, tip in enumerate(tips)]

# ── 겉면 2 · 뒷면: ⑤ 밤 산책 + 엔딩 컷, ⑥ 출처
x, y, p = panel(1, 0, "url(#night)", "겉면 2 · 뒷면 (⑤ + ⑥)")
s += p + [t(x + S, y + S + 34, "저녁 다음,", 30, "#fff", 700),
          t(x + S, y + S + 74, "밤 산책까지", 30, "#fff", 700),
          t(x + S, y + 160, "별랜턴을 켜고 서문시장 야시장으로", 16, "#fff"),
          t(x + S, y + 186, "숙박은 중구 동성로 일대", 15, "#cfd3e2"),
          f'<image href="{img("캐릭터_밤_크로스백_별랜턴.webp")}" x="{x+S}" y="{y+220}" width="{PW-2*S}" height="300" preserveAspectRatio="xMidYMid meet"/>',
          t(x + PW // 2, y + 556, "포롱이와 여울이가 함께 걷는 밤", 15, YEL, 700, "middle"),
          f'<line x1="{x+S}" y1="{y+620}" x2="{x+PW-S}" y2="{y+620}" stroke="#65708e"/>',
          t(x + S, y + 646, "출처", 12, "#cfd3e2", 700)]
src = ["원주통닭 소개: 한국관광공사 대한민국 구석구석", "「원주통닭」(S127, 확인 2026-11-26)",
       "저녁 후보: 앱 3단계 식사 후보 + 평화시장(동구 · 선택)", "지도는 그림 지도예요 · 실제 거리와 달라요",
       "운영시간 · 휴무는 바뀔 수 있어요", "리플렛 시안 v3 · 2026-11-30 · 지침 4단계 2-5"]
s += [t(x + S, y + 668 + i * 19, ln, 11, "#cfd3e2") for i, ln in enumerate(src)]

# ── 겉면 3 · 앞면: ① 제목 + 한 줄 약속 (둘 함께)
x, y, p = panel(2, 0, ORANGE, "겉면 3 · 앞면 (①)")
s += p + [f'<rect x="{x+S}" y="{y+S}" width="170" height="36" rx="18" fill="#fff"/>',
          t(x + S + 85, y + S + 25, "대구 중구 1박 2일", 16, ORANGE, 700, "middle"),
          t(x + S, y + 150, "포롱이와", 44, "#fff", 700),
          t(x + S, y + 204, "여울이의", 44, "#fff", 700),
          t(x + S, y + 258, "대구 탐험", 44, "#fff", 700),
          t(x + S, y + 306, "낮엔 골목을 걷고,", 18, "#fff"),
          t(x + S, y + 332, "저녁은 치킨도 골라 보고,", 18, "#fff"),
          t(x + S, y + 358, "밤 산책까지 이어지는 하루", 18, "#fff"),
          f'<image href="{img("캐릭터_낮_크로스백.webp")}" x="{x+S}" y="{y+420}" width="{PW-2*S}" height="330" preserveAspectRatio="xMidYMid meet"/>']

# ── 안쪽 1: ② 하루 흐름 띠 (세로)
x, y, p = panel(0, 1, "#fff", "안쪽 1 · 하루 흐름 (②)")
s += p + [t(x + S, y + S + 30, "하루 흐름", 26, INK, 700), t(x + S, y + S + 56, "DAY 1", 16, ORANGE, 700)]
flow = [("10:00", "근대골목", "낮", "청라언덕 · 골목 산책"), ("점심", "자유시간", "free", "가까운 곳에서 쉬며 골라 먹어요"),
        ("오후", "김광석길", "낮", "음악과 벽화 골목"), ("저녁", "저녁은 골라요", "eve", "치킨 · 다른 대구 음식"),
        ("밤", "서문시장 야시장", "night", "별랜턴과 함께")]
lx, y0, step = x + S + 18, y + 140, 92
s.append(f'<line x1="{lx}" y1="{y0}" x2="{lx}" y2="{y0+step*3}" stroke="{ORANGE}" stroke-width="5"/>')
s.append(f'<line x1="{lx}" y1="{y0+step*3}" x2="{lx}" y2="{y0+step*4}" stroke="{NAVY}" stroke-width="5"/>')
for i, (tm, name, kind, sub) in enumerate(flow):
    cy = y0 + i * step
    fill = {"낮": ORANGE, "free": "#fff", "eve": ORANGE, "night": NAVY}[kind]
    dash = ' stroke-dasharray="4 4"' if kind == "free" else ""
    s += [f'<circle cx="{lx}" cy="{cy}" r="13" fill="{fill}" stroke="{NAVY if kind=="night" else ORANGE}" stroke-width="3"{dash}/>',
          t(lx + 28, cy - 8, tm, 13, GRAY), t(lx + 28, cy + 14, name, 18, INK, 700 if kind != "free" else 400),
          t(lx + 28, cy + 34, sub, 13, GRAY)]
s += [t(x + S, y + 600, "DAY 2", 16, ORANGE, 700),
      t(x + S, y + 628, "동성로 → 신천 산책", 18, INK, 700),
      t(x + S, y + 652, "약 14:00 근대골목에서 마쳐요", 14, GRAY),
      t(x + S, y + PH - S, "그림은 순서만 보여 줘요 · 시각은 바뀔 수 있어요", 11, GRAY)]

# ── 안쪽 2: ③ 코스 지도 (여울이 주연)
x, y, p = panel(1, 1, CREAM, "안쪽 2 · 코스 지도 (③)")
s += p + [t(x + S, y + S + 30, "코스 지도", 26, INK, 700), t(x + S, y + S + 56, "번호 순서대로 둘러봐요", 14, GRAY),
          duo(x + PW - S - 112, y + S - 6, "y"),
          bubble(x + S, y + 118, PW - 2 * S, "지도는 내가 챙길게.\n1번부터 가 보자!", True)]
pins = [(1, "근대골목", 120, 330, ORANGE), (2, "점심 자유시간", 95, 430, "#fff"), (3, "김광석길", 260, 470, ORANGE),
        (4, "저녁", 215, 365, ORANGE), (5, "서문시장 야시장", 75, 240, NAVY),
        (6, "동성로", 205, 255, "#fff"), (7, "신천 산책", 300, 360, "#fff")]
s.append(f'<polyline points="{" ".join(f"{x+px},{y+py}" for _, _, px, py, _ in pins)}" fill="none" stroke="{NAVY}" stroke-width="3" stroke-dasharray="8 7" opacity=".55"/>')
for n, name, px, py, c in pins:
    s += [f'<circle cx="{x+px}" cy="{y+py}" r="15" fill="{c}" stroke="{NAVY}" stroke-width="2"/>',
          t(x + px, y + py + 6, str(n), 15, "#fff" if c in (ORANGE, NAVY) else INK, 700, "middle"),
          t(x + px, y + py + 34, name, 14, INK, 700, "middle")]
s += [t(x + S, y + 560, "6 · 7 = DAY 2", 13, GRAY), t(x + S, y + 580, "○ 흰 원 = 자유시간 · 산책", 13, GRAY)]
legend = ["1 근대골목 — 청라언덕 · 골목", "2 점심 자유시간", "3 김광석길", "4 저녁 (골라요)",
          "5 서문시장 야시장 · 숙박 동성로 일대", "6 동성로  7 신천 산책 → 약 14:00 마침"]
s += [t(x + S, y + 630 + i * 24, ln, 14, INK) for i, ln in enumerate(legend)]
s.append(t(x + S, y + PH - S, "그림 지도예요 · 실제 거리 · 축척과 달라요", 11, GRAY))

# ── 안쪽 3: ④ 저녁 선택 (포롱이 주연, 후보 같은 크기)
x, y, p = panel(2, 1, "#fff", "안쪽 3 · 저녁 선택 (④)")
s += p + [t(x + S, y + S + 30, "저녁은 골라요", 26, INK, 700), t(x + S, y + S + 56, "후보 중 하나, 또는 다른 곳도", 14, GRAY),
          duo(x + PW - S - 112, y + S - 6, "p"),
          bubble(x + S, y + 118, PW - 2 * S, "킁킁, 오늘 저녁은 뭐 먹지?", False)]
cards = [("대구 치킨", "원주통닭", "동성로 · 튀김통닭 · 양념통닭"),
         ("대구 치킨", "평화시장 닭똥집골목", "동구 · 선택 · 닭똥집"),
         ("다른 대구 음식", "산호찜갈비", "동인동 일대 · 찜갈비"),
         ("다른 대구 음식", "봉산찜갈비", "동인동 일대 · 찜갈비")]
ch = 92
for i, (tag, name, sub) in enumerate(cards):      # 모든 후보 같은 크기
    cy = y + 180 + i * (ch + 12)
    chicken = tag == "대구 치킨"
    s += [f'<rect x="{x+S}" y="{cy}" width="{PW-2*S}" height="{ch}" rx="14" fill="{CREAM}" stroke="{ORANGE if chicken else "#d9c7a3"}" stroke-width="2"/>',
          f'<rect x="{x+S+12}" y="{cy+12}" width="{82 if chicken else 108}" height="22" rx="11" fill="{ORANGE if chicken else NAVY}"/>',
          t(x + S + 12 + (41 if chicken else 54), cy + 28, tag, 12, "#fff", 700, "middle"),
          t(x + S + 12, cy + 60, name, 18, INK, 700), t(x + S + 12, cy + 81, sub, 13, GRAY)]
s += [bubble(x + S, y + 610, PW - 2 * S, "관광공사 소개로는 원주통닭이\n1978년 동성로에서 문을 열었대 (S127)", True, 14),
      t(x + S, y + 710, "방문 전 영업시간 · 휴무를 확인해요.", 14, INK),
      t(x + S, y + 734, "다른 식당에서 먹어도 좋아요.", 14, INK),
      t(x + S, y + PH - S, "후보: 앱 3단계 식사 후보 + 평화시장(선택)", 11, GRAY),
      "</svg>"]

out = HERE / "리플렛_A4_3단접지_시안_v3.svg"
out.write_text("".join(s), encoding="utf-8")
print(W, H)
