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
    # 12/1 실제 AI 결과에 'タイトル：… 本文：…' 모양도 있어 같이 나눈다.
    parts = parts or re.match(r'^\s*(?:タイトル|見出し)[：:]\s*(.*?)\s*本文[：:]\s*(.*)$', str(raw), re.S)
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


# ── SNS 카드뉴스 v3 (예진 11/30 시안: 정리본/홍보물/SNS카드뉴스_원고코스/, 12/1 앱 연결) ──────────────
# 1080×1350 한 장에 한 칸. 색은 남색·크림·노랑만, 안전 여백 64px, 말풍선 34px, 출처 24px.
# 문구는 새로 만들지 않는다: 장소 카드 = 4단계 장면 문구·말풍선, 저녁 카드 = 관광객 화면과 같은 저녁 후보, 나머지는 시안의 고정 안내.
_V3 = dict(W=1080, H=1350, M=64, NAVY='#273251', CREAM='#fff8ea', YELLOW='#ffc93c', INK='#161d38', ORANGE='#e98c19', LINE='#ece6da')
# 12/1: 관광객 랜딩(정보형 화면)과 같은 주황 #e98c19 · 선 #ece6da를 정보 표시(일차·시간대·번호)에만 쓴다.
_V3F = "font-family:'Malgun Gothic','Noto Sans JP','Noto Sans KR',sans-serif"
# 예진이 고른 장소 사진(홍보물/사진_원본, 출처는 만들기_장소카드.py 주석). 없으면 랜딩 사진, 그것도 없으면 남색 바탕.
_V3사진 = [
    ('향촌문화관', '향촌문화관_외관_위키.jpg', '사진: hyolee2 · Wikimedia Commons · CC BY-SA 4.0 · 잘라 씀'),
    ('근대골목', '근대골목_선교사주택.jpg', '사진: 국가유산청 · 공공누리 제1유형(출처표시) · 잘라 씀'),
    ('서문시장', '서문시장_입구_위키.jpg', '사진: hyolee2 · Wikimedia Commons · CC BY-SA 4.0 · 잘라 씀'),
    ('김광석', '김광석길_콘서트벽화.jpg', '사진: 대구광역시 · 공공누리 제1유형(출처표시) · 잘라 씀'),
    # 12/1 팀장 선택: Wikimedia Commons 'File:대구 계산성당.jpg'(Posiguy, 2011-09-25), 1080px 축소본.
    # 코스에는 '계산성당' · '대구 계산동성당' · '주교좌계산대성당'으로 나와 세 이름을 모두 잇는다.
    *[(key, '계산성당_정면_위키.jpg', '사진: Posiguy · Wikimedia Commons · CC BY-SA 4.0 · 잘라 씀')
      for key in ('계산성당', '계산동성당', '계산동 성당', '계산대성당')],
]


@lru_cache(maxsize=8)
def _원본사진(name):
    path = ROOT / '홍보물/사진_원본' / name
    return 'data:image/jpeg;base64,' + base64.b64encode(path.read_bytes()).decode() if path.exists() else None


def _폭(text, size):
    return sum(size if unicodedata.east_asian_width(ch) in 'WF' else size * .57 for ch in str(text))


def _단어줄(text, width, size, 고르게=False):
    """띄어쓰기 단위로 줄을 바꾼다(한 단어가 너무 길거나 일본어처럼 띄어쓰기가 없으면 글자 단위).
    고르게=True면 줄 수는 그대로 두고 줄 길이를 비슷하게 맞춘다(말풍선의 '…일정 / 이야.' 같은 외톨이 줄 방지)."""
    def wrap(w):
        lines = []
        for para in str(text or '').splitlines() or ['']:
            line = ''
            for word in para.split(' '):
                cand = (line + ' ' + word) if line else word
                if _폭(cand, size) <= w:
                    line = cand
                    continue
                if line:
                    lines.append(line)
                if _폭(word, size) <= w:
                    line = word
                else:
                    parts = _줄(word, w, size)
                    lines.extend(parts[:-1])
                    line = parts[-1] if parts else ''
            lines.append(line)
        return [x for x in lines if x] or ['']
    def 금칙(lines):
        # 일본어 줄머리 금칙: 。、）」 등이 줄 맨 앞에 오면 앞 줄 끝으로 붙인다(12/1 일본어판 '。' 외톨이)
        out = []
        for s in lines:
            while out and s and s[0] in '。、，．）」』！？ー…':
                out[-1] += s[0]
                s = s[1:]
            if s:
                out.append(s)
        return out or ['']
    _wrap = wrap
    wrap = lambda w: 금칙(_wrap(w))  # noqa: E731
    lines = wrap(width)
    if 고르게 and len(lines) > 1:
        w = width
        while w > size * 4 and len(wrap(w - size)) == len(lines):
            w -= size
        lines = wrap(w)
    return lines


def _v3조건(b, language):
    ja = language != '한국어'
    조건 = b.get('조건') or {}
    계절 = str(조건.get('계절') or '').strip()
    return dict(ja=ja, L=(lambda ko, jp: jp if ja else ko), 계절=계절,
                계절ja={'봄': '春', '여름': '夏', '가을': '秋', '겨울': '冬'}.get(계절, ''),
                당일='당일' in str(조건.get('체류기간') or ''))


def _v3칩(c):
    return c['L']('대구 하루 여행' if c['당일'] else '대구 1박 2일 여행', '大邱 日帰り旅' if c['당일'] else '大邱 1泊2日の旅')


def _표지배경():
    # 예진 표지 v3 배경: 코스 밖 가을 사진(고산골), 대구광역시 남구 · 공공누리 제1유형.
    return _원본사진('고산골_공룡공원_단풍.jpg')


def _v3아이콘(root, kind, x, y):
    NAVY, YELLOW = _V3['NAVY'], _V3['YELLOW']
    if kind == 'sun':
        g = _추가(root, 'g', stroke=NAVY, stroke_width=5, stroke_linecap='round')
        for d in range(0, 360, 45):
            _추가(g, 'line', x1=x, y1=y-20, x2=x, y2=y-29, transform=f'rotate({d} {x} {y})')
        _추가(root, 'circle', cx=x, cy=y, r=13, fill=NAVY)
    elif kind == 'bowl':
        _추가(root, 'path', d=f'M{x-26} {y-2} H{x+26} A26 24 0 0 1 {x-26} {y-2} Z', fill=NAVY)
        g = _추가(root, 'g', stroke=NAVY, stroke_width=5, stroke_linecap='round')
        _추가(g, 'line', x1=x-2, y1=y-8, x2=x+16, y2=y-30)
        _추가(g, 'line', x1=x+8, y1=y-8, x2=x+26, y2=y-30)
    elif kind == 'leg':
        g = _추가(root, 'g', transform=f'rotate(-45 {x} {y})')
        _추가(g, 'ellipse', cx=x, cy=y-8, rx=17, ry=20, fill=NAVY)
        _추가(g, 'rect', x=x-4, y=y+6, width=8, height=18, fill=NAVY)
        _추가(g, 'circle', cx=x-6, cy=y+26, r=6, fill=NAVY)
        _추가(g, 'circle', cx=x+6, cy=y+26, r=6, fill=NAVY)
    else:
        _추가(root, 'circle', cx=x-2, cy=y, r=22, fill=NAVY)
        _추가(root, 'circle', cx=x+9, cy=y-8, r=19, fill=YELLOW)


