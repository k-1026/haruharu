# 포스터 A3 세로 v2 — 지침 4단계 7_시안_캐릭터.md 2-5 배치 틀 ①~⑥ (QR 없음, 점심 자유시간)
# 실행: python 만들기_포스터_v2.py → 포스터_A3_세로_시안_v2.svg
import base64, pathlib

HERE = pathlib.Path(__file__).parent
IMG = HERE.parent / "랜딩_이미지"
W, H = 1000, 1414          # A3 비율. 1mm ≈ 3.37px → 안전 여백 15mm ≈ 51px, 본문 9pt ≈ 11px
M = 55                     # 안전 여백(px)
NAVY, CREAM, ORANGE, YEL, INK, GRAY = "#273251", "#fff8ea", "#e98c19", "#ffd15c", "#202a49", "#6f7482"


def img(name):
    return "data:image/webp;base64," + base64.b64encode((IMG / name).read_bytes()).decode()


def t(x, y, s, size, fill=INK, weight=400, anchor="start"):
    return f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}">{s}</text>'


def bubble(x, y, w, h, s, dark, tail="left"):
    bg, fg = (NAVY, "#fff") if dark else ("#fff", INK)
    tx = x + 24 if tail == "left" else x + w - 24
    lines = s.split("\n")
    out = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="16" fill="{bg}" stroke="{NAVY}" stroke-width="2"/>',
           f'<path d="M{tx-8} {y+h} l8 14 l8 -14z" fill="{bg}" stroke="{NAVY}" stroke-width="2"/>',
           f'<rect x="{tx-9}" y="{y+h-3}" width="18" height="4" fill="{bg}"/>']
    for i, ln in enumerate(lines):
        out.append(t(x + 16, y + 28 + i * 24, ln, 18, fg))
    return "".join(out)


FACE_P, FACE_Y = img("얼굴_포롱이.webp"), img("얼굴_여울이.webp")


def duo(x, y, lead, big=96):
    """2인 아이콘 컷(2-2 규칙 3). 주연 크게 앞, 보조 0.65배 뒤."""
    small = round(big * 0.65)
    a, b = (FACE_Y, FACE_P) if lead == "y" else (FACE_P, FACE_Y)
    return (f'<image href="{b}" x="{x+big-18}" y="{y+big-small}" width="{small}" height="{small}"/>'
            f'<image href="{a}" x="{x}" y="{y}" width="{big}" height="{big}"/>')


s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
     f'font-family="\'Malgun Gothic\',\'Noto Sans KR\',sans-serif">',
     '<defs><linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff9ed"/>'
     '<stop offset="1" stop-color="#f6e4c2"/></linearGradient>'
     '<linearGradient id="night" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#273251"/>'
     '<stop offset="1" stop-color="#10172f"/></linearGradient></defs>',
     f'<rect width="{W}" height="{H}" fill="url(#bg)"/>']

# ① 제목 + 한 줄 약속 (둘 함께)
s += [f'<rect x="{M}" y="50" width="214" height="42" rx="21" fill="{ORANGE}"/>',
      t(M + 107, 79, "대구 중구 1박 2일", 20, "#fff", 700, "middle"),
      t(M, 160, "포롱이와 여울이의", 58, INK, 700),
      t(M, 228, "대구 탐험", 58, INK, 700),
      t(M, 280, "낮엔 골목을 걷고, 저녁은 치킨도 골라 보고,", 25, INK),
      t(M, 314, "밤 산책까지 이어지는 하루", 25, INK),
      f'<image href="{img("캐릭터_낮_크로스백.webp")}" x="610" y="40" width="335" height="250" preserveAspectRatio="xMidYMid meet"/>',
      # 이름표 순서 = 그림 순서 (왼쪽 여울이 · 오른쪽 포롱이)
      f'<rect x="600" y="294" width="172" height="30" rx="15" fill="#fff" stroke="{NAVY}" stroke-width="2"/>',
      t(686, 314, "여울이 · 길 · 이야기 탐험가", 13, INK, 700, "middle"),
      f'<rect x="780" y="294" width="165" height="30" rx="15" fill="#fff" stroke="{ORANGE}" stroke-width="2"/>',
      t(862, 314, "포롱이 · 맛 · 발견 탐험가", 13, INK, 700, "middle")]

