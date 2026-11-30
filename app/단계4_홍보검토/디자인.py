"""통합 시안의 배경·구도·캐릭터를 재사용하는 코스별 홍보물과 QR 랜딩.

문구를 만들지 않는다. 4단계 에이전트 출력과 확정 코스만 배치한다.
정리본 원본은 보존하며, 생성 SVG에는 예시 코스·기존 QR을 남기지 않는다.
"""
import base64
import copy
import html
import io
import json
import re
import unicodedata
import xml.etree.ElementTree as ET
from functools import lru_cache
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

ROOT = Path(__file__).resolve().parents[2]
SVG = 'http://www.w3.org/2000/svg'
XLINK = 'http://www.w3.org/1999/xlink'
ET.register_namespace('', SVG)
ET.register_namespace('xlink', XLINK)
시안 = {
    'SNS 카드뉴스': ('SNS카드뉴스_예시안_v3_캐릭터배치_캐릭터.svg', 'sns', '1080×1350'),
    '리플릿': ('리플렛_A4_3단접지_알찬평면배치_v2_QR.svg', 'leaflet', 'A4 가로 · 3단 · 긴 코스는 펼침면 추가'),
    '포스터': ('포스터_A3_세로_시안_v1_QR.svg', 'poster', 'A3 세로'),
    '스탬프 투어 북': ('스탬프투어북_A5_디자인예시_v1_QR.svg', 'stampbook', 'A5 세로 · 코스 길이에 따라 쪽수 조정'),
}


def _tag(name):
    return '{' + SVG + '}' + name


@lru_cache(maxsize=32)
def _원본(name):
    return (ROOT / '정리본' / '홍보물' / name).read_text(encoding='utf-8')


def _추가(parent, tag, **attrs):
    return ET.SubElement(parent, _tag(tag), {k.replace('_', '-'): str(v) for k, v in attrs.items()})


def _줄(text, width, size):
    """동아시아 전각 문자를 고려해 줄바꿈한다. 원문을 자르지 않는다."""
    lines, line, used = [], '', 0
    for ch in str(text or ''):
        unit = size if unicodedata.east_asian_width(ch) in 'WF' else size * .57
        if ch == '\n' or (line and used + unit > width):
            lines.append(line)
            line, used = '', 0
            if ch == '\n':
                continue
        line += ch
        used += unit
    return lines + ([line] if line else [])


def 태그줄(tags, width, size):
    """해시태그는 태그 중간에서 끊지 않고 태그 단위로 줄을 바꾼다(11/30 실측: 일본어 '#東城路'가 '#東城/路'로 잘림)."""
    lines = []
    for tag in tags:
        if lines and len(_줄(lines[-1] + ' ' + tag, width, size)) == 1:
            lines[-1] += ' ' + tag
        else:
            lines.append(tag)
    return '\n'.join(lines)


def _글(value):
    if isinstance(value, dict):
        if value.get('안내'):
            return str(value['안내'])
        return ' · '.join(f'{k}: {_글(v)}' for k, v in value.items())
    if isinstance(value, list):
        return ' / '.join(_글(v) for v in value)
    return str(value or '')


def _코스명(b):
    for name in [b['코스카드'].get('코스이름'), b['확인'].get('코스이름')]:
        if name and name not in ['미정', '[코스 이름 미정]']:
            return str(name)
    return '코스 이름 미정'


def _문자(root, text, x, y, width, size=18, color='#202a49', weight='400'):
    lines = _줄(_글(text), width, size)
    t = _추가(root, 'text', x=x, y=y, fill=color, font_size=size, font_weight=weight,
              font_family='Malgun Gothic,Noto Sans JP,Noto Sans KR,sans-serif')
    for i, line in enumerate(lines):
        _추가(t, 'tspan', x=x, dy=0 if i == 0 else size * 1.45).text = line
    return y + len(lines) * size * 1.45


@lru_cache(maxsize=32)
def _그림(name):
    return 'data:image/webp;base64,' + base64.b64encode((ROOT / '정리본/랜딩_이미지' / name).read_bytes()).decode()


def _사진(root, name, x, y, w, h):
    _추가(root, 'image', href=_그림(name), x=x, y=y, width=w, height=h, preserveAspectRatio='xMidYMid meet')


@lru_cache(maxsize=4)
def _단독그림(symbol):
    source = ET.fromstring(_원본(시안['SNS 카드뉴스'][0]))
    return source.find(f'.//{_tag("symbol")}[@id="{symbol}"]/{_tag("image")}').get('{'+XLINK+'}href')


def _둘(root, night, x, y, w, h, 주연='동등'):
    if 주연 == '동등':
        _사진(root, '캐릭터_밤_크로스백_별랜턴.webp' if night else '캐릭터_낮_크로스백.webp', x, y, w, h)
        return
    raccoon_lead = 주연 in ['포롱이', '너구리', 'raccoon']
    for raccoon, symbol in [(True, 'chD' if night else 'chC'), (False, 'chF' if night else 'chE')]:
        lead = raccoon == raccoon_lead
        size = .59 if lead else .37
        _추가(root, 'image', href=_단독그림(symbol), x=x if raccoon else x+w*.55,
              y=y if lead else y+h*.25, width=w*size, height=h if lead else h*.75, preserveAspectRatio='xMidYMax meet')


@lru_cache(maxsize=1)
def _사진목록():
    source = (ROOT / '정리본/QR랜딩페이지_v1.html').read_text(encoding='utf-8')
    result = {}
    for block in re.findall(r"\{id:'p\d+'.*?(?=\n  \{id:|\n\];)", source, re.S):
        name = re.search(r"ko:\{.*?name:'([^']+)'", block, re.S)
        photo = re.search(r"photo:'([^']+)'", block)
        credit = re.search(r"credit:\{label:'([^']+)', author:'([^']+)', license:'([^']+)', url:'([^']+)'", block)
        if name and photo and credit:
            result[name[1]] = (photo[1], dict(zip(['label','author','license','url'], credit.groups())))
    return result


def _장소사진(name):
    clean = re.sub(r'\s*\([^)]*\)', '', name).strip()
    clean = re.sub(r'^대구(?:광역시)?\s*(?:중구|동구)?\s*', '', clean)
    clean = {'김광석길':'김광석 다시그리기길'}.get(clean, clean)
    return _사진목록().get(clean)