def _v3장소사진(place):
    name = _장소명(place)
    for key, file, credit in _V3사진:
        if key in name and _원본사진(file):
            return _원본사진(file), credit
    photo = _장소사진(place) or _사진목록().get({'동성로거리': '동성로', '동성로 거리': '동성로'}.get(name, ''))
    if photo:
        return _그림(Path(photo[0]).name), f"사진: {photo[1]['author']} · {photo[1]['license']}"
    return None, ''


# 12/1 저녁: 팀장 의견("아무도 안 볼 것 같다")으로 SNS 카드뉴스를 다시 그림. 이예진 v3 시안(c73e493)의 순서·문구 원칙을 바탕으로 한다.
# 참고(팀장이 보낸 계정): 밀코 매거진 — 모든 장 위 같은 머리띠 · 칸 이름표, 사실은 작은 정보 타일, 표지에 목차 미리 보기.
#   On.K — 장마다 같은 틀(시리즈 느낌), 흰 테두리 스티커 사진. 하나투어 — 굵은 큰 제목.
# 테마(Anthropic theme-factory 원칙: 한 묶음에는 테마 하나 — 색 · 글꼴 · 꾸밈을 처음부터 끝까지 같게, 12/1 팀장 선택):
#   A 따뜻한 귀향(기본, A+B 포함) = 여행 다이어리 — 연한 회색 종이 · 테이프 붙인 폴라로이드 · 형광펜 제목
#   (12/1 밤 팀장: 크림 · 남색 바탕은 빼기 → 다이어리 = 연한 회색 #f1f0ec, 밤 잡지 = 검정 #141414)
#   B 별빛 밤 = 밤 잡지 — 검정 바탕 · 사진 꽉 채움 · 명조 큰 제목 · 얇은 선
#   C 정보 안내 → 12/1 밤 팀장 결정으로 따로 그리지 않고 A(다이어리)로 그린다(흰 가이드북·사진 스티커 시안 모두 '눈에 안 들어온다').
# canvas-design 원칙: 장식은 덜고, 아무것도 겹치거나 화면 밖으로 나가지 않게, 여백을 지킨다.
# 1박 2일 판매 상품이라 장마다 '몇 일차'를 보이고, 하루 흐름 대신 '1박 2일 일정' 한 장으로 보여 준다.
# 사진 출처는 사진 바로 아래에 적는다. 사진이 없는 장소는 캐릭터 그림으로 채운다(빈 바탕 없음).
_D별 = [(92, 196, 12), (1010, 210, 10), (980, 1250, 16), (54, 1290, 9), (1030, 640, 11), (40, 610, 12), (540, 1320, 7)]


def _d조건(b, language):
    c = _v3조건(b, language)
    c['톤'] = str((b.get('확인') or {}).get('톤앤매너') or 'A+B')
    c['테마'] = 'B' if c['톤'] == 'B' else 'A'  # 12/1 밤 팀장: C(가이드북)는 빼고 다이어리 · 밤 잡지 두 가지만
    return c


def _d색(c):
    NAVY, YELLOW = _V3['NAVY'], _V3['YELLOW']
    if c['테마'] == 'B':
        return dict(테마='B', bg='#141414', ink='#f4efe4', sub='#bdbdbd', 제목=YELLOW, dot=None, star=YELLOW, star_op='.75',
                    상자='none', 상자선='#ffffff55', 상자글='#f4efe4', 상자부='#bdbdbd', 그림자=False, 기울기=False, 명조=True,
                    강조=YELLOW, 탭=YELLOW, 노랑=YELLOW)
    return dict(테마='A', bg='#f1f0ec', ink=NAVY, sub='#4a5170', 제목=NAVY, dot=NAVY, star=NAVY, star_op='.22',
                상자='#fff', 상자선='none', 상자글=NAVY, 상자부='#5d6380', 그림자=True, 기울기=True, 명조=False,
                강조=_V3['ORANGE'], 탭=_V3['ORANGE'], 노랑=YELLOW)


def _d글꼴(c, 명조=False):
    if 명조:
        return ("font-family:'Yu Mincho','Noto Serif JP','Noto Serif KR',serif" if c['ja']
                else "font-family:'Noto Serif KR','HANBatang',serif")
    return ("font-family:'Yu Gothic','Noto Sans JP','Meiryo','Noto Sans KR',sans-serif" if c['ja']
            else "font-family:'Noto Sans KR','Malgun Gothic','Yu Gothic',sans-serif")


def _d판(c, night=False):
    """종이 한 장. 테마 하나를 끝까지 쓴다(night는 A 테마의 밤 카드 별 포인트에만 쓴다)."""
    W, H = _V3['W'], _V3['H']
    p = _d색(c)
    root = ET.Element(_tag('svg'), {'width': str(W), 'height': str(H), 'viewBox': f'0 0 {W} {H}'})
    defs = _추가(root, 'defs')
    sh = _추가(defs, 'filter', id='sh', x='-20%', y='-20%', width='140%', height='140%')
    _추가(sh, 'feDropShadow', dx=0, dy=10, stdDeviation=12, flood_color='#0b1022', flood_opacity='.22')
    _추가(root, 'rect', width=W, height=H, fill=p['bg'])
    if p['dot']:
        pat = _추가(defs, 'pattern', id='dot', width=36, height=36, patternUnits='userSpaceOnUse')
        _추가(pat, 'circle', cx=2, cy=2, r=2, fill=p['dot'], opacity='.10')
        _추가(root, 'rect', width=W, height=H, fill='url(#dot)')
    if p['star']:
        for x, y, r in _D별:
            _d별(root, x, y, r, _V3['YELLOW'] if (night and p['테마'] == 'A') else p['star'],
                 '.9' if (night and p['테마'] == 'A') else p['star_op'])
    root.set('data-font', _d글꼴(c))
    root.set('data-serif', _d글꼴(c, True))
    root.set('data-theme', p['테마'])
    root.set('data-yellow', p['노랑'])
    return root, p


def _d별(root, x, y, r, fill, opacity='1'):
    _추가(root, 'path', d=f'M{x} {y-r} Q{x} {y} {x+r} {y} Q{x} {y} {x} {y+r} Q{x} {y} {x-r} {y} Q{x} {y} {x} {y-r} Z',
          fill=fill, opacity=opacity)


def _d글(root, x, y, text, size, fill, weight='700', anchor='start', extra='', serif=False):
    t = _추가(root, 'text', x=x, y=y, fill=fill,
              style=f"{root.get('data-serif' if serif else 'data-font')};font-size:{size}px;font-weight:{weight}{extra}")
    if anchor != 'start':
        t.set('text-anchor', anchor)
    t.text = str(text)
    return t


def _d맞춤(text, size, width, least=28):
    while size > least and _폭(text, size) > width:
        size -= 2
    return size


