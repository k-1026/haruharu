"""12/02 담당자가 홍보 문구를 직접 고친다.

AI 원본(4단계_구조화.json)은 그대로 두고, 고친 칸만 직접수정.json에 따로 저장해 읽을 때 겹쳐 쓴다.
고칠 수 있는 것은 글자뿐이다(장면 제목·본문·말풍선, 홍보물 짧은 글). 배치·사진·색·코스는 바꾸지 않는다.
한국어를 고쳐도 번역은 저절로 바뀌지 않는다(AI를 다시 돌리지 않음). 번역도 언어마다 직접 고친다.
"""
import copy
import re

파일 = '직접수정.json'
캐릭터 = ['포롱이', '여울이']
한도 = {'제목': 60, '본문': 400, '말풍선': 80, '짧은글': 120}


def 장면키(안, 장면ID):
    return f'{안 or "공통"}|{장면ID}'


def 나누기(raw):
    """번역 한 줄 글을 (제목, 본문)으로. 디자인._원문과 같은 세 모양을 읽는다. 못 나누면 ('', 전체)."""
    raw = str(raw or '')
    m = (re.match(r'^\s*[【\[][^】\]]+[】\]]\s*(.*?)\s*[【\[][^】\]]+[】\]]\s*(.*)$', raw, re.S)
         or re.match(r'^\s*(?:タイトル|見出し|제목|Title|标题|標題)\s*[：:]\s*(.*?)\s*/?\s*(?:本文|본문|Body|正文|內文|内文)\s*[：:]\s*(.*)$', raw, re.S | re.I)
         or re.match(r'^\s*([^\n]{1,80}?)\s*\n\s*(\S.*)$', raw, re.S))
    return (m.group(1), m.group(2)) if m else ('', raw.strip())


def 반영(홍보, 수정):
    """AI 원본에 고친 칸을 겹친 사본. 고친 행에는 '담당자수정': True 표시만 더한다(상태·검토자 칸은 그대로)."""
    if not 홍보 or not 수정 or not (수정.get('장면') or 수정.get('짧은글')):
        return 홍보
    h = copy.deepcopy(홍보)
    장면 = 수정.get('장면') or {}
    for row in h.get('문구목록') or []:
        v = (장면.get(장면키(row.get('안'), row.get('장면ID'))) or {}).get('한국어')
        if v:
            row.update({'제목': v['제목'], '본문': v['본문'], '말풍선': dict(v.get('말풍선') or {}), '담당자수정': True})
    for row in h.get('번역목록') or []:
        v = (장면.get(장면키(row.get('안'), row.get('장면ID'))) or {}).get(row.get('언어'))
        if v:
            row['번역'] = v['제목'] + '\n' + v['본문']
            if v.get('말풍선'):
                row['말풍선'] = dict(v['말풍선'])
            else:
                row.pop('말풍선', None)
            row['담당자수정'] = True
    짧은 = 수정.get('짧은글') or {}
    for row in h.get('홍보물문구') or []:
        v = 짧은.get(f"{row.get('홍보물')}|{row.get('칸')}")
        if not v:
            continue
        for language, text in v.items():
            if language == '한국어':
                row['문구'] = text
            else:
                row.setdefault('번역', {})[language] = text
        row['담당자수정'] = sorted(v)
    return h


def _글(value, 이름, 최대, 필수=True):
    text = re.sub(r'\s+', ' ', str(value or '')).strip() if 이름 != '본문' else str(value or '').strip()
    if 필수 and not text:
        raise ValueError(f'{이름}을(를) 적어 주세요.')
    if len(text) > 최대:
        raise ValueError(f'{이름}은(는) {최대}자 안쪽으로 적어 주세요. 지금 {len(text)}자예요.')
    return text


