# 카드뉴스 장소 카드 만들기 (틀 1개를 장소마다 재사용)
# 사용: python 만들기_장소카드.py <저장소 루트> [장소키]
# 문구는 스토리 검증(지침/4_홍보검토/11_스토리_검증.md)에서 '사용'·'조건부'인 표현만 넣는다.
import base64, io, sys
from pathlib import Path
from PIL import Image

ROOT = Path(sys.argv[1])
DIR = ROOT / '정리본/홍보물/SNS카드뉴스_원고코스'
PHOTO = ROOT / '홍보물/사진_원본'
CH = ROOT / '홍보물/캐릭터_이미지'

PLACES = {
    '향촌문화관': dict(
        out='04_향촌문화관_v2', day='DAY 1 · 01', num='01', area='중구',
        # 위키미디어 공용 File:Daegu_Literature_Museum_and_Hyangchon_Cultural_Center.JPG (hyolee2, CC BY-SA 4.0, 2448×3264).
        # 4:5로 잘라(y 100~3160) 1080×1350으로 줄인 사본. CC BY-SA: 출처 · 라이선스 · 변경 표시 필수, 이 카드도 같은 라이선스로 공개 (2026-11-30 사용자 선택)
        # 대안: 공공누리 63692 벽화(제1유형) `향촌문화관_벽화.jpg`
        photo='향촌문화관_외관_위키.jpg',
        credit='사진: hyolee2 · Wikimedia Commons · CC BY-SA 4.0 · 잘라 씀',
        who='여울이',                                  # 사실 말풍선 → 여울이
        bubble=['1912년엔 선남상업은행이', '있던 자리래.'],  # 11_스토리_검증 '사용' (KTO-HC·KTO-GC)
        desc=['2014년 전시문화공간으로 바뀐 곳',          # 같은 행 '사용'
              '11~3월 09:00–18:00 · 월요일 휴관'],   # 운영정보 S70 공식, 2026-11-18 확인
        # addr='…',  # 📍 주소: 공식 원문 확인 후 넣기 (저장소에 확인된 주소 없음)
    ),
    '근대골목': dict(
        out='05_근대골목_v2', day='DAY 1 · 02', num='02', area='중구',
        # 위키미디어 공용 File:선교사_스윗즈_주택Landscape.jpg = 국가유산청 사진(2013, 공공누리 제1유형, 4000×3000).
        # 4:5로 잘라(x 700~3100) 1080×1350으로 줄이고 지나가는 사람 얼굴을 흐리게 한 사본. 뒤 첨탑 건물은 계산성당이 아님(대구제일교회로 보임) (2026-11-30)
        photo='근대골목_선교사주택.jpg',
        credit='사진: 국가유산청 · 공공누리 제1유형(출처표시) · 잘라 씀',
        who='여울이',
        bubble=['선교사들이 심은', '담쟁이덩굴(청라)에서', '이름이 왔다고 한대.'],  # 11_스토리_검증 '조건부' (KTO-CR) — 단정 금지
        desc=['1900년대 초 선교사 주택, 지금은 박물관',      # 선교사 주택 '사용' (KTO-GD·KTO-CR)
              '대구광역시 유형문화유산이에요'],  # 선교사 주택 '사용' (KTO-GD·KTO-CR). 계산성당 줄은 사진 뒤 흰 교회(계산성당 아님)와 헷갈려 뺌 (2026-11-30)
    ),
    '서문시장': dict(
        out='06_서문시장_v2', day='DAY 1 · 03', num='03', area='중구',
        # 위키미디어 공용 File:Seomun_Market_Gate.JPG (hyolee2, CC BY-SA 4.0, 3264×2448, 밤 입구).
        # 4:5로 잘라(x 540~2498) 1080×1350으로 줄인 사본. 사람 · 번호판은 알아볼 수 없음 (2026-11-30)
        photo='서문시장_입구_위키.jpg',
        credit='사진: hyolee2 · Wikimedia Commons · CC BY-SA 4.0 · 잘라 씀',
        who='포롱이',                                  # 시장 = 발견 세트 → 포롱이, 말풍선은 감탄만 (사실은 설명 박스)
        bubble=['와, 구경할 게', '끝이 없겠다!'],
        desc=['대구 성곽 서쪽에 있어 붙은 이름이에요',             # 11_스토리_검증 '사용' (KTO-SM)
              '야시장 금 · 토 · 일 19:00–23:00 · 바뀔 수 있어요'],  # 운영정보 S69 공식(nightseomun.com), 2026-11-18 확인. 원문 "동계·악천후·명절 변경 가능"
        # 낮 시장 운영시간은 개인 출처(S67)뿐이라 넣지 않음
    ),
    '김광석길': dict(
        out='07_김광석길_v2', day='', num='', area='중구',
        # 공공누리 63309 "김광석 다시 그리기길 콘서트 벽화" (대구광역시 2020, 제1유형). 원본은 로그인해야 받을 수 있어 사용자가 전달
        photo='김광석길_콘서트벽화.jpg',
        credit='사진: 대구광역시 · 공공누리 제1유형(출처표시) · 잘라 씀',
        who='포롱이',                                  # 골목 · 포토존 = 발견 세트 → 포롱이 감탄
        bubble=['와, 골목 전체가', '노래 같아!'],
        desc=['가수 김광석이 살았던 방천시장 근처 골목',          # 11_스토리_검증 '사용' (KTO-KG)
              '앨범 「다시 부르기」에서 따온 이름 · 상시 개방'],   # '사용' (KTO-CR) · 운영정보 S94 공식, 2026-11-23 확인
    ),
}