# ② 하루 흐름 띠: 낮(A) → 점심 자유시간(짧게) → 저녁 → 밤(B · 랜턴)
y0 = 350
s += [f'<rect x="{M}" y="{y0}" width="{W-2*M}" height="150" rx="26" fill="#fff"/>',
      t(M + 28, y0 + 38, "DAY 1 하루 흐름", 20, INK, 700)]
steps = [("10:00", "근대골목", "낮"), ("점심", "자유시간", "free"), ("오후", "김광석길", "낮"),
         ("저녁", "골라요", "eve"), ("밤", "서문시장 야시장", "night")]
xs = [130, 300, 470, 640, 840]
s.append(f'<line x1="{xs[0]}" y1="{y0+88}" x2="{xs[-1]}" y2="{y0+88}" stroke="{ORANGE}" stroke-width="6"/>')
s.append(f'<line x1="{xs[3]}" y1="{y0+88}" x2="{xs[-1]}" y2="{y0+88}" stroke="{NAVY}" stroke-width="6"/>')
for x, (tm, name, kind) in zip(xs, steps):
    fill = {"낮": ORANGE, "free": "#fff", "eve": ORANGE, "night": NAVY}[kind]
    dash = ' stroke-dasharray="4 4"' if kind == "free" else ""
    s.append(f'<circle cx="{x}" cy="{y0+88}" r="15" fill="{fill}" stroke="{ORANGE if kind!="night" else NAVY}" stroke-width="3"{dash}/>')
    if kind == "night":
        s.append(t(x, y0 + 94, "★", 16, YEL, 700, "middle"))
    s.append(t(x, y0 + 66, tm, 16, GRAY, 400, "middle"))
    s.append(t(x, y0 + 126, name, 18, INK, 700 if kind != "free" else 400, "middle"))
s.append(t(W - M - 28, y0 + 38, "DAY 2  동성로 → 신천 산책 → 약 14:00 마침", 16, GRAY, 400, "end"))

# ③ 코스 지도 · 장소 (여울이 주연) | ④ 저녁 선택 (포롱이 주연)
y1, ph = 530, 470
colw = (W - 2 * M - 20) // 2  # 435
xL, xR = M, M + colw + 20
s += [f'<rect x="{xL}" y="{y1}" width="{colw}" height="{ph}" rx="26" fill="{CREAM}" stroke="#ecd9b4" stroke-width="2"/>',
      t(xL + 26, y1 + 44, "코스 지도", 26, INK, 700),
      t(xL + 26, y1 + 70, "번호 순서대로 둘러봐요", 16, GRAY)]
# 그림 지도(실제 축척 아님). 좌표는 대략 서→동 배치만 맞춤
pins = [(1, "근대골목", 140, 230, ORANGE), (2, "점심 자유시간", 115, 320, "#fff"), (3, "김광석길", 330, 345, ORANGE),
        (4, "저녁", 255, 250, ORANGE), (5, "서문시장 야시장", 85, 160, NAVY),
        (6, "동성로", 245, 170, "#fff"), (7, "신천 산책", 370, 255, "#fff")]
pts = " ".join(f"{xL+px},{y1+py}" for _, _, px, py, _ in pins)
s.append(f'<polyline points="{pts}" fill="none" stroke="{NAVY}" stroke-width="3" stroke-dasharray="8 7" opacity=".55"/>')
for n, name, px, py, c in pins:
    fg = "#fff" if c in (ORANGE, NAVY) else INK
    s.append(f'<circle cx="{xL+px}" cy="{y1+py}" r="16" fill="{c}" stroke="{NAVY}" stroke-width="2"/>')
    s.append(t(xL + px, y1 + py + 6, str(n), 16, fg, 700, "middle"))
    s.append(t(xL + px, y1 + py + 36, name, 15, INK, 700, "middle"))
s.append(t(xL + 26, y1 + 400, "6 · 7 = DAY 2   ○ 흰 원 = 자유시간 · 산책", 13, GRAY))
s.append(duo(xL + colw - 125, y1 + 14, "y", 76))
s.append(bubble(xL + 200, y1 + 92, 215, 60, "지도는 내가 챙길게.\n1번부터 가 보자!", True, "right"))
s.append(t(xL + 26, y1 + ph - 24, "그림 지도예요 · 실제 거리 · 축척과 달라요", 13, GRAY))

