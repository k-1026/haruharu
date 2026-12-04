"""홍보 결과의 결정 가능한 표기·후보·ID 검사. 외부 AI나 네트워크를 쓰지 않는다."""
import json
import re
from pathlib import Path
from app.단계3_코스검토.장소정보 import 장소목록

ROOT=Path(__file__).resolve().parents[2]


def _표(path):
    for line in path.read_text(encoding='utf-8').splitlines():
        if line.startswith('|'):
            yield [x.strip() for x in line.strip('|').split('|')]


def _문장(value):
    return json.dumps(value,ensure_ascii=False)


def _값(value):
    if isinstance(value,list):
        return [x for row in value for x in _값(row)]
    return re.findall(r'[A-Za-z][A-Za-z0-9_-]*|가정값|연결문장|미정',str(value))


_ID모양=r'[A-Za-z][A-Za-z0-9_-]*|가정값|연결문장|미정'


def _조각(value):
    """출처ID 칸을 쉼표·공백 등으로 나눈 조각. 조각 전체가 ID 모양이어야 한다(예: '연結문장'이 그냥 통과하지 않게)."""
    if isinstance(value,list):
        return [x for row in value for x in _조각(row)]
    return [x.strip('[]()"\'') for x in re.split(r'[\s,·/;]+',str(value)) if x.strip('[]()"\'')]


def _참조(fact):
    if isinstance(fact,list):
        for item in fact:yield from _참조(item)
    else:yield fact


# 11/30 홍보물 종류별 짧은 글(초안: inventory/반영사항/홍보물종류별_문구규칙_초안_1130.md, 이예진 1차 의견 반영).
# 칸 이름 → (자리 폭 px, 글자 크기 px, 최대 줄 수). 디자인.py가 같은 값으로 배치하고 공개 사본이 줄 수를 다시 본다.
홍보물칸={
    # 12/02 소개 = SNS 02 '이런 여행이에요' 장 아래 분위기 글(코스 장소·계절에 맞춰 AI가 씀, 약속 문구 없음)
    'SNS 카드뉴스':{'표지한줄':(364,16,1),'소개':(364,15,2),'마지막한줄':(364,26,2),'해시태그':(364,15,3)},
    '포스터':{'큰문장':(285,17,1),'작은문장':(285,13,2)},
    '스탬프 투어 북':{'표지한줄':(274,16,2)},
}
# 해시태그: 순위·최상급·최초·원조·도시 정체성(5_표현_필터 1장 B9)·인증·평가. 일본어 같은 뜻도 함께 막는다.
해시태그금지=re.compile(r'최초|원조|유일|수도|대표|인증|최고|최대|순위|선정|본고장|발상지|맛집|명소|\d+\s*[대위]|치킨\s*의?\s*도시|'
                     r'No\.?\s*1|首都|元祖|最初|発祥|一番|ランキング|認定|本場|名店',re.I)
# 짧은 글 전체: 식사·혜택 약속, QR·주소·가격(홍보물에 넣지 않음).
약속금지=re.compile(r'식[사비]\s*포함|시식권|할인|무료|보상|경품|QR|https?://|www\.|\d[\d,]*\s*원(?![가-힣])|食事付|割引|無料|特典|プレゼント',re.I)


def 칸줄수(kind,slot,value):
    """짧은 글이 그 홍보물 자리에서 몇 줄이 되는지. 디자인·공개 사본과 같은 줄바꿈 계산(12/02)."""
    from app.단계4_홍보검토.디자인 import _줄,태그줄
    width,size,_=홍보물칸[kind][slot]
    if slot=='해시태그':
        value=태그줄(value if isinstance(value,list) else str(value).split(' '),width,size)
    return len(_줄(value,width,size))


def 칸글자안내():
    """AI 요청에 넣을 '줄마다 몇 자' 안내. 숫자를 따로 적지 않고 홍보물칸(자리 폭·글자 크기·줄 수)에서 계산한다(12/02)."""
    out=[]
    for kind,slots in 홍보물칸.items():
        out.append(kind+' '+', '.join(f'{slot} {most}줄(줄마다 한국어 {int(w//size)}자 · 영문 {int(w//(size*.57))}자 안쪽)'
                                       for slot,(w,size,most) in slots.items() if slot!='해시태그'))
    return ' / '.join(out)