def _d큰제목(root, p, x, y, text, size, anchor='start', fill=None):
    """카드 제목. A = 남색 글자 + 노란 형광펜, B = 명조 노란 글자."""
    w = _폭(text, size) - 2*len(text)
    sx = x - w/2 if anchor == 'middle' else x
    if p['테마'] == 'A':
        _추가(root, 'rect', x=sx - 8, y=y - size*.42, width=w + 16, height=size*.5, rx=6, fill=_V3['YELLOW'],
              transform=f'rotate(-1 {sx} {y})')
        _d글(root, x, y, text, size, fill or p['제목'], '900', anchor, ';letter-spacing:-2px')
    else:
        _d글(root, x, y, text, size, fill or p['제목'], '700', anchor, ';letter-spacing:-3px', serif=True)


def _d출처(credit, ja):
    if ja:
        for k, v in [('사진:', '写真:'), ('잘라 씀', 'トリミング'), ('국가유산청', '国家遺産庁'), ('대구광역시 남구', '大邱広域市南区'),
                     ('대구광역시', '大邱広域市'), ('공공누리 제1유형(출처표시)', '公共ヌリ第1類型(出典表示)'), ('공공누리 제1유형', '公共ヌリ第1類型'),
                     ('공공누리', '公共ヌリ')]:
            credit = credit.replace(k, v)
    return credit


def _d머리띠(root, c, page=None, total=None):
    """모든 장 맨 위 같은 머리띠(시리즈 느낌): 왼쪽 얼굴 + 이름, 오른쪽 장 번호. 사진 위에서도 읽히게 B는 흰 글씨."""
    M = _V3['M']
    p = _d색(c)
    on_photo = root.get('data-photo') == '1'
    ink = '#fff' if on_photo else p['ink']
    cx, cy, r = M + 24, 62, 24
    _추가(root, 'circle', cx=cx, cy=cy, r=r + 4, fill='#fff')
    clip = _추가(root.find(_tag('defs')), 'clipPath', id='face')
    _추가(clip, 'circle', cx=cx, cy=cy, r=r)
    _추가(root, 'image', href=_그림('얼굴_포롱이.webp'), x=cx - r, y=cy - r, width=2*r, height=2*r,
          preserveAspectRatio='xMidYMid slice', clip_path='url(#face)')
    name = c['L']('포롱이와 여울이의 ' + ('대구 하루 여행' if c['당일'] else '대구 1박 2일'),
                  'ポロンとヨウリの' + ('大邱日帰り旅' if c['당일'] else '大邱1泊2日'))
    _d글(root, M + 62, 72, name, 26, ink, '800')
    if page and total:
        _d글(root, _V3['W'] - M, 72, f'{page} / {total}', 26, '#fff' if on_photo else p['sub'], '700', 'end')


def _d탭(root, p, x, y, text, size=30):
    """칸 이름표: '1일차 · 낮'처럼 1박 2일 어디쯤인지. A = 주황 바탕, B = 노란 테두리."""
    w = _폭(text, size) + 44
    if p['테마'] == 'B':
        _추가(root, 'rect', x=x, y=y, width=w, height=size + 24, rx=(size + 24)/2, fill='none', stroke=_V3['YELLOW'], stroke_width=2.5)
        _d글(root, x + w/2, y + size + 6, text, size, _V3['YELLOW'], '700', 'middle')
    else:
        _추가(root, 'rect', x=x, y=y, width=w, height=size + 24, rx=12 if p['테마'] == 'A' else (size + 24)/2, fill=p['탭'])
        _d글(root, x + w/2, y + size + 6, text, size, '#fff', '800', 'middle')
    return w


def _d상자(parent, p, x, y, w, h, rx=22):
    """흰 쪽지(A) · 얇은 선 칸(B)."""
    return _추가(parent, 'rect', x=x, y=y, width=w, height=h, rx=rx, fill=p['상자'], stroke=p['상자선'],
                 stroke_width=2, **({'filter': 'url(#sh)'} if p['그림자'] else {}))


def _d각도(p, rot):
    return rot if p['기울기'] else 0


def _d사진틀(root, c, p, href, x, y, w, h, rot, credit='', 빈칸=None):
    """A = 테이프 붙인 폴라로이드(출처는 아래 흰 여백), B = 둥근 사진(출처는 바로 아래).
    href가 없으면 노란 칸(A) 또는 별빛 칸(B)에 캐릭터 그림. 돌려주는 값은 틀의 아래쪽 y."""
    NAVY, YELLOW = _V3['NAVY'], _V3['YELLOW']
    lines = _단어줄(_d출처(credit, c['ja']), min(w - 20, 600), 20) if credit else []
    if p['테마'] != 'A':
        cid = f'clip{int(x)}{int(y)}'
        clip = _추가(root.find(_tag('defs')), 'clipPath', id=cid)
        _추가(clip, 'rect', x=x, y=y, width=w, height=h, rx=28)
        if href:
            _추가(root, 'image', href=href, x=x, y=y, width=w, height=h, preserveAspectRatio='xMidYMid slice', clip_path=f'url(#{cid})')
        else:
            _추가(root, 'rect', x=x, y=y, width=w, height=h, rx=28, fill='#262626' if p['테마'] == 'B' else '#fff1cc')
            for sx, sy, r in [(x + 60, y + 70, 18), (x + w - 70, y + 90, 13), (x + w - 110, y + h - 60, 16), (x + 80, y + h - 90, 11)]:
                _d별(root, sx, sy, r, YELLOW if p['테마'] == 'B' else _V3['ORANGE'], '.7')
            if 빈칸:
                _추가(root, 'image', href=_그림(빈칸), x=x + 30, y=y + 20, width=w - 60, height=h - 30, preserveAspectRatio='xMidYMax meet')
        for i, s in enumerate(lines):
            _d글(root, x + 4, y + h + 30 + i*26, s, 20, p['sub'], '400')
        return y + h + (14 + len(lines)*26 if lines else 0)
    bottom = max(64, 34 + len(lines) * 26)
    g = _추가(root, 'g', transform=f'rotate({rot} {x + w/2} {y + h/2})')
    _추가(g, 'rect', x=x - 20, y=y - 20, width=w + 40, height=h + 20 + bottom, rx=4, fill='#fff', filter='url(#sh)')
    if href:
        _추가(g, 'image', href=href, x=x, y=y, width=w, height=h, preserveAspectRatio='xMidYMid slice')
    else:
        _추가(g, 'rect', x=x, y=y, width=w, height=h, fill=YELLOW)
        for sx, sy, r in [(x + 60, y + 70, 18), (x + w - 70, y + 90, 13), (x + w - 110, y + h - 60, 16), (x + 80, y + h - 90, 11)]:
            _d별(g, sx, sy, r, NAVY, '.45')
        if 빈칸:
            _추가(g, 'image', href=_그림(빈칸), x=x + 30, y=y + 20, width=w - 60, height=h - 30, preserveAspectRatio='xMidYMax meet')
    for i, s in enumerate(lines):
        t = _추가(g, 'text', x=x, y=y + h + 30 + i * 26, fill='#5d6380', style=f"{root.get('data-font')};font-size:20px;font-weight:400")
        t.text = s
    _추가(g, 'rect', x=x + w/2 - 95, y=y - 44, width=190, height=52, fill=YELLOW, opacity='.88',
          transform=f'rotate(-5 {x + w/2} {y - 18})')
    return y + h + bottom