def _장소명(name):
    clean = re.sub(r'^대구(?:광역시)?\s*(?:중구|동구)?\s*', '', str(name)).strip()
    clean = re.sub(r'\s*\(대구(?:광역시)?\s*(?:중구|동구)\)', '', clean)
    return {'김광석길':'김광석 다시그리기길'}.get(clean, clean)


@lru_cache(maxsize=1)
def _일본어표기():
    text = (ROOT / '지침/4_홍보검토/12_번역_용어집.md').read_text(encoding='utf-8')
    official = text.split('## 2. 장소 이름 — 공식 표기', 1)[1].split('### 2-1.', 1)[0]
    result = {}
    for line in official.splitlines():
        cells = [x.strip() for x in line.strip('|').split('|')]
        if line.startswith('| ') and len(cells) >= 7 and cells[2] not in ['미확인', '일본어']:
            result[re.sub(r'\s*\(.*\)', '', cells[0]).strip()] = cells[2]
    return result


def _짧은이름(name):
    return {'서문시장 권역':'서문시장','김광석 다시그리기길':'김광석길','평화시장 닭똥집골목':'평화시장',
            '신천 산책':'신천','西門市場エリア':'西門市場','大邱平和市場タクトンチプ屋通り':'平和市場','新川さんぽ':'新川'}.get(name, name)


def _랜딩시각(row, scene):
    value = str(row.get('시각') or '')
    if '(가정)' not in value and not any(x in value for x in ['미확인','미정']):
        return value
    slot = str(scene.get('시간칸') or '')
    if slot == '낮':
        hour = re.match(r'(\d{1,2}):',value)
        return '오후' if hour and int(hour[1])>=12 else '오전'
    return slot or '방문 시간 확인 중'


def _주소(url, source):
    u = urlsplit(url)
    qs = dict(parse_qsl(u.query))
    qs['from'] = source
    return urlunsplit((u.scheme, u.netloc, u.path, urlencode(qs), u.fragment))


@lru_cache(maxsize=128)
def QR(url):
    import qrcode
    # 흰 여백 4모듈을 포함한 실제 QR. 외부 서비스 호출 없음.
    code = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, border=4)
    code.add_data(url)
    code.make(fit=True)
    return code.get_matrix()


def _큐알(root, url, x, y, size):
    matrix = QR(url)
    n = len(matrix)
    g = _추가(root, 'svg', x=x, y=y, width=size, height=size, viewBox=f'0 0 {n} {n}', shape_rendering='crispEdges')
    _추가(g, 'title').text = url
    _추가(g, 'rect', width=n, height=n, fill='white')
    path = ' '.join(f'M{x1},{y1}h1v1h-1z' for y1, row in enumerate(matrix) for x1, bit in enumerate(row) if bit)
    _추가(g, 'path', d=path, fill='black')


def _판(kind, template=0):
    """제공된 SVG에서 배경 판형을 가져온다. 예시 문구·QR·도식은 가져오지 않는다."""
    source = ET.fromstring(_원본(시안[kind][0]))
    if kind == '포스터':
        w, h = 1000, 1414
        bg = next(x for x in source if x.tag == _tag('rect'))
    else:
        panels = [x for x in source if x.tag == _tag('g') and x.get('transform', '').startswith('translate')]
        if kind == '리플릿':
            w, h, bg = 570, 705, None
        else:
            w, h = (420, 525) if kind == 'SNS 카드뉴스' else (330, 450)
            bg = next(x for x in panels[template % len(panels)] if x.tag == _tag('rect'))
    out = ET.Element(_tag('svg'), {'width': str(w), 'height': str(h), 'viewBox': f'0 0 {w} {h}'})
    for el in source:
        if el.tag == _tag('style'):
            out.append(copy.deepcopy(el))
        if el.tag == _tag('defs'):
            defs = ET.Element(_tag('defs'))
            for d in el:
                if d.tag != _tag('symbol'):
                    defs.append(copy.deepcopy(d))
            out.append(defs)
    if bg is not None:
        out.append(copy.deepcopy(bg))
    else:
        _추가(out, 'rect', width=w, height=h, rx=18, fill='#fff8ea')
    return out, w, h


def _짧은글(b, kind, slot, language, 기본):
    """11/30 홍보물 종류별 짧은 글. 공개 사본에 이 언어 글이 있으면 쓰고, 없으면 예전 고정 문장을 그대로 쓴다."""
    for row in b.get('홍보물문구') or []:
        if row.get('홍보물') == kind and row.get('칸') == slot:
            text = (row.get('글') or {}).get(language)
            if text:
                if isinstance(text, list):
                    from app.단계4_홍보검토.홍보검사 import 홍보물칸
                    width, size, _ = 홍보물칸[kind][slot]
                    return 태그줄(text, width, size)
                return text
    return 기본


def _원문(scene, language):
    c = scene.get('문구') or {}
    if language == '한국어':
        return c.get('제목') or scene['장소'], c.get('본문', '')
    tr = next((t for t in scene.get('번역', []) if t.get('언어') == language), {})
    raw = tr.get('번역', '')
    parts = re.match(r'^\s*[【\[][^】\]]+[】\]]\s*(.*?)\s*[【\[][^】\]]+[】\]]\s*(.*)$', str(raw), re.S)
    return (parts.group(1), parts.group(2)) if parts else (scene['장소'], raw or '')


