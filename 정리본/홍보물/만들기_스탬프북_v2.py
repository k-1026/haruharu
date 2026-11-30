# 스탬프북 A5 v2 (구매자 물품) — 지침 4단계 7_시안_캐릭터.md 2-5: ③ 지도 + 다녀온 곳 체크(낮) + 야간 스탬프(밤 칸만) + "내가 고른 저녁 · 밤" 칸
# QR · 판매 · 예약 · 혜택 문구 없음. 인증 방법 미정(11/29 제안 3절) → "정해지면 안내"
# 실행: python 만들기_스탬프북_v2.py → 스탬프북_A5_구매자용_시안_v2.svg (A5 펼침 2면)
import base64, pathlib

HERE = pathlib.Path(__file__).parent
IMG = HERE.parent / "랜딩_이미지"
K = 4                        # 1mm = 4px. A5 한 면 148×210mm = 592×840px
PW, PH, S = 148 * K, 210 * K, 8 * K   # 안전 여백 8mm
TOP = 60
W, H = PW * 2 + 80, TOP + PH + 40
NAVY, CREAM, ORANGE, YEL, INK, GRAY = "#273251", "#fff8ea", "#e98c19", "#ffd15c", "#202a49", "#6f7482"


def img(name):
    return "data:image/webp;base64," + base64.b64encode((IMG / name).read_bytes()).decode()


def t(x, y, s, size, fill=INK, weight=400, anchor="start"):
    return f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}">{s}</text>'


FACE_P, FACE_Y = img("얼굴_포롱이.webp"), img("얼굴_여울이.webp")


def duo(x, y, lead, big=72):
    """2인 아이콘 컷(2-2 규칙 3). 주연 크게 앞, 보조 0.65배 뒤."""
    small = round(big * 0.65)
    a, b = (FACE_Y, FACE_P) if lead == "y" else (FACE_P, FACE_Y)
    return (f'<image href="{b}" x="{x+big-14}" y="{y+big-small}" width="{small}" height="{small}"/>'
            f'<image href="{a}" x="{x}" y="{y}" width="{big}" height="{big}"/>')


s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
     f'font-family="\'Malgun Gothic\',\'Noto Sans KR\',sans-serif">',
     f'<rect width="{W}" height="{H}" fill="#ece8df"/>',
     t(40, 36, "스탬프북 A5 시안 v2 · 구매자 물품 (판매 문구 · QR 없음) · 2026-11-30", 18, INK, 700)]

# ── 왼쪽 면: ③ 코스 지도 (이동 · 지도 세트 = 여울이 주연)
x, y = 40, TOP
s += [f'<rect x="{x}" y="{y}" width="{PW}" height="{PH}" fill="{CREAM}"/>',
      t(x + S, y + S + 34, "포롱이와 여울이의", 22, INK, 700),
      t(x + S, y + S + 72, "대구 탐험 스탬프북", 32, INK, 700),
      duo(x + PW - S - 112, y + S, "y"),
      f'<rect x="{x+S}" y="{y+130}" width="{PW-2*S}" height="56" rx="16" fill="{NAVY}"/>',
      t(x + S + 18, y + 165, "여울이  지도는 내가 챙길게. 번호 순서대로 가 보자!", 16, "#fff")]
pins = [(1, "근대골목", 150, 330, ORANGE), (2, "점심 자유시간", 120, 460, "#fff"), (3, "김광석길", 400, 500, ORANGE),
        (4, "저녁", 330, 370, ORANGE), (5, "밤 · 서문시장 야시장", 110, 240, NAVY),
        (6, "동성로", 320, 250, "#fff"), (7, "신천 산책", 470, 380, "#fff")]
s.append(f'<polyline points="{" ".join(f"{x+px},{y+py}" for _, _, px, py, _ in pins)}" fill="none" stroke="{NAVY}" stroke-width="3" stroke-dasharray="8 7" opacity=".55"/>')
for n, name, px, py, c in pins:
    s += [f'<circle cx="{x+px}" cy="{y+py}" r="17" fill="{c}" stroke="{NAVY}" stroke-width="2"/>',
          t(x + px, y + py + 6, str(n), 16, "#fff" if c in (ORANGE, NAVY) else INK, 700, "middle"),
          t(x + px, y + py + 38, name, 15, INK, 700, "middle")]
legend = ["DAY 1  1 근대골목 → 2 점심 자유시간 → 3 김광석길", "         → 4 저녁(골라요) → 5 밤 · 숙박 동성로 일대",
          "DAY 2  6 동성로 → 7 신천 산책 → 약 14:00 마침", "○ 흰 원 = 자유시간 · 산책"]
s += [t(x + S + (58 if i == 1 else 0), y + 610 + i * 28, ln.strip(), 15, INK if i < 3 else GRAY) for i, ln in enumerate(legend)]
s.append(t(x + S, y + PH - S, "그림 지도예요 · 실제 거리 · 축척과 달라요 · 실제 길은 지도 앱에서 확인해요", 12, GRAY))