NAVY, CREAM, YELLOW, INK = '#273251', '#fff8ea', '#ffc93c', '#161d38'
F = "font-family:'Malgun Gothic','Noto Sans KR',sans-serif"

def b64(path, width):
    im = Image.open(path)
    if im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    buf = io.BytesIO(); im.save(buf, 'WEBP', quality=88)
    return 'data:image/webp;base64,' + base64.b64encode(buf.getvalue()).decode(), im.size

def text(x, y, s, size, fill, weight=700, anchor='start', extra=''):
    return f'<text x="{x}" y="{y}" text-anchor="{anchor}" style="{F};font-size:{size}px;font-weight:{weight}{extra}" fill="{fill}">{s}</text>'

def card(p):
    ph = PHOTO / p['photo']
    if ph.exists():
        src, _ = b64(ph, 1400)
        bg = f'<image href="{src}" width="1080" height="1350" preserveAspectRatio="xMidYMid slice"/>'
    else:  # 사진을 받기 전: 자리만 표시
        bg = (f'<rect width="1080" height="1350" fill="#8b8f9c"/>'
              + text(540, 640, '사진 자리', 56, '#fff', anchor='middle')
              + text(540, 700, f'홍보물/사진_원본/{p["photo"]}', 26, '#eef', 400, 'middle'))
    char_file = {'여울이': 'E_여울이_낮.png', '포롱이': 'C_포롱이_낮.png'}[p['who']]
    ch, (cw, chh) = b64(CH / char_file, 480)
    cw, chh = cw * 0.62, chh * 0.62
    cx, cy = 1080 - cw - 64, 1350 - chh - 250          # 캐릭터: 오른쪽, 설명 박스 위
    # 말풍선: 캐릭터 왼쪽, 꼬리는 오른쪽
    bw = max(len(s) for s in p['bubble']) * 34 + 70
    bh = 44 * len(p['bubble']) + 40
    bx, by = cx - bw - 10, cy + 40
    # 여울이(사실) = 남색 바탕 흰 글씨, 포롱이(감탄) = 크림 바탕 남색 글씨
    fill, line, ink = (CREAM, NAVY, NAVY) if p['who'] == '포롱이' else (NAVY, CREAM, '#fff')
    lines = ''.join(text(bx + bw / 2, by + 54 + i * 44, s, 34, ink, anchor='middle') for i, s in enumerate(p['bubble']))  # 말풍선 34px: 모든 카드 공통 (11/30)
    tail_y = by + bh / 2
    bubble = (f'<g filter="url(#sh)"><rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="34" fill="{fill}" stroke="{line}" stroke-width="5"/>'
              f'<path d="M{bx+bw-2} {tail_y-18} L{bx+bw+32} {tail_y+6} L{bx+bw-2} {tail_y+20} Z" fill="{fill}" stroke="{line}" stroke-width="5" stroke-linejoin="round"/>'
              f'<rect x="{bx+bw-8}" y="{tail_y-16}" width="8" height="34" fill="{fill}"/>{lines}</g>')
    name_w = len(p['out'].split('_')[1]) * 64 + 64
    dy = 48 if p.get('addr') else 0          # 주소 줄이 있으면 설명 박스를 위로 늘림
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="1350" viewBox="0 0 1080 1350" role="img">
<title>{p['out'].split('_')[1]}</title>
<defs>
  <filter id="sh" x="-10%" y="-10%" width="120%" height="130%"><feDropShadow dx="0" dy="8" stdDeviation="10" flood-color="#0b1022" flood-opacity=".45"/></filter>
  <linearGradient id="top" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{NAVY}" stop-opacity=".6"/><stop offset="1" stop-color="{NAVY}" stop-opacity="0"/></linearGradient>
  <linearGradient id="bot" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{NAVY}" stop-opacity="0"/><stop offset=".45" stop-color="{NAVY}" stop-opacity=".75"/><stop offset="1" stop-color="{NAVY}" stop-opacity=".95"/></linearGradient>
</defs>
{bg}
<rect width="1080" height="260" fill="url(#top)"/>
<rect y="800" width="1080" height="550" fill="url(#bot)"/>

<!-- 위: 장소 이름 박스 (일차 · 순번 · 시리즈 번호는 넣지 않음: 코스는 앱 결과로 정해짐, 2026-11-30 사용자) -->
<rect x="64" y="64" width="{name_w}" height="104" rx="14" fill="{YELLOW}" filter="url(#sh)"/>
{text(96, 140, p['out'].split('_')[1], 64, NAVY)}

<!-- 캐릭터 + 사실 말풍선 -->
<image href="{ch}" x="{cx:.0f}" y="{cy:.0f}" width="{cw:.0f}" height="{chh:.0f}"/>
{bubble}


<!-- 아래: 설명 박스 (📍주소는 확인된 것만, 없으면 줄을 뺀다) -->
<rect x="64" y="{1162-dy}" width="952" height="{124+dy}" rx="18" fill="{CREAM}" filter="url(#sh)"/>
{text(96, 1214-dy, p['desc'][0], 36, NAVY)}
{text(96, 1262-dy, p['desc'][1], 32, '#4a5170', 400)}
{text(96, 1262, '📍 ' + p['addr'], 30, '#4a5170', 400) if p.get('addr') else ''}
{text(1016, 1326, p['credit'], 24, '#e3e6f2', 400, 'end')}
</svg>'''

for key in (sys.argv[2:] or PLACES):
    p = PLACES[key]
    out = DIR / f"{p['out']}.svg"
    out.write_text(card(p), encoding='utf-8')
    print(out)