def _장면쪽(kind, scene, row, number, tone, language, url):
    from app.단계5_산출물.산출물 import _근거글
    night = scene['시간칸'] in ['저녁', '밤']
    dark = tone == 'B' or (tone == 'A+B' and night)
    ink = '#fff' if dark else '#202a49'
    photo = _장소사진(scene['장소'])
    head, body = _원문(scene, language)
    c = scene.get('문구') or {}
    blocks = [(head, 22, '700'), (body, 14, '400')]
    if language == '한국어':
        blocks += [(f'{name}: {line}', 12, '400') for name, line in (c.get('말풍선') or {}).items()]
    if photo:
        blocks += [('사진: '+photo[1]['author']+' · '+photo[1]['license'], 9, '400')]
        blocks += [('원본: '+photo[1]['url'], 8, '400')]
    roots = []

    def new_page(first):
        root, w, h = _판(kind, 3)
        _추가(root, 'rect', width=w, height=h, rx=18, fill='#273251' if dark else '#fff' if tone == 'C' else '#fff8ea')
        y = _문자(root, f"{number:02d} · {row.get('일차') or 1}일차 · {scene['시간칸']} · {row['시각']}" + ('' if first else ' · 이어보기'), 28, 32, w-56, 12, ink)
        if first and photo:
            _사진(root, Path(photo[0]).name, 28, y+4, w-56, 105)
            y += 120
        _문자(root, '포롱이 · 여울이와 대구의 낮과 밤을 만나요', 28, h-133, w-56, 9, ink)
        _둘(root, night, 25, h-118, w-50, 108, (scene.get('시안') or {}).get('주연', '동등'))
        roots.append(root)
        return root, w, h, y+8

    root, w, h, y = new_page(True)
    for text, size, weight in blocks:
        y += 5
        for line in _줄(_글(text), w-56, size):
            if y+size*1.5 > h-150:
                root, w, h, y = new_page(False)
            y = _문자(root, line, 28, y, w-56, size, ink, weight)
    return roots


