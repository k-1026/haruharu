# 카드뉴스 07 저녁 선택 · 10 밤 엔딩 카드 (지침 4단계 7_시안_캐릭터.md 2-5: SNS는 카드 1장에 한 칸, 마지막 = ⑤ 엔딩 + ⑥ 출처)
# 사용: python 만들기_저녁엔딩카드.py <저장소 루트>
# - 07_산호찜갈비 · 09_국일따로국밥(식당 고정 카드)을 대신한다: 저녁 = 후보 같은 크기 + 다른 곳 허용, 점심 = 자유시간(카드 없음)
# - 색 3가지(남색 · 크림 · 노랑)만. 저녁 칸 = 포롱이 1마리 + 랜턴(2-1 소품 규칙), 엔딩 = 둘 함께(2-1 엔딩 규칙)
# - 안전 여백 64px, 본문 32px · 출처 22px 이상 (2-5)
import base64, io, sys
from pathlib import Path
from PIL import Image

ROOT = Path(sys.argv[1])
DIR = ROOT / '정리본/홍보물/SNS카드뉴스_원고코스'
CH = ROOT / '홍보물/캐릭터_이미지'
NAVY, CREAM, YELLOW = '#273251', '#fff8ea', '#ffc93c'
F = "font-family:'Malgun Gothic','Noto Sans KR',sans-serif"
M = 64


def b64(path, width):
    im = Image.open(path)
    if im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    buf = io.BytesIO(); im.save(buf, 'WEBP', quality=88)
    return 'data:image/webp;base64,' + base64.b64encode(buf.getvalue()).decode(), im.size


def text(x, y, s, size, fill, weight=700, anchor='start'):
    return f'<text x="{x}" y="{y}" text-anchor="{anchor}" style="{F};font-size:{size}px;font-weight:{weight}" fill="{fill}">{s}</text>'


HEAD = '''<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="1350" viewBox="0 0 1080 1350" role="img"><title>{title}</title>
<defs><filter id="sh" x="-10%" y="-10%" width="120%" height="130%"><feDropShadow dx="0" dy="8" stdDeviation="10" flood-color="#0b1022" flood-opacity=".45"/></filter></defs>
<rect width="1080" height="1350" fill="{NAVY}"/>'''


