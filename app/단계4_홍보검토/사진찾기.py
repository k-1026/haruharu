"""홍보물 장소 사진 자동 찾기 (12/1 팀장 요청: "그때그때 알아서 사진을 찾아야").

- 직접 고른 사진(디자인._V3사진)·랜딩 사진이 없는 장소만 위키미디어 공용(Wikimedia Commons)에서 찾는다.
- 쓸 수 있는 조건이 분명한 사진만 쓴다: CC BY · CC BY-SA · CC0 · 공공 영역. 찍은 사람이 적혀 있어야 한다.
- 출처(찍은 사람 · 조건 · 원본 페이지)는 위키미디어에 적힌 값 그대로 저장한다. 앱이 지어내지 않는다.
- 맞는 사진을 못 찾으면 넣지 않는다(카드는 사진 없는 바탕). 엉뚱한 사진을 억지로 넣지 않는다.
- 한 번 찾은 사진은 홍보물/사진_자동 에 저장해 다음부터 인터넷 없이 쓴다.
- 자동으로 고른 사진은 직원 검토 화면에서 '다른 후보' · '빼기' · '이대로 쓰기'로 바꿀 수 있다.

디자인.py는 저장된사진()만 부른다(인터넷 없음). 인터넷 조회는 채우기() · 다음후보()에서만 한다.
HARUHARU_PHOTO_SEARCH=0 이면 인터넷 조회를 하지 않는다(자동 시험은 이 값으로 돈다).
"""
import base64
import csv
import json
import os
import re
import threading
import time
from datetime import date
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[2]
폴더 = ROOT / '홍보물' / '사진_자동'
목록파일 = 폴더 / '목록.json'
API = 'https://commons.wikimedia.org/w/api.php'
머리 = {'User-Agent': 'haruharu-promo-photo/0.1 (tourism planning prototype)'}
허용조건 = ('CC BY', 'CC BY-SA', 'CC0', 'Public domain', 'PD')
안쪽말 = ('내부', '실내', 'inner', 'interior', 'inside', 'stained', '스테인드', '전시', 'exhibit', '유물', 'artifact')
# 장소 자체가 아닌 사진(안내판·표지판·지도·버스 정류장·인물 등)은 후보에서 뺀다
뺄말 = ('정류소', '정류장', '버스', 'bus', '안내기', '안내판', '안내도', '표지', 'sign', 'map', '지도', '노선', '초상', 'portrait', '로고', 'logo')
바깥말 = ('정면', '외관', '전경', '입구', 'front', 'exterior', 'facade', 'entrance', 'view')
다시찾기일 = 30  # 못 찾은 장소는 30일 뒤에 다시 찾아본다
_잠금 = threading.Lock()


def 인터넷허용():
    return os.environ.get('HARUHARU_PHOTO_SEARCH', '1') != '0'


def 이름정리(name):
    """코스에 나오는 여러 이름을 같은 열쇠로 모은다: '대구 중구 계산성당' · '계산성당 (중구)' → '계산성당'."""
    clean = re.sub(r'\s*\([^)]*\)', '', str(name or '')).strip()
    # '대구 중구 계산성당' → '계산성당'. 단 '대구근대역사관'처럼 이름에 붙은 '대구'는 남긴다(다른 도시 근대역사관과 헷갈림).
    # '대구광역시 중구 대구 동성로거리'처럼 두 번 붙은 것도 모두 뗀다.
    clean = re.sub(r'^(?:대구(?:광역시)?\s+(?:(?:중구|동구)\s+)?)+', '', clean).strip()
    return clean


def _붙임(text):
    return re.sub(r'\s+', '', str(text or '')).lower()


def _글만(value):
    text = re.sub(r'<[^>]+>', '', str(value or ''))
    return re.sub(r'\s+', ' ', text.replace('&amp;', '&').replace('&quot;', '"').replace('&#39;', "'")).strip()


# ---------- 저장 목록 ----------
def 목록():
    try:
        return json.loads(목록파일.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}


def _저장(data):
    폴더.mkdir(parents=True, exist_ok=True)
    tmp = 목록파일.with_suffix('.tmp')
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
    tmp.replace(목록파일)
    _사진자료.cache_clear()


@lru_cache(maxsize=64)
def _사진자료(file, size):
    path = 폴더 / file
    return 'data:image/jpeg;base64,' + base64.b64encode(path.read_bytes()).decode() if path.exists() else None