# ── 12/02 식당 상호 번역 ──
# 실제 AI(영어)가 '삼덕통닭 동성로점'을 'Samdeok Chicken Dongseong-ro Branch'로 뜻 번역했다(용어집 2장: 상호는 뜻을 옮기지 않음).
# 화면과 같은 규칙으로 만든 읽기(영어·중국어 = 로마자 읽기, 일본어 = 용어집 가타카나)를 AI에게 알리고, 번역에 그 읽기가 없으면 다시 쓰게 한다.
def _알려진식당():
    return {re.sub(r'\s*\(.*?\)','',r['장소명']) for r in 장소목록() if r.get('장소유형')=='식당'}


def 식당표기(name,language):
    """번역에 그 식당을 쓸 때의 표기와 꼭 들어갈 읽기 (표기, 읽기). 정한 표기가 없으면 ('', '')(일본어 용어집에 없는 식당 등)."""
    from app.단계4_홍보검토.낱말 import 언어코드,식당이름들
    from app.단계4_홍보검토.여행자식사 import 일본어상호
    code=언어코드(language)
    shown=일본어상호().get(name,'') if code=='ja' else 식당이름들(name).get(code,'')
    m=re.search(r'[（(]([^（()）]+)[）)]$',shown)
    return (shown,m[1]) if m else ('','')


def 코스식당(course):
    """확정 코스 식사 후보·지정 식당 안의 알려진 식당 상호. 후보 글의 주소('대구광역시 중구 …')·권역 이름은 뺀다."""
    known=sorted((k for k in _알려진식당() if k),key=len,reverse=True);out=[]
    for meal in course.get('식사목록',[]) if isinstance(course,dict) else []:
        for x in [*(meal.get('추천후보') or []),meal.get('식당')]:
            name=next((k for k in known if isinstance(x,str) and k in x),None)
            if name and name not in out:out.append(name)
    return out


def 상호표기안내(course,languages):
    """AI 요청에 넣을 식당 상호 표기. 식당마다 손으로 적지 않고 화면과 같은 규칙에서 꺼낸다."""
    rows=[]
    for name in 코스식당(course):
        shown=[f'{language} {식당표기(name,language)[0]}' for language in languages if 식당표기(name,language)[0]]
        if shown:rows.append(f'{name} → '+' · '.join(shown))
    return '; '.join(rows)


def _상호빼기(text,names):
    for name in sorted((n for n in names if n),key=len,reverse=True):
        text=text.replace(name,' ')
    return text


def _읽기있음(reading,text):
    key=lambda s:re.sub(r'[\s\-·・\'’.]','',str(s)).lower()
    return key(reading) in key(text)


def _홍보물문구검사(promo):
    rows=promo.get('홍보물문구')
    if rows is None:return []
    if not isinstance(rows,list):return ['홍보물문구: 목록이어야 함']
    problems=[];seen=set()
    for row in rows:
        if not isinstance(row,dict):
            problems.append('홍보물문구: 행이 객체가 아님');continue
        kind,slot=row.get('홍보물'),row.get('칸')
        if kind not in 홍보물칸 or slot not in 홍보물칸[kind]:
            problems.append(f'홍보물문구: 쓸 수 없는 칸 {kind}/{slot}');continue
        if (kind,slot) in seen:problems.append(f'홍보물문구: {kind}/{slot} 중복')
        seen.add((kind,slot))
        tr=row.get('번역') or {}
        if not isinstance(tr,dict):
            problems.append(f'홍보물문구: {kind}/{slot} 번역은 언어별 객체여야 함');tr={}
        for language,value in [('한국어',row.get('문구')),*tr.items()]:
            if slot=='해시태그':
                tags=value if isinstance(value,list) else []
                if not tags or not all(isinstance(t,str) and re.fullmatch(r'#\S+',t) for t in tags):
                    problems.append(f'홍보물문구: {language} 해시태그는 "#"로 시작하고 띄어쓰기 없는 목록이어야 함');continue
                if language=='한국어' and not 3<=len(tags)<=5:problems.append('홍보물문구: 해시태그는 3~5개')
                for t in tags:
                    if 해시태그금지.search(t):problems.append(f'홍보물문구: 쓸 수 없는 해시태그 {t}')
                value=' '.join(tags)
            elif not isinstance(value,str) or not value.strip():
                problems.append(f'홍보물문구: {kind}/{slot} {language} 글이 비어 있음');continue
            if 약속금지.search(value):problems.append(f'홍보물문구: {kind}/{slot} {language}에 식사·혜택·QR·주소·가격 표현')
            # 12/02 실제 AI: 소개 두 줄이 줄마다 자리보다 길어 4줄 → 공개 사본에서 빠지고 기본 문장이 나왔다. 다시 쓰게 알린다.
            w,size,most=홍보물칸[kind][slot];n=칸줄수(kind,slot,value)
            if n>most:problems.append(f'홍보물문구: {kind}/{slot} {language} 글이 자리보다 김({n}줄, 최대 {most}줄 · '
                                      f'줄마다 한국어 {int(w//size)}자 · 영문 {int(w//(size*.57))}자 안쪽, 줄바꿈도 한 줄)')
            if language!='한국어' and re.search(r'[가-힣]',value):problems.append(f'홍보물문구: {kind}/{slot} {language} 번역에 한글이 섞임')
    return problems