def _d꽉사진(root, href, credit, ja, top=380, bottom_from=560):
    """B 테마: 사진을 화면 가득. 위·아래를 어둡게 해서 글씨가 읽히게. 출처는 오른쪽 아래."""
    W, H = _V3['W'], _V3['H']
    defs = root.find(_tag('defs'))
    for gid, stops in [('gt', [(0, '.7'), (1, '0')]), ('gb', [(0, '0'), ('.45', '.82'), (1, '.97')])]:
        g = _추가(defs, 'linearGradient', id=gid, x1=0, y1=0, x2=0, y2=1)
        for off, op in stops:
            _추가(g, 'stop', offset=off, stop_color='#0b0b0b', stop_opacity=op)
    _추가(root, 'image', href=href, width=W, height=H, preserveAspectRatio='xMidYMid slice')
    _추가(root, 'rect', width=W, height=top, fill='url(#gt)')
    _추가(root, 'rect', y=bottom_from, width=W, height=H - bottom_from, fill='url(#gb)')
    if credit:
        _d글(root, W - _V3['M'], H - 26, _d출처(credit, ja), 20, '#d9d9d9', '400', 'end')
    root.set('data-photo', '1')


def _d도장(root, x, y, a, b, rot=-10):
    """날짜 도장(일기장 날짜, A 테마만). 스탬프 투어의 인증 도장이 아니다."""
    ink = _V3['ORANGE']
    g = _추가(root, 'g', transform=f'rotate({rot} {x} {y})')
    _추가(g, 'circle', cx=x, cy=y, r=84, fill='#fff', stroke=ink, stroke_width=6)
    _추가(g, 'circle', cx=x, cy=y, r=70, fill='none', stroke=ink, stroke_width=2)
    for text, dy, size in [(a, -4, _d맞춤(a, 40, 120, 26)), (b, 36, _d맞춤(b, 26, 110, 18))]:
        t = _추가(g, 'text', x=x, y=y + dy, fill=ink, style=f"{root.get('data-font')};font-size:{size}px;font-weight:900")
        t.set('text-anchor', 'middle')
        t.text = text


def _d말풍선(root, x, y, lines, 사실, size=34, tail='right', at=None):
    """사실(여울이) = 남색 바탕 흰 글씨, 감탄(포롱이) = 흰 바탕 남색 글씨·남색 테두리."""
    NAVY = _V3['NAVY']
    fill, stroke, color = (NAVY, '#fff', '#fff') if 사실 else ('#fff', NAVY, NAVY)
    w = max(_폭(s, size) for s in lines) + 64
    h = round(size * 1.32) * len(lines) + 36
    g = _추가(root, 'g', filter='url(#sh)')
    _추가(g, 'rect', x=x, y=y, width=w, height=h, rx=min(40, h/2), fill=fill, stroke=stroke, stroke_width=4)
    if tail == 'right':
        at = y + h/2 if at is None else at
        tx = x + w
        d, cov = f'M{tx-2} {at-16} L{tx+30} {at+6} L{tx-2} {at+18} Z', (tx-7, at-14, 7, 30)
    else:
        at = x + w*.7 if at is None else at
        ty = y + h
        d, cov = f'M{at-16} {ty-2} L{at} {ty+28} L{at+18} {ty-2} Z', (at-14, ty-7, 30, 7)
    _추가(g, 'path', d=d, fill=fill, stroke=stroke, stroke_width=4, stroke_linejoin='round')
    _추가(g, 'rect', x=cov[0], y=cov[1], width=cov[2], height=cov[3], fill=fill)
    for i, s in enumerate(lines):
        t = _추가(g, 'text', x=x + w/2, y=y + 18 + size*.98 + i*round(size*1.32), fill=color,
                  style=f"{root.get('data-font')};font-size:{size}px;font-weight:700")
        t.set('text-anchor', 'middle')
        t.text = s
    return w, h


def _d캐릭터(root, symbol, x, y, w, h):
    _추가(root, 'image', href=_단독그림(symbol), x=x, y=y, width=w, height=h, preserveAspectRatio='xMidYMax meet')


def _d아이콘(root, kind, x, y, r=40):
    """일정 줄 앞 동그라미 아이콘. 숙박은 침대 모양."""
    NAVY = _V3['NAVY']
    _추가(root, 'circle', cx=x, cy=y, r=r, fill=root.get('data-yellow') or _V3['YELLOW'])
    if kind == 'bed':
        _추가(root, 'rect', x=x - 24, y=y - 4, width=48, height=16, rx=4, fill=NAVY)
        _추가(root, 'rect', x=x - 24, y=y - 18, width=16, height=14, rx=4, fill=NAVY)
        _추가(root, 'rect', x=x - 24, y=y + 10, width=6, height=10, fill=NAVY)
        _추가(root, 'rect', x=x + 18, y=y + 10, width=6, height=10, fill=NAVY)
    else:
        _v3아이콘(root, kind, x, y)


def _코스사진들(b, scenes, 개수):
    """표지에 붙일 코스 장소 사진(예진 사진·랜딩 사진, 출처 있는 것만). 같은 사진은 한 번만."""
    out, seen = [], set()
    for s in scenes:
        if s.get('시간칸') in ['점심', '숙박']:
            continue
        href, credit = _v3장소사진(s['장소'])
        if href and href not in seen:
            seen.add(href)
            out.append((href, credit))
        if len(out) >= 개수:
            break
    return out


def _d이름(c, place):
    n = _장소명(place)
    return _짧은이름(_일본어표기().get(n, n) if c['ja'] else n)


def _d일정(b, c, scenes, rows):
    """1박 2일 일정(일차별 줄 목록). 코스 시간표 순서 그대로, 저녁은 그날 저녁 후보가 있으면 숙박 앞에 '저녁 고르기'."""
    L = c['L']
    meals = {m.get('day', 1) for m in b.get('저녁후보') or [] if m.get('후보') or m.get('이름')}
    dinner = ('leg', L('저녁 고르기', '夕食えらび'), L('치킨 포함 후보 중', 'チキンを含む候補から'))
    days = {}
    for s, r in zip(scenes, list(rows) + [{}] * len(scenes)):
        day = (r or {}).get('일차') or 1
        slot = s.get('시간칸')
        items = days.setdefault(day, [])
        if slot == '점심':
            items.append(('bowl', L('점심 자유시간', '昼食・自由時間'), L('주변에서 골라요', '周辺で選べます')))
        elif slot == '숙박':
            if day in meals and not any(k == 'leg' for k, _, _ in items):
                items.append(dinner)
            area = str(s.get('장소', '')).split('·', 1)[-1].strip() if '·' in str(s.get('장소', '')) else ''
            items.append(('bed', L('하룻밤 머물기', '一泊する'), L(area, {'중구 도심': '中区の都心'}.get(area, '')) if area else ''))
        elif str(s.get('장소', '')).startswith(('점심 자유시간', '저녁 고르기')):
            continue
        else:
            kind = 'moon' if slot == '밤' else 'leg' if slot == '저녁' else 'sun'
            items.append((kind, _d이름(c, s['장소']), L({'낮': '낮 관광', '저녁': '저녁', '밤': '밤'}.get(slot, slot or ''),
                                                       {'낮': '昼の観光', '저녁': '夕方', '밤': '夜'}.get(slot, slot or ''))))
    for day in meals:
        items = days.setdefault(day, [])
        if not any(k == 'leg' for k, _, _ in items):
            items.append(dinner)
    return sorted(days.items())


