"""통합 시안의 배경·구도·캐릭터를 재사용하는 코스별 홍보물과 QR 랜딩.

문구를 만들지 않는다. 4단계 에이전트 출력과 확정 코스만 배치한다.
정리본 원본은 보존하며, 생성 SVG에는 예시 코스·기존 QR을 남기지 않는다.
"""
import base64
import copy
import html
import io
import json
import math
import re
import unicodedata
import xml.etree.ElementTree as ET
from functools import lru_cache
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from app.단계4_홍보검토.낱말 import (같은언어, 글자폭넓음, 말, 낱말, 사진출처, 언어코드, 장소이름, 장소표, 표 as 낱말표,
                                 기간 as 낱말기간, 코스이름 as 낱말코스이름, 시각 as 낱말시각)

ROOT = Path(__file__).resolve().parents[2]
# 한·일·중(간체·번체) 글꼴을 모두 둔다. 12/02 중국어판 추가.
_글꼴 = 'Malgun Gothic,Noto Sans JP,Noto Sans KR,Noto Sans SC,Noto Sans TC,Microsoft YaHei,Microsoft JhengHei,sans-serif'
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


# 12/02: 관광객 랜딩을 일본어로 바꿔도 제목·기간·지역 표시가 한국어로 남던 문제.
# 코스 이름은 담당자가 쓴 글이라 지어내 번역하지 않는다. 지역·계절·기간·'여행' 낱말로만 된 이름일 때만 바꾼다.
# 같은 날 오후: 낱말은 화면낱말표.json으로 옮기고 일본어·영어·중국어 간체·번체를 함께 다룬다(낱말.py).
def _일본어기간(기간):
    return 낱말기간(기간, '일본어')


def _일본어코스명(이름):
    return 낱말코스이름(이름, '일본어')


def _알맞은줄(text, width, size):
    """영어처럼 로마자가 한·중·일 글자보다 많은 글은 단어 단위로, 나머지는 예전처럼 글자 단위로 줄을 바꾼다(12/02)."""
    text = str(text or '')
    latin = sum(ch.isascii() and ch.isalpha() for ch in text)
    wide = sum(unicodedata.east_asian_width(ch) in 'WF' for ch in text)
    return _단어줄(text, width, size) if latin > wide else _줄(text, width, size)


def _문자(root, text, x, y, width, size=18, color='#202a49', weight='400'):
    text = _글(text)
    # 12/02: 영어처럼 한·중·일 글자가 없는 글은 단어 중간에서 끊지 않는다. 한국어·일본어·중국어는 예전 그대로 글자 단위.
    lines = _알맞은줄(text, width, size)
    t = _추가(root, 'text', x=x, y=y, fill=color, font_size=size, font_weight=weight,
              font_family=_글꼴)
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
    from app.단계4_홍보검토.낱말 import 장소표
    return {**장소표('ja'), **result}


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
            # 12/02: 조건은 '영어권', AI 글은 '영어'처럼 이름이 달라 언어 코드로 맞춘다.
            글 = row.get('글') or {}
            text = 글.get(language) or next((v for k, v in 글.items() if 같은언어(k, language)), None)
            if text:
                if isinstance(text, list):
                    from app.단계4_홍보검토.홍보검사 import 홍보물칸
                    width, size, _ = 홍보물칸[kind][slot]
                    return 태그줄(text, width, size)
                return text
    return 기본


def _원문(scene, language):
    c = scene.get('문구') or {}
    if 언어코드(language) == 'ko':
        return c.get('제목') or scene['장소'], c.get('본문', '')
    tr = next((t for t in scene.get('번역', []) if 같은언어(t.get('언어'), language)), {})
    raw = tr.get('번역', '')
    parts = re.match(r'^\s*[【\[][^】\]]+[】\]]\s*(.*?)\s*[【\[][^】\]]+[】\]]\s*(.*)$', str(raw), re.S)
    # 12/1 실제 AI 결과에 'タイトル：… 本文：…' 모양도 있어 같이 나눈다.
    # 12/02 영어 실제 결과는 '제목: … / 본문: …'. 영어·중국어 머리말(Title/Body, 标题/正文, 標題/內文)도 같이 나눈다.
    parts = parts or re.match(r'^\s*(?:タイトル|見出し|제목|Title|标题|標題)\s*[：:]\s*(.*?)\s*/?\s*(?:本文|본문|Body|正文|內文|内文)\s*[：:]\s*(.*)$', str(raw), re.S | re.I)
    # 12/02 13:48 영어 실제 결과는 머리말 없이 '제목 줄\n본문'. 첫 줄이 짧고 뒤에 글이 있으면 첫 줄을 제목으로 본다
    # (안 나누면 캐릭터 지도·홍보물 본문에 제목이 띄어쓰기 없이 붙어 나왔다).
    parts = parts or re.match(r'^\s*([^\n]{1,80}?)\s*\n\s*(\S.*)$', str(raw), re.S)
    # 번역이 없거나 나뉘지 않으면 제목 자리에 한국어 주소 대신 그 언어 장소 이름(용어집에 없으면 한국어 이름).
    return (parts.group(1), parts.group(2)) if parts else (장소이름(_장소명(scene['장소']), language), raw or '')


def _말풍선(scene, language):
    """12/02: 장면 말풍선. 한국어는 원문, 외국어는 AI가 옮긴 번역 행의 말풍선(없으면 빈 값 → 캐릭터만)."""
    if 언어코드(language) == 'ko':
        return (scene.get('문구') or {}).get('말풍선') or {}
    tr = next((t for t in scene.get('번역', []) if 같은언어(t.get('언어'), language)), {})
    return {k: v for k, v in (tr.get('말풍선') or {}).items() if isinstance(v, str) and v.strip()}


def _장면쪽(kind, scene, row, number, tone, language, url):
    from app.단계5_산출물.산출물 import _근거글
    night = scene['시간칸'] in ['저녁', '밤']
    dark = tone == 'B' or (tone == 'A+B' and night)
    ink = '#fff' if dark else '#202a49'
    photo = _장소사진(scene['장소'])
    head, body = _원문(scene, language)
    c = scene.get('문구') or {}
    blocks = [(head, 22, '700'), (body, 14, '400')]
    blocks += [(f'{말(name, language)}: {line}', 12, '400') for name, line in _말풍선(scene, language).items()]
    if photo:
        blocks += [(사진출처('사진: '+photo[1]['author']+' · '+photo[1]['license'], language), 9, '400')]
        blocks += [(사진출처('원본: ', language)+photo[1]['url'], 8, '400')]
    roots = []

    def new_page(first):
        root, w, h = _판(kind, 3)
        _추가(root, 'rect', width=w, height=h, rx=18, fill='#273251' if dark else '#fff' if tone == 'C' else '#fff8ea')
        y = _문자(root, f"{number:02d} · {말('{day}일차', language, day=row.get('일차') or 1)} · {말(scene['시간칸'], language)} · {낱말시각(row['시각'], language)}"
                  + ('' if first else ' · ' + 말('이어보기', language)), 28, 32, w-56, 12, ink)
        if first and photo:
            _사진(root, Path(photo[0]).name, 28, y+4, w-56, 105)
            y += 120
        _문자(root, 말('포롱이 · 여울이와 대구의 낮과 밤을 만나요', language), 28, h-133, w-56, 9, ink)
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
_V3F = "font-family:'Malgun Gothic','Noto Sans JP','Noto Sans KR','Noto Sans SC','Noto Sans TC','Microsoft YaHei','Microsoft JhengHei',sans-serif"
# 예진이 고른 장소 사진(홍보물/사진_원본, 출처는 만들기_장소카드.py 주석). 없으면 랜딩 사진, 그것도 없으면 남색 바탕.
_V3사진 = [
    ('향촌문화관', '향촌문화관_외관_위키.jpg', '사진: hyolee2 · Wikimedia Commons · CC BY-SA 4.0 · 잘라 씀'),
    ('근대골목', '근대골목_선교사주택.jpg', '사진: 국가유산청 · 공공누리 제1유형(출처표시)'),
    ('서문시장', '서문시장_입구_위키.jpg', '사진: hyolee2 · Wikimedia Commons · CC BY-SA 4.0 · 잘라 씀'),
    ('김광석', '김광석길_콘서트벽화.jpg', '사진: 대구광역시 · 공공누리 제1유형(출처표시)'),
    # 12/1 팀장 선택: Wikimedia Commons 'File:대구 계산성당.jpg'(Posiguy, 2011-09-25), 1080px 축소본.
    # 코스에는 '계산성당' · '대구 계산동성당' · '주교좌계산대성당'으로 나와 세 이름을 모두 잇는다.
    *[(key, '계산성당_정면_위키.jpg', '사진: Posiguy · Wikimedia Commons · CC BY-SA 4.0 · 잘라 씀')
      for key in ('계산성당', '계산동성당', '계산동 성당', '계산대성당')],
    # 12/03 사용자 선택(정리본/시안_홍보사진_후보_1203.html). 공공기관 사진이 없거나(봉산) 제3유형 '변경 금지'뿐이라(근대역사관)
    # 위키미디어 개인 사진을 씀. 4:5로 잘라 1080×1350. 봉산문화거리는 차 번호판이 안 보이게 오른쪽으로 잘라 씀.
    # File:Daegu_Modern_History_Museum.JPG (hyolee2) · File:Bongsan_Culture_Street.jpg (Choi2451, 2016-10-09)
    ('근대역사관', '대구근대역사관_외관_위키.jpg', '사진: hyolee2 · Wikimedia Commons · CC BY-SA 4.0 · 잘라 씀'),
    ('봉산문화거리', '봉산문화거리_위키.jpg', '사진: Choi2451 · Wikimedia Commons · CC BY-SA 4.0 · 잘라 씀'),
    # 12/03 사용자 선택, 공공누리(kogl.or.kr) 제1유형 원본을 받아 4:5로 잘라 1080×1350.
    # 서상돈고택_001.jpg(한국관광공사 2016, recommendIdx=3017) · 경상감영공원 선화당과 징청각 전경(대구광역시 중구 2019, 50677)
    # · 국채보상운동기념공원 달구벌대종 야간 전경(대구광역시 2020, 63290). 실내 '국채보상운동기념관'·도서관에는 공원 사진을 쓰지 않는다.
    ('서상돈', '서상돈고택_관광공사.jpg', '사진: 한국관광공사 · 공공누리 제1유형(출처표시)'),
    ('경상감영', '경상감영공원_전경_중구.jpg', '사진: 대구광역시 중구 · 공공누리 제1유형(출처표시)'),
    *[(key, '국채보상공원_달구벌대종_야경_대구시.jpg', '사진: 대구광역시 · 공공누리 제1유형(출처표시)')
      for key in ('국채보상운동기념공원', '국채보상공원')],
    # 12/03 실내 대체 장소(사용자 선택 F1 · G1 · H1, 정리본/시안_홍보사진_후보_실내_1203.html). 4:5로 잘라 1080×1350.
    # File:Yangnyeongsi Oriental Medicine Museum (Daegu) 20221126 001.jpg (Mobius6) · 국채보상운동기념관 입구(대구광역시 2020, 63295)
    # · 스파크랜드1(대구광역시 2023 대구화보, 63610; 지금 이름 '동성로 스파크', 같은 건물). '국채보상운동기념관' 열쇠는 도서관·공원과 겹치지 않는다.
    # 도서관 인문자료실 · 더현대 휴게공간은 쓸 수 있는 사진이 없어 장소 카드 없이 소개 목록에만 나온다.
    ('한의약박물관', '약령시한의약박물관_외관_위키.jpg', '사진: Mobius6 · Wikimedia Commons · CC BY-SA 4.0 · 잘라 씀'),
    ('국채보상운동기념관', '국채보상운동기념관_입구_대구시.jpg', '사진: 대구광역시 · 공공누리 제1유형(출처표시)'),
    ('스파크', '동성로스파크_야경_대구시.jpg', '사진: 대구광역시 · 공공누리 제1유형(출처표시)'),
    # 12/03 사용자 선택 L1(정리본/시안_홍보사진_후보_도서관_1203.html). 한국관광콘텐츠랩 관광정보 '국채보상운동기념도서관'
    # 1번 사진(tong.visitkorea.or.kr 3569648, 1620×1080), 사진별 공공누리 제1유형 확인. 4:5로 잘라 관광공사 표시는 빠짐.
    # 더현대 대구는 관광공사 사진이 모두 제3유형(변경 금지)이라 카드가 없다.
    ('기념도서관', '국채보상운동기념도서관_외관_관광공사.jpg', '사진: 한국관광공사 · 공공누리 제1유형(출처표시)'),
]


@lru_cache(maxsize=32)
def _원본사진(name):
    path = ROOT / '홍보물/사진_원본' / name
    mime = 'image/png' if path.suffix.lower() == '.png' else 'image/jpeg'
    return f'data:{mime};base64,' + base64.b64encode(path.read_bytes()).decode() if path.exists() else None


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
    # 12/02: 한국어가 아니면 모두 일본어로 그리던 것을 고른 언어(일본어·영어·중국어 간체·번체)로. 글자는 화면낱말표.json.
    code = 언어코드(language)
    ja = code != 'ko'  # 외국어판(말풍선 원문이 한국어뿐이라 빼는 등)
    조건 = b.get('조건') or {}
    계절 = str(조건.get('계절') or '').strip()
    return dict(ja=ja, code=code, L=(lambda ko, **v: 말(ko, code, **v)), 계절=계절,
                계절ja=낱말(계절, code) or '' if 계절 else '',
                당일='당일' in str(조건.get('체류기간') or ''))


def _v3칩(c):
    return c['L']('대구 하루 여행' if c['당일'] else '대구 1박 2일 여행')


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


# 12/1 밤 SNS 카드뉴스 '하루 하늘' 디자인(팀장: "틀 다 바꿔도 되니 잘 해 봐", 참고 = 하나투어 공식 인스타그램).
# 하나투어 틀에서 가져온 것: 화면 가득한 바탕 · 맨 위 말풍선 띠 · 아주 큰 흰 글씨(진한 테두리)에 핵심만 노랑 ·
#   둥근 창 안의 또렷한 사진 · 창 밖으로 튀어나오는 스티커(우리는 포롱이 · 여울이).
# 우리 것으로 바꾼 점: 바탕은 시간대 하늘 — 낮 = 파란 하늘, 저녁 = 노을, 밤 = 보랏빛 밤하늘, 표지 = 낮→밤 한 장.
#   '낮부터 밤까지 머무는 대구'를 넘길 때마다 하늘색으로 보여 준다. 크림 · 남색 단색 바탕은 쓰지 않는다(팀장).
#   톤앤매너 B(별빛 밤)는 모든 장을 밤하늘로 그린다.
# 지키는 것: 장소 설명 · 말풍선 · 표지 한 줄 · 마지막 한 줄은 4단계 AI 원문만. QR · 주소 · 예약/혜택 문구 없음.
#   사진은 출처 확인된 것만, 사진마다 창 안 오른쪽 아래에 출처. 저녁 후보(식당 이름)는 SNS에 넣지 않는다(팀장 12/1).
#   캐릭터는 표지 · 말풍선이 있는 장소 카드 · 마지막 장에만(팀장: 모든 장에 나올 필요 없음).
_H하늘 = {
    '낮': ('#2f9be8', '#7fcdf7', '#d9f2ff'),
    '저녁': ('#e9622f', '#ff9f58', '#ffd89a'),
    '밤': ('#191846', '#36287a', '#6a4aa6'),
    '하루': ('#2f9be8', '#ff9f58', '#36287a'),
    '낮노을': ('#2f9be8', '#7fcdf7', '#ff9f58'),   # 톤 A 표지: 밤 없이 낮 → 노을
    '옅은': ('#cfe6f7', '#e3f1fb', '#f2f8fd'),     # 톤 C: 아주 옅은 하늘(흰 단색 아님), 장식 없음
    'A엽서': ('#f8dcd0', '#ecdfe0', '#d8e8f4'),   # 12/04 Codex 시안 A 오늘의 엽서: 살구 → 하늘
    'B별빛': ('#1f1d52', '#3a2c78', '#6a4aa5'),   # B 별빛: 남색 → 보라(노란 별)
    'C초록': ('#6ab84a', '#6ab84a', '#6ab84a'),   # C 한눈에: 위 초록(아래 연노랑 면은 _노랑면)
    'AB하루': ('#f6d6e4', '#9b7bb8', '#2e2a64'),  # A+B 빛이 바뀌는 하루: 분홍 → 보라 → 남색
    'AB낮': ('#f8d8e6', '#f6d6e4', '#f4d2e2'),    # A+B 리플릿 3단 = 낮 · 저녁 · 밤 바탕
    'AB저녁': ('#c4a3dc', '#bf9fd8', '#b896d2'),
    'AB밤': ('#2c2866', '#2a2660', '#26225a'),
}
_H글 = '#1d2145'   # 큰 글씨 테두리
_B별 = [(860, 1240, 16), (960, 1300, 10), (110, 1270, 12), (1010, 1160, 9), (560, 1310, 7)]  # 12/04 B: 아래쪽 노란 별
_D별 = [(92, 196, 12), (1010, 210, 10), (980, 1250, 16), (54, 1290, 9), (1030, 640, 11), (40, 610, 12), (540, 1320, 7)]