# ── 오른쪽 면: 다녀온 곳 체크(낮) + 야간 스탬프(밤 칸만) + "내가 고른 저녁 · 밤" 칸
# 2026-11-30 사람2: 스탬프는 밤 칸만(앱 stampEligible · 야간스탬프_운영검토 11/29와 같음). 낮 장소는 스탬프가 아닌 체크 메모
x = 40 + PW
s += [f'<rect x="{x}" y="{y}" width="{PW}" height="{PH}" fill="#fff"/>',
      f'<line x1="{x}" y1="{y}" x2="{x}" y2="{y+PH}" stroke="#d9c7a3" stroke-dasharray="6 6"/>',
      t(x + S, y + S + 30, "다녀온 곳 체크", 24, INK, 700),
      t(x + S, y + S + 56, "낮에 들른 곳을 표시하는 내 메모예요 · 스탬프나 인증이 아니에요", 13, GRAY)]
visits = [(1, "근대골목"), (3, "김광석길"), (6, "동성로"), (7, "신천 산책")]
for i, (n, name) in enumerate(visits):
    vx = x + S + 10 + (i % 2) * 250
    vy = y + 130 + (i // 2) * 40
    s += [f'<rect x="{vx}" y="{vy-18}" width="22" height="22" rx="4" fill="#fff" stroke="{INK}" stroke-width="1.5"/>',
          t(vx + 34, vy, f"{n} {name}", 16, INK)]
s.append(t(x + S + 10, y + 222, "2 점심은 자유시간이라 칸이 없어요", 13, GRAY))

# 야간 스탬프 (서문시장 야시장 = 밤 칸)
ny = y + 250
s += [f'<rect x="{x+S}" y="{ny}" width="{PW-2*S}" height="200" rx="18" fill="{NAVY}"/>',
      t(x + S + 22, ny + 40, "★ 야간 스탬프", 22, "#FED665", 700),
      t(x + S + 22, ny + 72, "밤 일정에서만 찍어요", 15, "#fff"),
      t(x + S + 22, ny + 98, "식당 이용 · 구매와 상관없어요", 15, "#fff"),
      t(x + S + 22, ny + 124, "인증 방법은 정해지면 안내해요", 13, "#cfd3e2"),
      f'<circle cx="{x+PW-S-110}" cy="{ny+92}" r="62" fill="none" stroke="#FED665" stroke-width="2.5" stroke-dasharray="6 6"/>',
      t(x + PW - S - 110, ny + 178, "5 서문시장 야시장", 15, "#fff", 700, "middle")]

# 내가 고른 저녁 · 밤 (포롱이 주연 = 먹거리)
by = y + 480
s += [f'<rect x="{x+S}" y="{by}" width="{PW-2*S}" height="300" rx="18" fill="{CREAM}" stroke="{ORANGE}" stroke-width="2"/>',
      t(x + S + 20, by + 40, "내가 고른 저녁 · 밤", 22, INK, 700),
      duo(x + PW - S - 100, by + 10, "p", 60),
      t(x + S + 20, by + 82, "저녁", 16, ORANGE, 700)]
opts = ["원주통닭", "평화시장 닭똥집골목(동구)", "산호찜갈비", "봉산찜갈비"]
for i, o in enumerate(opts):
    ox = x + S + 20 + (i % 2) * 250
    oy = by + 112 + (i // 2) * 32
    s += [f'<rect x="{ox}" y="{oy-15}" width="18" height="18" rx="3" fill="#fff" stroke="{INK}" stroke-width="1.5"/>',
          t(ox + 28, oy, o, 15, INK)]
s += [f'<rect x="{x+S+20}" y="{by+165}" width="18" height="18" rx="3" fill="#fff" stroke="{INK}" stroke-width="1.5"/>',
      t(x + S + 48, by + 180, "다른 곳 :", 15, INK),
      f'<line x1="{x+S+120}" y1="{by+184}" x2="{x+PW-S-24}" y2="{by+184}" stroke="{GRAY}"/>',
      t(x + S + 20, by + 220, "밤", 16, NAVY, 700),
      f'<rect x="{x+S+20}" y="{by+235}" width="18" height="18" rx="3" fill="#fff" stroke="{INK}" stroke-width="1.5"/>',
      t(x + S + 48, by + 250, "서문시장 야시장", 15, INK),
      f'<rect x="{x+S+200}" y="{by+235}" width="18" height="18" rx="3" fill="#fff" stroke="{INK}" stroke-width="1.5"/>',
      t(x + S + 228, by + 250, "다른 곳 :", 15, INK),
      f'<line x1="{x+S+300}" y1="{by+254}" x2="{x+PW-S-24}" y2="{by+254}" stroke="{GRAY}"/>',
      t(x + S + 20, by + 284, "고른 곳을 적어 두는 칸이에요 · 예약이나 스탬프가 아니에요", 13, GRAY),
      t(x + S, y + PH - S, "운영시간 · 휴무는 방문 전 확인해요 · 스탬프북 시안 v2 · 지침 4단계 2-5", 12, GRAY),
      "</svg>"]

out = HERE / "스탬프북_A5_구매자용_시안_v2.svg"
out.write_text("".join(s), encoding="utf-8")
print(W, H)