def _d목차(root, c, p, plan, x, y, w):
    """표지 목차 미리 보기(밀코식): 일차별로 갈 곳을 한 줄씩. 돌려주는 값은 상자 아래 y."""
    L = c['L']
    lines = []
    for day, items in plan:
        text = ' → '.join(name for _, name, _ in items)
        for i, s in enumerate(_단어줄(text, w - 150, 28)[:2]):
            lines.append((L(f'{day}일차', f'{day}日目') if i == 0 else '', s))
    h = 36 + len(lines) * 46
    _d상자(root, p, x, y, w, h, 20)
    for i, (label, s) in enumerate(lines):
        yy = y + 50 + i*46
        if label:
            _d글(root, x + 28, yy, label, 28, p['강조'], '900')
        _d글(root, x + 150, yy, s, 28, p['상자글'], '700')
    return y + h


def _SNS표지v3(b, language, cover, scenes=(), rows=()):
    """01 표지: 사진 + 큰 제목 + AI 표지 한 줄 + 1박 2일 목차 미리 보기 + 포롱이.
    A = 폴라로이드 두 장(가을이면 단풍 + 코스 사진), B = 사진 한 장 꽉 채움, C = 위쪽 둥근 사진 한 장."""
    c = _d조건(b, language)
    ja, L = c['ja'], c['L']
    W, H, M = (_V3[k] for k in ['W', 'H', 'M'])
    root, p = _d판(c)
    photos = []
    if c['계절'] == '가을' and _표지배경():
        photos.append((_표지배경(), '사진: 대구광역시 남구 · 공공누리 제1유형'))
    photos += _코스사진들(b, scenes, 2 - len(photos))  # 사진은 두 장까지(겹치면 출처가 가려진다)
    l1 = (f"{c['계절ja']}の大邱、" if c['계절ja'] else '大邱、') if ja else (f"{c['계절']} 대구," if c['계절'] else '대구,')
    l2 = L('낮부터 밤까지', '昼から夜まで')
    plan = _d일정(b, c, scenes, rows)
    감탄 = L(f"와, {c['계절']} 대구다!" if c['계절'] else '와, 대구다!', f"わあ、{c['계절ja']}の大邱だ！" if c['계절ja'] else 'わあ、大邱だ！')
    if p['테마'] == 'B' and photos:
        _d꽉사진(root, photos[0][0], photos[0][1], ja, 360, 520)
        size = min(_d맞춤(l1, 132, W - 2*M), _d맞춤(l2, 132, W - 2*M))
        y = 760
        _d글(root, M, y, l1, size, '#fff', '700', extra=';letter-spacing:-4px', serif=True)
        _d글(root, M, y + size*1.1, l2, size, _V3['YELLOW'], '700', extra=';letter-spacing:-4px', serif=True)
        y += size*1.1 + 64
        for line in _단어줄(cover, W - 2*M, 36, True)[:2]:
            _d글(root, M, y, line, 36, '#efefef', '300')
            y += 46
        _d목차(root, c, dict(p, 상자='#0b0b0b99'), plan, M, y + 10, W - 2*M - 240)
        _d캐릭터(root, 'chD', W - M - 210, H - 70 - 280, 210, 280)
        return root
    spots = {1: [(170, 160, 740, 470, -3)], 2: [(100, 170, 450, 450, -5), (620, 160, 340, 360, 5)]}
    if photos:
        for (href, credit), (x, yy, w, h, r) in zip(photos, spots[len(photos)]):
            _d사진틀(root, c, p, href, x, yy, w, h, r, credit)
    else:
        _d사진틀(root, c, p, None, 170, 160, 740, 470, -3, 빈칸='캐릭터_낮_크로스백.webp')
    _d도장(root, 900 if len(photos) != 1 else 930, 720 if len(photos) != 1 else 180,
           L('하루' if c['당일'] else '1박2일', '日帰り' if c['당일'] else '1泊2日'), L('대구', '大邱'), -12)
    y = 790
    size = min(_d맞춤(l1, 116, W - 2*M), _d맞춤(l2, 116, W - 2*M))
    _d글(root, M, y, l1, size, p['제목'], '900', extra=';letter-spacing:-3px')
    _d큰제목(root, p, M, y + size*1.08, l2, size)
    y += size*1.08 + 62
    for line in _단어줄(cover, W - 2*M, 36, True)[:2]:
        _d글(root, M, y, line, 36, p['sub'], '500')
        y += 46
    _d목차(root, c, p, plan, M, y + 6, W - 2*M - 250)
    _d캐릭터(root, 'chC', W - M - 220, H - 40 - 290, 220, 290)
    _d말풍선(root, W - M - 220 - 30, H - 40 - 290 - 64, [감탄], False, 28, tail='down', at=W - M - 110)
    _d글(root, M, H - 40, L('옆으로 넘겨 보세요', '横にめくってね'), 26, p['ink'], '700')
    return root