def 출처글(c):
    return f"사진: {c['작가']} · Wikimedia Commons · {c['조건']} · 잘라 씀"


def 저장된사진(place):
    """디자인이 부르는 곳. (그림 data URI, 출처 한 줄) 또는 (None, ''). 인터넷을 쓰지 않는다."""
    item = 목록().get(이름정리(place))
    if not item or item.get('상태') not in ('자동', '확정') or not item.get('파일'):
        return None, ''
    path = 폴더 / item['파일']
    if not path.exists():
        return None, ''
    c = item['후보'][item.get('선택', 0)]
    return _사진자료(item['파일'], path.stat().st_size), 출처글(c)


# ---------- 위키미디어 조회 ----------
class 조회오류(Exception):
    """인터넷·위키미디어 쪽 문제. '사진 없음'으로 기록하지 않고 다음에 다시 찾는다."""


def _읽기(params, 횟수=4):
    from urllib.error import HTTPError
    url = API + '?' + urlencode({**params, 'format': 'json', 'maxlag': 5})
    for n in range(횟수):
        try:
            with urlopen(Request(url, headers=머리), timeout=10) as r:
                return json.loads(r.read().decode('utf-8'))
        except HTTPError as e:
            if e.code != 429 or n == 횟수 - 1:
                raise
            # 너무 자주 물었다는 답: 기다리라는 시간만큼(최대 20초) 쉬고 다시 묻는다
            time.sleep(min(20, int(e.headers.get('Retry-After') or 5) + n * 3))


def _받기(url):
    with urlopen(Request(url, headers=머리), timeout=20) as r:
        data = r.read()
    if data[:3] != b'\xff\xd8\xff':
        raise ValueError('JPEG가 아닌 응답')
    return data


def _조건(meta):
    name = _글만(meta.get('LicenseShortName', {}).get('value'))
    if not name or 'NC' in name.upper() or 'ND' in name.upper().replace('AND', ''):
        return ''
    return name if any(name.upper().startswith(x.upper()) for x in 허용조건) else ''


@lru_cache(maxsize=1)
def _영어이름표():
    """번역 용어집(지침/4_홍보검토/12_번역_용어집.md)의 '한국어 | 영어' 표기. 미확인 칸은 쓰지 않는다."""
    out = {}
    path = ROOT / '지침' / '4_홍보검토' / '12_번역_용어집.md'
    try:
        lines = path.read_text(encoding='utf-8').splitlines()
    except OSError:
        return out
    for line in lines:
        cells = [x.strip() for x in line.strip().strip('|').split('|')]
        if len(cells) < 2 or not cells[0] or set(cells[0]) <= set('-: '):
            continue
        en = re.sub(r'\[[^\]]*\]|\([^)]*\)', '', cells[1]).strip()
        if re.fullmatch(r"[A-Za-z][A-Za-z0-9 .,'&-]{3,}", en):
            out.setdefault(이름정리(cells[0]), en)
    return out


def 영어이름(name):
    return _영어이름표().get(이름정리(name), '')


def 점수(names, c):
    """장소 이름(한글 또는 용어집 영어)이 파일 이름·분류·설명에 실제로 있어야 후보가 된다(0점이면 버림)."""
    names = [names] if isinstance(names, str) else names
    title, cats, desc = _붙임(c['제목']), _붙임(c.get('분류', '')), _붙임(c.get('설명', ''))
    keys = [_붙임(n) for n in names if n]
    key = next((k for k in keys if k in title or k in cats or k in desc), None)
    if not key:
        # 영어 이름은 단어 순서가 달라도 된다: 'Museum of Oriental Medicine' ↔ 'Oriental Medicine Museum'
        for n in names[1:]:
            words = [w for w in re.findall(r'[a-z0-9]+', str(n).lower()) if len(w) > 2 and w not in ('the', 'and', 'of')]
            if len(words) >= 2 and all(w in title + cats + desc for w in words):
                key = words[0]
                break
    if not key:
        return 0
    if any(w in title + desc for w in 뺄말):
        return 0
    # 짧고 흔한 이름(예: '근대역사관')은 다른 도시 사진일 수 있어 '대구'가 적힌 사진만 쓴다
    if len(_붙임(names[0])) < 6 and not any(w in title + cats + desc for w in ('대구', 'daegu', 'taegu')):
        return 0
    score = (3 if key in title else 0) + (2 if key in cats else 0) + (1 if key in desc else 0)
    words = (title + desc)
    if any(w in words for w in 안쪽말):
        score -= 3
    if any(w in words for w in 바깥말):
        score += 1
    if c['높이'] >= c['너비']:
        score += 1  # 카드는 세로(1080×1350)라 세로 사진이 덜 잘린다
    if min(c['너비'], c['높이']) >= 1000:
        score += 1
    return score


