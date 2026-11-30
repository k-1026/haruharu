# 카드뉴스 표지 v3 만들기: 코스 밖 가을 사진(고산골)을 배경 전체에 깐 SVG 한 장
import base64, io, sys
from pathlib import Path
from PIL import Image

ROOT = Path(sys.argv[1])
OUT = ROOT / '정리본/홍보물/SNS카드뉴스_원고코스/01_표지_v3.svg'
BG = ROOT / '홍보물/사진_원본/고산골_공룡공원_단풍.jpg'
IMG = ROOT / 'docs/qr/랜딩_이미지'
CH = ROOT / '홍보물/캐릭터_이미지'

def b64(path, width=None):
    im = Image.open(path)
    if width and im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    buf = io.BytesIO(); im.save(buf, 'WEBP', quality=88)
    return 'data:image/webp;base64,' + base64.b64encode(buf.getvalue()).decode(), im.size

bg, (bw, bh) = b64(BG, 1080)  # 1125×1500 → 1080×1440, 아래 slice로 4:5에 맞춤
porong, (pw, ph) = b64(CH / 'C_포롱이_낮.png', 520)
yeouri, (yw, yh) = b64(CH / 'E_여울이_낮.png', 480)

NAVY, CREAM, YELLOW, INK = '#273251', '#fff8ea', '#ffc93c', '#161d38'
F = "font-family:'Malgun Gothic','Noto Sans KR',sans-serif"

def photo(href, x, y, deg, label):
    # 폴라로이드 한 장: 흰 테두리 + 아래 라벨, 살짝 기울임
    w, h = 880, 275
    return f'''<g transform="rotate({deg} {x + w/2} {y + h/2})">
  <rect x="{x-14}" y="{y-14}" width="{w+28}" height="{h+66}" rx="10" fill="#fff" filter="url(#sh)"/>
  <image href="{href}" x="{x}" y="{y}" width="{w}" height="{h}" preserveAspectRatio="xMidYMid slice"/>
  <rect x="{x+16}" y="{y+16}" width="{len(label)*28+36}" height="48" rx="24" fill="{YELLOW}"/>
  <text x="{x+34}" y="{y+50}" style="{F};font-size:27px;font-weight:700" fill="{NAVY}">{label}</text>
</g>'''

def bubble(x, y, w, h, tail, fill, color, stroke, lines):
    # tail: ('down', x좌표) 또는 ('right', y좌표)
    side, at = tail
    if side == 'down':
        ty = y + h
        path = f'M{at-18} {ty-2} L{at} {ty+30} L{at+20} {ty-2} Z'; cov = (at-16, ty-8, 34, 8)
    else:
        tx = x + w
        path = f'M{tx-2} {at-18} L{tx+32} {at+6} L{tx-2} {at+20} Z'; cov = (tx-8, at-16, 8, 34)
    t = f'<path d="{path}" fill="{fill}" stroke="{stroke}" stroke-width="5" stroke-linejoin="round"/>'
    c = f'<rect x="{cov[0]}" y="{cov[1]}" width="{cov[2]}" height="{cov[3]}" fill="{fill}"/>'
    txt = ''.join(f'<text x="{x + w/2}" y="{y + 52 + i*44}" text-anchor="middle" style="{F};font-size:34px;font-weight:700" fill="{color}">{s}</text>' for i, s in enumerate(lines))
    return f'<g filter="url(#sh)"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="34" fill="{fill}" stroke="{stroke}" stroke-width="5"/>{t}{c}{txt}</g>'

def title(y, parts, size=104):
    # parts: [(글자, 색)] — 그림자 한 겹 + 본문
    spans = ''.join(f'<tspan fill="{c}">{t}</tspan>' for t, c in parts)
    shadow = ''.join(f'<tspan>{t}</tspan>' for t, _ in parts)
    st = f'{F};font-size:{size}px;font-weight:700;letter-spacing:-2px'
    return (f'<text x="66" y="{y+7}" style="{st}" fill="{INK}">{shadow}</text>'
            f'<text x="60" y="{y}" style="{st}">{spans}</text>')

svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="1350" viewBox="0 0 1080 1350" role="img">
<title>가을 대구, 골목과 시장을 따라 — 포롱이와 여울이의 탐험</title>
<defs>
  <filter id="sh" x="-10%" y="-10%" width="120%" height="130%"><feDropShadow dx="0" dy="8" stdDeviation="10" flood-color="#0b1022" flood-opacity=".45"/></filter>
  <linearGradient id="top" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{NAVY}" stop-opacity=".85"/><stop offset=".6" stop-color="{NAVY}" stop-opacity=".45"/><stop offset="1" stop-color="{NAVY}" stop-opacity="0"/></linearGradient>
  <linearGradient id="bot" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{NAVY}" stop-opacity="0"/><stop offset="1" stop-color="{NAVY}" stop-opacity=".9"/></linearGradient>
</defs>
<rect width="1080" height="1350" fill="{NAVY}"/>
<image href="{bg}" x="0" y="0" width="1080" height="1350" preserveAspectRatio="xMidYMid slice"/>
<rect width="1080" height="560" fill="url(#top)"/>
<rect y="980" width="1080" height="370" fill="url(#bot)"/>

<!-- 위: 코스 칩 -->
<rect x="60" y="58" width="420" height="62" rx="31" fill="{YELLOW}"/>
<text x="270" y="101" text-anchor="middle" style="{F};font-size:32px;font-weight:700" fill="{NAVY}">대구 중구 · 1박 2일 코스</text>

<!-- 제목 -->
{title(262, [('가을 대구,', '#fff')])}
{title(384, [('골목', YELLOW), ('과 ', '#fff'), ('시장', YELLOW), ('을 따라', '#fff')])}
<text x="62" y="452" style="{F};font-size:40px;font-weight:700;paint-order:stroke;stroke:{INK};stroke-width:6px;stroke-linejoin:round" fill="{CREAM}">포롱이와 여울이의 탐험</text>


<!-- 캐릭터 + 말풍선 (포롱이: 감탄 / 여울이: 사실) -->
<image href="{porong}" x="30" y="955" width="{pw*0.62:.0f}" height="{ph*0.62:.0f}"/>
<image href="{yeouri}" x="780" y="975" width="{yw*0.58:.0f}" height="{yh*0.58:.0f}"/>
{bubble(290, 1110, 300, 80, ('down', 330), CREAM, NAVY, NAVY, ['와, 가을 대구다!'])}
{bubble(350, 1205, 410, 80, ('right', 1240), NAVY, '#fff', CREAM, ['골목부터 시장까지 걷자'])}

<!-- 사진 출처 -->
<text x="560" y="1334" text-anchor="middle" style="{F};font-size:20px" fill="#e3e6f2" opacity=".9">사진: 대구광역시 남구 · 공공누리 제1유형(출처표시)</text>
</svg>'''

OUT.write_text(svg, encoding='utf-8')
print(OUT, len(svg))