def _d조건(b, language):
    c = _v3조건(b, language)
    code = c['code']  # 톤 틀 글은 L(한국어, 일본어): 일본어는 적어 둔 글, 그 밖의 언어는 화면낱말표(없으면 한국어)
    c['L'] = lambda ko, jp=None, **v: ((jp.format(**v) if v else jp) if code == 'ja' and jp and ko not in 낱말표()['홍보물'] else 말(ko, code, **v))
    c['톤'] = str((b.get('확인') or {}).get('톤앤매너') or 'A+B')
    c['밤만'] = c['톤'] == 'B'
    c['낮만'] = c['톤'] == 'A'     # 따뜻한 귀향: 낮 · 노을만, 별랜턴 없음
    c['정보형'] = c['톤'] == 'C'   # 정보 안내: 옅은 하늘, 큰 정보 칩, 캐릭터는 표지 · 마지막 장만
    return c


def _d글꼴(c):
    if c['code'].startswith('zh'):
        return _V3F
    return ("font-family:'Yu Gothic','Noto Sans JP','Meiryo','Noto Sans KR',sans-serif" if c['code'] == 'ja'
            else "font-family:'Noto Sans KR','Malgun Gothic','Yu Gothic',sans-serif")


def _d별(root, x, y, r, fill, opacity='1'):
    _추가(root, 'path', d=f'M{x} {y-r} Q{x} {y} {x+r} {y} Q{x} {y} {x} {y+r} Q{x} {y} {x-r} {y} Q{x} {y} {x} {y-r} Z',
          fill=fill, opacity=opacity)


def _d글(root, x, y, text, size, fill, weight='700', anchor='start', extra=''):
    t = _추가(root, 'text', x=x, y=y, fill=fill, style=f"{root.get('data-font') or _V3F};font-size:{size}px;font-weight:{weight}{extra}")  # 묶음(g) 안이면 기본 글꼴
    if anchor != 'start':
        t.set('text-anchor', anchor)
    t.text = str(text)
    return t


def _d맞춤(text, size, width, least=28):
    while size > least and _폭(text, size) > width:
        size -= 2
    return size


def _d출처(credit, code):
    """사진 출처 글을 고른 언어로(12/03: 예전엔 외국어판이면 모두 일본어로 바꿨음). True는 예전 호출(일본어)."""
    code = 'ja' if code is True else (code or 'ko')
    return 사진출처(credit, code) if code != 'ko' else credit


def _h하늘(c, slot):
    if c['정보형']:
        return '옅은'
    if c['밤만']:
        return '밤'
    if c['낮만'] and slot in ('밤', '하루'):
        return '저녁' if slot == '밤' else '낮노을'
    return '저녁' if slot == '저녁' else '밤' if slot == '밤' else '하루' if slot == '하루' else '낮'


def _h판(c, sky):
    """한 장: 시간대 하늘 + 구름(낮) · 해(저녁) · 별(밤). 머리띠 글씨는 흰색."""
    W, H = _V3['W'], _V3['H']
    root = ET.Element(_tag('svg'), {'width': str(W), 'height': str(H), 'viewBox': f'0 0 {W} {H}'})
    defs = _추가(root, 'defs')
    f = _추가(defs, 'filter', id='sh', x='-20%', y='-20%', width='140%', height='140%')
    _추가(f, 'feDropShadow', dx=0, dy=12, stdDeviation=14, flood_color='#0b0b1e', flood_opacity='.30')
    f = _추가(defs, 'filter', id='glow', x='-10%', y='-10%', width='120%', height='120%')
    _추가(f, 'feGaussianBlur', stdDeviation=12)
    f = _추가(defs, 'filter', id='soft', x='-30%', y='-30%', width='160%', height='160%')
    _추가(f, 'feGaussianBlur', stdDeviation=18)
    # 스티커: 그림 모양대로 흰 테두리 + 그림자
    f = _추가(defs, 'filter', id='stk', x='-15%', y='-15%', width='130%', height='130%')
    _추가(f, 'feMorphology', **{'in': 'SourceAlpha'}, operator='dilate', radius=8, result='d')
    _추가(f, 'feFlood', flood_color='#fff', result='w')
    _추가(f, 'feComposite', **{'in': 'w', 'in2': 'd'}, operator='in', result='o')
    _추가(f, 'feDropShadow', **{'in': 'o'}, dx=0, dy=10, stdDeviation=10, flood_color='#0b0b1e', flood_opacity='.30', result='os')
    m = _추가(f, 'feMerge')
    _추가(m, 'feMergeNode', **{'in': 'os'})
    _추가(m, 'feMergeNode', **{'in': 'SourceGraphic'})
    top, mid, bottom = _H하늘[sky]
    g = _추가(defs, 'linearGradient', id='sky', x1=0, y1=0, x2=0, y2=1)
    for off, col in [(0, top), (.55, mid), (1, bottom)]:
        _추가(g, 'stop', offset=off, stop_color=col)
    _추가(root, 'rect', width=W, height=H, fill='url(#sky)')
    if sky in ('낮', '낮노을'):
        for cx, cy, rx, ry in [(170, 560, 190, 60), (930, 400, 210, 70), (860, 1200, 240, 70), (180, 1250, 200, 60)]:
            _추가(root, 'ellipse', cx=cx, cy=cy, rx=rx, ry=ry, fill='#fff', opacity='.55', filter='url(#soft)')
    elif sky == '저녁':
        _추가(root, 'circle', cx=880, cy=330, r=150, fill='#fff3c4', opacity='.55', filter='url(#soft)')
    elif sky in ('밤', '하루'):
        for x, y, r in _D별:
            _d별(root, x, y, r * 1.3, '#FED665', '.85')   # 12/04 지침 노란 별 #FED665
    elif sky == 'B별빛':
        for x, y, r in _B별:
            _별5(root, x, y, r)
    root.set('data-font', _d글꼴(c))
    root.set('data-yellow', _V3['YELLOW'])
    return root


def _d머리띠(root, c, page=None, total=None):
    """모든 장 맨 위 머리띠(시리즈 느낌). 12/04 톤별 모양(톤별 한 벌): A 날짜 메모 · B 액자 이름표 · C 번호 칩 · A+B 시간 점,
    테마 3개 · 그 밖은 얼굴 + 이름 + 장 번호."""
    M = _V3['M']
    name = c['L']('포롱이와 여울이의 ' + ('대구 하루 여행' if c['당일'] else '대구 1박 2일'),
                  'ポロンとヨウリの' + ('大邱日帰り旅' if c['당일'] else '大邱1泊2日'))
    t = _톤틀.get(c['톤'])
    if t:  # 12/04 Codex 시안: 왼쪽 작은 시리즈 제목 + 오른쪽 '01 / 04' + 아래 가는 줄(톤색)
        ink = '#fff' if t['틀'] == '별빛' else t['ink']
        _d글(root, M, 64, c['L'](t['시리즈']), 24, ink, '700')
        if page and total:
            _d글(root, _V3['W'] - M, 64, f'{page:02d} / {total:02d}', 22, ink, '700', 'end')
        _추가(root, 'line', x1=M, y1=86, x2=_V3['W'] - M, y2=86, stroke=t['줄'], stroke_width=3)
        return
    cx, cy, r = M + 24, 62, 24
    _추가(root, 'circle', cx=cx, cy=cy, r=r + 4, fill='#fff')
    clip = _추가(root.find(_tag('defs')), 'clipPath', id='face')
    _추가(clip, 'circle', cx=cx, cy=cy, r=r)
    _추가(root, 'image', href=_그림('얼굴_포롱이.webp'), x=cx - r, y=cy - r, width=2*r, height=2*r,
          preserveAspectRatio='xMidYMid slice', clip_path='url(#face)')
    sh = f';paint-order:stroke;stroke:{_H글};stroke-opacity:.35;stroke-width:5px;stroke-linejoin:round'
    ink, sh = (_V3['NAVY'], '') if c['정보형'] or root.get('data-light') else ('#fff', sh)  # 밝은 바탕 위에선 흰 글씨가 안 보인다
    _d글(root, M + 62, 72, name, 26, ink, '800', extra=sh)
    if page and total:
        _d글(root, _V3['W'] - M, 72, f'{page} / {total}', 26, ink, '800', 'end', sh)


def _h띠(root, cx, y, text, size=32):
    """맨 위 말풍선 띠(하나투어식): 남색 알약 + 흰 테두리 + 아래 꼬리."""
    NAVY = _V3['NAVY']
    size = _d맞춤(text, size, _V3['W'] - 220, 22)
    w = _폭(text, size) * .95 + 72
    h = size + 34
    g = _추가(root, 'g', filter='url(#sh)')
    _추가(g, 'rect', x=cx - w/2, y=y, width=w, height=h, rx=h/2, fill=NAVY, stroke='#fff', stroke_width=4)
    _추가(g, 'path', d=f'M{cx-16} {y+h-2} L{cx} {y+h+22} L{cx+16} {y+h-2} Z', fill=NAVY, stroke='#fff', stroke_width=4, stroke_linejoin='round')
    _추가(g, 'rect', x=cx - 14, y=y + h - 8, width=28, height=8, fill=NAVY)
    t = _추가(g, 'text', x=cx, y=y + size + 10, fill='#fff', style=f"{root.get('data-font')};font-size:{size}px;font-weight:800")
    t.set('text-anchor', 'middle')
    t.text = text
    return y + h + 22


@lru_cache(maxsize=1)
def _도현():
    """제목 글꼴 도현(Do Hyeon, OFL, 홍보물/글꼴). 받는 쪽에 글꼴이 없어도 보이게 SVG 안에 통째로 넣는다(12/02 예진 결정)."""
    path = ROOT / '홍보물/글꼴/DoHyeon-Regular.ttf'
    return base64.b64encode(path.read_bytes()).decode() if path.exists() else ''


def _h제목(root, x, y, text, size, 노랑=False, anchor='middle'):
    """아주 큰 글씨: 흰색(핵심은 노랑) + 진한 테두리. 한국어 큰 제목(56px 이상)은 도현, 일본어는 글자가 없어 기본 글꼴."""
    font, weight, stroke = root.get('data-font'), 900, .14
    if size >= 56 and 'Noto Sans JP' not in font and _도현():
        defs = root.find(_tag('defs'))
        if defs.find(_tag('style')) is None:
            _추가(defs, 'style').text = f"@font-face{{font-family:'Do Hyeon';src:url(data:font/ttf;base64,{_도현()})}}"
        font, weight, stroke = "font-family:'Do Hyeon','Noto Sans KR',sans-serif", 400, .09  # 굵은 글꼴이라 테두리를 얇게
    t = _추가(root, 'text', x=x, y=y, fill=_V3['YELLOW'] if 노랑 else '#fff',
              style=(f"{font};font-size:{size}px;font-weight:{weight};letter-spacing:{-size*.035:.1f}px;"
                     f"paint-order:stroke;stroke:{_H글};stroke-width:{size*stroke:.0f}px;stroke-linejoin:round"))
    if anchor != 'start':
        t.set('text-anchor', anchor)
    t.text = text
    return t


def _h창(root, c, href, credit, x, y, w, h, 빈칸=None, rx=100, 출처왼쪽=False):
    """둥근 창 안의 또렷한 사진(빛나는 흰 테두리). 사진이 없으면 반투명 창에 캐릭터 그림. 출처는 창 안 오른쪽 아래."""
    _추가(root, 'rect', x=x - 8, y=y - 8, width=w + 16, height=h + 16, rx=rx + 8, fill='#fff', opacity='.6', filter='url(#glow)')
    cid = f'win{int(x)}{int(y)}'
    clip = _추가(root.find(_tag('defs')), 'clipPath', id=cid)
    _추가(clip, 'rect', x=x, y=y, width=w, height=h, rx=rx)
    if href:
        _추가(root, 'image', href=href, x=x, y=y, width=w, height=h, preserveAspectRatio='xMidYMid slice', clip_path=f'url(#{cid})')
    else:
        _추가(root, 'rect', x=x, y=y, width=w, height=h, rx=rx, fill='#fff', opacity='.28')
        if 빈칸:
            _추가(root, 'image', href=_그림(빈칸), x=x + 40, y=y + 30, width=w - 80, height=h - 50,
                  preserveAspectRatio='xMidYMax meet', filter='url(#stk)')
    _추가(root, 'rect', x=x, y=y, width=w, height=h, rx=rx, fill='none', stroke='#fff', stroke_width=6, opacity='.92')
    if href and credit:
        text = _d출처(credit, c['code'])
        size = 19
        tw = _폭(text, size) * .9 + 26
        while tw > w - 80 and size > 14:
            size -= 1
            tw = _폭(text, size) * .9 + 26
        bx, by = (x + rx/3 if 출처왼쪽 else x + w - rx/3 - tw), y + h - 46
        _추가(root, 'rect', x=bx, y=by, width=tw, height=30, rx=15, fill='#0b0b1e', opacity='.6')
        _d글(root, bx + 13, by + 21, text, size, '#fff', '500')


def _h쪽지(root, x, y, w, h, rx=30):
    _추가(root, 'rect', x=x, y=y, width=w, height=h, rx=rx, fill='#fff', filter='url(#sh)')


def _h칩(root, x, y, items, maxw=None, big=False):
    """흰 알약 칸: 작은 주황 이름 + 굵은 남색 값(머무는 시간 · 다음 일정 · 일차별 길). big = 톤 C(정보형) 큰 칩."""
    maxw = maxw or (_V3['W'] - 2*x)
    ls, v0, h = (26, 34, 70) if big else (22, 28, 58)
    for label, value in items:
        vs = _d맞춤(value, v0, maxw - _폭(label, ls) - 70, 18)
        w = (_폭(label, ls) + _폭(value, vs)) * .93 + 64
        g = _추가(root, 'g', filter='url(#sh)')
        _추가(g, 'rect', x=x, y=y, width=w, height=h, rx=h/2, fill='#fff')
        t = _추가(g, 'text', x=x + 26, y=y + h*.67, style=f"{root.get('data-font')};font-weight:900")
        a = _추가(t, 'tspan', fill='#c96f00', style=f'font-size:{ls}px;font-weight:700')
        a.text = label + '  '
        v = _추가(t, 'tspan', fill=_V3['NAVY'], style=f'font-size:{vs}px')
        v.text = value
        x += w + 14


def _h캐릭터(root, symbol, x, y, w, h):
    _추가(root, 'image', href=_단독그림(symbol), x=x, y=y, width=w, height=h, preserveAspectRatio='xMidYMax meet', filter='url(#stk)')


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


def _d아이콘(root, kind, x, y, r=40):
    """일정 줄 앞 동그라미 아이콘. 숙박은 침대 모양."""
    NAVY = _V3['NAVY']
    _추가(root, 'circle', cx=x, cy=y, r=r, fill=_V3['YELLOW'])
    if kind == 'bed':
        _추가(root, 'rect', x=x - 24, y=y - 4, width=48, height=16, rx=4, fill=NAVY)
        _추가(root, 'rect', x=x - 24, y=y - 18, width=16, height=14, rx=4, fill=NAVY)
        _추가(root, 'rect', x=x - 24, y=y + 10, width=6, height=10, fill=NAVY)
        _추가(root, 'rect', x=x + 18, y=y + 10, width=6, height=10, fill=NAVY)
    else:
        _v3아이콘(root, kind, x, y)


def _코스사진들(b, scenes, 개수):
    """코스 장소 사진(예진 사진·랜딩 사진, 출처 있는 것만). 같은 사진은 한 번만."""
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
    # 12/03: 외국어판은 그 언어의 용어집 표기(예전엔 영어판에도 일본어 이름이 나왔음). 용어집에 없거나 미확인이면 한국어 그대로
    표기 = (_일본어표기() if c['code'] == 'ja' else 장소표(c['code'])) if c['ja'] else {}
    return _짧은이름(표기.get(n) or n)


def _d일정(b, c, scenes, rows):
    """1박 2일 일정(일차별 줄 목록). 코스 시간표 순서 그대로. 저녁은 식당 이름 없이 '저녁 고르기' 한 줄(팀장 12/1)."""
    L = c['L']
    meals = {m.get('day', 1) for m in b.get('저녁후보') or [] if m.get('후보') or m.get('이름')}
    dinner = ('leg', L('저녁 고르기', '夕食えらび'), L('각자 골라요', '各自で選べます'))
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


_표지장소 = [('근대골목', ('근대골목', '청라언덕', '선교사')), ('서문시장', ('서문시장',)), ('김광석길', ('김광석',)),
           ('동성로', ('동성로',)), ('향촌문화관', ('향촌문화관',))]