def 고치기(원본, 수정, 값):
    """요청 하나(장면 한 개의 한 언어, 또는 짧은 글 한 칸의 한 언어)를 수정 기록에 반영한 새 기록을 돌려준다."""
    수정 = copy.deepcopy(수정 or {})
    수정.setdefault('장면', {})
    수정.setdefault('짧은글', {})
    language = str(값.get('언어') or '한국어')
    되돌리기 = 값.get('되돌리기') is True
    if 값.get('종류') == '장면':
        key = 장면키(값.get('안'), 값.get('장면ID'))
        if not any(장면키(r.get('안'), r.get('장면ID')) == key for r in 원본.get('문구목록') or []):
            raise ValueError('고칠 장면을 찾을 수 없습니다.')
        if language != '한국어' and not any(장면키(r.get('안'), r.get('장면ID')) == key and r.get('언어') == language
                                           for r in 원본.get('번역목록') or []):
            raise ValueError('이 장면에는 그 언어 번역이 없습니다.')
        대상 = 수정['장면'].setdefault(key, {})
        if 되돌리기:
            대상.pop(language, None)
            if not 대상:
                수정['장면'].pop(key)
        else:
            bubble = 값.get('말풍선') or {}
            if not isinstance(bubble, dict):
                raise ValueError('말풍선 값을 확인하세요.')
            대상[language] = {'제목': _글(값.get('제목'), '제목', 한도['제목']),
                            '본문': _글(값.get('본문'), '본문', 한도['본문']),
                            '말풍선': {k: t for k in 캐릭터 if (t := _글(bubble.get(k), k + ' 말풍선', 한도['말풍선'], False))}}
        이름 = key
    elif 값.get('종류') == '짧은글':
        row = next((r for r in 원본.get('홍보물문구') or [] if r.get('홍보물') == 값.get('홍보물') and r.get('칸') == 값.get('칸')), None)
        if not row:
            raise ValueError('고칠 홍보물 글 칸을 찾을 수 없습니다.')
        if language != '한국어' and language not in (row.get('번역') or {}):
            raise ValueError('이 칸에는 그 언어 번역이 없습니다.')
        key = f"{row['홍보물']}|{row['칸']}"
        대상 = 수정['짧은글'].setdefault(key, {})
        if 되돌리기:
            대상.pop(language, None)
            if not 대상:
                수정['짧은글'].pop(key)
        elif row['칸'] == '해시태그':
            tags = [t if t.startswith('#') else '#' + t for t in str(값.get('글') or '').replace(',', ' ').split()]
            if not tags:
                raise ValueError('해시태그를 하나 이상 적어 주세요.')
            if len(' '.join(tags)) > 한도['짧은글']:
                raise ValueError(f"해시태그는 모두 합쳐 {한도['짧은글']}자 안쪽으로 적어 주세요.")
            대상[language] = tags
        else:
            대상[language] = _글(값.get('글'), '글', 한도['짧은글'])
        이름 = key
    else:
        raise ValueError('고칠 문구 종류를 확인하세요.')
    수정.setdefault('기록', []).append({'대상': 이름, '언어': language, '처리': '되돌리기' if 되돌리기 else '고침'})
    수정['기록'] = 수정['기록'][-100:]
    return 수정


def 추가검사(수정):
    """직접 고친 장면 글에만 더 보는 검사. AI 결과는 표현 필터를 거치지만 사람이 쓴 글은 거치지 않아서
    짧은 글과 같은 약속 금지(식사·혜택·QR·주소·가격)와 번역의 한글 섞임을 본다."""
    from app.단계4_홍보검토.홍보검사 import 약속금지
    out = []
    for key, langs in (수정 or {}).get('장면', {}).items():
        for language, v in langs.items():
            글 = ' '.join([v['제목'], v['본문'], *v.get('말풍선', {}).values()])
            장면 = key.split('|', 1)[-1]
            if 약속금지.search(글):
                out.append(f'직접 수정: {장면} {language}에 식사·혜택·QR·주소·가격 표현')
            if language != '한국어' and re.search(r'[가-힣]', 글):
                out.append(f'직접 수정: {장면} {language} 번역에 한글이 섞임')
    return out


def 요약(수정):
    """화면용: 어떤 장면·칸의 어떤 언어를 고쳤는지."""
    수정 = 수정 or {}
    return {'장면': {k: sorted(v) for k, v in (수정.get('장면') or {}).items()},
            '짧은글': {k: sorted(v) for k, v in (수정.get('짧은글') or {}).items()}}