def _SNS소개(b, language, scenes=()):
    """02 소개: 여행 티켓 두 장(미리 보는 것 · 고르는 것) + 코스 장소 사진. 숙소·가격·혜택은 미정이라 넣지 않는다.
    12/1 밤 팀장: 캐릭터가 모든 장에 나올 필요는 없다 → 사진이 있으면 캐릭터 대신 코스 사진(출처 표시)."""
    c = _d조건(b, language)
    L = c['L']
    W, M, NAVY, YELLOW = (_V3[k] for k in ['W', 'M', 'NAVY', 'YELLOW'])
    root, p = _d판(c)
    _d탭(root, p, M, 112, L('여행 소개', '旅のしょうかい'))
    head = L('이런 여행이에요', 'こんな旅です')
    _d큰제목(root, p, M, 280, head, _d맞춤(head, 96, W - 2*M))
    tickets = [(L('미리 보는 것', '事前に見るもの'), [L('캐릭터 지도로', 'キャラクター地図で'), L('하루를 둘러봐요', '一日を見てまわる')], -2, 'sun'),
               (L('고르는 것', '選ぶもの'), [L('저녁은 정해 주지 않아요,', '夕食は決めつけません、'), L('치킨 포함 후보 중에 골라요', 'チキンを含む候補から選べます')], 1.5, 'leg')]
    for i, (label, lines, rot, ico) in enumerate(tickets):
        x, y, w, h = M + 10, 350 + i*250, W - 2*M - 20, 210
        g = _추가(root, 'g', transform=f'rotate({_d각도(p, rot)} {x + w/2} {y + h/2})')
        _d상자(g, p, x, y, w, h)
        stub = YELLOW if (i == 0 or p['테마'] == 'B') else NAVY
        if p['테마'] == 'A':
            _추가(g, 'rect', x=x, y=y, width=150, height=h, rx=22, fill=stub)
            _추가(g, 'rect', x=x + 120, y=y, width=30, height=h, fill=stub)
            for cy in [y, y + h]:
                _추가(g, 'circle', cx=x + 150, cy=cy, r=18, fill=p['bg'])
            _추가(g, 'line', x1=x + 150, y1=y + 26, x2=x + 150, y2=y + h - 26, stroke='#c9cbd6', stroke_width=4, stroke_dasharray='10 10')
            if i == 1:
                _추가(g, 'circle', cx=x + 75, cy=y + h/2, r=40, fill=p['노랑'])
            _v3아이콘(g, ico, x + 75, y + h/2)
        else:
            _d아이콘(g, ico, x + 75, y + h/2, 44)
        t = _추가(g, 'text', x=x + 190, y=y + 62, fill=p['상자부'],
                  style=f"{root.get('data-font')};font-size:28px;font-weight:700")
        t.text = label
        for j, s in enumerate(lines):
            size = _d맞춤(s, 46, w - 230, 32)
            t = _추가(g, 'text', x=x + 190, y=y + 122 + j*58, fill=p['상자글'],
                      style=f"{root.get('data-font')};font-size:{size}px;font-weight:900")
            t.text = s
    photos = _코스사진들(b, scenes, 3)[-2:]  # 표지 첫 장과 겹치지 않게 뒤쪽 사진부터
    if p['테마'] == 'B' and photos:
        _d사진틀(root, c, p, photos[-1][0], M, 870, W - 2*M, 270, 0, photos[-1][1])
    elif photos:
        spots = [(110, 890, 380, 230, -3), (590, 880, 380, 230, 3)] if len(photos) == 2 else [(250, 885, 580, 230, -2)]
        for (href, credit), (x, y, w, h, r) in zip(photos, spots):
            _d사진틀(root, c, p, href, x, y, w, h, r, credit)
    else:  # 사진이 하나도 없을 때만 캐릭터로 채운다(빈 바탕 없음)
        _사진(root, '캐릭터_밤_크로스백_별랜턴.webp' if p['테마'] == 'B' else '캐릭터_낮_크로스백.webp', 240, 860, W - 480, 330)
    _d글(root, W/2, 1246, L('포롱이와 여울이를 따라', 'ポロンとヨウリと一緒に'), 36, p['ink'], '500', 'middle')
    _d글(root, W/2, 1298, L('대구에서 하루를 보내요' if c['당일'] else '대구에서 1박 2일을 보내요',
                            '大邱で一日を過ごそう' if c['당일'] else '大邱で1泊2日を過ごそう'), 38, p['ink'], '900', 'middle')
    return root