def 내용검사(promo,course,evidence=None):
    problems=_홍보물문구검사(promo)
    # 알려진 상호와 명시적 제외 대상을 대조한다. 미등록 상호의 자동 인식·번역 검수는 별도다.
    allowed=set()
    for meal in course.get('식사목록',[]):
        allowed.update(x for x in meal.get('추천후보',[]) if isinstance(x,str))
        if meal.get('식당'):allowed.add(meal['식당'])
    known=_알려진식당()
    excluded={r['대상명'] for r in course.get('운영검토기록',{}).get('운영확인',[]) if r.get('처리')=='제외'}
    for field in ['대응표','문구목록','번역목록','코스카드','홍보물문구']:
        text=_문장(promo.get(field))
        for name in sorted(known|excluded):
            if name and name in text and (name in excluded or not any(name in x for x in allowed)):
                problems.append(f'{field}: 3단계 추천후보·지정식당에 없는 상호 {name}')
    # 용어집 표마다 머리줄이 다르다(장소 표: 영어가 2번째 칸, 용어 표: 로마자 다음). 표마다 머리줄로 언어 칸을 찾는다.
    # 한 칸에 '표기 (쓰임) / 표기 (쓰임)'처럼 여러 표기가 있으면 그중 하나만 맞아도 통과한다.
    glossary=[];header=None
    for row in _표(ROOT/'지침/4_홍보검토/12_번역_용어집.md'):
        if all(set(x)<=set('-: ') for x in row):continue
        if '일본어' in row and ('영어' in row):header={name:i for i,name in enumerate(row)};continue
        if any(x in ('공식표기','상태') for x in row):header=None;continue
        if header and len(row)>=len(header):glossary.append((header,row))
    for row in promo.get('번역목록',[]):
        language={'영어권':'영어'}.get(row.get('언어'),row.get('언어'))
        source=next((r for r in promo.get('문구목록',[]) if (r.get('안','공통'),r.get('장면ID'))==(row.get('안','공통'),row.get('장면ID'))),{})
        original=_문장([source.get('제목',''),source.get('본문','')])
        translated=str(row.get('번역',''))
        # 12/02 말풍선 번역(외국어판 캐릭터 말풍선): 객체·글·한글 섞임만 본다.
        bub=row.get('말풍선')
        if bub is not None:
            if not isinstance(bub,dict) or not all(isinstance(v,str) for v in bub.values()):
                problems.append(f'번역목록: {row.get("장면ID")} {row.get("언어")} 말풍선은 {{"포롱이": 글, "여울이": 글}} 객체여야 함')
            # 12/03: 식당 상호는 규칙상 '국문 상호 (로마자)'로 쓰므로 그 상호 글자는 빼고 본다(예전엔 이 충돌로 두 날을 통째로 다시 써 2분 넘게 더 걸렸음)
            elif any(re.search(r'[가-힣]',_상호빼기(v,known|set(코스식당(course)))) for v in bub.values()):
                problems.append(f'번역목록: {row.get("장면ID")} {row.get("언어")} 말풍선 번역에 한글이 섞임')
        # 12/02: 식당 상호는 읽기 표기가 있어야 하고, 상호 안의 장소 낱말(동성로점의 '동성로')은 용어집 거리 이름으로 보지 않는다.
        for name in sorted((n for n in known|set(코스식당(course)) if n and n in original),key=len,reverse=True):
            if name not in original:continue
            original=original.replace(name,' ')
            shown,reading=식당표기(name,language)
            # 로마자 읽기는 어느 언어에서든 뜻 번역이 아니므로 받는다(11/26 일본어 실제 답 'Gugil Ttarogukbap').
            from app.단계4_홍보검토.낱말 import 로마자
            if reading and not any(_읽기있음(x,translated) for x in (reading,로마자(name),name)):
                problems.append(f'번역목록: {row.get("장면ID")} {row.get("언어")} 식당 상호 {name}의 뜻을 옮기지 말고 {shown}로 적기')
        for header,term in glossary:
            if language not in header:continue
            name=term[0].split('(')[0].strip()
            # 12/04 '치킨 (양념치킨)'처럼 메모에 '"치킨" 단독 항목은 없음'이라 적힌 줄은 괄호 속 이름(양념치킨)이
            # 쓰였을 때만 본다. 그냥 '치킨'에 'Seasoned Fried Chicken'(양념)을 요구하면 없는 메뉴를 만들게 된다.
            # '막창 (돼지막창구이)'는 막창=돼지막창으로 정한 줄이라 그대로 '막창'으로 본다.
            full=re.search(r'\(([가-힣]+)\)',term[0])
            if full and '단독 항목은 없음' in ' '.join(term):name=full.group(1)
            expected=term[header[language]].strip('` ')
            if not name or name not in original or expected in ['','—'] or expected.startswith('미확인'):continue
            choices=[re.sub(r'\s*\([^)]*\)\s*$','',x).strip('` ') for x in expected.split(' / ')]
            if not any(x and x in translated for x in choices):
                problems.append(f'번역 용어집 표기 불일치: {name} / {row.get("언어")} = {expected}'
                                f' ({row.get("장면ID")} 번역에 이 이름이 없음 → 이 장면의 "고치기"로 넣어 주세요)')
    story=(ROOT/'지침/4_홍보검토/11_스토리_검증.md').read_text(encoding='utf-8')
    story_ids=set(re.findall(r'^\|\s*([A-Z]+-[A-Z0-9-]+)\s*\|',story,re.M))
    references={'가정값','연결문장','미정'}|story_ids
    if evidence is not None:
        for row in evidence:
            references.update(_값(row.get('출처ID',row.get('출처',''))))
    valid_r={r.get('근거ID') for r in evidence or []}
    짧은글=[r for r in promo.get('홍보물문구') or [] if isinstance(r,dict)] if isinstance(promo.get('홍보물문구'),list) else []
    for row in promo.get('문구목록',[])+짧은글:
        for fact in _참조(row.get('사실근거')):
            if isinstance(fact,dict):
                rids=_값(fact.get('근거ID',[]));sids=_값(fact.get('출처ID',[]))
                for piece in _조각(fact.get('출처ID',[])):
                    # 한글만인 출처 설명('대구관광실태조사')은 예전처럼 둔다. 깨진 ID만 잡는다:
                    # 한자 섞임('연結문장'), 영문·한글 붙음('S1연결'), 허용 밖 기호('미정?!').
                    broken=(re.search(r'[^A-Za-z0-9_\-가-힣]',piece) or
                            (re.search(r'[가-힣]',piece) and re.search(r'[A-Za-z0-9]',piece)))
                    if broken and not re.fullmatch(_ID모양,piece):
                        problems.append(f'사실근거: 허용되지 않은 출처ID {piece}')
                for rid in rids:
                    if not re.fullmatch(r'R\d+',rid) or (evidence is not None and rid not in valid_r):
                        problems.append(f'사실근거: 잘못된 근거ID {rid}')
            else:sids=_값(fact) if fact else []
            for sid in sids:
                if sid not in references and not re.fullmatch(r'S\d+',sid) and not (not isinstance(fact,dict) and re.fullmatch(r'R\d+',sid) and (evidence is None or sid in valid_r)):
                    problems.append(f'사실근거: 허용되지 않은 출처ID {sid}')
    return list(dict.fromkeys(problems))