def _작가(meta):
    raw = str(meta.get('Artist', {}).get('value') or '')
    link = re.search(r'<a\s[^>]*>(.*?)</a>', raw, re.S)  # 'Syonsi This photo was taken with…' 같은 덧붙임 빼기
    return _글만(link[1] if link else raw)[:60]


def 후보찾기(name, 읽기=None, 개수=5):
    """장소 이름(한글 · 용어집 영어)으로 쓸 수 있는 사진 후보를 점수 순으로 돌려준다."""
    읽기 = 읽기 or _읽기
    key = 이름정리(name)
    if not key:
        return []
    en = 영어이름(key)
    titles, 오류 = [], None
    for query in dict.fromkeys([key, en or f'대구 {key}']):
        try:
            found = 읽기({'action': 'query', 'list': 'search', 'srsearch': query, 'srnamespace': 6, 'srlimit': 15})
        except Exception as e:
            오류 = e
            continue
        titles += [x['title'] for x in found.get('query', {}).get('search', []) if x['title'] not in titles]
    if not titles:
        if 오류:
            raise 조회오류(str(오류))
        return []
    out = []
    for i in range(0, len(titles), 30):
        try:
            info = 읽기({'action': 'query', 'titles': '|'.join(titles[i:i+30]), 'prop': 'imageinfo',
                        'iiprop': 'url|size|mime|extmetadata', 'iiurlwidth': 1080})
        except Exception as e:
            raise 조회오류(str(e))
        for page in info.get('query', {}).get('pages', {}).values():
            ii = (page.get('imageinfo') or [{}])[0]
            meta = ii.get('extmetadata', {})
            조건 = _조건(meta)
            작가 = _작가(meta)
            if ii.get('mime') != 'image/jpeg' or not 조건 or not 작가 or not ii.get('thumburl'):
                continue
            c = {'제목': page['title'], '원본페이지': ii.get('descriptionurl', ''), '받을주소': ii['thumburl'].split('?')[0],
                 '너비': ii.get('width', 0), '높이': ii.get('height', 0), '작가': 작가, '조건': 조건,
                 '조건주소': _글만(meta.get('LicenseUrl', {}).get('value')),
                 '설명': _글만(meta.get('ImageDescription', {}).get('value'))[:120],
                 '분류': _글만(meta.get('Categories', {}).get('value'))[:300]}
            c['점수'] = 점수([key, en], c)
            if c['점수'] > 0 and min(c['너비'], c['높이']) >= 600:
                out.append(c)
    out.sort(key=lambda c: (-c['점수'], c['제목']))
    return out[:개수]


def _파일이름(key, n):
    safe = re.sub(r'[^0-9A-Za-z가-힣]+', '_', key).strip('_') or 'place'
    return f'{safe}_{n + 1}.jpg'


def _내려받아(key, item, n, 받기=None):
    받기 = 받기 or _받기
    c = item['후보'][n]
    data = 받기(c['받을주소'])
    폴더.mkdir(parents=True, exist_ok=True)
    file = _파일이름(key, n)
    (폴더 / file).write_bytes(data)
    item.update(선택=n, 파일=file)


def 찾아두기(place, 읽기=None, 받기=None, 오늘=None):
    """한 장소: 저장된 결과가 있으면 그대로, 없으면 찾아서 가장 알맞은 사진 1장을 받아 둔다."""
    key = 이름정리(place)
    오늘 = 오늘 or date.today().isoformat()
    with _잠금:
        data = 목록()
        item = data.get(key)
        if item and item.get('상태') in ('자동', '확정', '뺌'):
            return item
        if item and item.get('상태') == '없음' and (date.fromisoformat(오늘) - date.fromisoformat(item['찾은날'])).days < 다시찾기일:
            return item
        후보 = 후보찾기(key, 읽기)  # 조회오류는 그대로 올려 보낸다(기록하지 않음)
        item = {'상태': '없음', '찾은날': 오늘, '후보': 후보}
        for n in range(len(후보)):
            try:
                _내려받아(key, item, n, 받기)
                item['상태'] = '자동'
                break
            except Exception:
                continue
        if 후보 and item['상태'] == '없음':
            raise 조회오류('후보 사진을 받지 못했습니다.')
        data[key] = item
        _저장(data)
        return item


