# 11/30 확정 코스(앱 runs/20261130_153048 · 홍보_20261130_173010) + 세 홍보물이 같이 쓰는 그리기 도구
# 시각은 가정값이라 시간대(오전 · 점심 …)로만 쓴다. 사실 문장은 4단계 검증 말풍선만.
# 일본어판: python 만들기_….py ja → 파일 이름 끝 _ja. 글은 일본어.py 표를 따르고, 식당 상호는 한글 + 로마자(12/1 사용자)
import base64, pathlib, re, sys

HERE = pathlib.Path(__file__).parent
IMG, ICON = HERE.parent / "랜딩_이미지", HERE / "아이콘"
NAVY, CREAM, ORANGE, YEL, INK, GRAY, LINE = "#273251", "#fff8ea", "#e98c19", "#ffd15c", "#202a49", "#6f7482", "#e9dcc3"
LANG = "ja" if "ja" in sys.argv[1:] else "ko"
SUF = "_ja" if LANG == "ja" else ""
FONT = ("font-family=\"'Yu Gothic','Meiryo','Noto Sans JP',sans-serif\"" if LANG == "ja"
        else "font-family=\"'Malgun Gothic','Noto Sans KR',sans-serif\"")
if LANG == "ja":
    from 일본어 import JA, KEEP, ROMAN


def L(s):
    """한국어 → 일본어판 글. 표에 없는 한국어 줄이 남으면 멈춘다(빠진 번역을 바로 찾게)."""
    if LANG == "ko" or not re.search("[가-힣]", s):
        return s
    if s in JA:
        return JA[s]
    m = re.fullmatch(r"동성로까지 걸어서 약 (\d+)분", s)
    if m:
        return f"東城路まで徒歩約{m[1]}分"
    if s in KEEP:
        return s
    raise KeyError(f"일본어 표에 없음: {s}")


def roman(name):
    return ROMAN.get(name, "") if LANG == "ja" else ""

# (일차, 시간대, 짧은 이름, 한 줄, 아이콘, 종류) 종류: 장소 · 점심 · 저녁 · 밤 · 숙박
# 점심 = 식당 후보 중 고르기(12/2 팀 합의). 11/30 기록엔 점심 후보가 없어 이름 없이 문구만
코스 = [
    (1, "오전", "근대골목", "골목을 천천히 걸어요", "alley", "장소"),
    (1, "점심", "점심은 골라요", "서문시장 주변 · 후보 중 골라요", "market", "점심"),
    (1, "오후", "계산성당", "근대골목 안에 있는 성당", "church", "장소"),
    (1, "오후", "국채보상운동기념관", "실내에서 차분히 둘러봐요", "museum", "장소"),
    (1, "저녁", "저녁은 골라요", "후보 3곳 · 다른 곳도 좋아요", "gukbap", "저녁"),
    (1, "밤", "동성로 밤 산책", "불빛 거리를 걸으며 마무리", "night", "밤"),
    (1, "숙박", "숙소", "중구 도심에서 직접 골라요", "hanok", "숙박"),
    (2, "오전", "약령시 한의약박물관", "둘째 날 아침, 실내 관람", "museum", "장소"),
    (2, "점심", "점심은 골라요", "박물관 주변 · 후보 중 골라요", "market", "점심"),
]
# 저녁 후보 = 앱 랜딩과 같은 3곳(3단계 저녁 동선 점검 후보). 걸음 = 저녁 뒤 동성로까지 도보(카카오맵 조회값)
저녁 = [("국일따로국밥", "따로국밥", "gukbap", 3), ("원주통닭", "통닭", "chicken", 8), ("삼덕통닭 동성로점", "통닭", "chicken", 15)]
치킨이야기 = ("관광공사 소개로는 원주통닭이", "1978년 동성로에서 문을 열었대.")
치킨출처 = "원주통닭 이야기: 한국관광공사 대한민국 구석구석"
안내 = "식사는 각자 고르고 각자 결제해요 · 운영시간과 휴무는 방문 전에 확인해요"


def img(name):
    return "data:image/webp;base64," + base64.b64encode((IMG / name).read_bytes()).decode()


def icon(name, x, y, size):
    d = base64.b64encode((ICON / f"{name}.svg").read_bytes()).decode()
    return f'<image href="data:image/svg+xml;base64,{d}" x="{x}" y="{y}" width="{size}" height="{size}"/>'


def t(x, y, s, size, fill=INK, weight=400, anchor="start"):
    return f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}">{L(s)}</text>'


FACE = {"p": img("얼굴_포롱이.webp"), "y": img("얼굴_여울이.webp")}


def say(x, y, who, lines, size=17, w=None, dark=None):
    """얼굴 하나 + 말풍선. 포롱이 = 흰 풍선(감탄), 여울이 = 남색 풍선(사실)."""
    dark = who == "y" if dark is None else dark
    bg, fg = (NAVY, "#fff") if dark else ("#fff", INK)
    f = size * 3
    lines = [x for ln in lines for x in L(ln).split("\n")]   # 일본어는 줄을 다시 나눌 수 있음
    w = w or max(len(ln) for ln in lines) * size * 0.98 + 32
    h = 20 + len(lines) * (size + 8)
    bx = x + f + 12
    out = [f'<image href="{FACE[who]}" x="{x}" y="{y + h / 2 - f / 2}" width="{f}" height="{f}"/>',
           f'<path d="M{bx + 2} {y + h / 2 - 8} l-12 8 l12 8z" fill="{bg}" stroke="{NAVY}" stroke-width="2"/>',
           f'<rect x="{bx}" y="{y}" width="{w}" height="{h}" rx="16" fill="{bg}" stroke="{NAVY}" stroke-width="2"/>']
    out += [t(bx + 16, y + 10 + (i + 1) * (size + 8) - 4, ln, size, fg) for i, ln in enumerate(lines)]
    return "".join(out)


def svg(w, h, body, bg="#fbf4e6"):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" {FONT}>'
            f'<rect width="{w}" height="{h}" fill="{bg}"/>' + "".join(body) + "</svg>")


def stop_color(kind):
    return {"밤": NAVY, "숙박": "#fff"}.get(kind, ORANGE)


assert [c[2] for c in 코스 if c[5] == "장소"] == ["근대골목", "계산성당", "국채보상운동기념관", "약령시 한의약박물관"]