def dinner():
    cands = [('대구 치킨', '원주통닭', '동성로', '튀김통닭 · 양념통닭'),
             ('다른 대구 음식', '산호찜갈비', '동인동 일대', '찜갈비'),
             ('다른 대구 음식', '봉산찜갈비', '동인동 일대', '찜갈비')]
    s = [HEAD.format(title='저녁 · 골라요', NAVY=NAVY),
         f'<rect x="{M}" y="{M}" width="480" height="104" rx="14" fill="{YELLOW}" filter="url(#sh)"/>',
         text(M + 32, M + 76, '저녁은 골라요', 64, NAVY),
         # 일차 칩(DAY 1 · 저녁)은 넣지 않음: 코스는 앱 결과로 정해짐 (2026-11-30 사용자)
         text(M, 250, '후보 중 하나, 또는 다른 곳도 좋아요', 36, CREAM, 400)]
    for i, (tag, name, where, what) in enumerate(cands):  # 모든 후보 같은 크기 · 라벨 줄(용인 위클리 뉴스 참고)
        y = 300 + i * 176
        chicken = tag == '대구 치킨'
        s += [f'<rect x="{M}" y="{y}" width="{1080-2*M}" height="156" rx="24" fill="{CREAM}" filter="url(#sh)"/>',
              f'<rect x="{M+32}" y="{y+26}" width="{190 if chicken else 240}" height="46" rx="23" fill="{YELLOW if chicken else NAVY}"/>',
              text(M + 32 + (95 if chicken else 120), y + 59, tag, 26, NAVY if chicken else '#fff', anchor='middle'),
              text(M + 32, y + 126, name, 48, NAVY),
              *[e for j, (lab, val) in enumerate((('어디', where), ('무엇', what)))
                for e in (f'<rect x="{1080-M-380}" y="{y+42+j*54}" width="76" height="40" rx="20" fill="{NAVY}"/>',
                          text(1080 - M - 342, y + 70 + j * 54, lab, 24, '#fff', anchor='middle'),
                          text(1080 - M - 290, y + 72 + j * 54, val, 30, NAVY, 400))]]
    ch, (cw, chh) = b64(CH / 'D_포롱이_밤.png', 420)
    cw, chh = cw * 0.74, chh * 0.74
    cx, cy = 1080 - M - cw, 1350 - 150 - chh
    s += [f'<image href="{ch}" x="{cx:.0f}" y="{cy:.0f}" width="{cw:.0f}" height="{chh:.0f}"/>',
          # 포롱이 = 감탄, 크림 말풍선
          f'<g filter="url(#sh)"><rect x="{M}" y="{cy+70:.0f}" width="520" height="96" rx="40" fill="{CREAM}"/>'
          f'<path d="M{M+518} {cy+100:.0f} L{M+556} {cy+118:.0f} L{M+518} {cy+136:.0f} Z" fill="{CREAM}"/></g>',
          text(M + 260, cy + 130, '킁킁, 오늘 저녁은 뭐 먹지?', 34, NAVY, anchor='middle'),
          text(M, 1350 - 104, '예약은 아니에요 · 방문 전 영업시간 · 휴무 확인', 32, CREAM, 400),
          text(M, 1350 - M, '저녁 후보: 앱 3단계 식사 후보 · 원주통닭 메뉴: 한국관광공사(S127, 확인 2026-11-26)', 24, CREAM, 400),
          '</svg>']
    return ''.join(s)


def ending():
    ch, (cw, chh) = b64(CH / 'B_둘_밤.png', 900)
    w = 1080 - 2 * M
    h = chh * w / cw
    s = [HEAD.format(title='밤 엔딩', NAVY=NAVY),
         text(540, M + 90, '저녁 다음,', 72, CREAM, anchor='middle'),
         text(540, M + 180, '밤 산책까지', 72, YELLOW, anchor='middle'),
         text(540, M + 250, '별랜턴을 켜고 밤 산책도 골라요', 36, CREAM, 400, 'middle'),
         f'<image href="{ch}" x="{M}" y="{340}" width="{w}" height="{min(h, 600):.0f}" preserveAspectRatio="xMidYMid meet"/>',
         text(540, 1000, '포롱이와 여울이가 함께 걷는 밤', 36, YELLOW, anchor='middle'),
         text(540, 1052, '저녁과 밤을 골라 나만의 하루를 이어요', 32, CREAM, 400, 'middle'),
         # 저장 유도 한 줄 (11/30 Social Media Skills 점검, QR · 주소 아님)
         f'<rect x="{540-300}" y="1082" width="600" height="60" rx="30" fill="{YELLOW}"/>',
         text(540, 1123, '저장해 두고 여행 계획할 때 꺼내 봐요', 30, NAVY, anchor='middle'),
         f'<line x1="{M}" y1="1170" x2="{1080-M}" y2="1170" stroke="{CREAM}" stroke-opacity=".4"/>',
         text(M, 1214, '출처', 24, CREAM),
         text(M, 1250, '사진 출처는 각 카드 아래에 적었어요 · 저녁 후보: 앱 3단계 식사 후보', 24, CREAM, 400),
         text(M, 1282, '운영시간 · 휴무는 바뀔 수 있어 방문 전 확인이 필요해요', 24, CREAM, 400),
         '</svg>']
    return ''.join(s)


for name, fn in (('08_저녁선택', dinner), ('10_밤엔딩', ending)):
    out = DIR / f'{name}.svg'
    out.write_text(fn(), encoding='utf-8')
    print(out)