s += [f'<rect x="{xR}" y="{y1}" width="{colw}" height="{ph}" rx="26" fill="#fff" stroke="#ecd9b4" stroke-width="2"/>',
      t(xR + 26, y1 + 44, "저녁은 골라요", 26, INK, 700),
      t(xR + 26, y1 + 70, "후보 중 하나, 또는 다른 곳도 좋아요", 16, GRAY)]
s.append(duo(xR + colw - 125, y1 + 14, "p", 76))
s.append(bubble(xR + 170, y1 + 88, 245, 36, "킁킁, 오늘 저녁은 뭐 먹지?", False, "right"))
cards = [("대구 치킨", "원주통닭", "동성로 · 튀김통닭 · 양념통닭"),
         ("대구 치킨", "평화시장 닭똥집골목", "동구 · 선택 · 닭똥집"),
         ("다른 대구 음식", "산호찜갈비", "동인동 일대 · 찜갈비"),
         ("다른 대구 음식", "봉산찜갈비", "동인동 일대 · 찜갈비")]
cw, chh = (colw - 52 - 14) // 2, 96   # 모든 후보 같은 크기
for i, (tag, name, sub) in enumerate(cards):
    cx = xR + 26 + (i % 2) * (cw + 14)
    cy = y1 + 146 + (i // 2) * (chh + 14)
    chicken = tag == "대구 치킨"
    s += [f'<rect x="{cx}" y="{cy}" width="{cw}" height="{chh}" rx="16" fill="{CREAM}" stroke="{ORANGE if chicken else "#d9c7a3"}" stroke-width="2"/>',
          f'<rect x="{cx+12}" y="{cy+12}" width="{86 if chicken else 114}" height="24" rx="12" fill="{ORANGE if chicken else NAVY}"/>',
          t(cx + 12 + (43 if chicken else 57), cy + 29, tag, 13, "#fff", 700, "middle"),
          t(cx + 12, cy + 62, name, 17 if len(name) > 8 else 19, INK, 700),
          t(cx + 12, cy + 84, sub, 13, GRAY)]
s.append(bubble(xR + 26, y1 + 362, colw - 52, 56, "관광공사 소개로는 원주통닭이\n1978년 동성로에서 문을 열었대 (S127)", True, "left"))
s.append(t(xR + 26, y1 + ph - 14, "방문 전 영업시간 · 휴무 확인 · 다른 식당에서 먹어도 돼요", 13, GRAY))

# ⑤ 밤 산책 한 줄 + 엔딩 컷 (둘 동등, 랜턴) — 옛 QR 자리(오른쪽 아래)
y2 = 1030
s += [f'<rect x="{M}" y="{y2}" width="{W-2*M}" height="250" rx="30" fill="url(#night)"/>',
      t(M + 36, y2 + 70, "저녁 다음, 밤 산책까지", 36, "#fff", 700),
      t(M + 36, y2 + 116, "별랜턴을 켜고 서문시장 야시장으로", 22, "#fff"),
      t(M + 36, y2 + 150, "숙박은 중구 동성로 일대 · 다음 날은 동성로와 신천", 18, "#cfd3e2"),
      f'<circle cx="{M+52}" cy="{y2+200}" r="14" fill="{YEL}"/>',
      t(M + 76, y2 + 207, "포롱이와 여울이가 함께 걷는 밤", 18, YEL),
      f'<image href="{img("캐릭터_밤_크로스백_별랜턴.webp")}" x="600" y="{y2+10}" width="330" height="230" preserveAspectRatio="xMidYMid meet"/>']

# ⑥ 출처 · 사진 라이선스 (작게)
y3 = 1310
s += [t(M, y3 + 12, "출처  원주통닭 소개: 한국관광공사 대한민국 구석구석「원주통닭」(S127, 확인 2026-11-26)", 12, GRAY),
      t(M, y3 + 32, "저녁 후보: 앱 3단계 식사 후보(산호찜갈비 · 봉산찜갈비 · 원주통닭) + 평화시장 닭똥집골목(동구 · 선택) · 운영시간 · 휴무는 방문 전 확인", 12, GRAY),
      t(M, y3 + 52, "지도는 그림 지도 · 포스터 A3 세로 시안 v2 · 2026-11-30 · 지침 4단계 2-5 배치 틀", 12, GRAY),
      "</svg>"]

out = HERE / "포스터_A3_세로_시안_v2.svg"
out.write_text("".join(s), encoding="utf-8")
print(out)