def _표지그림(scenes):
    """12/02 사용자: 코스에서 처음 나오는 장소의 수채 일러스트(Codex 생성), 맞는 그림이 없으면 공통 골목 그림.
    지금은 장소 그림이 실제와 달라 공통 그림만 둔다(장소 파일은 보류_장소별_일러스트/). 다시 만든 그림을 사진_원본에 넣으면 바로 쓰인다."""
    for s in scenes:
        name = str(s.get('장소', ''))
        for key, words in _표지장소:
            if any(w in name for w in words):
                return _원본사진(f'표지_일러스트_{key}.jpg') or _원본사진('표지_일러스트_공통.jpg')
    return _원본사진('표지_일러스트_공통.jpg') or _원본사진('표지_일러스트.png')


def _SNS표지v3(b, language, cover, scenes=(), rows=()):
    """01 표지(12/04 Codex 시안 틀): A 형광 띠(AI 표지 한 줄) + 한 줄 제목 + 테이프 사진 + 흰 경로 라벨 · 발자국 /
    B 가운데 두 줄 제목(흰 · 노랑) + 크림 액자 사진 + 크림 라벨 / C 두 줄 제목 + 흰 칩 3개 + 흰 테두리 사진 + 노란 면에 한 줄 · 흰 상자 /
    A+B 남색 제목 + 흰 테두리 사진 + 크림 상자 + 노란 줄. 글은 AI 표지 한 줄 · 계절 제목 · 코스 경로만."""
    c = _d조건(b, language)
    ja, L = c['ja'], c['L']
    W, H = _V3['W'], _V3['H']
    root, s = _틀판(c)
    m, 틀 = s['m'], s['틀']
    # 12/02 예진 시안 3번: 수채 일러스트(글씨 없는 판)가 있으면 표지 창에 넣는다. 톤 B(모두 밤)는 낮 그림이라 예전 표지.
    그림 = None if c['밤만'] else _표지그림(scenes)
    photos = [(그림, 'AI로 만든 이미지')] if 그림 else []  # 사용자 12/02: AI 생성 표기를 창 안에 넣는다
    if c['밤만']:  # 12/04 지침 2-6: B 표지에 낮(단풍 · 낮 장소) 사진을 쓰지 않는다. 도심 밤 사진, 없으면 별랜턴 둘(예전 밤 표지)
        photos = [p for p in [_v3장소사진('스파크')] if p[0]]
    else:
        if not 그림 and c['계절'] == '가을' and _표지배경():
            photos.append((_표지배경(), '사진: 대구광역시 남구 · 공공누리 제1유형'))
        photos += _코스사진들(b, scenes, 1 - len(photos))  # 창은 한 장(사진마다 출처)
    l1 = L('{계절} 대구,', 계절=c['계절ja'] if ja else c['계절']) if c['계절'] and (c['계절ja'] or not ja) else L('대구,')  # 12/03: 영어판에 'の大邱' 나오던 것
    l2 = L('낮부터 밤까지', '昼から夜まで')
    if 그림:  # 일본어는 AI 초안(12/02, 홍보물 일본어 검수표)
        l1, l2 = L('오늘,', '今日、'), L('대구를 걷다', '大邱を歩く')
    y = 120
    if 틀 == '엽서':  # 노란 형광 띠 위 AI 표지 한 줄
        cs = _d맞춤(cover, 30, W - 2*m - 60, 20)
        cw = _폭(cover, cs) + 44
        _추가(root, 'rect', x=m, y=y + 8, width=cw, height=cs + 24, fill=_테이프색, opacity='.7', transform=f'rotate(-1.5 {m + cw/2} {y + 20})')
        _d글(root, m + 22, y + cs + 12, cover, cs, s['ink'], '700')
        y += cs + 50
    한줄 = l1 + ' ' + l2
    lines = [한줄] if 틀 in ('엽서', '하루') and _폭(한줄, 84) <= W - 2*m else [l1, l2]
    size = min(_d맞춤(t, 92, W - 2*m, 40) for t in lines)
    for k, t in enumerate(lines):
        y += size * 1.12
        _틀제목(root, s, W/2, y, t, size, k == 1 and 틀 == '별빛')
    if 그림:
        y += 64
        _틀글(root, s, W/2, y, L('골목의 시간부터 시장의 온기까지', '路地の時間から市場のぬくもりまで'), 34, 틀 != '한눈', 'middle', '700')
    if 틀 in ('별빛', '하루'):  # AI 표지 한 줄은 제목 아래 부제
        y += 52
        _틀글(root, s, W/2, y, cover, _d맞춤(cover, 30, W - 2*m, 20), anchor='middle', weight='600', fill=s['sub'])
    plan = _d일정(b, c, scenes, rows)
    routes = [L('{day}일차', day=d) + '  ' + (' → '.join(n for k, n, _ in items if k in ('sun', 'moon')) or '·') for d, items in plan][:2]
    if 틀 == '한눈':  # C: 제목 아래 흰 칩 3개(기간 · 장소 수 · 저녁)
        _h칩(root, m, y + 30, [(L('기간'), L('당일') if c['당일'] else L('1박 2일')), (L('장소'), L('{n}곳', n=len(_SNS장소칸(scenes)))),
                              (L('저녁'), L('후보 중 골라요'))], W - 2*m)
        y += 90
    block = (70 if 틀 == '한눈' else 0) + 40 + 74 * len(routes)
    top, bottom = y + 56, H - 70 - block
    href, credit = photos[0] if photos else (None, '')
    빈칸 = '캐릭터_밤_크로스백_별랜턴.webp' if c['밤만'] else '캐릭터_낮_크로스백.webp'
    if 틀 == '한눈':
        _노랑면(root, bottom - 150)
    _틀사진(root, c, s, href, credit, m, top, W - 2*m, bottom - top, 빈칸, -1 if 틀 == '엽서' else 0)
    if href and not 그림:  # 일러스트에는 둘이 이미 그려져 있다
        if c['밤만']:
            _추가(root, 'image', href=_그림(빈칸), x=W - 320, y=bottom - 300, width=270, height=330, preserveAspectRatio='xMidYMax meet', filter='url(#stk)')
        else:
            _h캐릭터(root, 'chC', W - 300, bottom - 250, 250, 330)
    yy = bottom + 44
    if 틀 == '한눈':
        _틀글(root, s, W/2, yy + 20, cover, _d맞춤(cover, 30, W - 2*m, 20), anchor='middle', weight='800')
        yy += 50
    for t in routes:
        if 틀 in ('한눈', '하루'):
            yy = _라벨(root, s, m + 30, yy, W - 2*m - 60, t, 30, True) + 14
        else:
            yy = _라벨(root, s, m + 10, yy, min(W - 2*m - 20, _폭(t, 26) + 60), t, 26) + 14
    if 틀 == '하루':
        _추가(root, 'line', x1=m + 60, y1=yy + 6, x2=W - m - 60, y2=yy + 6, stroke='#FED665', stroke_width=6, stroke_linecap='round')
    if 틀 == '엽서':
        _발자국(root, W - 360, H - 60)
    return root


SNS장소최대 = 7  # 인스타 캐러셀 10장 = 표지 1 + 소개 1 + 장소 7 + 마지막 1 (디자인 담당 12/1)


def _SNS장소칸(scenes):
    """장소 카드로 만들 칸(점심 자유시간 · 숙박 · 저녁 고르기 제외)의 번호. 코스 순서 그대로, 앞 7곳만."""
    out = [i for i, s in enumerate(scenes)
           if s.get('시간칸') not in ['점심', '숙박'] and not str(s.get('장소', '')).startswith(('점심 자유시간', '저녁 고르기'))]
    return out[:SNS장소최대]


# ── 12/04 Codex 시안 틀(사용자 결정 "틀만, 글은 실제"): 톤마다 바탕 · 머리띠 · 사진 틀 · 칸 나누기만 시안대로 ──
# 글 · 사진은 실제 코스 데이터(장소 이름 · AI 문구 · 식사 안내 · 사진 출처). 시안의 자리 채움 글은 쓰지 않는다.
# A 오늘의 엽서(낮, 별랜턴 없음) · B 별빛 액자(밤, 별랜턴) · C 한눈에(초록 위 + 연노랑 아래, 장소 면 캐릭터 없음) · A+B 빛이 바뀌는 하루.
_톤틀 = {
    'A': dict(틀='엽서', sky='A엽서', ink='#2d3150', 강조='#c0522a', 줄='#c8805a', sub='#6b5d5a', 시리즈='대구에 부치는 오늘의 엽서'),
    'B': dict(틀='별빛', sky='B별빛', ink='#ffffff', 강조='#FED665', 줄='#e8c66a', sub='#e4def5', 시리즈='별빛 아래의 대구'),
    'C': dict(틀='한눈', sky='C초록', ink='#1f3320', 강조='#2f6d1f', 줄='#FED665', sub='#3f4d3c', 시리즈='대구 한눈에 보기'),
    'A+B': dict(틀='하루', sky='AB하루', ink='#2e2a64', 강조='#7a4f9e', 줄='#ffffff', sub='#5b5280', 시리즈='대구의 하루, 빛이 바뀌는 시간'),
}
_C노랑 = '#fdf2a4'   # C 아래 연노랑 면
_테이프색 = '#ffd86b'
_B크림 = '#fff3d0'
_B남색 = '#1c1a4a'


def _틀판(c, 쪽=None):
    """표지 · 소개 · 장소 · 마지막 장 바탕(톤 하늘). 돌려줌: root, 글씨 설정 s. C의 아래 노란 면은 장마다 _노랑면으로."""
    t = _톤틀.get(c['톤'], _톤틀['A+B'])
    root = _h판(c, t['sky'])
    root.set('data-light', '' if t['틀'] == '별빛' else '1')
    return root, dict(t, m=90)


def _노랑면(root, y):
    """C: y부터 아래를 연노랑 면으로. 하늘 바로 위에 끼워 넣어 먼저 그린 글 · 상자를 가리지 않는다."""
    el = _추가(root, 'rect', x=0, y=y, width=_V3['W'], height=_V3['H'] - y, fill=_C노랑)
    root.remove(el)
    root.insert(2, el)   # 0 = defs, 1 = 하늘


def _색(s, y, 강조=False):
    """A+B는 아래로 갈수록 남색이라 y 700 아래 글은 흰 · 노랑."""
    if s['틀'] == '하루' and y > 700:
        return '#FED665' if 강조 else '#fff'
    return s['강조'] if 강조 else s['ink']


def _틀글(root, s, x, y, text, size, 강조=False, anchor='start', weight='800', fill=None):
    return _d글(root, x, y, text, size, fill or _색(s, y, 강조), weight, anchor)


def _틀제목(root, s, x, y, text, size, 강조=False, anchor='middle'):
    return _d글(root, x, y, text, size, _색(s, y, 강조), '800', anchor, f';letter-spacing:{-size*.02:.1f}px')


def _별5(root, x, y, r, fill='#FED665'):
    pts = ' '.join(f'{x + (r if k % 2 == 0 else r*.45) * math.sin(k*math.pi/5):.1f},{y - (r if k % 2 == 0 else r*.45) * math.cos(k*math.pi/5):.1f}'
                   for k in range(10))
    _추가(root, 'polygon', points=pts, fill=fill)


def _테이프(root, cx, y, w=150, rot=-3):
    _추가(root, 'rect', x=cx - w/2, y=y - 18, width=w, height=36, fill=_테이프색, opacity='.8', transform=f'rotate({rot} {cx} {y})')


def _발자국(root, x, y, n=6, color='#c0522a'):
    for i in range(n):
        px, py = x + i*30, y - i*7 + (6 if i % 2 else 0)
        _추가(root, 'circle', cx=px, cy=py, r=5, fill=color, opacity='.75')
        _추가(root, 'circle', cx=px + 9, cy=py - 5, r=3, fill=color, opacity='.75')


def _틀사진(root, c, s, href, credit, x, y, w, h, 빈칸=None, rot=0, 출처색=None):
    """톤 사진 틀: A 흰 카드 + 주황갈색 테두리 + 노란 테이프 · B 크림 두꺼운 액자 · C · A+B 흰 테두리.
    출처는 사진 안 왼쪽 아래(좁은 사진은 틀 아래 작은 글씨). 사진이 없으면 캐릭터(빈 창 금지)."""
    틀 = s['틀']
    g = _추가(root, 'g', transform=f'rotate({rot} {x + w/2:.0f} {y + h/2:.0f})') if rot else root
    pad, fill = (14, _B크림) if 틀 == '별빛' else (12, '#fffdf8' if 틀 == '엽서' else '#fff')
    _추가(g, 'rect', x=x - pad, y=y - pad, width=w + 2*pad, height=h + 2*pad, rx=8 if 틀 == '별빛' else 14, fill=fill, filter='url(#sh)',
          **({'stroke': s['줄'], 'stroke_width': 3} if 틀 == '엽서' else {'stroke': '#FED665', 'stroke_width': 3} if 틀 == '별빛' else {}))
    cid = f'tp{int(x)}{int(y)}{int(w)}'
    _추가(_추가(root.find(_tag('defs')), 'clipPath', id=cid), 'rect', x=x, y=y, width=w, height=h, rx=8)
    if href:
        _추가(g, 'image', href=href, x=x, y=y, width=w, height=h, preserveAspectRatio='xMidYMid slice', clip_path=f'url(#{cid})')
    elif 빈칸:
        _추가(g, 'image', href=_그림(빈칸), x=x + 24, y=y + 16, width=w - 48, height=h - 24, preserveAspectRatio='xMidYMax meet', filter='url(#stk)')
    if href and credit:
        text = _d출처(credit, c['code'])
        if w < 400:
            for k, t in enumerate(_단어줄(text, w + 2*pad, 15)[:2]):
                _d글(g, x - pad, y + h + pad + 22 + k*19, t, 15, 출처색 or s['sub'], '500')
        else:
            size = 18
            while _폭(text, size) * .9 + 26 > w - 40 and size > 13:
                size -= 1
            tw = _폭(text, size) * .9 + 26
            _추가(g, 'rect', x=x + 14, y=y + h - 44, width=tw, height=30, rx=15, fill='#0b0b1e', opacity='.6')
            _d글(g, x + 27, y + h - 23, text, size, '#fff', '500')
    if 틀 == '엽서':
        _테이프(g, x + w/2, y - pad, 160)


def _캐릭터카드(root, s, 그림, x, y, w, h):
    fill, stroke = {'엽서': ('#fffdf8', s['줄']), '한눈': (_C노랑, '#3f8f2c')}.get(s['틀'], (_B크림, '#FED665'))
    _추가(root, 'rect', x=x, y=y, width=w, height=h, rx=16, fill=fill, stroke=stroke, stroke_width=5, filter='url(#sh)')
    _추가(root, 'image', href=그림, x=x + 30, y=y + 22, width=w - 60, height=h - 44, preserveAspectRatio='xMidYMid meet', filter='url(#stk)')
    if s['틀'] == '엽서':
        _테이프(root, x + w/2, y, 160)


def _라벨(root, s, x, y, w, text, size=28, 가운데=False):
    """작은 라벨 상자(코스 경로 등): A 흰 쪽지 · B 크림 · C 흰 상자 · A+B 크림."""
    fill = '#fffdf8' if s['틀'] == '엽서' else '#fff' if s['틀'] == '한눈' else _B크림
    size = _d맞춤(text, size, w - 48, 18)
    _추가(root, 'rect', x=x, y=y, width=w, height=size + 34, rx=12, fill=fill, filter='url(#sh)')
    _d글(root, x + w/2 if 가운데 else x + 24, y + size + 10, text, size, _V3['NAVY'], '800', 'middle' if 가운데 else 'start')
    return y + size + 34