def _스탬프북v2(b, rows, language):
    """스탬프 투어 북 A5 v2 (예진 시안 정리본/홍보물/스탬프북_A5_구매자용_시안_v2.svg, integration 92698ee)를 실제 코스로 그린다.
    왼쪽 면: 그림 지도(방문 순서만, 실제 거리·축척 아님) + 순서표. 오른쪽 면: 다녀온 곳 체크(낮) · 야간 스탬프(밤 칸만) · 내가 고른 저녁·밤.
    QR·판매·예약·혜택·인증 문구 없음. 저녁 후보는 b['저녁후보'](홍보실행이 관광객 화면과 같은 저녁목록에서 넣음)만 쓴다."""
    ja = language != '한국어'
    K = 4
    PW, PH, S = 148*K, 210*K, 8*K
    NAVY, CREAM, ORANGE, YEL, INK, GRAY = '#273251', '#fff8ea', '#e98c19', '#FED665', '#202a49', '#6f7482'
    L = (lambda ko, jp: jp if ja else ko)

    def 판(fill):
        root = ET.Element(_tag('svg'), {'width': str(PW), 'height': str(PH), 'viewBox': f'0 0 {PW} {PH}'})
        _추가(root, 'rect', width=PW, height=PH, fill=fill)
        return root

    def 얼굴(root, x, y, lead, big=72):
        small = round(big*.65)
        a, c = ('얼굴_여울이.webp', '얼굴_포롱이.webp') if lead == 'y' else ('얼굴_포롱이.webp', '얼굴_여울이.webp')
        _사진(root, c, x+big-14, y+big-small, small, small)
        _사진(root, a, x, y, big, big)

    def 칸(root, x, y, size=22):
        _추가(root, 'rect', x=x, y=y-size+4, width=size, height=size, rx=4, fill='#fff', stroke=INK, stroke_width=1.5)

    def 이름(row):
        name = _장소명(row['장소'])
        if not ja:
            return _짧은이름(name)
        jp = _일본어표기().get(name) or {'점심 자유시간': '昼食・自由時間', '저녁 고르기': '夕食えらび'}.get(name.split(' · ')[0], name)
        return _짧은이름(jp)

    stops = [(i, r) for i, r in enumerate(rows, 1) if r.get('시간칸') != '숙박']
    # ── 왼쪽 면: 그림 지도
    left = 판(CREAM)
    _문자(left, L('포롱이와 여울이의', 'ポロンとヨウリの'), S, S+34, PW-2*S-130, 22, INK, '700')
    _문자(left, L('대구 탐험 스탬프북', '大邱探検スタンプブック'), S, S+72, PW-2*S-130, 30, INK, '700')
    _문자(left, _짧은글(b, '스탬프 투어 북', '표지한줄', language, L('대구의 낮과 밤을 만나요', '大邱の昼と夜に出会う')), S, S+108, PW-2*S-130, 16, GRAY)
    얼굴(left, PW-S-112, S, 'y')
    _추가(left, 'rect', x=S, y=150, width=PW-2*S, height=52, rx=16, fill=NAVY)
    _문자(left, L('여울이  지도는 내가 챙길게. 번호 순서대로 가 보자!', 'ヨウリ  地図はわたしが持つね。番号の順に行こう！'), S+18, 182, PW-2*S-36, 15, '#fff')
    # 지그재그 순서 도식: 실제 위치가 아니라 방문 순서만 보여 준다.
    top, bottom = 250, 470
    per = max(1, (len(stops)+1)//2)
    pts = []
    for k, (n, r) in enumerate(stops):
        col = k % per
        line = k // per
        x = S+50 + (col*(PW-2*S-100)/max(1, per-1) if per > 1 else 0)
        if line % 2:
            x = PW - x
        y = top + line*(bottom-top) + (30 if col % 2 else -10)
        pts.append((x, y, n, r))
    _추가(left, 'polyline', points=' '.join(f'{x:.0f},{y:.0f}' for x, y, _, _ in pts), fill='none', stroke=NAVY,
          stroke_width=3, stroke_dasharray='8 7', opacity='.55')
    for x, y, n, r in pts:
        free = r.get('시간칸') == '점심'
        fill = '#fff' if free else NAVY if r.get('시간칸') == '밤' else ORANGE
        _추가(left, 'circle', cx=f'{x:.0f}', cy=f'{y:.0f}', r=17, fill=fill, stroke=NAVY, stroke_width=2,
              stroke_dasharray='4 3' if free else 'none')
        t = _추가(left, 'text', x=f'{x:.0f}', y=f'{y+6:.0f}', fill=INK if free else '#fff', font_size=16, font_weight='700', text_anchor='middle',
                 font_family='Malgun Gothic,Noto Sans JP,Noto Sans KR,sans-serif')
        t.text = str(n)
        t2 = _추가(left, 'text', x=f'{x:.0f}', y=f'{y+36:.0f}', fill=INK, font_size=12, font_weight='700', text_anchor='middle',
                  font_family='Malgun Gothic,Noto Sans JP,Noto Sans KR,sans-serif')
        label = re.sub(r'\s*·\s*(중구|동구|中区|東区)$', '', 이름(r))  # '저녁 고르기 · 중구' → '저녁 고르기'
        for j, part in enumerate(_줄(label, 84, 12)[:2]):  # 이웃 이름과 겹치지 않게 좁게 두 줄까지
            _추가(t2, 'tspan', x=f'{x:.0f}', dy=0 if j == 0 else 15).text = part
    days = sorted({r.get('일차') or 1 for _, r in stops})
    y = 640
    for d in days:
        seq = ' → '.join(f'{n} {이름(r)}' for n, r in stops if (r.get('일차') or 1) == d)
        y = _문자(left, f'DAY {d}  ' + seq, S, y, PW-2*S, 14, INK) + 6
    _문자(left, L('○ 점선 원 = 점심 자유시간 · 남색 = 밤', '○ 点線の円 = 昼食・自由時間 · 紺色 = 夜'), S, y+4, PW-2*S, 12, GRAY)
    _문자(left, L('그림 지도예요 · 실제 거리 · 축척과 달라요 · 실제 길은 지도 앱에서 확인해요',
                 '絵地図です · 実際の距離・縮尺とは異なります · 道順は地図アプリでご確認ください'), S, PH-S-14, PW-2*S, 11, GRAY)

    # ── 오른쪽 면
    right = 판('#fff')
    _문자(right, L('다녀온 곳 체크', '行った場所チェック'), S, S+30, PW-2*S, 24, INK, '700')
    _문자(right, L('낮에 들른 곳을 표시하는 내 메모예요 · 스탬프나 인증이 아니에요', '昼に寄った場所に付ける自分のメモです · スタンプや認証ではありません'), S, S+56, PW-2*S, 12, GRAY)
    visits = [(n, r) for n, r in stops if r.get('시간칸') not in ['점심', '저녁', '밤']]
    y = 140
    for k, (n, r) in enumerate(visits):
        vx = S+10 + (k % 2)*250
        vy = y + (k//2)*36
        칸(right, vx, vy)
        _문자(right, f'{n} {이름(r)}', vx+32, vy-2, 210, 15, INK)
    y = y + ((len(visits)+1)//2)*36
    if any(r.get('시간칸') == '점심' for _, r in stops):
        _문자(right, L('점심은 자유시간이라 칸이 없어요', '昼食は自由時間なので欄がありません'), S+10, y, PW-2*S, 12, GRAY)
        y += 22
    night = [(n, r) for n, r in stops if r.get('시간칸') == '밤' and not r.get('식사')]
    ny = y + 10
    box = 190
    _추가(right, 'rect', x=S, y=ny, width=PW-2*S, height=box, rx=18, fill=NAVY)
    _문자(right, L('★ 야간 스탬프', '★ 夜のスタンプ'), S+22, ny+40, 300, 22, YEL, '700')
    _문자(right, L('밤 일정에서만 찍어요', '夜の日程だけで押します'), S+22, ny+72, 280, 14, '#fff')
    _문자(right, L('식당 이용 · 구매와 상관없어요', 'お店の利用・購入とは関係ありません'), S+22, ny+96, 280, 14, '#fff')
    _문자(right, L('인증 방법은 정해지면 안내해요', '認証方法は決まり次第お知らせします'), S+22, ny+120, 280, 12, '#cfd3e2')
    for k, (n, r) in enumerate(night[:2] or []):
        cx = PW-S-110 - k*130
        _추가(right, 'circle', cx=cx, cy=ny+86, r=54, fill='none', stroke=YEL, stroke_width=2.5, stroke_dasharray='6 6')
        _문자(right, f'{n} {이름(r)}', cx-60, ny+170, 120, 13, '#fff', '700')
    if not night:
        _문자(right, L('이 코스에는 야간 스탬프 장소가 없어요', 'このコースには夜のスタンプ場所がありません'), PW-S-230, ny+90, 210, 13, '#fff')
    by = ny + box + 24
    _추가(right, 'rect', x=S, y=by, width=PW-2*S, height=PH-by-S-30, rx=18, fill=CREAM, stroke=ORANGE, stroke_width=2)
    _문자(right, L('내가 고른 저녁 · 밤', '自分で選んだ夕食・夜'), S+20, by+38, 360, 22, INK, '700')
    얼굴(right, PW-S-100, by+10, 'p', 56)
    y = by + 80
    for meal in b.get('저녁후보') or []:
        _문자(right, L(f"저녁 · DAY {meal.get('day', 1)}", f"夕食・DAY {meal.get('day', 1)}"), S+20, y, 300, 15, ORANGE, '700')
        y += 28
        names = list(meal.get('이름') or [])
        for k, nm in enumerate(names):
            ox = S+20 + (k % 2)*250
            칸(right, ox, y + (k//2)*30, 18)
            _문자(right, nm, ox+28, y-2 + (k//2)*30, 210, 14, INK)
        y += ((len(names)+1)//2)*30
        칸(right, S+20, y, 18)
        _문자(right, L('다른 곳 :', 'ほかの店 :'), S+48, y-2, 100, 14, INK)
        _추가(right, 'line', x1=S+130, y1=y+2, x2=PW-S-24, y2=y+2, stroke=GRAY)
        y += 40
    if night:
        _문자(right, L('밤', '夜'), S+20, y, 100, 15, NAVY, '700')
        y += 28
        칸(right, S+20, y, 18)
        _문자(right, 이름(night[0][1]), S+48, y-2, 170, 14, INK)
        칸(right, S+230, y, 18)
        _문자(right, L('다른 곳 :', 'ほかの場所 :'), S+258, y-2, 100, 14, INK)
        _추가(right, 'line', x1=S+350, y1=y+2, x2=PW-S-24, y2=y+2, stroke=GRAY)
        y += 30
    _문자(right, L('고른 곳을 적어 두는 칸이에요 · 예약이나 스탬프가 아니에요', '選んだ場所を書いておく欄です · 予約やスタンプではありません'), S+20, PH-S-48, PW-2*S-40, 12, GRAY)
    _문자(right, L('운영시간 · 휴무는 방문 전 확인해요', '営業時間・休業日は訪問前にご確認ください'), S, PH-S-6, PW-2*S, 11, GRAY)
    return [left, right]


def 만들기(b, landing_url, language='한국어'):
    from app.단계5_산출물.산출물 import _근거글
    from app.단계5_산출물.공개자료 import 공개묶음
    b = 공개묶음(b)
    results = []
    title = _코스명(b)
    scenes = b['장면']
    rows = b['시간표']
    for kind in b['확인'].get('홍보물', ['SNS 카드뉴스']):
        if kind not in 시안:
            continue
        url = _주소(landing_url, 시안[kind][1])
        pages = []
        # 긴 코스도 예시의 고정 장소 수에 맞춰 자르지 않는다.
        root, w, h = _판(kind)
        tone = b['확인'].get('톤앤매너', 'A+B')
        dark = tone == 'B' or (tone == 'A+B' and kind in ['SNS 카드뉴스', '스탬프 투어 북'])
        bg = '#273251' if dark else '#fff' if tone == 'C' else '#fff8ea'
        next(x for x in root if x.tag == _tag('rect')).set('style', 'fill:'+bg)
        ink = '#ffffff' if dark else '#202a49'
        if kind == '포스터':
            _문자(root, '대구 여행 코스', 55, 75, 880, 21, ink)
            _문자(root, title, 55, 160, 880, 44, ink, weight='700')
            _문자(root, b['코스카드'].get('대상문장', ''), 55, 320, 880, 24, ink)
            _추가(root, 'rect', x=55, y=410, width=890, height=390, rx=35, fill='#273251')
            _둘(root, False, 70, 430, 525, 355)
            _문자(root, '포롱이 · 여울이', 610, 490, 310, 28, '#fff')
            _문자(root, b['조건'].get('체류기간', ''), 610, 550, 310, 26, '#fff')
            _문자(root, '코스 한눈에 보기', 55, 865, 880, 34, ink, weight='700')
            _문자(root, ' → '.join(r['장소'] for r in rows), 55, 925, 880, max(15, 24 - len(rows)), ink, weight='700')
            if scenes:
                head, body = _원문(scenes[0], language)
                _문자(root, head, 55, 1100, 620, 22, ink, '700')
                _문자(root, body, 55, 1150, 620, 17, ink)
            _둘(root, True, 735, 1080, 200, 180)
            # 자리 폭·글자 크기는 홍보검사.홍보물칸과 같다(포스터 큰문장 285px·17px·1줄, 작은문장 13px·2줄).
            _문자(root, _짧은글(b, kind, '큰문장', language, '대구의 밤도 함께'), 700, 1310, 285, 17, ink, '700')
            small = _짧은글(b, kind, '작은문장', language, '')
            if small:
                _문자(root, small, 700, 1336, 285, 13, ink)
            _문자(root, '식사는 개별 선택·개별 결제입니다.', 55, 1370, 650, 18, ink)
        else:
            _문자(root, '포롱이 · 여울이의 대구 탐험', 28, 40, w-56, 15, ink)
            title_size = 25
            while len(_줄(title, w-56, title_size))*title_size*1.45 > h*.23 and title_size>10:
                title_size -= 1
            _문자(root, title, 28, 95, w-56, title_size, ink, '700')
            _둘(root, False, 25, h*.37, w-50, h*.29)
            _문자(root, b['조건'].get('체류기간', '') + ' 여행', 28, h*.73, w-150, 15, ink)
            cover = _짧은글(b, kind, '표지한줄', language, '대구의 낮과 밤을 만나요') if kind in ['SNS 카드뉴스', '스탬프 투어 북'] else '대구의 낮과 밤을 만나요'
            _문자(root, cover, 28, h-40 if len(_줄(cover, w-56, 16)) < 2 else h-58, w-56, 16, ink)
        pages.append(root)
        for i, s in enumerate(scenes if kind != '포스터' else []):
            # A3 포스터와 리플릿에도 원문을 빠짐없이 담는 상세 면을 둔다.
            pages.extend(_장면쪽(kind, s, rows[i], i+1, tone, language, url))
        if kind == 'SNS 카드뉴스':
            # 11/30: 하루를 정리하는 마지막 장. AI 글(마지막한줄·해시태그)이 하나라도 있을 때만 만든다.
            last = _짧은글(b, kind, '마지막한줄', language, '')
            tags = _짧은글(b, kind, '해시태그', language, '')
            if last or tags:
                end, w2, h2 = _판(kind)
                next(x for x in end if x.tag == _tag('rect')).set('style', 'fill:'+bg)
                _문자(end, '포롱이 · 여울이의 대구 탐험', 28, 40, w2-56, 15, ink)
                y = _문자(end, last or '대구의 낮과 밤을 만나요', 28, 110, w2-56, 26, ink, '700')
                if tags:
                    _문자(end, tags, 28, y+18, w2-56, 15, ink)
                _둘(end, True, 25, h2*.5, w2-50, h2*.36)
                pages.append(end)
        if kind == '리플릿':
            # 바깥쪽: 뒤표지·코스 요약·표지 / 안쪽: 장소별 상세 3면씩.
            info, _, _ = _판(kind)
            _문자(info, '여행 전 확인해요', 30, 60, 510, 28, weight='700')
            _문자(info, b['코스카드'].get('식사안내', ''), 30, 120, 510, 19)
            _문자(info, '운영시간·휴무·이동 조건은 방문 전 확인하세요. 식당은 후보이며 다른 식당도 선택할 수 있습니다.', 30, 290, 510, 19)
            _둘(info, True, 150, 440, 270, 190)
            route, _, _ = _판(kind)
            _문자(route, '코스 한눈에 보기', 30, 60, 510, 28, weight='700')
            _문자(route, '\n'.join(f"{r.get('일차') or 1}일차 · {r['시각']} · {r['장소']}" for r in rows), 30, 120, 510, max(12, 22-len(rows)//2))
            panels = [info, route, pages[0], *pages[1:]]
            while len(panels) % 3:
                extra, _, _ = _판(kind)
                _둘(extra, False, 60, 160, 450, 300)
                _문자(extra, '대구의 밤을 즐겨요', 30, 70, 510, 28)
                panels.append(extra)
            pages = []
            for offset in range(0, len(panels), 3):
                sheet = ET.Element(_tag('svg'), {'width':'1710', 'height':'705', 'viewBox':'0 0 1710 705'})
                for col, panel in enumerate(panels[offset:offset+3]):
                    panel.set('x', str(col*570)); panel.set('y', '0')
                    panel.set('width', '570'); panel.set('height', '705')
                    sheet.append(panel)
                pages.append(sheet)
        if kind == '스탬프 투어 북':
            # 11/30 예진 v2(구매자용, QR 없음): 지도 + 다녀온 곳 체크(낮) + 야간 스탬프(밤 칸만) + 내가 고른 저녁·밤. 예전 v1 장면 쪽은 쓰지 않는다.
            pages = _스탬프북v2(b, rows, language)
        for i, root in enumerate(pages, 1):
            if kind == 'SNS 카드뉴스':
                root.set('width', '1080'); root.set('height', '1350')
            elif kind == '스탬프 투어 북':
                root.set('width', '148mm'); root.set('height', '210mm')
            elif kind == '포스터':
                root.set('width', '297mm'); root.set('height', '420mm')
            elif kind == '리플릿':
                root.set('width', '297mm'); root.set('height', '210mm')
            svg = ET.tostring(root, encoding='unicode')
            results.append({'종류': kind, '페이지': i, '언어': language, '규격': 시안[kind][2],
                            '이름': f'{시안[kind][1]}_{i:02d}.svg', 'svg': svg,
                            '원본': '정리본/홍보물/' + ('스탬프북_A5_구매자용_시안_v2.svg' if kind == '스탬프 투어 북' else 시안[kind][0])})
    return results


def 미리보기(pages, landing_url, b=None):
    chunks = []
    for kind in dict.fromkeys(x['종류'] for x in pages):
        selected = [p for p in pages if p['종류'] == kind]
        chunks.append('<section><h2>' + html.escape(kind) + '</h2><p>' + html.escape(selected[0]['규격']) + '</p><div class="pages">')
        for p in selected:
            data = base64.b64encode(p['svg'].encode()).decode()
            chunks.append(f'<figure><img alt="{html.escape(kind)} {p["페이지"]}면" src="data:image/svg+xml;base64,{data}"><figcaption>{p["페이지"]}면</figcaption></figure>')
        chunks.append('</div></section>')
    download = ''
    if b and b.get('홍보id'):
        u = urlsplit(landing_url)
        link = urlunsplit((u.scheme, u.netloc, '/plan/design.zip', urlencode({'id':b['홍보id']}), ''))
        download = f' · <a href="{html.escape(link, quote=True)}" download>홍보물 내려받기 (ZIP)</a>'
    return ('<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>코스별 홍보물 디자인</title><style>body{margin:20px;background:#eee9df;font-family:Malgun Gothic,sans-serif;color:#202a49}a{color:#70411d}'
            '.pages{display:flex;flex-wrap:wrap;gap:18px}figure{margin:0;width:min(100%,330px)}img{display:block;width:100%;height:auto}figcaption{margin:8px 0}'
            '@media print{body{margin:0;background:white}header,h2,section>p,figcaption{display:none}.pages{display:block}figure{width:100%;break-after:page;page-break-after:always}img{max-height:275mm;width:100%;object-fit:contain}}</style>'
            '<header><h1>코스별 홍보물</h1><p>'+html.escape((b or {}).get('버전안내',''))+'</p><p>브라우저 인쇄에서 PDF로 저장할 수 있습니다. 홍보물에는 구매자용 모바일 웹 QR과 주소를 넣지 않습니다.</p>'
            +download+'</header>' + ''.join(chunks) + '</html>')


def _저녁후보(meal):
    """여행자식사.저녁목록의 한 저녁 칸 → 예진 랜딩 틀의 candidates 모양(11/30 integration 92698ee).
    메뉴·영업 정보는 새로 만들지 않고, 확인된 이동 시간만 짧게 붙인다. 고를 수 없는 후보는 빼고, 같은 기기 메모 id(장소명)를 쓴다."""
    out = []
    for c in meal.get('candidates') or []:
        if not c.get('available'):
            continue
        walk = c.get('walk')
        if c.get('far'):
            out.append({'id': c['id'], 'tag': 'tagChicken', 'name': c['name'], 'q': c['name'],
                        'ko': '조금 멀어요' + (f' · 도보 약 {walk}분' if isinstance(walk, (int, float)) else '') + ' · 택시나 버스 추천',
                        'ja': '少し遠いです' + (f'・徒歩約{walk}分' if isinstance(walk, (int, float)) else '') + '・タクシーやバスがおすすめ'})
            continue
        out.append({'id': c['id'], 'tag': 'tagChicken' if c.get('chicken') else 'tagOther', 'name': c['name'], 'q': c['name'],
                    'ko': f'앞 일정에서 도보 약 {walk}분' if isinstance(walk, (int, float)) else '',
                    'ja': f'前の日程から徒歩約{walk}分' if isinstance(walk, (int, float)) else ''})
    return out


# 11/30 사용자 승인: 밤 고르기 = 야외 장소가 주인공, 실내는 '비 올 때' 작은 안내.
# 야외 추가 후보는 crosscheck C62~C64(S134~S136, 상시 개방·연중무휴 공식 안내, 사람 검토 전)만 쓴다. 조명·공연·행사는 말하지 않는다.
# 중구 코스에만 붙인다(조사 범위). 도보분은 C69 실제 지도 큰길우선 원주통닭 출발 값이다.
_밤야외 = [
    {'id': '경상감영공원', 'name': '경상감영공원', 'q': '경상감영공원', 'ko': '공원 산책 · 원주통닭에서 도보 약 14분', 'ja': '公園さんぽ・ウォンジュトンダクから徒歩約14分'},
    {'id': '국채보상운동기념공원', 'name': '국채보상운동기념공원', 'q': '국채보상운동기념공원', 'ko': '공원 산책 · 원주통닭에서 도보 약 8분', 'ja': '公園さんぽ・ウォンジュトンダクから徒歩約8分'},
    {'id': '동성로거리', 'name': '동성로 거리', 'q': '동성로', 'ko': '거리 산책 · 원주통닭에서 도보 약 8분', 'ja': '通りさんぽ・ウォンジュトンダクから徒歩約8分'},
]
# 실내 대체: C77(S157·S158 인문자료실 평일 09~22시, 토·일 09~17시, 휴관일 있음) · C79(S162·S163 더현대 대구 휴게공간, 점포 20시/20:30까지)
_비올때 = {'ko': '비가 오면 실내로: 국채보상운동기념도서관 4층 인문자료실(평일 22시까지 · 주말 17시까지) · 더현대 대구 휴게공간(20시 무렵까지). 휴관일 · 운영시간은 방문 전 확인해요.',
          'ja': '雨の日は屋内へ：国債報償運動記念図書館4階 人文資料室（平日22時まで・週末17時まで）・ザ・現代大邱の休憩スペース（20時ごろまで）。休館日・営業時間は訪問前にご確認ください。'}


def _밤후보(name, 지역):
    """코스의 밤 장소를 첫 카드로, 중구면 출처가 있는 야외 산책 후보를 뒤에 붙인다(같은 곳은 한 번만)."""
    out = [{'id': name, 'tag': 'tagNight', 'name': name, 'q': name, 'ko': '오늘 코스의 밤 장소', 'ja': '今日のコースの夜の場所'}]
    if '중구' in str(지역 or ''):
        out += [c for c in _밤야외 if c['name'].replace(' ', '') not in name.replace(' ', '')]
    return [{**c, 'tag': 'tagNight'} for c in out]


def 미리보기일본어(b):
    """하루 미리보기(캐릭터 화면) 일본어판용 {칸ID: {이름, 소개}}. 랜딩과 같은 용어집 표기와 확정 번역만 쓴다(없으면 빈 값 → 화면이 한국어 이름 유지)."""
    from app.단계5_산출물.공개자료 import 공개묶음
    bb = 공개묶음(b)
    out = {}
    for s, row in zip(bb['장면'], bb['시간표']):
        name = _장소명(row['장소'])
        ja = _일본어표기().get(name, '')
        title, desc = _원문(s, '일본어') if s.get('번역') else ('', '')
        out[row.get('칸ID')] = {'이름': ja, '소개': (str(desc).strip() if s.get('번역') else '')}
    return out


def 밤목록(b, 저녁=None, 칸ID=None):
    """랜딩과 하루 미리보기(캐릭터 화면)가 같이 쓰는 밤 고르기 후보. 첫 밤 칸(식사 아닌 칸) 하나만 만든다.
    저녁 = 여행자식사.저녁목록 결과. 도보분은 원주통닭 출발 값이라 저녁 후보에 원주통닭이 없으면 분을 뗀다."""
    from app.단계5_산출물.공개자료 import 공개묶음
    bb = 공개묶음(b)
    for s, row in zip(bb['장면'], bb['시간표']):
        if s['시간칸'] != '밤' or row.get('식사') or (칸ID and row.get('칸ID') != 칸ID):
            continue
        nights = _밤후보(_장소명(row['장소']), bb['조건'].get('지역'))
        if not any('원주통닭' in str(c.get('name', '')) for m in (저녁 or []) for c in m.get('candidates', []) if c.get('available')):
            nights = [{**c, 'ko': c['ko'].split(' · ')[0], 'ja': c['ja'].split('・')[0]} for c in nights]
        return [{'id': row.get('칸ID'), 'day': row.get('일차') or 1, 'candidates': nights, 'rain': _비올때['ko'], 'rainJa': _비올때['ja']}]
    return []


def 랜딩(b, key, notice='', 저녁=None):
    """예진 랜딩 틀(정리본/QR랜딩페이지_v1.html)의 UI·이미지·출처를 유지하며 예시 데이터(PLACES)만 코스 값으로 바꾼다.
    11/30 새 틀은 앱 데이터 이름(stampEligible·freeTime·pick/candidates·mealId·short)을 직접 읽으므로 화면 코드는 거의 고치지 않는다.
    저녁: 여행자식사.저녁목록(course, 조건) 결과. 주면 첫 저녁 칸에 후보 고르기를 채운다(관광객 미리보기와 같은 기기 메모 키)."""
    from app.단계5_산출물.공개자료 import 공개묶음
    b = 공개묶음(b)
    source = (ROOT / '정리본/QR랜딩페이지_v1.html').read_text(encoding='utf-8')
    dinners = {m.get('id'): m for m in (저녁 or [])}
    # 사진과 출처 메타데이터는 원본 페이지의 한 묶음 그대로 재사용한다.
    places = []
    for i, (s, row) in enumerate(zip(b['장면'], b['시간표']), 1):
        title, desc = _원문(s, '한국어')
        ja_title, ja_desc = _원문(s, '일본어')
        c = s.get('문구') or {}
        name = _장소명(row['장소'])
        ja_name = _일본어표기().get(name, {'점심 자유시간':'昼食・自由時間','자유식':'自由食','중구 자유식':'中区・自由食','동구 자유식':'東区・自由食'}.get(name, name))
        # 11/30: 저녁 칸은 산출물에서 '저녁 고르기 · 권역'으로 온다. 권역 하나로 지도 검색하지 않고 일본어도 맞춘다.
        저녁고르기 = name.startswith('저녁 고르기')
        if 저녁고르기:
            권역 = re.sub(r'^저녁 고르기\s*·\s*', '', name)
            ja_name = '夕食えらび' + ('・' + _일본어표기().get(권역, {'중구':'中区','동구':'東区'}.get(권역, 권역)) if 권역 else '')
        duration = row.get('머무는시간')
        duration_text = f'약 {duration}분' if isinstance(duration, (int, float)) and duration>0 else str(duration or '')
        common = {'time': _랜딩시각(row,s), 'slot': f"{row.get('일차') or 1}일차", 'stay': duration_text,
                  'hl': [str(row['식사'])] if row.get('식사') else []}
        p = {'id': f'p{i}', 'day': row.get('일차') or 1, 'n': i, 'night': s['시간칸'] in ['저녁','밤'], 'lead':'both',
             'stampEligible':s['시간칸']=='밤' and not row.get('식사'),'freeTime':s['시간칸']=='점심',
             '원본장소':row['장소'], '원본시각':row['시각'], 'short':{'ko':_짧은이름(name),'ja':_짧은이름(ja_name)}, 'photo':None,
             # 지도 검색어: 네이버는 '대구'를 붙이고 카카오는 붙이면 결과가 없다(예진 틀 mapLinks 메모, 11/26 실측).
             'mapQ': None if s['시간칸']=='점심' or '자유식' in name or 저녁고르기 or s['시간칸']=='숙박'
                     else {'k': name, 'n': '대구 ' + name, 'g': name + ' 대구'},
             'ko': {**common, 'name': name, 'desc': title+' · '+desc,
             'bub': list((c.get('말풍선') or {}).items())}, 'ja': {**common, 'name': ja_name, 'desc': ja_title+' · '+ja_desc}}
        if p['freeTime']:
            p['ko']['phText'], p['ja']['phText'] = '자유시간', '自由時間'
        if s['시간칸'] == '숙박':
            p['lodging'] = True  # 숙소는 '다녀온 곳 체크' 대상이 아니다(11/30 실화면 확인)
        meal = dinners.get(row.get('칸ID'))
        if s['시간칸'] == '저녁' and meal and not any(x.get('pick') == 'dinner' for x in places):
            p.update({'pick': 'dinner', 'mealId': row.get('칸ID'), 'candidates': _저녁후보(meal)})
            p['ko']['phText'], p['ja']['phText'] = '저녁 고르기', '夕食を選ぶ'
        if s['시간칸'] == '밤' and not row.get('식사') and not any(x.get('pick') == 'night' for x in places):
            night = next(iter(밤목록(b, 저녁, row.get('칸ID'))), None)
            p.update({'pick': 'night', 'mealId': row.get('칸ID'), 'candidates': night['candidates'] if night else []})
            p['ko']['desc'] += ' ' + _비올때['ko']
            p['ja']['rainNote'] = _비올때['ja']
        if isinstance(duration,(int,float)) and duration>0:
            p['ja']['stay'] = f'約{duration}分'
        p['ja']['slot'] = f"DAY {row.get('일차') or 1}"
        p['ja']['hl'] = ['食事は各自で選び、お支払いください。'] if row.get('식사') else []
        if not s.get('번역'):
            p['ja']['desc'] = ''
        if p['ja'].get('rainNote'):
            p['ja']['desc'] = (p['ja']['desc'] + ' ' + p['ja'].pop('rainNote')).strip()
        if s['시간칸']=='점심' and row.get('점심권역'):
            p['ja']['desc']+=' 自由昼食エリア（目安）: '+str(row['점심권역'])+'。お店の指定はありません。'
        p['ja']['time'] = {'오전':'午前','낮':'日中','오후':'午後','점심':'お昼','저녁':'夕方','밤':'夜','숙박':'宿泊','2일차오전':'午前'}.get(common['time'],common['time']).replace(' · 고정',' · 時刻指定')
        photo = _장소사진(row['장소'])
        if photo:
            p['photo'], p['credit'] = photo
        places.append(p)
    title = _코스명(b)
    payload = {'key': key, 'title': title, 'places': places, 'period': b['조건'].get('체류기간', ''),
               'end': b['시작종료'],
               'meal': _글(b['코스카드'].get('식사안내', '')), 'mealJa':'食事は各自で選び、お支払いください。',
               'tagline':_글(b['코스카드'].get('한눈에',''))}
    safe = json.dumps(payload, ensure_ascii=False).replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026')
    source = re.sub(r'const PLACES = \[.*?\n\];', lambda _: 'const COURSE = '+safe+';\nconst PLACES = COURSE.places;', source, count=1, flags=re.S)
    # 11/30 예진 새 틀(integration 92698ee)은 기기 메모 키·밤 칸 스탬프·점심 자유시간·지도 링크 생략·한 줄 진행 표시를
    # 앱 데이터 이름으로 직접 처리한다. 예전 틀에 하던 바꾸기(dgx_ 키, 순서 도식 좌표, night_stars 등)는 지웠다.
    # 일정표 끝: 틀은 1일차 뒤에 '숙박 · 동성로 일대'(예시)를 고정으로 붙인다. 앱은 숙박 칸을 일정에 넣으므로 마지막 날 끝만 붙인다.
    source = re.sub(r'  if\(day===1\) rows.push.*?\n  else rows.push.*?;\n',
        "  if(day===Math.max(...PLACES.map(p=>p.day))) rows.push(`<li><span class=\"t\">${esc(t('endTime'))}</span><span>${esc(t('end'))}</span><span></span></li>`);\n", source)
    source = re.sub(r'    const short = lang===.*?;\n', '    const short=p.short[lang];\n', source, flags=re.S)  # 야간 스탬프 칸 짧은 이름
    source = source.replace('${L.hl?', '${L.hl&&L.hl.length?')
    source = source.replace('const VISIT = p=>!p.freeTime && !p.night && !p.stampEligible;',
                            'const VISIT = p=>!p.freeTime && !p.night && !p.stampEligible && !p.lodging;')
    source = source.replace("  $('#mapAll').href =", "  $('#mapAll').hidden=gq.length<2;\n  $('#mapAll').href =")
    # 틀의 화면 문구(스탬프·다녀온 곳·고르기 안내)는 예진 원고를 그대로 쓰고, 코스마다 다른 값만 바꾼다.
    override = """
for(const [locale, labels] of Object.entries(T)){
 labels.brand=COURSE.title;labels.h1a=COURSE.title;labels.h1b='';
 labels.kick=COURSE.period;labels.chip1=COURSE.period;labels.chip3='대구';
 if(!PLACES.some(p=>p.pick))labels.chip2=String(PLACES.length)+(locale==='ja'?'件の日程':'개 일정');
 labels.foot=locale==='ja'?COURSE.mealJa:COURSE.meal;labels.aiNote='';
 labels.tagline=COURSE.tagline;labels.day1='DAY 1';labels.day2='DAY 2';
 labels.end=String(COURSE.end.종료지점||'');labels.endTime=String(COURSE.end.종료시각||'');
}
"""
    source = source.replace('/* ---------- 상태 ---------- */', override+'\n/* ---------- 상태 ---------- */')
    source = source.replace('</style>', '.stars button{min-width:0}.stars .l{white-space:normal;overflow-wrap:anywhere;max-width:100%}.tl li{grid-template-columns:80px minmax(0,1fr) auto}.tl a,.hl span,.card p{overflow-wrap:anywhere}.hd b{min-width:0}.wrap{width:100%}</style>', 1)
    source = source.replace('applyLang();\nconst JUMP', """applyLang();
for(const tab of document.querySelectorAll('.tabs button')){tab.hidden=!PLACES.some(p=>p.day===Number(tab.dataset.day));}
const JUMP"""
    )
    source = source.replace("const n=$('#jaNote'); n.hidden = lang!=='ja'; n.textContent = T.ja.aiNote;", "const n=$('#jaNote'); n.hidden = true; n.textContent = '';")
    source = re.sub(r'<!--.*?-->', '', source, flags=re.S)
    return source