def _SNS흐름(b, language, scenes=(), rows=()):
    """03 1박 2일 일정: 일차마다 칸 한 장, 코스 순서대로 장소 · 점심 자유시간 · 저녁 고르기 · 하룻밤 머물기."""
    c = _d조건(b, language)
    L = c['L']
    W, H, M = (_V3[k] for k in ['W', 'H', 'M'])
    root, p = _d판(c)
    plan = _d일정(b, c, scenes, rows) or [(1, [])]
    one = c['당일'] or len(plan) == 1
    _d탭(root, p, M, 112, L('하루 일정' if one else '1박 2일 일정', '一日の予定' if one else '1泊2日の予定'))
    head = L('하루는 이렇게 흘러가요' if one else '1박 2일, 이렇게 흘러가요', '一日の流れ' if one else '1泊2日の流れ')
    _d큰제목(root, p, M, 270, head, _d맞춤(head, 84, W - 2*M))
    n = sum(len(items) for _, items in plan)
    row_h = max(74, min(96, (H - 330 - 150 - len(plan)*96) // max(n, 1)))
    y = 320
    for day, items in plan:
        h = 80 + len(items)*row_h
        _d상자(root, p, M, y, W - 2*M, h, 24)
        _d탭(root, p, M + 28, y + 22, L(f'{day}일차', f'{day}日目'), 28)
        for i, (kind, name, sub) in enumerate(items):
            cy = y + 80 + i*row_h + row_h/2
            if i:
                _추가(root, 'line', x1=M + 28, y1=cy - row_h/2, x2=W - M - 28, y2=cy - row_h/2,
                      stroke='#ffffff30' if p['테마'] == 'B' else _V3['LINE'], stroke_width=2)
            _d아이콘(root, kind, M + 70, cy, 30)
            _d글(root, M + 122, cy + 13, name, _d맞춤(name, 38, 470, 26), p['상자글'], '900')
            if sub:
                _d글(root, W - M - 32, cy + 11, sub, _d맞춤(sub, 26, 330, 18), p['상자부'], '500', 'end')
        y += h + 24
    _d글(root, M, H - 56, L('점심 · 저녁은 각자 골라 결제해요', '昼食・夕食は各自で選んでお支払い'), 30, p['ink'], '500')
    return root


def _d말풍선글(scene, language, ja):
    """말풍선은 4단계 AI 원문만: 한국어는 문구목록 말풍선, 다른 언어는 번역목록의 말풍선 번역(없으면 비움)."""
    bubbles = (scene.get('문구') or {}).get('말풍선') or {}
    who = '여울이' if bubbles.get('여울이') or not bubbles.get('포롱이') else '포롱이'
    if ja:
        tr = next((t for t in scene.get('번역', []) if t.get('언어') == language), {})
        return who, (tr.get('말풍선') or {}).get(who, '')
    return who, bubbles.get(who, '')


def _SNS장소(b, scene, language, row=None, 여러날=False, 다음=''):
    """04~ 장소 카드: 칸 이름표 + 사진 + 큰 장소 이름 + 장면 제목·본문 + 정보 타일(언제 · 머무는 시간 · 다음 일정) + 말풍선.
    B 테마이고 사진이 있으면 사진을 화면 가득 깔고 글은 아래 어두운 곳에."""
    c = _d조건(b, language)
    ja, L = c['ja'], c['L']
    W, H, M, NAVY = (_V3[k] for k in ['W', 'H', 'M', 'NAVY'])
    night = scene.get('시간칸') in ['저녁', '밤']
    root, p = _d판(c, night)
    href, credit = _v3장소사진(scene['장소'])
    name = _d이름(c, scene['장소'])
    head, body = _원문(scene, language)
    if ja and head == scene['장소']:
        head = name  # 번역에 제목 칸이 없으면 한국어 주소 대신 일본어 장소 이름
    day = (row or {}).get('일차') or 1
    slot = _랜딩시각(row or {}, scene) if row else scene.get('시간칸', '')
    slot = L(slot, {'오전': '午前', '오후': '午後', '낮': '昼', '저녁': '夕方', '밤': '夜'}.get(slot, slot))
    when = (L(f'{day}일차 · ', f'{day}日目・') if 여러날 else '') + slot
    stay = (row or {}).get('머무는시간')
    tiles = [(L('언제', 'いつ'), when)]
    if isinstance(stay, (int, float)) and stay > 0:
        tiles.append((L('머무는 시간', '滞在'), L(f'약 {stay:g}분', f'約{stay:g}分')))
    if 다음:
        tiles.append((L('다음 일정', '次の予定'), 다음))
    tile_h, tile_y = 120, H - 56 - 120
    who, text = _d말풍선글(scene, language, ja)
    symbol = {('여울이', False): 'chE', ('여울이', True): 'chF', ('포롱이', False): 'chC', ('포롱이', True): 'chD'}[(who, night or p['테마'] == 'B')]
    full = p['테마'] == 'B' and href
    if full:
        _d꽉사진(root, href, credit, ja, 300, 520)
        _d탭(root, p, M, 112, when)
    else:
        _d탭(root, p, M, 112, when)
    # 글 묶음 높이를 먼저 재고, 남는 높이만큼 사진을 키운다. 원문은 자르지 않고 글자를 줄여 맞춘다.
    ns = _d맞춤(name, 120 if full else 104, W - 2*M, 64)
    for hs, bs in [(42, 32), (40, 30), (38, 28), (36, 27), (34, 26), (30, 24)]:
        hl, bl = _단어줄(head, W - 2*M, hs), _단어줄(body, W - 2*M, bs)
        text_h = ns + 24 + len(hl)*round(hs*1.3) + 10 + len(bl)*round(bs*1.45)
        if text_h <= 400:
            break
    if full:
        y = tile_y - 40 - text_h + ns
        bubble_anchor = y - ns - 60
    else:
        ph = max(340, min(600, tile_y - 36 - text_h - 50 - 64 - 200))
        pw = 800 if p['테마'] == 'A' else W - 2*M
        px, py = (W - pw)/2, 200
        frame_bottom = _d사진틀(root, c, p, href, px, py, pw, ph, -2, credit if href else '',
                               빈칸=None if href else ('캐릭터_밤_크로스백_별랜턴.webp' if (night or p['테마'] == 'B') else '캐릭터_낮_크로스백.webp'))
        y = frame_bottom + 40 + ns
        bubble_anchor = py + ph - 50
    _d큰제목(root, p, M, y, name, ns, fill='#fff' if full else None)
    y += 14
    for s in hl:
        y += round(hs*1.3)
        _d글(root, M, y, s, hs, _V3['YELLOW'] if full else p['ink'], '800')
    y += 10
    for s in bl:
        y += round(bs*1.45)
        _d글(root, M, y, s, bs, '#e6e6e6' if full else p['sub'], '300' if full else '400')
    # 정보 타일(밀코식): 코스 값 그대로만
    gap = 16
    tw = (W - 2*M - gap*(len(tiles) - 1)) / len(tiles)
    tp = dict(p, 상자='#0b0b0bcc') if full else p
    for i, (label, value) in enumerate(tiles):
        tx = M + i*(tw + gap)
        _d상자(root, tp, tx, tile_y, tw, tile_h, 20)
        _d글(root, tx + 24, tile_y + 44, label, 24, p['강조'], '800')
        _d글(root, tx + 24, tile_y + 94, value, _d맞춤(value, 36, tw - 48, 20), p['상자글'], '900')
    # 캐릭터는 사진 오른쪽 아래(B 꽉 사진은 장소 이름 위 오른쪽), 말풍선은 그 왼쪽.
    if href and text:  # 12/1 밤 팀장: 캐릭터는 말풍선(AI 원문)이 있을 때만
        _d캐릭터(root, symbol, W - 30 - 210, bubble_anchor + (60 - 270 if not full else -230), 210, 270)
    if text:
        size = 32
        lines = _단어줄(text, 540, size, True)
        while len(lines) > 3 and size > 24:
            size -= 2
            lines = _단어줄(text, 540, size, True)
        bw = max(_폭(s, size) for s in lines) + 64
        bh = round(size * 1.32) * len(lines) + 36
        if href:
            top = bubble_anchor - bh if not full else bubble_anchor - 170 - bh/2
            _d말풍선(root, W - 30 - 210 - bw - 6, top, lines, who == '여울이', size, 'right', top + bh/2)
        else:
            _d말풍선(root, (W - (800 if p['테마'] == 'A' else W - 2*M))/2 + 30, 230, lines, who == '여울이', size, 'down')
    return root


def _SNS저녁(b, meal, language, 여러날):
    """저녁 고르기: 관광객 화면과 같은 저녁 후보(고를 수 있는 것만)를 고르기 쪽지로. 메뉴·예약·혜택은 넣지 않는다."""
    c = _d조건(b, language)
    L = c['L']
    W, H, M, NAVY, YELLOW = (_V3[k] for k in ['W', 'H', 'M', 'NAVY', 'YELLOW'])
    root, p = _d판(c, True)
    _d탭(root, p, M, 112, (L(f"{meal.get('day', 1)}일차 · ", f"{meal.get('day', 1)}日目・") if 여러날 else '') + L('저녁', '夕食'))
    head = L('저녁은 골라요', '夕食は選ぼう')
    _d큰제목(root, p, M, 290, head, _d맞춤(head, 100, W - 2*M))
    _d글(root, M, 356, L('후보 중 하나, 또는 다른 곳도 좋아요', '候補からひとつ、ほかのお店もOK'), 36, p['ink'], '500')
    cands = meal.get('후보') or [{'이름': n} for n in meal.get('이름', [])]
    gap, rh = (212, 188) if len(cands) <= 3 else (140, 124)
    y = 400
    for i, cand in enumerate(cands):
        chicken = cand.get('치킨')
        rot = _d각도(p, [-1.5, 1, -0.8, 1.2][i % 4])
        g = _추가(root, 'g', transform=f'rotate({rot} {W/2} {y + rh/2})')
        _d상자(g, p, M, y, W - 2*M, rh, 20)
        _추가(g, 'circle', cx=M + 64, cy=y + rh/2, r=26, fill='none', stroke=p['상자글'], stroke_width=5)
        tag = L('대구 치킨', 'テグのチキン') if chicken else L('다른 대구 음식', 'ほかの大邱グルメ')
        tw = _폭(tag, 26) + 40
        _추가(g, 'rect', x=M + 120, y=y + 22, width=tw, height=44, rx=22,
              fill=p['노랑'] if chicken else (_V3['ORANGE'] if p['테마'] == 'B' else NAVY))
        t = _추가(g, 'text', x=M + 120 + tw/2, y=y + 53, fill=NAVY if chicken else '#fff',
                  style=f"{root.get('data-font')};font-size:26px;font-weight:700")
        t.set('text-anchor', 'middle')
        t.text = tag
        t = _추가(g, 'text', x=M + 120, y=y + rh - 30, fill=p['상자글'],
                  style=f"{root.get('data-font')};font-size:{56 if rh > 140 else 42}px;font-weight:900")
        t.text = cand['이름']
        walk = cand.get('도보')
        note = (L('조금 멀어요 · 택시나 버스 추천', '少し遠いです・タクシーやバスがおすすめ') if cand.get('멀다')
                else L(f'앞 일정에서 도보 약 {walk}분', f'前の日程から徒歩約{walk}分') if isinstance(walk, (int, float)) else '')
        if note:
            t = _추가(g, 'text', x=W - M - 30, y=y + 53, fill=p['상자부'], style=f"{root.get('data-font')};font-size:26px;font-weight:500")
            t.set('text-anchor', 'end')
            t.text = note
        y += gap
    _d글(root, M, H - 104, L('예약은 아니에요 · 방문 전 영업시간 · 휴무 확인', '予約ではありません・営業時間と定休日は事前に確認'), 30, p['ink'], '500')
    _d글(root, M, H - 58, L('식사는 각자 골라 결제해요', '食事は各自で選んでお支払い'), 26, p['sub'], '400')
    return root


def _SNS끝(b, language, last, tags):
    """마지막 장: 밤 엔딩. 큰 달 앞에 별랜턴 든 둘 + AI 마지막 한 줄·해시태그 + 출처 안내."""
    c = _d조건(b, language)
    L = c['L']
    W, M, NAVY, YELLOW = (_V3[k] for k in ['W', 'M', 'NAVY', 'YELLOW'])
    root, p = _d판(c, True)
    a, bb = L('저녁 다음,', '夕食のあと、'), L('밤 산책까지', '夜さんぽまで')
    _d글(root, W/2, 230, a, _d맞춤(a, 88, W - 2*M), p['ink'], '700' if p['명조'] else '900', 'middle', ';letter-spacing:-2px', serif=p['명조'])
    _d큰제목(root, p, W/2, 340, bb, _d맞춤(bb, 104, W - 2*M), 'middle')
    _d글(root, W/2, 415, L('별랜턴을 켜고 밤 산책도 골라요', '星ランタンを灯して夜さんぽも選べます'), 34, p['ink'], '500', 'middle')
    _추가(root, 'circle', cx=W/2, cy=690, r=240, fill=p['노랑'], opacity='.18')
    _추가(root, 'circle', cx=W/2, cy=690, r=180, fill=p['노랑'], opacity='.22')
    _사진(root, '캐릭터_밤_크로스백_별랜턴.webp', M + 80, 460, W - 2*M - 160, 450)
    y = 975
    for s in _단어줄(last or L('포롱이와 여울이가 함께 걷는 밤', 'ポロンとヨウリと歩く夜'), W - 2*M, 42, True)[:2]:
        _d글(root, W/2, y, s, 42, YELLOW if p['테마'] == 'B' else p['제목'], '700' if p['명조'] else '900', 'middle', serif=p['명조'])
        y += 54
    for s in ([s for s in str(tags or '').split('\n') if s][:2] or [L('저녁과 밤을 골라 나만의 하루를 이어요', '夕食と夜を選んで自分だけの一日に')]):
        _d글(root, W/2, y, s, 28, p['ink'], '500', 'middle')
        y += 40
    save = L('저장해 두고 여행 계획할 때 꺼내 봐요', '保存して旅の計画に使ってね')
    w = _폭(save, 30) + 64
    _추가(root, 'rect', x=W/2 - w/2, y=y + 6, width=w, height=62, rx=31, fill=p['노랑'])
    save_ink = NAVY
    _d글(root, W/2, y + 48, save, 30, save_ink, '800', 'middle')
    _추가(root, 'line', x1=M, y1=1214, x2=W - M, y2=1214, stroke=p['sub'], stroke_opacity='.4', stroke_width=2)
    _d글(root, M, 1256, L('사진 출처는 각 사진 아래에 적었어요', '写真の出典は各写真の下に記載'), 24, p['sub'], '400')
    _d글(root, M, 1292, L('운영시간 · 휴무는 바뀔 수 있어 방문 전 확인이 필요해요', '営業時間・休みは変わることがあるので事前に確認してください'), 24, p['sub'], '400')
    return root


def _d다음(c, scenes, rows, i, meals):
    """장소 카드 '다음 일정' 타일: 코스 시간표의 다음 칸(점심 자유시간 · 저녁 고르기 · 하룻밤 머물기 · 다음 장소)."""
    L = c['L']
    day = ((rows[i] if i < len(rows) else {}) or {}).get('일차') or 1
    for j in range(i + 1, len(scenes)):
        s, r = scenes[j], (rows[j] if j < len(rows) else {}) or {}
        if (r.get('일차') or 1) != day:
            return L('저녁 고르기', '夕食えらび') if day in meals else ''
        slot = s.get('시간칸')
        if slot == '점심' or str(s.get('장소', '')).startswith('점심 자유시간'):
            return L('점심 자유시간', '昼食・自由時間')
        if slot == '숙박':
            return L('저녁 고르기', '夕食えらび') if day in meals else L('하룻밤 머물기', '一泊する')
        if str(s.get('장소', '')).startswith('저녁 고르기'):
            return L('저녁 고르기', '夕食えらび')
        return _d이름(c, s['장소'])
    return L('저녁 고르기', '夕食えらび') if day in meals else ''


def _SNS카드뉴스(b, language, scenes, rows):
    """01 표지 → 02 소개 → 03 1박 2일 일정 → 장소 카드(그날 장소 뒤에 저녁 고르기) → 밤 엔딩.
    점심 자유시간·숙박은 카드를 만들지 않는다(예진 시안: 점심 = 자유시간 카드 없음). 다 만든 뒤 머리띠·장 번호를 붙인다."""
    kind = 'SNS 카드뉴스'
    c = _d조건(b, language)
    pages = [_SNS표지v3(b, language, _짧은글(b, kind, '표지한줄', language, '대구의 낮과 밤을 만나요'), scenes, rows),
             _SNS소개(b, language, scenes), _SNS흐름(b, language, scenes, rows)]
    meals = {m.get('day', 1): m for m in b.get('저녁후보') or [] if m.get('후보') or m.get('이름')}
    days = [(r or {}).get('일차') or 1 for r in rows]
    여러날 = len(meals) > 1 or len(set(days)) > 1
    for i, s in enumerate(scenes):
        if s.get('시간칸') not in ['점심', '숙박'] and not str(s.get('장소', '')).startswith(('점심 자유시간', '저녁 고르기')):
            pages.append(_SNS장소(b, s, language, rows[i] if i < len(rows) else None, 여러날, _d다음(c, scenes, rows, i, set(meals))))
        day = days[i] if i < len(days) else 1
        nxt = days[i+1] if i + 1 < len(scenes) and i + 1 < len(days) else None
        if nxt != day and day in meals:
            pages.append(_SNS저녁(b, meals.pop(day), language, 여러날))
    for m in list(meals.values()):
        pages.append(_SNS저녁(b, m, language, 여러날))
    pages.append(_SNS끝(b, language, _짧은글(b, kind, '마지막한줄', language, ''), _짧은글(b, kind, '해시태그', language, '')))
    for i, p in enumerate(pages):
        _d머리띠(p, c, i + 1 if i else None, len(pages))
        for k in ['data-font', 'data-serif', 'data-theme', 'data-photo', 'data-yellow']:
            p.attrib.pop(k, None)
    return pages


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
        for i, s in enumerate(scenes if kind not in ['포스터', 'SNS 카드뉴스'] else []):
            # A3 포스터와 리플릿에도 원문을 빠짐없이 담는 상세 면을 둔다.
            pages.extend(_장면쪽(kind, s, rows[i], i+1, tone, language, url))
        if kind == 'SNS 카드뉴스':
            # 12/1: 예진 SNS 카드뉴스 v3(표지·소개·하루 흐름·장소·저녁 고르기·밤 엔딩)로 바꿈.
            pages = _SNS카드뉴스(b, language, scenes, rows)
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
                            '원본': '정리본/홍보물/' + {'스탬프 투어 북': '스탬프북_A5_구매자용_시안_v2.svg', 'SNS 카드뉴스': 'SNS카드뉴스_원고코스/'}.get(kind, 시안[kind][0])})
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