def _일정목록(root, c, s, scenes, rows, 칸, 여러날, y, bottom, 크기=1.0, 머무름=False):
    """소개 장 일차별 일정표(12/04 사용자): 코스 시간표 순서대로 장소(장소 카드와 같은 번호) · 점심 자유시간 · 저녁 고르기 ·
    하룻밤 머물기 + 오른쪽 시각(확정 시각만, 가정은 오전 · 오후). 리플릿은 크기(글 배율) · 머무름(머무는 시간)을 켠다. 식당 이름은 쓰지 않는다(팀장 12/1).
    A = 메모 줄 위 · C = 흰 줄 상자 + 노란 번호 네모 · B · A+B = 노란 번호. 여러 날이고 줄이 많으면 일차마다 두 칸으로 나눈다. 돌려줌: 끝 y."""
    L, W, m = c['L'], _V3['W'], s['m']
    번호 = {i: k + 1 for k, i in enumerate(칸)}
    days, 저녁날 = {}, set()
    for i, sc in enumerate(scenes):
        r = (rows[i] if i < len(rows) else {}) or {}
        day, slot, place = r.get('일차') or 1, sc.get('시간칸') or '', str(sc.get('장소', ''))
        when = _랜딩시각(r, sc) if r else slot
        when = L(when, {'오전': '午前', '오후': '午後', '낮': '昼', '저녁': '夕方', '밤': '夜'}.get(when, when)) if when else ''
        if slot == '점심' or place.startswith('점심 자유시간'):
            item = (None, L('점심 자유시간', '昼食・自由時間'), when)
        elif slot == '저녁' or place.startswith('저녁 고르기'):
            if day in 저녁날:
                continue
            저녁날.add(day)
            item = (None, L('저녁 고르기', '夕食えらび'), when)
        elif slot == '숙박':
            item = (None, L('하룻밤 머물기', '一泊する'), '')
        elif i in 번호:
            stay = r.get('머무는시간')
            if 머무름 and isinstance(stay, (int, float)) and stay > 0:
                when = (when + ' · ' if when else '') + L('약 {stay}분', stay=f'{stay:g}')
            item = (번호[i], _d이름(c, place), when)
        else:
            continue
        days.setdefault(day, []).append(item)
    groups = sorted(days.items())
    두칸 = 여러날 and not 머무름 and len(groups) == 2 and sum(len(v) for _, v in groups) + 2 > 7
    cols = [[g] for g in groups] if 두칸 else [groups]
    n = max(sum(len(v) + (1 if 여러날 else 0) for _, v in col) for col in cols)
    row = max(44 * 크기, min((84 if s['틀'] == '한눈' else 66) * 크기, (bottom - y) // max(n, 1)))
    cw = (W - 2*m - 30) / len(cols)
    end = y
    for k, col in enumerate(cols):
        x0, yy = m + k * (cw + 30), y
        for day, items in col:
            if 여러날:
                _틀글(root, s, x0, yy + row * .72, L('{day}일차', day=day), 28 * 크기, True, weight='900')
                yy += row
            for num, name, when in items:
                cy = yy + row/2
                ns = _d맞춤(name, (28 if 두칸 else 30) * 크기, cw - 80 * 크기 - _폭(when, 22 * 크기) - 30, 18)
                if s['틀'] == '한눈':
                    _h쪽지(root, x0, yy + 5, cw, row - 10, 12)
                    q = row - 30
                    if num:
                        _추가(root, 'rect', x=x0 + 14, y=cy - q/2, width=q + 12, height=q, rx=8, fill='#FED665')
                        _d글(root, x0 + 20 + q/2, cy + 9, f'{num:02d}', 24 * 크기, _V3['NAVY'], '900', 'middle')
                    ink, sc, nx = _V3['NAVY'], '#5d6380', x0 + q + 44
                else:
                    ink = _색(s, cy)
                    sc = '#e4def5' if s['틀'] == '별빛' or (s['틀'] == '하루' and cy > 700) else s['sub']
                    if s['틀'] == '엽서':
                        _추가(root, 'line', x1=x0, y1=yy + row - 4, x2=x0 + cw, y2=yy + row - 4, stroke=s['줄'], stroke_width=2, opacity='.6')
                    if num:
                        엽서 = s['틀'] == '엽서'
                        _추가(root, 'circle', cx=x0 + 22 * 크기, cy=cy, r=18 * 크기, fill='none' if 엽서 else '#FED665', stroke=s['강조'] if 엽서 else 'none', stroke_width=3)
                        _d글(root, x0 + 22 * 크기, cy + 8 * 크기, str(num), 22 * 크기, s['강조'] if 엽서 else _V3['NAVY'], '900', 'middle')
                    else:
                        _추가(root, 'circle', cx=x0 + 22 * 크기, cy=cy, r=7 * 크기, fill=sc)
                    nx = x0 + 54 * 크기
                _d글(root, nx, cy + 10 * 크기, name, ns, ink if num else sc, '800' if num else '600')
                if when:
                    _d글(root, x0 + cw - 14, cy + 8 * 크기, when, 22 * 크기, sc, '600', 'end')
                yy += row
        end = max(end, yy)
    return end


def _시간칸사진(scenes, slot):
    """소개 A+B 세 칸: 그 시간칸 코스 장소 중 출처 있는 사진 첫 장."""
    for sc in scenes:
        if sc.get('시간칸') == slot:
            href, credit = _v3장소사진(sc.get('장소', ''))
            if href:
                return href, credit
    return None, ''


def _SNS소개(b, language, scenes=(), rows=(), 칸=None, 여러날=False):
    """02 소개(12/04 Codex 시안 틀): '이런 여행이에요' + AI 소개 두 줄 + 고르기(저녁 · 밤 산책) + 장소 목록(장소 카드와 같은 최대 7곳).
    A = 왼쪽 제목 · 주황 밑줄 · 오른쪽 위 작은 테이프 사진 · 메모 줄 위 목록 / B = 사진 두 칸(캡션 = 장소 이름) · 금색 줄 /
    C = 흰 줄 상자 01 · 02 · 03 + 아래 노란 면 / A+B = 낮 · 저녁 · 밤 세 칸(그 시간 장소 사진, 없으면 캐릭터).
    지도 미리 보기 · 대상 · 숙소 · 가격 · 혜택 · 식당 이름은 넣지 않는다."""
    c = _d조건(b, language)
    L = c['L']
    W, H, NAVY = _V3['W'], _V3['H'], _V3['NAVY']
    root, s = _틀판(c)
    m, 틀 = s['m'], s['틀']
    칸 = _SNS장소칸(scenes) if 칸 is None else 칸
    head = L('이런 여행이에요', 'こんな旅です')
    # AI가 코스마다 쓴 '소개' 두 줄(장소 · 계절). 없으면(예전 기록) 고정 두 줄. 민지님 12/02 다국어판과 같은 규칙.
    기본 = L('포롱이와 여울이를 따라') + '\n' + L('대구에서 하루를 보내요' if c['당일'] else '대구에서 1박 2일을 보내요')
    소개 = str(_짧은글(b, 'SNS 카드뉴스', '소개', language, 기본))
    label, pick = L('고르기', '選ぶもの'), L('저녁 · 밤 산책', '夕食と夜さんぽ')
    후보 = L('저녁은 정해 주지 않아요,', '夕食は決めていません、') + ' ' + L('후보 중에 골라요', '候補の中から選べます')  # 일본어는 원어민 검수 전 초안
    사진 = _코스사진들(b, scenes, 2)
    가운데 = 틀 in ('별빛', '하루')
    y = 200
    if 틀 == '엽서':
        _틀제목(root, s, m, y, head, _d맞춤(head, 60, W - 2*m - 340), anchor='start')
        _추가(root, 'line', x1=m, y1=y + 26, x2=m + min(_폭(head, 60), W - 2*m - 340), y2=y + 26, stroke=s['강조'], stroke_width=4, stroke_linecap='round')
        tw = W - 2*m - (340 if 사진 else 0)
        if 사진:
            _틀사진(root, c, s, *사진[0], W - m - 290, 250, 290, 210, rot=3)
        y += 110
        for k, t in enumerate([x for p in 소개.split('\n') for x in _단어줄(p, tw, 32, True)][:3]):
            _틀글(root, s, m, y, t, 34 if k == 0 else 30, k == 0, weight='800' if k == 0 else '600')
            y += 50
        y = max(y + 20, 560 if 사진 else 0)
    else:
        _틀제목(root, s, W/2 if 가운데 else m, y, head, _d맞춤(head, 64, W - 2*m), anchor='middle' if 가운데 else 'start')
        y += 62
        for t in [x for p in 소개.split('\n') for x in _단어줄(p, W - 2*m, 30, True)][:2]:
            _틀글(root, s, W/2 if 가운데 else m, y, t, 30, 틀 == '별빛', 'middle' if 가운데 else 'start', '600',
                 None if 틀 == '별빛' else s['sub'])
            y += 44
        y += 30
    if 틀 == '별빛' and 사진:  # 사진 두 칸 나란히, 캡션 = 장소 이름은 _코스사진들에 없어 장소 칸에서 다시 찾는다
        n = len(사진)
        pw = (W - 2*m - 28 * (n - 1)) / n
        이름 = [_d이름(c, sc['장소']) for sc in scenes if _v3장소사진(sc.get('장소', ''))[0] in [p[0] for p in 사진]
              and sc.get('시간칸') not in ['점심', '숙박']]
        for k, (href, credit) in enumerate(사진):
            _틀사진(root, c, s, href, credit, m + k * (pw + 28), y + 14, pw, 250)
            if k < len(이름):
                _틀글(root, s, m + k * (pw + 28) + pw/2, y + 320, 이름[k], _d맞춤(이름[k], 28, pw, 18), anchor='middle', weight='700')
        y += 350
        _추가(root, 'line', x1=m + 60, y1=y, x2=W - m - 60, y2=y, stroke=s['줄'], stroke_width=3)
        y += 30
    if 틀 == '하루':  # 낮 · 저녁 · 밤 세 칸
        cw = (W - 2*m - 40) / 3
        for k, (slot, fill) in enumerate([('낮', '#fbeedd'), ('저녁', '#d9c3ea'), ('밤', '#2e2a64')]):
            x = m + k * (cw + 20)
            _추가(root, 'rect', x=x, y=y, width=cw, height=300, rx=12, fill=fill, filter='url(#sh)')
            href, credit = _시간칸사진(scenes, slot)
            _틀사진(root, c, s, href, credit, x + 22, y + 22, cw - 44, 200,
                  '캐릭터_낮_크로스백.webp' if slot == '낮' else '캐릭터_밤_크로스백_별랜턴.webp', 출처색=NAVY if k < 2 else '#fff')
            _d글(root, x + cw/2, y + 340, L(slot, {'낮': '昼', '저녁': '夕方', '밤': '夜'}[slot]), 30, _색(s, y + 340), '800', 'middle')
        y += 380
    # 고르기 줄 + 후보 안내 한 줄
    if 틀 == '한눈':
        end = _일정목록(root, c, s, scenes, rows, 칸, 여러날, y, H - 330)
        _노랑면(root, end + 30)
        _추가(root, 'line', x1=m + 60, y1=end + 80, x2=W - m - 60, y2=end + 80, stroke='#3f8f2c', stroke_width=4)
        y = end + 110
    bw = _폭(label, 28) + _폭(pick, 34) + 120
    bx = W/2 - bw/2 if 가운데 or 틀 == '한눈' else m
    if 틀 in ('하루', '한눈'):
        _추가(root, 'rect', x=bx, y=y, width=bw, height=64, rx=32, fill='#f6e3ee' if 틀 == '하루' else '#fff', filter='url(#sh)')
        _d글(root, bx + 36, y + 43, label, 28, s['강조'], '800')
        _d글(root, bx + 36 + _폭(label, 28) + 30, y + 44, pick, 34, NAVY, '900')
    else:
        _틀글(root, s, bx, y + 44, label, 28, True)
        _틀글(root, s, bx + _폭(label, 28) + 26, y + 44, pick, 34, weight='900')
    y += 104
    fs = _d맞춤(후보, 30, W - 2*m, 20)
    _틀글(root, s, W/2 if bx != m else m, y, 후보, fs, 틀 == '엽서', 'middle' if bx != m else 'start', '700')
    y += 40
    if 틀 != '한눈':
        _일정목록(root, c, s, scenes, rows, 칸, 여러날, y, H - 110)
    # 각자 결제 안내: 예전 일정 장에 있던 줄. 어디에 둘지 팀 확인 전이라 우선 소개 장 맨 아래에 둔다.
    _틀글(root, s, W/2, H - 60, L('점심 · 저녁은 각자 골라 결제해요', '昼食・夕食は各自で選んでお支払い'), 28, anchor='middle', weight='700')
    if 틀 == '엽서':
        _발자국(root, m, H - 110)
    return root


def _SNS흐름(b, language, scenes=(), rows=()):
    """03 1박 2일 일정: 일차마다 흰 쪽지 한 장, 코스 순서대로 장소(번호) · 점심 자유시간 · 저녁 고르기 · 하룻밤 머물기."""
    c = _d조건(b, language)
    L = c['L']
    W, H, NAVY = _V3['W'], _V3['H'], _V3['NAVY']
    root = _h판(c, _h하늘(c, '낮'))
    plan = _d일정(b, c, scenes, rows) or [(1, [])]
    one = c['당일'] or len(plan) == 1
    y = _h띠(root, W/2, 116, L('하루 일정' if one else '1박 2일 일정', '一日の予定' if one else '1泊2日の予定'))
    head = L('하루는 이렇게 흘러가요' if one else '1박 2일, 이렇게 흘러가요', '一日の流れ' if one else '1泊2日の流れ')
    _h제목(root, W/2, y + 80, head, _d맞춤(head, 88, W - 140))
    y += 126
    n = sum(len(items) for _, items in plan)
    row_h = max(66, min(88, (H - y - 110 - len(plan) * 100) // max(n, 1)))
    num = 0
    for day, items in plan:
        h = 84 + len(items)*row_h
        _h쪽지(root, 90, y, W - 180, h, 32)
        tw = _폭(L('{day}일차', day=day), 26) + 40
        _추가(root, 'rect', x=118, y=y + 22, width=tw, height=44, rx=22, fill=NAVY)
        _d글(root, 118 + tw/2, y + 54, L('{day}일차', day=day), 26, '#fff', '800', 'middle')
        for i, (kind, name, sub) in enumerate(items):
            cy = y + 84 + i*row_h + row_h/2
            if i:
                _추가(root, 'line', x1=118, y1=cy - row_h/2, x2=W - 118, y2=cy - row_h/2, stroke=_V3['LINE'], stroke_width=2)
            if kind in ('sun', 'moon'):
                num += 1
                _추가(root, 'circle', cx=158, cy=cy, r=27, fill=_V3['ORANGE'])
                _d글(root, 158, cy + 11, str(num), 30, '#fff', '900', 'middle')
            else:
                _d아이콘(root, kind, 158, cy, 27)
            _d글(root, 206, cy + 13, name, _d맞춤(name, 36, 450, 24), NAVY, '900')
            if sub:
                _d글(root, W - 118, cy + 11, sub, _d맞춤(sub, 25, 300, 18), '#5d6380', '500', 'end')
        y += h + 22
    _d글(root, W/2, H - 60, L('점심 · 저녁은 각자 골라 결제해요', '昼食・夕食は各自で選んでお支払い'), 30, '#fff', '800', 'middle',
         f';paint-order:stroke;stroke:{_H글};stroke-width:8px;stroke-linejoin:round')
    return root


def _d말풍선글(scene, language, ja):
    """말풍선은 4단계 AI 원문만: 한국어는 문구목록 말풍선, 다른 언어는 번역목록의 말풍선 번역(없으면 비움)."""
    bubbles = (scene.get('문구') or {}).get('말풍선') or {}
    who = '여울이' if bubbles.get('여울이') or not bubbles.get('포롱이') else '포롱이'
    if ja:
        tr = next((t for t in scene.get('번역', []) if 같은언어(t.get('언어'), language)), {})
        return who, (tr.get('말풍선') or {}).get(who, '')
    return who, bubbles.get(who, '')


def _p말(root, c, x_right, y_bottom, who, text, maxw):
    """캐릭터 한마디: 흰 상자 + 주황 이름표(포롱이 · 여울이) + 남색 글씨."""
    size = 30
    lines = _단어줄(text, maxw - 56, size, True)
    while len(lines) > 3 and size > 22:
        size -= 2
        lines = _단어줄(text, maxw - 56, size, True)
    label = c['L'](who, {'포롱이': 'ポロン', '여울이': 'ヨウリ'}.get(who, who))
    lh = round(size * 1.38)
    w = max([_폭(s, size) for s in lines] + [_폭(label, 24)]) + 56
    h = 30 + 24 + lh * len(lines) + 4
    x, y = x_right - w, y_bottom - h
    g = _추가(root, 'g', filter='url(#sh)')
    _추가(g, 'rect', x=x, y=y, width=w, height=h, rx=22, fill='#fff')
    _d글(g, x + 28, y + 44, label, 24, '#c96f00', '800')
    for i, s in enumerate(lines):
        _d글(g, x + 28, y + 44 + 14 + size + i * lh, s, size, _V3['NAVY'], '700')
    return h


def _장소자료(b, scene, language, row, 여러날, 다음):
    """장소 카드 틀들이 같이 쓰는 내용(문구는 4단계 AI 원문 · 코스 시간표만)."""
    c = _d조건(b, language)
    ja, L = c['ja'], c['L']
    href, credit = _v3장소사진(scene['장소'])
    name = _d이름(c, scene['장소'])
    head, body = _원문(scene, language)
    if ja and head == scene['장소']:
        head = name  # 번역에 제목 칸이 없으면 한국어 주소 대신 일본어 장소 이름
    day = (row or {}).get('일차') or 1
    slot = _랜딩시각(row or {}, scene) if row else scene.get('시간칸', '')
    slot = L(slot, {'오전': '午前', '오후': '午後', '낮': '昼', '저녁': '夕方', '밤': '夜'}.get(slot, slot))
    when = (L('{day}일차 · ', day=day) if 여러날 else '') + slot
    chips = []
    stay = (row or {}).get('머무는시간')
    if isinstance(stay, (int, float)) and stay > 0:
        chips.append((L('머무는 시간', '滞在'), L('약 {stay}분', stay=f'{stay:g}')))
    if 다음:
        chips.append((L('다음', '次'), 다음))
    if ':' in slot:  # 확정 시각만(가정 시각은 _랜딩시각이 오전 · 오후로 바꾼다)
        chips.insert(0, (L('도착', '到着'), slot))
    who, text = _d말풍선글(scene, language, ja)
    # 12/04 사용자: 포롱이 감탄 + 여울이 사실 둘 다(4단계 AI 원문만, 번역이 없으면 그 말은 뺀다)
    tr = next((t for t in scene.get('번역', []) if 같은언어(t.get('언어'), language)), {}) if ja else {}
    원 = (tr.get('말풍선') if ja else (scene.get('문구') or {}).get('말풍선')) or {}
    말들 = [(w, 원[w]) for w in ('포롱이', '여울이') if 원.get(w)]
    밤칸 = scene.get('시간칸') in ['저녁', '밤']
    return dict(c=c, slot0=scene.get('시간칸'), href=href, credit=credit, name=name, title=head if head and head != name else name,
                body=body, when=when, pill=when + (' · ' if when else '') + name, chips=chips, who=who, text=text, 말들=말들,
                둘=('캐릭터_밤_크로스백_별랜턴.webp' if 밤칸 and not c['낮만'] else '캐릭터_낮_크로스백.webp'))


def _p본문(root, x, y_bottom, w, body, size=29, fill='#fff', ink='#2b3150', rx=26, 상자=True, 가운데=False):
    """AI 본문 글(아래 끝 기준). 위 끝 y를 돌려준다. 상자=False면 글만."""
    if not body:
        return y_bottom
    bl = _단어줄(body, w - 56, size, True)
    while len(bl) > 4 and size > 23:
        size -= 2
        bl = _단어줄(body, w - 56, size, True)
    lh = round(size * 1.55)
    h = 44 + len(bl) * lh
    top = y_bottom - h
    if 상자:
        _추가(root, 'rect', x=x, y=top, width=w, height=h, rx=rx, fill=fill, filter='url(#sh)')
    for i, s in enumerate(bl):
        _d글(root, x + w/2 if 가운데 else x + 28, top + 22 + size + i * lh, s, size, ink, '500', 'middle' if 가운데 else 'start',
             ';letter-spacing:-.3px')
    return top


def _p사진(root, d, x, y, w, h, rx=24):
    """네모 사진(둥근 모서리). 사진이 없으면 반투명 칸에 캐릭터(빈 창 금지)."""
    cid = f'ph{int(x)}{int(y)}'
    _추가(_추가(root.find(_tag('defs')) if root.find(_tag('defs')) is not None else root, 'clipPath', id=cid), 'rect',
          x=x, y=y, width=w, height=h, rx=rx)
    if d['href']:
        _추가(root, 'image', href=d['href'], x=x, y=y, width=w, height=h, preserveAspectRatio='xMidYMid slice', clip_path=f'url(#{cid})')
    else:
        _추가(root, 'rect', x=x, y=y, width=w, height=h, rx=rx, fill='#fff', opacity='.4')
        _추가(root, 'image', href=_그림(d['둘']), x=x + 40, y=y + 20, width=w - 80, height=h - 30,
              preserveAspectRatio='xMidYMax meet', filter='url(#stk)')


def _p둘과말(root, d, right, bottom, cw=230, ch=220):
    """오른쪽 아래 캐릭터 둘 + 왼쪽에 한마디(이름표). 차지한 높이의 위 끝을 돌려준다. 말풍선이 없으면 캐릭터도 없다."""
    말들 = d.get('말들') or ([(d['who'], d['text'])] if d['text'] else [])
    if not 말들:
        return bottom
    _추가(root, 'image', href=_그림(d['둘']), x=right - cw, y=bottom - ch, width=cw, height=ch,
          preserveAspectRatio='xMidYMax meet', filter='url(#stk)')
    y = bottom - 20
    for who, text in reversed(말들):  # 아래부터 여울이 → 포롱이 순으로 쌓는다
        y -= _p말(root, d['c'], right - cw - 6, y, who, text, 540) + 14
    return min(bottom - ch, y + 14) - 18


def _본문상자(root, s, x, y_bottom, w, label, body, fill, label색, 글색, stroke=None, size=28):
    """라벨 + AI 본문 상자(아래 끝 기준). 위 끝 y를 돌려준다."""
    if not body:
        return y_bottom
    bl = _단어줄(body, w - 56, size, True)
    while len(bl) > 4 and size > 22:
        size -= 2
        bl = _단어줄(body, w - 56, size, True)
    lh = round(size * 1.5)
    h = 40 + (40 if label else 0) + len(bl) * lh
    top = y_bottom - h
    _추가(root, 'rect', x=x, y=top, width=w, height=h, rx=14, fill=fill, filter='url(#sh)', **({'stroke': stroke, 'stroke_width': 3} if stroke else {}))
    yy = top + 20
    if label:
        _d글(root, x + 28, yy + 26, label, 24, label색, '800')
        yy += 40
    for i, t in enumerate(bl):
        _d글(root, x + 28, yy + size + i * lh, t, size, 글색, '600', extra=';letter-spacing:-.3px')
    return top


def _틀장소(d):
    """장소 카드(12/04 Codex 시안 틀): 위 왼쪽 AI 제목 + 작은 설명(시간 · 장소) → 톤 사진 틀 → 칩 → 본문 상자 → 한마디(+ 캐릭터).
    A 흰 '엽서 메모' 쪽지 · 발자국 / B 남색 '별빛 기록' 상자 / C 오른쪽 위 장소 알약 · 노란 면 위 본문 카드 · 큰 칩 · 캐릭터 없음
    (여울이 사실 한 줄은 '알아 두면 좋아요' 상자) / A+B 남색 상자(노란 시간 라벨). 문구는 4단계 AI 원문 · 코스 시간표만."""
    c = d['c']
    L = c['L']
    W, H, NAVY = _V3['W'], _V3['H'], _V3['NAVY']
    root, s = _틀판(c)
    m, 틀 = s['m'], s['틀']
    # 위: AI 제목 + 작은 설명. C는 오른쪽 위 흰 알약에 장소 이름
    pw = 0
    if 틀 == '한눈':
        ns = _d맞춤(d['name'], 28, 320, 18)
        pw = _폭(d['name'], ns) + 56
        _추가(root, 'rect', x=W - m - pw, y=124, width=pw, height=60, rx=30, fill='#fff', filter='url(#sh)')
        _d글(root, W - m - pw/2, 164, d['name'], ns, NAVY, '800', 'middle')
    ts = 52
    tl = _단어줄(d['title'], W - 2*m - pw - 20, ts, True)
    if len(tl) > 2:
        ts = 42
        tl = _단어줄(d['title'], W - 2*m - pw - 20, ts, True)
    y = 120
    for t in tl[:2]:
        y += round(ts * 1.2)
        _d글(root, m, y, t, ts, s['강조'] if 틀 == '별빛' else s['ink'], '800', extra=f';letter-spacing:{-ts*.02:.1f}px')
    y += 46
    desc = d['when'] if 틀 == '한눈' else d['pill']
    _d글(root, m, y, desc, _d맞춤(desc, 26, W - 2*m, 18), s['sub'], '600')
    # 아래부터: 한마디(+ 캐릭터) → 본문 상자 → 칩 → 사진
    if 틀 == '한눈':
        bottom = H - 50  # 캐릭터 대신 말을 글 상자로: 여울이 사실 = '알아 두면 좋아요', 포롱이 = 이름표
        for who, text in reversed(d['말들']):
            lab = L('알아 두면 좋아요', 'ちょっと豆知識') if who == '여울이' else L(who, {'포롱이': 'ポロン'}.get(who, who))
            bottom = _본문상자(root, s, m, bottom, W - 2*m, lab, text, '#fff', s['강조'], NAVY, size=26) - 16
        bottom = min(bottom, H - 60)
    else:
        bottom = _p둘과말(root, d, W - 60, H - 40, 220, 210) if d['말들'] else H - 60
        if 틀 == '엽서' and not d['말들']:
            _발자국(root, W - 330, H - 50)
    label, fill, lc, gc, stroke = {
        '엽서': (L('엽서 메모'), '#fffdf8', s['강조'], s['ink'], s['줄']),
        '별빛': (L('별빛 기록'), _B남색, '#FED665', '#fff', None),
        '한눈': (d['when'], '#fffbe0', s['강조'], NAVY, '#e8d36a'),
        '하루': (d['when'], '#2b2760', '#FED665', '#fff', None)}[틀]
    box_y = _본문상자(root, s, m, bottom, W - 2*m, label, d['body'], fill, lc, gc, stroke)
    chip_y = box_y - 24 - (70 if 틀 == '한눈' else 58)
    if d['chips']:
        _h칩(root, m, chip_y, d['chips'], W - 2*m, big=틀 == '한눈')
    else:
        chip_y = box_y
    ptop = y + 44
    ph = max(260, chip_y - 34 - ptop)
    if 틀 == '한눈':
        _노랑면(root, ptop + ph - 60)
    _틀사진(root, c, s, d['href'], d['credit'], m, ptop, W - 2*m, ph, d['둘'], -1 if 틀 == '엽서' else 0)
    return root


# 12/02 예진 요청: 톤마다 SNS 틀이 하나라 담당자 '시안 고르기' 칸은 고른 톤의 틀 이름·설명만 보여 준다.
SNS톤틀 = {
    'A+B': ('빛이 바뀌는 하루', '분홍→보라→남색 하루 그라데이션 · 낮·저녁·밤 세 칸 · 흰 테두리 사진 · 남색 글 상자'),
    'A': ('오늘의 엽서', '살구→하늘 엽서 · 노란 테이프 붙은 사진 · 주황 발자국 · 메모 줄'),
    'B': ('별빛 액자', '남색→보라 별밤 · 크림 액자 사진 · 노란 별 · 남색 글 상자'),
    'C': ('한눈에 보기', '위 초록 · 아래 연노랑 면 · 흰 카드와 노란 번호 칸 · 체크리스트'),
    '탑승권': ('여행 탑승권', '남색 표 · 노란 노선 줄이 첫 장부터 끝 장까지 이어지는 1박 2일 여행표'),
    '에디토리얼': ('에디토리얼', '남색 표지 · 크림 종이에 노란 덩어리 무늬 · 굵은 제목과 노란 형광펜 · 흰 테두리 덩어리 사진 창'),
    '여행계정': ('여행 계정', '화면 가득한 실제 사진 · 파란 알약 꼬리표와 큰 흰 제목 · 기울인 흰 테두리 사진 카드 · 번호 원 코스 줄'),
}


def _SNS장소(b, scene, language, row=None, 여러날=False, 다음=''):
    """장소 카드 — 톤마다 예진 시안 틀(12/02 사용자 결정): A+B = ① 파스텔 시간줄 · A = 손그림 일기 · B = 액자 카드 · C = 초록 정보형.
    바탕은 팀장 규칙(크림 · 남색 단색 · 노랑 바탕 금지)에 맞춰 그라데이션으로 바꿈. 문구는 4단계 AI 원문만."""
    d = _장소자료(b, scene, language, row, 여러날, 다음)
    return _틀장소(d)


def _SNS끝(b, language, last, tags):
    """마지막 장(12/04 Codex 시안 틀): 두 줄 제목 + 톤 캐릭터 카드(A 테이프 · 별랜턴 없음 / B · A+B 크림 + 노란 테두리, 별랜턴 /
    C 초록 테두리 노란 카드 + 위 체크리스트) + AI 마지막 한 줄 · 해시태그 + 노란 저장 버튼 + 출처 안내. A는 카드 아래 큰 주황 한 줄 제목."""
    c = _d조건(b, language)
    L = c['L']
    W, H, NAVY = _V3['W'], _V3['H'], _V3['NAVY']
    root, s = _틀판(c)
    m, 틀 = s['m'], s['틀']
    낮 = c['낮만']  # 12/04 지침 2-6: A(낮)는 밤 문구 없이 노을까지
    a, bb = (L('골목 다음,'), L('노을까지')) if 낮 else (L('저녁 다음,', '夕食のあと、'), L('밤 산책까지', '夜さんぽまで'))
    sub = L('해 질 녘까지 천천히 걸어요') if 낮 else L('별랜턴을 켜고 밤 산책도 골라요', '星ランタンを灯して夜さんぽも選べます')
    그림 = _그림('캐릭터_낮_크로스백.webp' if 낮 else '캐릭터_밤_크로스백_별랜턴.webp')
    if 틀 == '엽서':
        _캐릭터카드(root, s, 그림, W/2 - 300, 160, 600, 400)
        한줄 = a + ' ' + bb
        size = _d맞춤(한줄, 72, W - 2*m)
        _틀제목(root, s, W/2, 660, 한줄, size, True)
        y = 720
        _틀글(root, s, W/2, y, sub, 32, anchor='middle', weight='600', fill=s['sub'])
    else:
        size = min(_d맞춤(a, 80, W - 2*m), _d맞춤(bb, 80, W - 2*m))
        _틀제목(root, s, W/2, 120 + size * 1.1, a, size)
        _틀제목(root, s, W/2, 120 + size * 2.25, bb, size, True)
        y = 120 + size * 2.25 + 56
        _틀글(root, s, W/2, y, sub, 30, anchor='middle', weight='600', fill=None if 틀 == '별빛' else s['sub'])
        if 틀 == '한눈':  # 떠나기 전 체크리스트(노란 체크) → 캐릭터 카드
            for k, t in enumerate([L('운영시간 · 휴무 확인'), L('저녁 후보 고르기'), L('편한 신발 챙기기')]):
                yy = y + 30 + k * 78
                _추가(root, 'rect', x=m + 60, y=yy, width=W - 2*m - 120, height=62, rx=10, fill='#fff', filter='url(#sh)')
                _추가(root, 'rect', x=m + 80, y=yy + 13, width=36, height=36, rx=6, fill='#FED665')
                _추가(root, 'path', d=f'M{m + 88} {yy + 31} l8 8 l14 -16', fill='none', stroke=NAVY, stroke_width=4, stroke_linecap='round')
                _d글(root, m + 136, yy + 42, t, _d맞춤(t, 30, W - 2*m - 220, 20), NAVY, '800')
            y += 30 + 3 * 78
            _노랑면(root, y + 150)
            _캐릭터카드(root, s, 그림, W/2 - 220, y + 10, 440, 280)
            y += 290
        else:
            _캐릭터카드(root, s, 그림, W/2 - 300, y + 30, 600, 400)
            y += 430
    y += 74
    기본끝 = L('포롱이와 여울이가 함께 걷는 하루') if 낮 else L('포롱이와 여울이가 함께 걷는 밤', 'ポロンとヨウリと歩く夜')
    for t in _단어줄(last or 기본끝, W - 2*m, 40, True)[:2]:
        _틀제목(root, s, W/2, y, t, 40)
        y += 52
    for t in ([t for t in str(tags or '').split('\n') if t][:2] or [L('저녁을 골라 나만의 하루를 이어요') if 낮 else L('저녁과 밤을 골라 나만의 하루를 이어요', '夕食と夜を選んで自分だけの一日に')]):
        _틀글(root, s, W/2, y, t, 26, True, 'middle', '700')
        y += 38
    save = L('저장해 두고 여행 계획할 때 꺼내 봐요', '保存して旅の計画に使ってね')
    w = _폭(save, 28) + 72
    _추가(root, 'rect', x=W/2 - w/2, y=y + 2, width=w, height=60, rx=12, fill='#FED665', filter='url(#sh)')
    _d글(root, W/2, y + 43, save, 28, NAVY, '800', 'middle')
    if 틀 == '엽서':
        _발자국(root, m + 40, y + 120)
    if 틀 in ('별빛', '하루'):
        for x, yy, r in [(110, 1150, 16), (980, 1130, 12), (1010, 1230, 8)]:
            _별5(root, x, yy, r)
    nc = '#e4def5' if 틀 in ('별빛', '하루') else s['sub']
    _d글(root, W/2, H - 84, L('사진 출처는 각 사진에 적었어요', '写真の出典は各写真に記載'), 22, nc, '500', 'middle')
    _d글(root, W/2, H - 52, L('운영시간 · 휴무는 바뀔 수 있어 방문 전 확인이 필요해요', '営業時間・休みは変わることがあるので事前に確認してください'), 22, nc, '500', 'middle')
    return root


def _d다음(c, scenes, rows, i, meals):
    """장소 카드 '다음' 칸: 코스 시간표의 다음 칸(점심 자유시간 · 저녁 고르기 · 하룻밤 머물기 · 다음 장소)."""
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
    """01 표지 → 02 소개(장소 목록 포함) → 장소 카드(코스 순서, 최대 7) → 밤 엔딩 = 최대 10장(인스타 캐러셀 한도, 디자인 담당 12/1).
    점심 자유시간 · 숙박은 카드가 없다. 저녁 후보(식당 이름) 카드는 만들지 않는다(팀장 12/1).
    예전 03 일정 장(_SNS흐름)은 소개 장에 합쳐 뺐다. 점심 · 저녁 고르기 · 숙박 줄을 어디에 둘지는 팀 확인 중. 다 만든 뒤 머리띠 · 장 번호를 붙인다."""
    kind = 'SNS 카드뉴스'
    c = _d조건(b, language)
    meals = {m.get('day', 1) for m in b.get('저녁후보') or [] if m.get('후보') or m.get('이름')}
    days = [(r or {}).get('일차') or 1 for r in rows]
    여러날 = len(meals) > 1 or len(set(days)) > 1
    칸 = _SNS장소칸(scenes)
    pages = [_SNS표지v3(b, language, _짧은글(b, kind, '표지한줄', language, c['L']('대구의 낮과 밤을 만나요')), scenes, rows),
             _SNS소개(b, language, scenes, rows, 칸, 여러날)]
    # 12/03 사용자 결정: 확인된 사진이 없는 장소(이상화고택 · 실내 대체 장소 등)는 장소 카드를 만들지 않는다.
    # 사진 칸을 캐릭터로 채우던 모양은 쓰지 않음. 장소 이름은 02 소개 목록에 그대로 남는다. 사진을 구하면 카드가 다시 생긴다.
    for i in 칸:
        if not _v3장소사진(scenes[i].get('장소', ''))[0]:
            continue
        pages.append(_SNS장소(b, scenes[i], language, rows[i] if i < len(rows) else None, 여러날, _d다음(c, scenes, rows, i, meals)))
    pages.append(_SNS끝(b, language, _짧은글(b, kind, '마지막한줄', language, ''), _짧은글(b, kind, '해시태그', language, '')))
    for i, p in enumerate(pages):
        _d머리띠(p, c, i + 1 if i or c['톤'] in _톤틀 else None, len(pages))
        for k in ['data-font', 'data-yellow', 'data-light']:
            p.attrib.pop(k, None)
    return pages


def _스탬프북v2(b, rows, language):
    """스탬프 투어 북 A5 v2 (예진 시안 정리본/홍보물/스탬프북_A5_구매자용_시안_v2.svg, integration 92698ee)를 실제 코스로 그린다.
    왼쪽 면: 그림 지도(방문 순서만, 실제 거리·축척 아님) + 순서표. 오른쪽 면: 다녀온 곳 체크(낮) · 야간 스탬프(밤 칸만) · 내가 고른 저녁·밤.
    QR·판매·예약·혜택·인증 문구 없음. 저녁 후보는 b['저녁후보'](홍보실행이 관광객 화면과 같은 저녁목록에서 넣음)만 쓴다."""
    ja = 언어코드(language) != 'ko'  # 외국어판
    K = 4
    PW, PH, S = 148*K, 210*K, 8*K
    NAVY, CREAM, ORANGE, YEL, INK, GRAY = '#273251', '#fff8ea', '#e98c19', '#FED665', '#202a49', '#6f7482'
    L = (lambda ko, **v: 말(ko, language, **v))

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
        return _짧은이름(장소이름(name, language))

    stops = [(i, r) for i, r in enumerate(rows, 1) if r.get('시간칸') != '숙박']
    # ── 왼쪽 면: 그림 지도
    left = 판(CREAM)
    _문자(left, L('포롱이와 여울이의'), S, S+34, PW-2*S-130, 22, INK, '700')
    _문자(left, L('대구 탐험 스탬프북'), S, S+72, PW-2*S-130, 30, INK, '700')
    _문자(left, _짧은글(b, '스탬프 투어 북', '표지한줄', language, L('대구의 낮과 밤을 만나요')), S, S+108, PW-2*S-130, 16, GRAY)
    얼굴(left, PW-S-112, S, 'y')
    _추가(left, 'rect', x=S, y=150, width=PW-2*S, height=52, rx=16, fill=NAVY)
    _문자(left, L('여울이  지도는 내가 챙길게. 번호 순서대로 가 보자!'), S+18, 182, PW-2*S-36, 15, '#fff')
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
                 font_family=_글꼴)
        t.text = str(n)
        t2 = _추가(left, 'text', x=f'{x:.0f}', y=f'{y+36:.0f}', fill=INK, font_size=12, font_weight='700', text_anchor='middle',
                  font_family=_글꼴)
        label = re.sub(r'\s*·\s*(중구|동구|中区|東区)$', '', 이름(r))  # '저녁 고르기 · 중구' → '저녁 고르기'
        # 이웃 이름과 겹치지 않게 좁게 두 줄까지. 영어처럼 긴 이름은 글자를 줄여 세 줄까지(12/02).
        fs, parts = 12, _알맞은줄(label, 84, 12)
        if len(parts) > 2:
            fs, parts = 10, _알맞은줄(label, 84, 10)[:3]
        t2.set('font-size', str(fs))
        for j, part in enumerate(parts[:3] if fs == 10 else parts[:2]):
            _추가(t2, 'tspan', x=f'{x:.0f}', dy=0 if j == 0 else fs + 3).text = part
    days = sorted({r.get('일차') or 1 for _, r in stops})
    y = 640
    for d in days:
        seq = ' → '.join(f'{n} {이름(r)}' for n, r in stops if (r.get('일차') or 1) == d)
        y = _문자(left, f'DAY {d}  ' + seq, S, y, PW-2*S, 14, INK) + 6
    _문자(left, L('○ 점선 원 = 점심 자유시간 · 남색 = 밤'), S, y+4, PW-2*S, 12, GRAY)
    _문자(left, L('그림 지도예요 · 실제 거리 · 축척과 달라요 · 실제 길은 지도 앱에서 확인해요'), S, PH-S-14, PW-2*S, 11, GRAY)

    # ── 오른쪽 면
    right = 판('#fff')
    _문자(right, L('다녀온 곳 체크'), S, S+30, PW-2*S, 24, INK, '700')
    _문자(right, L('낮에 들른 곳을 표시하는 내 메모예요 · 스탬프나 인증이 아니에요'), S, S+56, PW-2*S, 12, GRAY)
    visits = [(n, r) for n, r in stops if r.get('시간칸') not in ['점심', '저녁', '밤']]
    y = 140
    for k, (n, r) in enumerate(visits):
        vx = S+10 + (k % 2)*250
        vy = y + (k//2)*36
        칸(right, vx, vy)
        _문자(right, f'{n} {이름(r)}', vx+32, vy-2, 210, 15, INK)
    y = y + ((len(visits)+1)//2)*36
    if any(r.get('시간칸') == '점심' for _, r in stops):
        _문자(right, L('점심은 자유시간이라 칸이 없어요'), S+10, y, PW-2*S, 12, GRAY)
        y += 22
    night = [(n, r) for n, r in stops if r.get('시간칸') == '밤' and not r.get('식사')]
    ny = y + 10
    box = 190
    _추가(right, 'rect', x=S, y=ny, width=PW-2*S, height=box, rx=18, fill=NAVY)
    _문자(right, L('★ 야간 스탬프'), S+22, ny+40, 300, 22, YEL, '700')
    _문자(right, L('밤 일정에서만 찍어요'), S+22, ny+72, 280, 14, '#fff')
    _문자(right, L('식당 이용 · 구매와 상관없어요'), S+22, ny+96, 280, 14, '#fff')
    _문자(right, L('인증 방법은 정해지면 안내해요'), S+22, ny+120, 280, 12, '#cfd3e2')
    for k, (n, r) in enumerate(night[:2] or []):
        cx = PW-S-110 - k*130
        _추가(right, 'circle', cx=cx, cy=ny+86, r=54, fill='none', stroke=YEL, stroke_width=2.5, stroke_dasharray='6 6')
        _문자(right, f'{n} {이름(r)}', cx-60, ny+170, 120, 13, '#fff', '700')
    if not night:
        _문자(right, L('이 코스에는 야간 스탬프 장소가 없어요'), PW-S-230, ny+90, 210, 13, '#fff')
    by = ny + box + 24
    _추가(right, 'rect', x=S, y=by, width=PW-2*S, height=PH-by-S-30, rx=18, fill=CREAM, stroke=ORANGE, stroke_width=2)
    _문자(right, L('내가 고른 저녁 · 밤'), S+20, by+38, 360, 22, INK, '700')
    얼굴(right, PW-S-100, by+10, 'p', 56)
    y = by + 80
    for meal in b.get('저녁후보') or []:
        _문자(right, L('저녁 · DAY {day}', day=meal.get('day', 1)), S+20, y, 300, 15, ORANGE, '700')
        y += 28
        names = list(meal.get('이름') or [])
        for k, nm in enumerate(names):
            ox = S+20 + (k % 2)*250
            칸(right, ox, y + (k//2)*30, 18)
            _문자(right, nm, ox+28, y-2 + (k//2)*30, 210, 14, INK)
        y += ((len(names)+1)//2)*30
        칸(right, S+20, y, 18)
        _문자(right, L('다른 곳 :'), S+48, y-2, 100, 14, INK)
        _추가(right, 'line', x1=S+130, y1=y+2, x2=PW-S-24, y2=y+2, stroke=GRAY)
        y += 40
    if night:
        _문자(right, L('밤'), S+20, y, 100, 15, NAVY, '700')
        y += 28
        칸(right, S+20, y, 18)
        _문자(right, 이름(night[0][1]), S+48, y-2, 170, 14, INK)
        칸(right, S+230, y, 18)
        _문자(right, L('다른 곳 :#밤'), S+258, y-2, 100, 14, INK)
        _추가(right, 'line', x1=S+350, y1=y+2, x2=PW-S-24, y2=y+2, stroke=GRAY)
        y += 30
    _문자(right, L('고른 곳을 적어 두는 칸이에요 · 예약이나 스탬프가 아니에요'), S+20, PH-S-48, PW-2*S-40, 12, GRAY)
    _문자(right, L('운영시간 · 휴무는 방문 전 확인해요'), S, PH-S-6, PW-2*S, 11, GRAY)
    return [left, right]


def _외국곳(text, code):
    """장소·권역 이름 하나를 그 언어 표기로(12/03). 용어집·낱말표에 있는 것만 바꾸고, 없으면 None(지어내지 않음)."""
    text = str(text or '').strip()
    if not text or code == 'ko':
        return None
    표기 = _일본어표기() if code == 'ja' else 장소표(code)
    base = _장소명(text)
    for k in (text, base, _짧은이름(base), re.sub(r'거리$', '', base), {'김광석길': '김광석 다시그리기길'}.get(base, base)):
        if 표기.get(k):
            return _짧은이름(표기[k])
    m = re.match(r'^(.+?)\s*주변$', text)
    if m:
        앞 = _외국곳(m.group(1), code)
        if 앞:
            return f'{앞} {말("주변", code)}' if code == 'en' else 앞 + 말('주변', code)
    바꿈 = _권역말(text, code)
    return 바꿈 if 바꿈 != text else None


def _테마이름바꾸기(pages, scenes, rows, language):
    """테마 카드의 글 속 한국어 장소·권역 이름을 그 언어 표기로 바꾼다(사진 찾기는 이미 끝난 뒤라 영향 없음)."""
    code = 언어코드(language)
    이름들 = set()
    for s in scenes or []:
        p = re.sub(r'^(?:숙박|저녁 고르기|점심 자유시간)\s*·?\s*', '', str(s.get('장소') or '')).strip()
        이름들.update([p, _장소명(p), _짧은이름(_장소명(p))])
    for r in rows or []:
        이름들.update([str((r or {}).get('식사권역') or '').strip(), re.sub(r'^숙박\s*·\s*', '', str((r or {}).get('장소') or '')).strip()])
    표 = {n: _외국곳(n, code) for n in 이름들 if n and re.search('[가-힣]', n)}
    표 = sorted(((k, v) for k, v in 표.items() if v), key=lambda kv: -len(kv[0]))
    if not 표:
        return
    def 바꾸기(t):
        if not t or not re.search('[가-힣]', t):
            return t
        for k, v in 표:
            t = t.replace(k, v)
        return t
    for root in pages:
        for el in root.iter():
            el.text, el.tail = 바꾸기(el.text), 바꾸기(el.tail)


def 만들기(b, landing_url, language='한국어'):
    from app.단계5_산출물.산출물 import _근거글
    from app.단계5_산출물.공개자료 import 공개묶음
    b = 공개묶음(b)
    results = []
    # 12/02: 포스터·리플릿 고정 글자도 고른 언어로(예전엔 일본어판에도 한국어로 남았음). 담당자가 쓴 한국어 글은 외국어판에서 고정 안내로 바꾼다.
    외국 = 언어코드(language) != 'ko'
    L = (lambda ko, **v: 말(ko, language, **v))
    title = 낱말코스이름(_코스명(b), language)
    기간글 = 낱말기간(b['조건'].get('체류기간', ''), language)
    곳 = (lambda r: 장소이름(_장소명(r['장소']), language) if 외국 else r['장소'])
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
            _문자(root, L('대구 여행 코스'), 55, 75, 880, 21, ink)
            _문자(root, title, 55, 160, 880, 44, ink, weight='700')
            _문자(root, '' if 외국 else b['코스카드'].get('대상문장', ''), 55, 320, 880, 24, ink)
            _추가(root, 'rect', x=55, y=410, width=890, height=390, rx=35, fill='#273251')
            _둘(root, False, 70, 430, 525, 355)
            _문자(root, L('포롱이 · 여울이'), 610, 490, 310, 28, '#fff')
            _문자(root, 기간글, 610, 550, 310, 26, '#fff')
            _문자(root, L('코스 한눈에 보기'), 55, 865, 880, 34, ink, weight='700')
            _문자(root, ' → '.join(곳(r) for r in rows), 55, 925, 880, max(15, 24 - len(rows)), ink, weight='700')
            if scenes:
                head, body = _원문(scenes[0], language)
                _문자(root, head, 55, 1100, 620, 22, ink, '700')
                _문자(root, body, 55, 1150, 620, 17, ink)
            _둘(root, tone in ('B', 'A+B'), 735, 1080, 200, 180)
            # 자리 폭·글자 크기는 홍보검사.홍보물칸과 같다(포스터 큰문장 285px·17px·1줄, 작은문장 13px·2줄).
            _문자(root, _짧은글(b, kind, '큰문장', language, L('대구의 밤도 함께')), 700, 1310, 285, 17, ink, '700')
            small = _짧은글(b, kind, '작은문장', language, '')
            if small:
                _문자(root, small, 700, 1336, 285, 13, ink)
            _문자(root, L('식사는 개별 선택·개별 결제입니다.'), 55, 1370, 650, 18, ink)
        else:
            _문자(root, L('포롱이 · 여울이의 대구 탐험'), 28, 40, w-56, 15, ink)
            title_size = 25
            while len(_줄(title, w-56, title_size))*title_size*1.45 > h*.23 and title_size>10:
                title_size -= 1
            _문자(root, title, 28, 95, w-56, title_size, ink, '700')
            _둘(root, False, 25, h*.37, w-50, h*.29)
            _문자(root, L('{기간} 여행', 기간=기간글), 28, h*.73, w-150, 15, ink)
            cover = _짧은글(b, kind, '표지한줄', language, L('대구의 낮과 밤을 만나요')) if kind in ['SNS 카드뉴스', '스탬프 투어 북'] else L('대구의 낮과 밤을 만나요')
            _문자(root, cover, 28, h-40 if len(_줄(cover, w-56, 16)) < 2 else h-58, w-56, 16, ink)
        pages.append(root)
        n = 0
        for i, s in enumerate(scenes if kind not in ['포스터', 'SNS 카드뉴스'] else []):
            # A3 포스터와 리플릿에도 원문을 빠짐없이 담는 상세 면을 둔다.
            if kind == '리플릿' and str(rows[i].get('장소', '')).startswith('저녁 고르기'):
                continue  # 12/02 사용자(홍보물 담당): 리플릿은 저녁 고르기 상세 면을 뺀다. '코스 한눈에 보기' 줄은 남김
            n += 1
            pages.extend(_장면쪽(kind, s, rows[i], n, tone, language, url))
        if kind == 'SNS 카드뉴스':
            # 12/1: 예진 SNS 카드뉴스 v3(표지·소개·하루 흐름·장소·저녁 고르기·밤 엔딩)로 바꿈.
            pages = _SNS카드뉴스(b, language, scenes, rows)
            if tone == '탑승권':  # 12/03 사용자 확정 테마: 여행 탑승권 SNS 틀(테마_탑승권.py)
                from app.단계4_홍보검토.테마_탑승권 import SNS as _탑승권SNS
                pages = _탑승권SNS(b, language, scenes, rows)
            elif tone == '에디토리얼':  # 12/03 사용자 선택 배포용 시안 A(테마_에디토리얼.py)
                from app.단계4_홍보검토.테마_에디토리얼 import SNS as _에디SNS
                pages = _에디SNS(b, language, scenes, rows)
            elif tone == '여행계정':  # 12/03 사용자 선택 배포용 시안 B(테마_여행계정.py)
                from app.단계4_홍보검토.테마_여행계정 import SNS as _계정SNS
                pages = _계정SNS(b, language, scenes, rows)
        if kind == '리플릿':
            # 바깥쪽: 뒤표지·코스 요약·표지 / 안쪽: 장소별 상세 3면씩.
            info, _, _ = _판(kind)
            _문자(info, L('여행 전 확인해요'), 30, 60, 510, 28, weight='700')
            _문자(info, L('식사는 개별 선택·개별 결제입니다.') if 외국 else b['코스카드'].get('식사안내', ''), 30, 120, 510, 19)
            _문자(info, L('운영시간·휴무·이동 조건은 방문 전 확인하세요. 식당은 후보이며 다른 식당도 선택할 수 있습니다.'), 30, 290, 510, 19)
            _둘(info, tone in ('B', 'A+B'), 150, 440, 270, 190)   # 별랜턴은 밤 톤만(지침 2-6)
            route, _, _ = _판(kind)
            _문자(route, L('코스 한눈에 보기'), 30, 60, 510, 28, weight='700')
            _문자(route, '\n'.join(f"{L('{day}일차', day=r.get('일차') or 1)} · {낱말시각(r['시각'], language)} · {곳(r)}" for r in rows), 30, 120, 510, max(12, 22-len(rows)//2))
            panels = [info, route, pages[0], *pages[1:]]
            while len(panels) % 3:
                extra, _, _ = _판(kind)
                _둘(extra, False, 60, 160, 450, 300)
                _문자(extra, L('대구에서 만나요'), 30, 70, 510, 28)
                panels.append(extra)
            pages = []
            for offset in range(0, len(panels), 3):
                sheet = ET.Element(_tag('svg'), {'width':'1710', 'height':'705', 'viewBox':'0 0 1710 705'})
                for col, panel in enumerate(panels[offset:offset+3]):
                    panel.set('x', str(col*570)); panel.set('y', '0')
                    panel.set('width', '570'); panel.set('height', '705')
                    sheet.append(panel)
                pages.append(sheet)
        if kind in ('포스터', '리플릿') and tone in ('탑승권', '에디토리얼', '여행계정', 'A', 'B', 'C', 'A+B'):
            # 12/03 사용자: 고른 테마는 포스터 · 리플릿도 같은 디자인으로(테마_인쇄.py, SNS 카드를 재료로 씀)
            # 12/04 4톤도 같은 방식(톤별 한 벌, 지침 7_시안_캐릭터 1-4). 아래 기본 틀은 이름 없는 톤에만 남는다.
            from app.단계4_홍보검토 import 테마_인쇄
            pages = (테마_인쇄.포스터 if kind == '포스터' else 테마_인쇄.리플릿)(tone, b, language, scenes, rows)
        if tone in ('탑승권', '에디토리얼', '여행계정') and kind in ('SNS 카드뉴스', '포스터', '리플릿') and 외국:
            _테마이름바꾸기(pages, scenes, rows, language)  # 12/03: 테마 틀은 장소·권역 이름을 한국어로 넣으므로 다 그린 뒤 그 언어 표기로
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


def _한눈보기(pages, 보기):
    """12/03 담당자 화면 안에 끼우는 가벼운 보기. 머리글·내려받기 링크 없이 그림만.
    grid: 모든 장을 작은 그림으로 한 줄에 여러 장. 누르면 그 장만 크게(스크립트 없이 :target).
    cover: 첫 장 한 장만(버전 비교 카드용)."""
    if 보기 == 'cover':
        p = pages[0] if pages else None
        img = '' if not p else f'<img alt="" src="data:image/svg+xml;base64,{base64.b64encode(p["svg"].encode()).decode()}">'
        return ('<!doctype html><html lang="ko"><meta charset="utf-8"><style>html,body{margin:0;background:transparent;overflow:hidden}'
                'img{display:block;width:100%;height:auto}</style>' + img + '</html>')
    figs, big = [], []
    for i, p in enumerate(pages, 1):
        data = base64.b64encode(p['svg'].encode()).decode()
        figs.append(f'<a class="t" href="#p{i}" aria-label="{i}장 크게 보기"><img alt="" src="data:image/svg+xml;base64,{data}"><span>{i}</span></a>')
        big.append(f'<div class="lb" id="p{i}"><a class="x" href="#" aria-label="닫기"></a><img alt="{i}장" src="data:image/svg+xml;base64,{data}"></div>')
    return ('<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><style>'
            'html,body{margin:0;background:transparent;font:13px/1.4 Pretendard,"Malgun Gothic",sans-serif;color:#3b2a1e}'
            '.g{display:grid;grid-template-columns:repeat(auto-fill,minmax(132px,1fr));gap:12px;padding:2px}'
            '.t{position:relative;display:block;border-radius:6px;overflow:hidden;box-shadow:0 0 0 1px rgba(59,42,30,.14);transition:transform .15s,box-shadow .15s}'
            '.t:hover,.t:focus-visible{transform:translateY(-2px);box-shadow:0 0 0 2px #c2621c;outline:none}'
            '.t img{display:block;width:100%;height:auto}.t span{position:absolute;left:6px;top:6px;min-width:20px;padding:1px 6px;border-radius:10px;background:rgba(32,42,73,.82);color:#fff;font-size:11px;text-align:center}'
            '.lb{display:none;position:fixed;inset:0;background:rgba(20,16,12,.86);align-items:center;justify-content:center;padding:16px}.lb:target{display:flex}'
            '.lb img{position:relative;max-width:100%;max-height:100%;border-radius:4px}.lb .x{position:absolute;inset:0}'
            '@media (prefers-reduced-motion:reduce){.t{transition:none}}</style>'
            '<div class="g">' + ''.join(figs) + '</div>' + ''.join(big) + '</html>')


def 미리보기(pages, landing_url, b=None, 보기=''):
    if 보기 in ('grid', 'cover'):
        return _한눈보기(pages, 보기)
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


def _일본어이름(c):
    """12/01 용어집 v0.14: 일본어 화면 식당 이름(nameJa, 국문 상호 + 가타카나). 여행자식사가 붙인 값만 넘긴다."""
    # 12/02: 영어·중국어 화면은 nameI18n(국문 상호 + 로마자 읽기, 규칙으로 만든 AI 초안)을 함께 넘긴다.
    from app.단계4_홍보검토.낱말 import 식당이름들
    i18n = c.get('nameI18n') or 식당이름들(c.get('name'))
    return {**({'nameJa': c['nameJa']} if c.get('nameJa') else {}), **({'nameI18n': i18n} if i18n else {})}


# ── 12/02 관광객 화면(랜딩)·캐릭터 지도 다국어 ──────────────────────────────────────────────
# 예전에는 한국어(ko)·일본어(ja) 두 칸만 손으로 만들었다. 이제 일본어·영어·중국어 간체·번체를 같은 방식으로 만든다.
# 글자는 화면낱말표.json '랜딩' 묶음(한국어 열쇠 → 언어 칸), 장소 이름은 번역 용어집 2장, 장면 글은 AI 번역.
_화면언어 = ('ja', 'en', 'zh-Hans', 'zh-Hant')


def _랜딩말(ko, code, **v):
    if code == 'ko':
        글 = ko.split('#', 1)[0]
    else:
        칸 = 낱말표()['랜딩'].get(ko) or 낱말표()['홍보물'].get(ko) or {}
        글 = 칸.get(code) or ko.split('#', 1)[0]
    return 글.format(**v) if v else 글


def _잇기(code, *parts):
    """칸 이어 붙이기: 한국어 ' · ', 일본어 '・', 그 밖 ' · '."""
    return (' · ' if code == 'ko' else _랜딩말('이름사이', code)).join(p for p in parts if p)


def _권역말(text, code):
    """'중구 도심'처럼 낱말로만 된 권역 이름을 바꾼다. 모르는 낱말이 있으면 그대로(지어내지 않음)."""
    if code == 'ko':
        return text
    found = 장소표(code).get(text)
    if found:
        return found
    words = [낱말(w, code) for w in str(text).split()]
    if not words or any(w is None for w in words):
        return text
    return (' ' if code == 'en' else '').join(words)


def _후보글(code, walk, far=False):
    걸음 = isinstance(walk, (int, float))
    if far:
        return _잇기(code, _랜딩말('조금 멀어요', code), _랜딩말('도보 약 {walk}분', code, walk=walk) if 걸음 else '',
                   _랜딩말('택시나 버스 추천', code))
    return _랜딩말('앞 일정에서 도보 약 {walk}분', code, walk=walk) if 걸음 else ''


def _저녁후보(meal):
    """여행자식사.저녁목록의 한 저녁 칸 → 예진 랜딩 틀의 candidates 모양(11/30 integration 92698ee).
    메뉴·영업 정보는 새로 만들지 않고, 확인된 이동 시간만 짧게 붙인다. 고를 수 없는 후보는 빼고, 같은 기기 메모 id(장소명)를 쓴다.
    12/02: 안내 글은 ko·ja에 더해 en·zh-Hans·zh-Hant 칸도 만든다(화면낱말표)."""
    out = []
    for c in meal.get('candidates') or []:
        if not c.get('available'):
            continue
        far = bool(c.get('far'))
        out.append({'id': c['id'], 'tag': 'tagChicken' if far or c.get('chicken') else 'tagOther', 'name': c['name'],
                    **_일본어이름(c), 'q': c['name'],
                    **{code: _후보글(code, c.get('walk'), far) for code in ('ko',) + _화면언어}})
    return out


def _점심후보(meal):
    """여행자식사.점심목록의 한 점심 칸 → 랜딩 틀 candidates 모양(12/01 사용자 결정: 랜딩에도 점심 후보).
    치킨 표시 없이 '점심 식당' 태그, 확인된 걷는 시간만 붙인다. 고를 수 없는 후보는 뺀다."""
    out = []
    for c in meal.get('candidates') or []:
        if not c.get('available'):
            continue
        out.append({'id': c['id'], 'tag': 'tagLunch', 'name': c['name'], **_일본어이름(c), 'q': c['name'],
                    **{code: _후보글(code, c.get('walk')) for code in ('ko',) + _화면언어}})
    return out


# 11/30 사용자 승인: 밤 고르기 = 야외 장소가 주인공, 실내는 '비 올 때' 작은 안내.
# 야외 추가 후보는 crosscheck C62~C64(S134~S136, 상시 개방·연중무휴 공식 안내, 사람 검토 전)만 쓴다. 조명·공연·행사는 말하지 않는다.
# 중구 코스에만 붙인다(조사 범위). 도보분은 C69 실제 지도 큰길우선 원주통닭 출발 값이다.
_밤야외 = [
    {'id': '경상감영공원', 'name': '경상감영공원', 'q': '경상감영공원', '종류': '공원 산책', 'walk': 14},
    {'id': '국채보상운동기념공원', 'name': '국채보상운동기념공원', 'q': '국채보상운동기념공원', '종류': '공원 산책', 'walk': 8},
    {'id': '동성로거리', 'name': '동성로 거리', 'q': '동성로', '종류': '거리 산책', 'walk': 8},
]
# 실내 대체: C77(S157·S158 인문자료실 평일 09~22시, 토·일 09~17시, 휴관일 있음) · C79(S162·S163 더현대 대구 휴게공간, 점포 20시/20:30까지)
_비올때열쇠 = '비가 오면 실내로: 국채보상운동기념도서관 4층 인문자료실(평일 22시까지 · 주말 17시까지) · 더현대 대구 휴게공간(20시 무렵까지). 휴관일 · 운영시간은 방문 전 확인해요.'
_비올때 = {code: _랜딩말(_비올때열쇠, code) for code in ('ko',) + _화면언어}


def _밤후보(name, 지역, 걸음=True):
    """코스의 밤 장소를 첫 카드로, 중구면 출처가 있는 야외 산책 후보를 뒤에 붙인다(같은 곳은 한 번만).
    걸음=False면 원주통닭 출발 도보분을 뗀다(저녁 후보에 원주통닭이 없을 때)."""
    codes = ('ko',) + _화면언어
    out = [{'id': name, 'name': name, 'q': name, **{code: _랜딩말('오늘 코스의 밤 장소', code) for code in codes}}]
    if '중구' in str(지역 or ''):
        for c in _밤야외:
            if c['name'].replace(' ', '') in name.replace(' ', ''):
                continue
            out.append({'id': c['id'], 'name': c['name'], 'q': c['q'],
                        **{code: _잇기(code, _랜딩말(c['종류'], code),
                                       _랜딩말('원주통닭에서 도보 약 {walk}분', code, walk=c['walk']) if 걸음 else '')
                           for code in codes}})
    return [{**c, 'tag': 'tagNight'} for c in out]


def 미리보기번역(b, language):
    """하루 미리보기(캐릭터 화면) 외국어판용 {칸ID: {이름, 소개}}. 랜딩과 같은 용어집 표기와 그 언어 번역만 쓴다
    (없으면 빈 값 → 화면이 한국어 이름 유지)."""
    from app.단계5_산출물.공개자료 import 공개묶음
    bb = 공개묶음(b)
    code = 언어코드(language)
    out = {}
    for s, row in zip(bb['장면'], bb['시간표']):
        name = _장소명(row['장소'])
        번역있음 = any(같은언어(t.get('언어'), code) for t in s.get('번역', []))
        title, desc = _원문(s, code) if 번역있음 else ('', '')
        out[row.get('칸ID')] = {'이름': 장소표(code).get(name, ''), '소개': (str(desc).strip() if 번역있음 else '')}
    return out


def 미리보기일본어(b):
    return 미리보기번역(b, '일본어')


def 화면언어들(b):
    """이 코스 관광객 화면에 켤 언어 코드: 한국어 + 1단계에서 고른 언어만.
    12/02 사용자 결정: 영어권을 골랐으면 English만 나와야 한다(예전처럼 일본어를 늘 켜지 않는다)."""
    codes = ['ko']
    for name in b.get('언어', []) or []:
        code = 언어코드(name)
        if code in _화면언어 and code not in codes:
            codes.append(code)
    return codes


def 밤목록(b, 저녁=None, 칸ID=None):
    """랜딩과 하루 미리보기(캐릭터 화면)가 같이 쓰는 밤 고르기 후보. 첫 밤 칸(식사 아닌 칸) 하나만 만든다.
    저녁 = 여행자식사.저녁목록 결과. 도보분은 원주통닭 출발 값이라 저녁 후보에 원주통닭이 없으면 분을 뗀다."""
    from app.단계5_산출물.공개자료 import 공개묶음
    bb = 공개묶음(b)
    for s, row in zip(bb['장면'], bb['시간표']):
        if s['시간칸'] != '밤' or row.get('식사') or (칸ID and row.get('칸ID') != 칸ID):
            continue
        걸음 = any('원주통닭' in str(c.get('name', '')) for m in (저녁 or []) for c in m.get('candidates', []) if c.get('available'))
        nights = _밤후보(_장소명(row['장소']), bb['조건'].get('지역'), 걸음)
        return [{'id': row.get('칸ID'), 'day': row.get('일차') or 1, 'candidates': nights, 'rain': _비올때['ko'], 'rainJa': _비올때['ja'],
                 'rainText': _비올때}]
    return []


_시간낱말 = {'오전': '오전', '낮': '낮#시간', '오후': '오후', '점심': '점심#시간', '저녁': '저녁#시간', '밤': '밤#시간',
          '숙박': '숙박#시간', '2일차오전': '오전'}


def _외국어칸(code, s, row, name, common, duration):
    """한 장소의 외국어 화면 칸(예전 'ja' 칸과 같은 모양). 장소 이름은 용어집, 글은 그 언어 AI 번역만 쓴다."""
    번역있음 = any(같은언어(t.get('언어'), code) for t in s.get('번역', []))
    title, desc = _원문(s, code)
    이름 = 장소표(code).get(name)
    if not 이름:
        if name == '점심 자유시간':
            이름 = 말('점심 자유시간', code)
        elif name.endswith('자유식'):
            앞 = name[:-3].strip()
            이름 = _잇기(code, _권역말(앞, code) if 앞 else '', _랜딩말('자유식', code))
        elif name.startswith('저녁 고르기'):
            권역 = re.sub(r'^저녁 고르기\s*·?\s*', '', name)
            이름 = _잇기(code, _랜딩말('저녁 고르기', code), _권역말(권역, code) if 권역 else '')
        elif s['시간칸'] == '숙박' and name.startswith('숙박'):
            권역 = re.sub(r'^숙박\s*·?\s*', '', name)
            이름 = _잇기(code, _랜딩말('숙박', code), _권역말(권역, code) if 권역 else '')
        else:
            이름 = name
    시각 = common['time']
    time = _랜딩말(_시간낱말[시각], code) if 시각 in _시간낱말 else 시각
    time = time.replace(' · 고정', ' · ' + _랜딩말('고정#시간', code))
    칸 = {**common, 'name': 이름, 'desc': ' · '.join(x for x in (str(title or '').strip(), str(desc or '').strip()) if x) if 번역있음 else '', 'time': time,
         'slot': f"DAY {row.get('일차') or 1}",
         'hl': [_랜딩말('식사는 각자 고르고 결제해 주세요.', code)] if row.get('식사') else []}
    if isinstance(duration, (int, float)) and duration > 0:
        칸['stay'] = _랜딩말('약 {n}분', code, n=duration)
    if s['시간칸'] == '점심' and row.get('점심권역'):
        칸['desc'] = (칸['desc'] + ' ' + _랜딩말('자유 점심 권역(참고): {권역}. 식당은 정하지 않았어요.', code,
                                               권역=_권역말(str(row['점심권역']), code))).strip()
    return 칸


_이동글 = ('구간별 이동 안내', '보유 자료의 노선 참고 정보입니다. 탑승 정류장·방향·버스 번호·배차는 출발할 때 지도에서 다시 확인하세요. 자유 식사와 숙소 이동은 실제 목적지를 정한 뒤 확인하세요.',
          '구간 {n}개 펼쳐 보기', '연결 가능한 장소 구간이 없습니다. 장소 카드의 지도에서 목적지를 확인하세요.', '노선 상세는 지도에서 확인하세요.',
          '보유 이동표', '확인#이동표', '권역 대표 위치 기준 · 실제 입구와 다를 수 있습니다.', '네이버지도:', '대중교통 길찾기 ↗',
          '도보 길찾기 ↗', '앱이 없으면 웹 지도:', '대중교통', '도보', '원본#사진')


def _랜딩설명(title, desc, place, slot):
    """12/03 사용자: 홍보 본문이 빈 장소는 '제목 · '처럼 점만 남았다. 본문이 비면 캐릭터 지도와 같은
    확인된 장소 소개(장소정보.장소안내)를 쓰고, 그것도 없으면 제목만 둔다(지어내지 않음). 점심·저녁·숙박 칸은 소개를 붙이지 않는다."""
    desc = str(desc or '').strip()
    if not desc and slot not in ('점심', '저녁', '숙박'):
        from app.단계3_코스검토.장소정보 import 장소안내
        desc = str((장소안내(place, 시간칸=slot) or {}).get('소개') or '').strip()
    return ' · '.join(x for x in (str(title or '').strip(), desc) if x)


def 랜딩(b, key, notice='', 저녁=None, 점심=None):
    """예진 랜딩 틀(정리본/QR랜딩페이지_v1.html)의 UI·이미지·출처를 유지하며 예시 데이터(PLACES)만 코스 값으로 바꾼다.
    11/30 새 틀은 앱 데이터 이름(stampEligible·freeTime·pick/candidates·mealId·short)을 직접 읽으므로 화면 코드는 거의 고치지 않는다.
    저녁: 여행자식사.저녁목록(course, 조건) 결과. 주면 첫 저녁 칸에 후보 고르기를 채운다(관광객 미리보기와 같은 기기 메모 키).
    12/02: 외국어 칸을 일본어만이 아니라 이 코스 번역 언어(영어·중국어 간체·번체)까지 같은 방식으로 만든다."""
    from app.단계5_산출물.공개자료 import 공개묶음
    b = 공개묶음(b)
    source = (ROOT / '정리본/QR랜딩페이지_v1.html').read_text(encoding='utf-8')
    dinners = {m.get('id'): m for m in (저녁 or [])}
    lunches = {m.get('id'): m for m in (점심 or [])}
    langs = 화면언어들(b)
    외국 = [c for c in langs if c != 'ko']
    # 사진과 출처 메타데이터는 원본 페이지의 한 묶음 그대로 재사용한다.
    places = []
    for i, (s, row) in enumerate(zip(b['장면'], b['시간표']), 1):
        title, desc = _원문(s, '한국어')
        c = s.get('문구') or {}
        name = _장소명(row['장소'])
        저녁고르기 = name.startswith('저녁 고르기')
        duration = row.get('머무는시간')
        duration_text = f'약 {duration}분' if isinstance(duration, (int, float)) and duration>0 else str(duration or '')
        common = {'time': _랜딩시각(row,s), 'slot': f"{row.get('일차') or 1}일차", 'stay': duration_text,
                  'hl': [str(row['식사'])] if row.get('식사') else []}
        칸들 = {code: _외국어칸(code, s, row, name, common, duration) for code in 외국}
        p = {'id': f'p{i}', 'day': row.get('일차') or 1, 'n': i, 'night': s['시간칸'] in ['저녁','밤'], 'lead':'both',
             'stampEligible':s['시간칸']=='밤' and not row.get('식사'),'freeTime':s['시간칸']=='점심',
             '원본장소':row['장소'], '원본시각':row['시각'],
             'short': {'ko': _짧은이름(name), **{code: _짧은이름(칸['name']) for code, 칸 in 칸들.items()}}, 'photo':None,
             # 지도 검색어: 네이버는 '대구'를 붙이고 카카오는 붙이면 결과가 없다(예진 틀 mapLinks 메모, 11/26 실측).
             'mapQ': None if s['시간칸']=='점심' or '자유식' in name or 저녁고르기 or s['시간칸']=='숙박'
                     else {'k': name, 'n': '대구 ' + name, 'g': name + ' 대구'},
             'ko': {**common, 'name': name, 'desc': _랜딩설명(title, desc, row['장소'], s['시간칸']),
             'bub': list((c.get('말풍선') or {}).items())}, **칸들}
        if p['freeTime']:
            p['ko']['phText'] = '자유시간'
            for code in 외국:
                p[code]['phText'] = _랜딩말('자유시간', code)
        if s['시간칸'] == '숙박':
            p['lodging'] = True  # 숙소는 '다녀온 곳 체크' 대상이 아니다(11/30 실화면 확인)
        meal = dinners.get(row.get('칸ID'))
        if s['시간칸'] == '저녁' and meal and not any(x.get('pick') == 'dinner' for x in places):
            p.update({'pick': 'dinner', 'mealId': row.get('칸ID'), 'candidates': _저녁후보(meal)})
            p['ko']['phText'] = '저녁 고르기'
            for code in 외국:
                p[code]['phText'] = _랜딩말('저녁을 골라요', code)
        # 12/01: 점심 칸마다(1·2일차) 후보가 있으면 고르기를 붙인다. 자유시간은 그대로이고 고르지 않아도 된다.
        lunch = lunches.get(row.get('칸ID'))
        if s['시간칸'] == '점심' and lunch and _점심후보(lunch):
            p.update({'pick': 'lunch', 'mealId': row.get('칸ID'), 'candidates': _점심후보(lunch)})
        if s['시간칸'] == '밤' and not row.get('식사') and not any(x.get('pick') == 'night' for x in places):
            night = next(iter(밤목록(b, 저녁, row.get('칸ID'))), None)
            p.update({'pick': 'night', 'mealId': row.get('칸ID'), 'candidates': night['candidates'] if night else []})
            p['ko']['desc'] += ' ' + _비올때['ko']
            for code in 외국:
                p[code]['desc'] = (p[code]['desc'] + ' ' + _비올때[code]).strip()
        photo = _장소사진(row['장소'])
        if photo:
            p['photo'], p['credit'] = photo
            if isinstance(p['credit'], dict):
                # 12/02: 사진 출처도 화면 언어로. 장소 이름은 아는 표기만 바꾸고, 기관·라이선스는 사진출처 표를 쓴다.
                cr = p['credit']
                p['creditI18n'] = {code: {'label': ', '.join(_권역말(x.strip(), code) for x in str(cr.get('label', '')).split(',')),
                                          'author': 사진출처(str(cr.get('author', '')), code),
                                          'license': 사진출처(str(cr.get('license', '')), code)} for code in 외국}
        places.append(p)
    title = _코스명(b)
    # 서버(홍보실행.랜딩문서)가 '지도 열기' 옆에 끼우는 캐릭터 화면 버튼 글자. 언어를 바꾸면 data-t로 함께 바뀐다(12/02).
    if 저녁:
        walk_key = '캐릭터와 식사·밤 고르기' if any(_점심후보(m) for m in (점심 or [])) else '캐릭터와 저녁·밤 고르기'
    else:
        walk_key = '캐릭터와 코스 둘러보기'
    모두 = lambda f: {code: f(code) for code in langs}
    period = b['조건'].get('체류기간', '')
    payload = {'key': key, 'title': title, 'places': places, 'period': period, 'end': b['시작종료'],
               'meal': _글(b['코스카드'].get('식사안내', '')), 'tagline': _글(b['코스카드'].get('한눈에', '')),
               'langs': langs,
               # 영어·중국어 화면 글자(틀의 T.ko 글 → 그 언어). 일본어는 틀에 T.ja가 있다.
               'words': {ko: {code: v[code] for code in 외국 if code != 'ja' and v.get(code)} for ko, v in 낱말표()['랜딩'].items()},
               'walkGo': 모두(lambda code: _랜딩말(walk_key, code)),
               'transportGo': 모두(lambda code: _랜딩말('구간별 이동 안내', code)),
               # 서버가 끼우는 구간별 이동 안내(여행표시.이동영역)의 data-tr 글자, 사진 출처 '원본' 링크 글자.
               'transportI18n': 모두(lambda code: {k: _랜딩말(k, code) for k in _이동글}),
               # 외국어판: 제목·기간은 낱말로만 바꾸고(지어내지 않음), 한 줄 요약은 그 언어 장소 이름을 순서대로 잇는다.
               'titleI18n': 모두(lambda code: 낱말코스이름(title, code)),
               'periodI18n': 모두(lambda code: 낱말기간(period, code)),
               'daeguI18n': 모두(lambda code: 낱말('대구', code) or '대구'),
               'countI18n': 모두(lambda code: _랜딩말('{n}개 일정', code, n=len(places))),
               'mealI18n': 모두(lambda code: _랜딩말('식사는 각자 고르고 결제해 주세요.', code)),
               'taglineI18n': 모두(lambda code: ' → '.join(p[code]['name'] for p in places if p.get(code, {}).get('name')))}
    # 예전 이름(일본어 전용 칸)도 남겨 둔다: 다른 화면·시험이 읽는다.
    # 12/02: 일본어를 고르지 않은 코스에는 일본어 칸이 없으므로 빈 글로 둔다(화면에 일본어 버튼도 없다).
    payload.update({'mealJa': payload['mealI18n'].get('ja', ''), 'titleJa': payload['titleI18n'].get('ja', ''),
                    'periodJa': payload['periodI18n'].get('ja', ''), 'taglineJa': payload['taglineI18n'].get('ja', '')})
    safe = json.dumps(payload, ensure_ascii=False).replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026')
    source = re.sub(r'const PLACES = \[.*?\n\];', lambda _: 'const COURSE = '+safe+';\nconst PLACES = COURSE.places;', source, count=1, flags=re.S)
    # 11/30 예진 새 틀(integration 92698ee)은 기기 메모 키·밤 칸 스탬프·점심 자유시간·지도 링크 생략·한 줄 진행 표시를
    # 앱 데이터 이름으로 직접 처리한다. 예전 틀에 하던 바꾸기(dgx_ 키, 순서 도식 좌표, night_stars 등)는 지웠다.
    # 일정표 끝: 틀은 1일차 뒤에 '숙박 · 동성로 일대'(예시)를 고정으로 붙인다. 앱은 숙박 칸을 일정에 넣으므로 마지막 날 끝만 붙인다.
    source = re.sub(r'  if\(day===1\) rows.push.*?\n  else rows.push.*?;\n',
        "  if(day===Math.max(...PLACES.map(p=>p.day))) rows.push(`<li><span class=\"t\">${esc(t('endTime'))}</span><span>${esc(t('end'))}</span><span></span></li>`);\n", source)
    source = re.sub(r'    const short = lang===.*?;\n', '    const short=p.short[lang]||p.short.ko;\n', source, flags=re.S)  # 야간 스탬프 칸 짧은 이름
    source = source.replace('${L.hl?', '${L.hl&&L.hl.length?')
    source = source.replace('const VISIT = p=>!p.freeTime && !p.night && !p.stampEligible;',
                            'const VISIT = p=>!p.freeTime && !p.night && !p.stampEligible && !p.lodging;')
    source = source.replace("  $('#mapAll').href =", "  $('#mapAll').hidden=gq.length<2;\n  $('#mapAll').href =")
    # 틀의 화면 문구(스탬프·다녀온 곳·고르기 안내)는 예진 원고를 그대로 쓰고, 코스마다 다른 값만 바꾼다.
    # 12/02: 이 코스에 번역이 있는 영어·중국어는 T.ko 글을 화면낱말표로 옮긴 T[언어]를 만들고 언어 버튼을 켠다.
    override = """
const WORDS = COURSE.words || {};
for(const code of COURSE.langs){
 if(T[code]) continue;
 const tr = v => Array.isArray(v) ? v.map(tr) : ((WORDS[v] && WORDS[v][code]) || v);
 T[code] = {}; for(const [k,v] of Object.entries(T.ko)) T[code][k] = tr(v);
}
document.querySelectorAll('.lang button').forEach(b=>{ b.hidden=!COURSE.langs.includes(b.dataset.lang); });
for(const [locale, labels] of Object.entries(T)){
 const KO=locale==='ko', pick=o=>(o && (o[locale] ?? o.ko)) ?? '';
 labels.brand=pick(COURSE.titleI18n);labels.h1a=labels.brand;labels.h1b='';
 labels.kick=pick(COURSE.periodI18n);labels.chip1=labels.kick;labels.chip3=pick(COURSE.daeguI18n);
 if(!PLACES.some(p=>p.pick))labels.chip2=pick(COURSE.countI18n);
 labels.foot=KO?COURSE.meal:pick(COURSE.mealI18n);labels.aiNote='';
 labels.tagline=KO?COURSE.tagline:pick(COURSE.taglineI18n);labels.day1='DAY 1';labels.day2='DAY 2';
 labels.end=String(COURSE.end.종료지점||'');labels.endTime=String(COURSE.end.종료시각||'');
 labels.walkGo=pick(COURSE.walkGo);labels.transportGo=pick(COURSE.transportGo);
}
function renderTransport(){
 const TR=(COURSE.transportI18n||{})[lang]||{}, NM={};
 for(const p of PLACES){ if(p.ko&&p.ko.name) NM[p.ko.name]=(p[lang]&&p[lang].name)||p.ko.name; }
 document.querySelectorAll('[data-tr]').forEach(el=>{ const k=el.dataset.tr, v=TR[k]||k.split('#')[0];
  el.textContent = el.dataset.n!=null ? v.replace('{n}', el.dataset.n) : v; });
 document.querySelectorAll('[data-pl]').forEach(el=>{ const k=el.dataset.pl, short=k.replace(/^대구(광역시)? *(중구|동구)? */,'');
  el.textContent = lang==='ko' ? k : (NM[short]||k); });
}
"""
    source = source.replace('/* ---------- 상태 ---------- */', override+'\n/* ---------- 상태 ---------- */')
    # 12/02: 이 코스가 고르지 않은 언어(주소 ?lang=ja, 휴대폰 언어, 예전 기기 메모)로는 열지 않고 한국어로 연다.
    source = source.replace("if(!T[lang]) lang='ko';", "if(!T[lang] || !COURSE.langs.includes(lang)) lang='ko';", 1)
    # 12/02: 사진 출처·'원본' 링크와 서버가 끼우는 구간별 이동 안내(data-tr·data-pl)도 화면 언어를 따른다.
    source = source.replace("typeof p.credit==='object' ? p.credit :", "typeof p.credit==='object' ? Object.assign({i18n:p.creditI18n||{}}, p.credit) :", 1)
    source = source.replace("CREDITS.map(c=>`<li>", "CREDITS.map(c0=>Object.assign({},c0,(c0.i18n||{})[lang]||{})).map(c=>`<li>", 1)
    source = source.replace('rel="noopener">원본</a>`', 'rel="noopener">${esc(((COURSE.transportI18n||{})[lang]||{})["원본#사진"]||"원본")}</a>`', 1)
    source = source.replace('renderCredits(); renderSave();', 'renderCredits(); renderSave(); renderTransport();', 1)
    source = source.replace('</style>', '.stars button{min-width:0}.stars .l{white-space:normal;overflow-wrap:anywhere;max-width:100%}.tl li{grid-template-columns:80px minmax(0,1fr) auto}.tl a,.hl span,.card p{overflow-wrap:anywhere}.hd b{min-width:0}.wrap{width:100%}</style>', 1)
    source = source.replace('applyLang();\nconst JUMP', """applyLang();
for(const tab of document.querySelectorAll('.tabs button')){tab.hidden=!PLACES.some(p=>p.day===Number(tab.dataset.day));}
const JUMP"""
    )
    source = source.replace("const n=$('#jaNote'); n.hidden = lang!=='ja'; n.textContent = T.ja.aiNote;", "const n=$('#jaNote'); n.hidden = true; n.textContent = '';")
    source = re.sub(r'<!--.*?-->', '', source, flags=re.S)
    return source