def 채우기(places, 읽기=None, 받기=None, 손댐=None):
    """홍보물에 나오는 장소 중 사진이 없는 곳을 찾아 둔다. 인터넷이 꺼져 있으면 아무것도 하지 않는다."""
    if 읽기 is None and not 인터넷허용():
        return []
    손댐 = 손댐 or (lambda p: False)
    done = []
    for place in dict.fromkeys(이름정리(p) for p in places if p):
        if not place or 손댐(place):
            continue
        try:
            찾아두기(place, 읽기, 받기)
            done.append(place)
        except Exception:
            continue
        if 읽기 is None:
            time.sleep(2)  # 위키미디어에 한꺼번에 몰아 묻지 않는다
    return done


# ---------- 직원 검토 ----------
def 바꾸기(place, 동작, 받기=None):
    """직원 검토 화면의 단추: '다음'(다른 후보) · '빼기' · '확정'(이대로 쓰기) · '되돌리기'(빼기 취소)."""
    key = 이름정리(place)
    with _잠금:
        data = 목록()
        item = data.get(key)
        if not item:
            raise ValueError('자동으로 찾은 사진이 없는 장소입니다.')
        if 동작 == '빼기':
            item['상태'] = '뺌'
        elif 동작 == '되돌리기':
            item['상태'] = '자동' if item.get('파일') else '없음'
        elif 동작 == '확정':
            if not item.get('파일'):
                raise ValueError('쓸 사진이 없습니다.')
            item['상태'] = '확정'
        elif 동작 == '다음':
            후보 = item.get('후보') or []
            if len(후보) < 2:
                raise ValueError('다른 후보가 없습니다.')
            start = item.get('선택', 0)
            for step in range(1, len(후보)):
                n = (start + step) % len(후보)
                try:
                    _내려받아(key, item, n, 받기)
                    item['상태'] = '자동'
                    break
                except Exception:
                    continue
            else:
                raise ValueError('다른 후보 사진을 받지 못했습니다.')
        else:
            raise ValueError('알 수 없는 동작입니다.')
        data[key] = item
        _저장(data)
        return 요약(key, item)


def 요약(key, item):
    c = (item.get('후보') or [{}])[item.get('선택', 0)] if item.get('후보') else {}
    return {'장소': key, '상태': item.get('상태'), '후보수': len(item.get('후보') or []), '선택': item.get('선택', 0) + 1,
            '출처': 출처글(c) if c else '', '원본페이지': c.get('원본페이지', ''), '제목': c.get('제목', ''),
            '그림': ('/plan/photo?' + urlencode({'name': key, 'v': item.get('파일', '')})) if item.get('파일') else ''}


def 그림파일(place):
    item = 목록().get(이름정리(place)) or {}
    path = 폴더 / item['파일'] if item.get('파일') else None
    return path.read_bytes() if path and path.exists() else None


# ---------- 전체 미리 채우기 ----------
def 자료장소():
    """데모 장소 자료 중 카드에 사진이 들어가는 곳(식당·해설 프로그램 제외)."""
    path = ROOT / 'research' / 'data' / '장소운영정보_중구동구_데모코스_2026.csv'
    with path.open(encoding='utf-8-sig') as f:
        rows = list(csv.DictReader(f))
    return [r['장소명'] for r in rows if r.get('장소명') and not re.search(r'식당|해설 프로그램', r.get('장소유형', ''))]


if __name__ == '__main__':
    import sys
    from app.단계4_홍보검토.디자인 import 손으로고른사진
    places = sys.argv[1:] or 자료장소()
    for p in places:
        if 손으로고른사진(p):
            print(f'{p}: 직접 고른 사진 있음 · 건너뜀')
            continue
        try:
            item = 찾아두기(p)
        except 조회오류 as e:
            print(f'{p}: 조회 실패(다음에 다시) · {e}')
            time.sleep(10)
            continue
        print(f"{p}: {item['상태']}", 출처글(item['후보'][item['선택']]) if item.get('파일') else '')
        time.sleep(2)
