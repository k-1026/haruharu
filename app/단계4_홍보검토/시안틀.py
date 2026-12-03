"""12/02 예진 홍보물 시안 틀(PR #41, 정리본/홍보물/시안_틀/틀) 연결.

틀은 course.json 하나를 읽어 그리는 HTML이다. 여기서는
1) 확정 코스·4단계 문구(공개 사본 b)를 course.json 모양으로 바꾸고(새 문장·사실을 만들지 않음),
2) 틀 HTML에 그 데이터·공통 스크립트·그림을 모두 넣은 한 파일짜리 문서를 만든다.
시안 바꾸기는 같은 데이터로 다른 틀을 여는 것이라 AI를 다시 돌리지 않는다.
틀은 한국어로 만들어졌다(README_팀원용.md). 외국어판은 같은 장면의 AI 번역과 아래 고정 글자 표로 채운다(AI 초안).
색·포즈·QR 규칙은 팀 확정 전 제안값이다.
"""
import base64
import json
import re
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
틀폴더 = ROOT / '정리본/홍보물/시안_틀/틀'
그림폴더 = ROOT / '정리본/홍보물/시안_틀/assets'
최대장소 = 6
# 장면 자리 한도(README_팀원용.md · common.js 검사와 같은 값)
제목줄, 감탄길이, 사실길이, 짧은길이 = 9, 13, 64, 8
기본감탄 = '우와, 가 보자!'  # 포롱이 감탄이 13자를 넘고 잘라 쓸 수 없을 때만 쓰는 고정 감탄(사실 아님)


@lru_cache(maxsize=1)
def 시안목록():
    """designs.json 그대로. {'SNS 카드뉴스': [{id, name, desc, thumb, template, min_stops, max_stops, ...}], ...}"""
    return json.loads((틀폴더 / 'designs.json').read_text(encoding='utf-8'))['types']


def 시안찾기(tid):
    for kind, items in 시안목록().items():
        for item in items:
            if item['id'] == tid:
                return kind, item
    raise ValueError('없는 시안입니다.')


def _줄나눔(text, n):
    """띄어쓰기 단위로 한 줄 n자 이하. 한 낱말이 n자를 넘으면 글자 단위로 끊는다."""
    out, cur = [], ''
    for w in str(text).split():
        while len(w) > n:
            if cur:
                out.append(cur); cur = ''
            out.append(w[:n]); w = w[n:]
        if cur and len(cur) + 1 + len(w) > n:
            out.append(cur); cur = w
        else:
            cur = (cur + ' ' + w).strip()
    if cur:
        out.append(cur)
    return out


def _제목(title, place, n=제목줄):
    """AI 장면 제목을 한 줄 n자·2줄 안에. 넘치면 앞의 'OO에서 '를 떼고(장소는 칩에 이미 나옴), 그래도 넘치면 장소 이름."""
    for t in (title, re.sub(r'^\S+에서\s+', '', str(title))):
        lines = _줄나눔(t, n)
        if t and len(lines) <= 2:
            return '\n'.join(lines)
    return '\n'.join(_줄나눔(place, n)[:2])


def _감탄(text, n=감탄길이):
    """포롱이 감탄을 n자 안에. 못 맞추면 빈 값(부르는 쪽이 그 언어의 고정 감탄을 넣는다)."""
    text = str(text or '').strip()
    first = re.split(r'(?<=[!?.！？])\s*', text)[0]
    for s in (text, first, re.split(r'[,、，]\s*', first, maxsplit=1)[-1]):
        if s and len(s) <= n:
            return s
    return ''


def _사실(text, n=사실길이):
    text = str(text or '').strip()
    if len(text) <= n:
        return text
    first = re.split(r'(?<=[.!?다요야어。！？])\s*', text)[0]
    return first if len(first) <= n else ''


def _사진(place):
    from app.단계4_홍보검토 import 디자인 as D
    photo, credit = D._v3장소사진(place)
    if not photo:
        name = D._장소명(place)
        if name.startswith('대구 '):
            photo, credit = D._v3장소사진(name[3:])
    return photo, credit


def _글(b, slot, 기본='', language='한국어'):
    from app.단계4_홍보검토.디자인 import _짧은글
    text = _짧은글(b, 'SNS 카드뉴스', slot, language, 기본)
    return text if isinstance(text, str) else 기본


# 틀 안 고정 글자 번역(12/02 AI 초안 · 원어민 검수 전). 화면낱말표(낱말.말)에 같은 글자가 있으면 그것을 먼저 쓴다.
_틀낱말 = {
    '사진 자리': {'ja': '写真スペース', 'en': 'Photo space', 'zh-Hans': '照片位置', 'zh-Hant': '照片位置'},
    '사진 자리\n(출처가 확인된 사진이 아직 없어요)': {'ja': '写真スペース\n(出典を確認した写真はまだありません)', 'en': 'Photo space\n(no photo with a confirmed source yet)', 'zh-Hans': '照片位置\n(暂无已确认出处的照片)', 'zh-Hant': '照片位置\n(暫無已確認出處的照片)'},
    '이것만 기억해요': {'ja': 'これだけ覚えてね', 'en': 'Just remember', 'zh-Hans': '记住这几点', 'zh-Hant': '記住這幾點'},
    '오늘의 순서': {'ja': '今日の順番', 'en': "Today's order", 'zh-Hans': '今天的顺序', 'zh-Hant': '今天的順序'},
    '여울이의 메모': {'ja': 'ヨウリのメモ', 'en': "Yeouri's note", 'zh-Hans': 'Yeouri的笔记', 'zh-Hant': 'Yeouri的筆記'},
    '편한 신발로 천천히 걸어요': {'ja': '歩きやすい靴でゆっくり歩こう', 'en': 'Wear comfy shoes and walk slowly', 'zh-Hans': '穿舒适的鞋慢慢走', 'zh-Hant': '穿舒適的鞋慢慢走'},
    '운영 시간과 휴무일은 방문 전에 확인해요': {'ja': '営業時間と休みは行く前に確認してね', 'en': 'Check hours and closing days before you go', 'zh-Hans': '出发前确认营业时间和休息日', 'zh-Hant': '出發前確認營業時間和休息日'},
    '식사는 각자 골라서 개별 결제해요': {'ja': '食事は各自で選んでお支払いください', 'en': 'Choose your own meals and pay separately', 'zh-Hans': '用餐各自选择、各自付款', 'zh-Hant': '用餐各自選擇、各自付款'},
    '저장해 두고, 걷는 날 다시 펼쳐 보세요': {'ja': '保存して、歩く日にまた開いてね', 'en': 'Save it and open it again on your walking day', 'zh-Hans': '先保存，出游那天再打开看看', 'zh-Hant': '先保存，出遊那天再打開看看'},
    '너는 어디가\n더 궁금해?': {'ja': 'どこが\n気になる?', 'en': 'Where are\nyou curious?', 'zh-Hans': '你更想\n去哪里?', 'zh-Hant': '你更想\n去哪裡?'},
    '천천히\n골라 봐.': {'ja': 'ゆっくり\n選んでね。', 'en': 'Take your\ntime.', 'zh-Hans': '慢慢\n挑吧。', 'zh-Hant': '慢慢\n挑吧。'},
    '낮에서 밤까지,\n같이 걷자': {'ja': '昼から夜まで、\nいっしょに歩こう', 'en': "From day to night,\nlet's walk", 'zh-Hans': '从白天到夜晚，\n一起走吧', 'zh-Hant': '從白天到夜晚，\n一起走吧'},
    '우와, 가 보자!': {'ja': 'わあ、行こう!', 'en': "Wow, let's go!", 'zh-Hans': '哇，走吧!', 'zh-Hant': '哇，走吧!'},
    '{기간} 코스': {'ja': '{기간}コース', 'en': '{기간} course', 'zh-Hans': '{기간}路线', 'zh-Hant': '{기간}路線'},
    '하루 코스': {'ja': '日帰りコース', 'en': 'Day course', 'zh-Hans': '一日路线', 'zh-Hant': '一日路線'},
    '대구 {기간} 스탬프 투어 북': {'ja': '大邱{기간} スタンプツアーブック', 'en': 'Daegu {기간} Stamp Tour Book', 'zh-Hans': '大邱{기간} 印章旅行手册', 'zh-Hant': '大邱{기간} 印章旅行手冊'},
    '대구 하루 스탬프 투어 북': {'ja': '大邱日帰り スタンプツアーブック', 'en': 'Daegu Day Stamp Tour Book', 'zh-Hans': '大邱一日 印章旅行手册', 'zh-Hant': '大邱一日 印章旅行手冊'},
    '장소는 예시예요': {'ja': '場所は例です', 'en': 'Places are examples', 'zh-Hans': '地点仅为示例', 'zh-Hant': '地點僅為示例'},
    '대구의 낮과 밤을 만나요': {'ja': '大邱の昼と夜に出会おう', 'en': "Meet Daegu's day and night", 'zh-Hans': '遇见大邱的白天与夜晚', 'zh-Hant': '遇見大邱的白天與夜晚'},
    '{장소}에 들러요.': {'ja': '{장소}に立ち寄ります。', 'en': 'We stop by {장소}.', 'zh-Hans': '我们会去{장소}看看。', 'zh-Hant': '我們會去{장소}看看。'},
    '저녁은 후보 중에서 고르거나 다른 곳도 좋아.': {'ja': '夕食は候補から選んでも、ほかのお店でもいいよ。', 'en': 'Pick dinner from the list, or eat anywhere you like.', 'zh-Hans': '晚餐可以从候选中选，也可以去别处。', 'zh-Hant': '晚餐可以從候選中選，也可以去別處。'},
    # 틀 코드 안 글자(스탬프 북·별랜턴 설명 등)
    '도장 장소 후보': {'ja': 'スタンプ場所の候補', 'en': 'Stamp spot candidates', 'zh-Hans': '盖章地点候选', 'zh-Hant': '蓋章地點候選'},
    '장소는 예시예요 · 내 기록용 표시예요': {'ja': '場所は例です · 自分の記録用です', 'en': 'Places are examples · for your own record', 'zh-Hans': '地点仅为示例 · 仅供自己记录', 'zh-Hant': '地點僅為示例 · 僅供自己記錄'},
    '도장 자리는 다녀온 뒤 내가 표시해요': {'ja': 'スタンプ欄は行った後に自分で記入します', 'en': 'Mark the stamp spot yourself after visiting', 'zh-Hans': '去过之后自己在盖章处做标记', 'zh-Hant': '去過之後自己在蓋章處做標記'},
    '밤 장소만 야간 스탬프 후보 칸이 있어요': {'ja': '夜の場所だけ夜間スタンプ候補欄があります', 'en': 'Only night spots have a night stamp box', 'zh-Hans': '只有夜间地点有夜间印章候选栏', 'zh-Hant': '只有夜間地點有夜間印章候選欄'},
    '내 기록용 표시예요 · 인증·보상이 아니에요': {'ja': '自分の記録用です · 認証・特典ではありません', 'en': 'For your own record · not proof or a reward', 'zh-Hans': '仅供自己记录 · 不是认证或奖励', 'zh-Hant': '僅供自己記錄 · 不是認證或獎勵'},
    '오늘의 길 · 방문 순서는 자유예요 · 그림이에요, 실제 지도가 아니에요': {'ja': '今日の道 · 回る順番は自由です · イラストで、実際の地図ではありません', 'en': "Today's path · visit in any order · a drawing, not a real map", 'zh-Hans': '今天的路线 · 参观顺序自由 · 示意图，非实际地图', 'zh-Hant': '今天的路線 · 參觀順序自由 · 示意圖，非實際地圖'},
    '야간 스탬프<br>후보': {'ja': '夜間スタンプ<br>候補', 'en': 'Night stamp<br>candidate', 'zh-Hans': '夜间印章<br>候选', 'zh-Hant': '夜間印章<br>候選'},
    '도장<br>자리': {'ja': 'スタンプ<br>欄', 'en': 'Stamp<br>here', 'zh-Hans': '盖章<br>处', 'zh-Hant': '蓋章<br>處'},
    '내가 고른 점심': {'ja': '選んだランチ', 'en': 'My lunch pick', 'zh-Hans': '我选的午餐', 'zh-Hant': '我選的午餐'},
    '내가 고른 저녁': {'ja': '選んだ夕食', 'en': 'My dinner pick', 'zh-Hans': '我选的晚餐', 'zh-Hant': '我選的晚餐'},
    '내가 고른 밤': {'ja': '選んだ夜', 'en': 'My night pick', 'zh-Hans': '我选的夜晚', 'zh-Hant': '我選的夜晚'},
    '메모': {'ja': 'メモ', 'en': 'Notes', 'zh-Hans': '备忘', 'zh-Hant': '備忘'},
    '이름': {'ja': '名前', 'en': 'Name', 'zh-Hans': '名称', 'zh-Hant': '名稱'},
    '날짜': {'ja': '日付', 'en': 'Date', 'zh-Hans': '日期', 'zh-Hant': '日期'},
    '스탬프 투어 북': {'ja': 'スタンプツアーブック', 'en': 'Stamp Tour Book', 'zh-Hans': '印章旅行手册', 'zh-Hant': '印章旅行手冊'},
    '퍼블릭 도메인': {'ja': 'パブリックドメイン', 'en': 'Public domain', 'zh-Hans': '公有领域', 'zh-Hant': '公有領域'},
    '별랜턴을 든 ': {'ja': '星ランタンを持った', 'en': 'with a star lantern: ', 'zh-Hans': '提着星星灯的', 'zh-Hant': '提著星星燈的'},
}


def 틀말(ko, language, **값):
    """틀 고정 글자를 고른 언어로. 화면낱말표 → 이 파일의 표 → 한국어 순서."""
    from app.단계4_홍보검토.낱말 import 말, 언어코드
    code = 언어코드(language)
    글 = ko
    if code != 'ko':
        글 = 말(ko, language)
        if 글 == ko.split('#', 1)[0]:
            글 = (_틀낱말.get(ko) or {}).get(code, ko)
    return 글.format(**값) if 값 else 글


def _한도(language):
    """(제목 한 줄, 감탄, 사실) 글자 한도. 한국어·일본어·중국어는 틀 한도 그대로, 영어는 글자 폭이 좁아 넓힌다."""
    from app.단계4_홍보검토.낱말 import 언어코드
    code = 언어코드(language)
    if code == 'en':
        return 16, 24, 110
    # 일본어·중국어 글자는 틀 제목 글꼴에서 한글보다 조금 넓어 9자면 끝이 잘린다(12/02 화면 확인).
    return (제목줄 - 1 if code in ('ja', 'zh-Hans', 'zh-Hant') else 제목줄), 감탄길이, 사실길이


def _장소고르기(scenes, rows):
    """점심 자유시간·숙박은 뺀다(기존 SNS 카드뉴스와 같음). 저녁은 날마다 '저녁 고르기' 한 장.
    6곳을 넘으면 밤·첫 저녁을 남기고 앞 순서의 낮 장소로 채운다. 순서는 코스 순서 그대로."""
    from app.단계4_홍보검토.디자인 import _장소명
    items = []
    for i, s in enumerate(scenes):
        slot = s.get('시간칸') or ''
        place = str(s.get('장소', ''))
        if slot in ['점심', '숙박'] or place.startswith('점심 자유시간'):
            continue
        time = slot if slot in ['낮', '저녁', '밤'] else '낮'
        name = '저녁 고르기' if time == '저녁' else re.sub(r'^대구 ', '', _장소명(place))
        day = ((rows[i] if i < len(rows) else None) or {}).get('일차') or 1
        if time == '저녁' and any(x['time'] == '저녁' and x['day'] == day for x in items):
            continue
        items.append({'i': i, 'time': time, 'name': name, 'day': day, 'scene': s})
    if len(items) <= 최대장소:
        return items, []
    keep = [x for x in items if x['time'] == '밤'][:2]
    keep += [x for x in items if x['time'] == '저녁'][:1]
    for x in items:
        if len(keep) >= 최대장소:
            break
        if x not in keep:
            keep.append(x)
    keep.sort(key=lambda x: x['i'])
    return keep, [x['name'] for x in items if x not in keep]


def 코스자료(b, language='한국어'):
    """공개 사본 b → course.json 모양 dict와 담당자용 안내 목록(안내는 한국어).
    외국어판은 같은 장면의 AI 번역(제목·본문·말풍선)과 공개 문구 번역만 쓴다. 번역이 없으면 정해진 안내 문장."""
    from app.단계4_홍보검토 import 디자인 as D
    from app.단계4_홍보검토.낱말 import 언어코드, 사진출처, 장소이름, 코스이름 as 낱말코스이름, 기간 as 낱말기간
    ko = 언어코드(language) == 'ko'
    줄, 감, 사 = _한도(language)
    notes = []
    picked, dropped = _장소고르기(b.get('장면') or [], b.get('시간표') or [])
    if dropped:
        notes.append(f'틀에는 장소가 {최대장소}곳까지 들어가서 {", ".join(dropped)}은(는) 빠졌어요.')
    stops = []
    for x in picked:
        s = x['scene']
        c = s.get('문구') or {}
        if ko:
            head, body, bubble, place = c.get('제목') or x['name'], c.get('본문', ''), c.get('말풍선') or {}, x['name']
        else:
            # 용어집 이름만 쓴다(없으면 한글 상호 그대로). '동성로거리'처럼 '거리'가 붙은 이름은 '동성로'로도 찾아본다.
            place = 틀말('저녁 고르기', language) if x['time'] == '저녁' else next(
                (n for n in (장소이름(k, language, k) for k in (x['name'], re.sub(r'\s*거리$', '', x['name'])))
                 if not re.search('[가-힣]', n)), x['name'])
            head, body = D._원문(s, language)
            bubble = D._말풍선(s, language)
            # 번역에 제목·본문 표시가 없으면 _원문은 제목 자리에 장소 이름을 준다. 일본어·중국어는 원래 띄어 쓰지 않아
            # 첫 줄바꿈·띄어쓰기가 제목과 본문 사이다(AI 번역 '제목\n본문'이 공개 사본에서 한 칸으로 합쳐짐).
            raw = str(body or '').strip()
            if head == 장소이름(D._장소명(s['장소']), language):
                if 언어코드(language) in ('ja', 'zh-Hans', 'zh-Hant') and re.search(r'\s', raw) and not re.search(r'[。！？!?]', re.split(r'\s', raw, maxsplit=1)[0]):
                    head, body = re.split(r'\s+', raw, maxsplit=1)
                else:
                    head = place  # 영어처럼 띄어 쓰는 말은 제목·본문 경계를 알 수 없어 장소 이름을 제목으로
        fact = _사실(bubble.get('여울이'), 사)
        if not fact and not ko:
            fact = _사실(re.split(r'(?<=[。.!?！？])\s*', str(body or '').strip())[0], 사)
        if not fact:
            fact = 틀말('{장소}에 들러요.', language, 장소=place) if x['time'] != '저녁' else 틀말('저녁은 후보 중에서 고르거나 다른 곳도 좋아.', language)
            if ko:
                notes.append(f'{place}: 여울이 사실 문장이 없거나 64자를 넘어 기본 안내로 넣었어요.')
        stop = {'time': x['time'], 'place': place, 'short': place[:짧은길이 if not 언어코드(language) == 'en' else 16],
                'title': _제목(head or place, place, 줄), 'fact': fact,
                'react': _감탄(bubble.get('포롱이'), 감) or 틀말(기본감탄, language)}
        photo, credit = (None, '') if x['time'] == '저녁' else _사진(str(s.get('장소', '')))
        if photo:
            stop.update(photo=photo, photo_alt=place, credit=place + ' · ' + 사진출처(credit, language).replace('퍼블릭 도메인', 틀말('퍼블릭 도메인', language)))
        else:
            stop.update(photo=None, photo_note=틀말('사진 자리\n(출처가 확인된 사진이 아직 없어요)', language))
            if x['time'] != '저녁' and ko:
                notes.append(f'{place}: 출처가 확인된 사진이 없어 "사진 자리"로 나와요.')
        stops.append(stop)
    title = D._코스명(b) if ko else 낱말코스이름(D._코스명(b), language)
    cover = _글(b, '표지한줄', 틀말('대구의 낮과 밤을 만나요', language), language)
    last = _글(b, '마지막한줄', '', language)
    closing = '\n'.join(_줄나눔(last, 줄)) if last and len(_줄나눔(last, 줄)) <= 2 else 틀말('낮에서 밤까지,\n같이 걷자', language)
    first = next((s for s in stops if s.get('photo')), None)
    기간 = str((b.get('조건') or {}).get('체류기간', '')).strip()
    기간글 = 기간.replace(' ', '') if ko else 낱말기간(기간, language)
    stamp_title = 틀말('대구 {기간} 스탬프 투어 북', language, 기간=기간글) if 기간 and len(기간.replace(' ', '')) <= 4 else 틀말('대구 하루 스탬프 투어 북', language)
    course = {
        'theme': 'p2',
        'cover': {'title': '\n'.join(_줄나눔(title, 7 if 줄 == 제목줄 else 14)), 'subtitle': cover,
                  **({'photo': first['photo'], 'photo_alt': first['place'], 'credit': first['credit']} if first else {})},
        'stops': stops,
        'closing': {'title': closing, 'save': 틀말('저장해 두고, 걷는 날 다시 펼쳐 보세요', language),
                    'porong': 틀말('너는 어디가\n더 궁금해?', language), 'yeouri': 틀말('천천히\n골라 봐.', language),
                    'credit': ' / '.join(dict.fromkeys(s['credit'] for s in stops if s.get('credit')))},
        'leaflet': {'tag': 틀말('{기간} 코스', language, 기간=기간글) if 기간 else 틀말('하루 코스', language),
                    'tips': [틀말(t, language) for t in ['편한 신발로 천천히 걸어요', '운영 시간과 휴무일은 방문 전에 확인해요', '식사는 각자 골라서 개별 결제해요']],
                    'qr': None},
        'poster': {'headline': '\n'.join(_줄나눔(title, 줄)[:2]), 'sub': cover, 'qr': None},
        'stamp': {'title': stamp_title, 'cover_line': cover[:20 if 줄 == 제목줄 else 40], 'example_note': 틀말('장소는 예시예요', language)},
    }
    return course, notes


@lru_cache(maxsize=16)
def _그림자료(name):
    path = 그림폴더 / name
    kind = {'.webp': 'image/webp', '.png': 'image/png', '.jpg': 'image/jpeg'}.get(path.suffix, 'application/octet-stream')
    return f'data:{kind};base64,' + base64.b64encode(path.read_bytes()).decode()


# 틀 코드 안의 한국어 고정 글자. 긴 것부터 바꾼다(짧은 글자가 긴 글자 안을 먼저 바꾸지 않게).
_코드글자 = ['오늘의 길 · 방문 순서는 자유예요 · 그림이에요, 실제 지도가 아니에요', '내 기록용 표시예요 · 인증·보상이 아니에요',
          '도장 자리는 다녀온 뒤 내가 표시해요', '밤 장소만 야간 스탬프 후보 칸이 있어요', '장소는 예시예요 · 내 기록용 표시예요',
          '야간 스탬프<br>후보', '도장 장소 후보', '도장<br>자리', '이것만 기억해요', '오늘의 순서', '여울이의 메모', '별랜턴을 든 ',
          '내가 고른 점심', '내가 고른 저녁', '내가 고른 밤', '스탬프 투어 북', '사진 자리']


def _코드번역(code, language):
    from app.단계4_홍보검토.낱말 import 언어코드
    if 언어코드(language) == 'ko':
        return code
    for ko in _코드글자:
        code = code.replace(ko, 틀말(ko, language))
    for ko in ['메모', '이름', '날짜']:
        code = code.replace(f"'{ko}'", "'" + 틀말(ko, language) + "'").replace(f'>{ko}<', '>' + 틀말(ko, language) + '<')
    for ko in ['여울이', '포롱이']:
        code = code.replace(f"'{ko}'", "'" + 틀말(ko, language) + "'").replace(f'>{ko}<', '>' + 틀말(ko, language) + '<')
    return code


def 문서(b, tid, language='한국어'):
    """고른 틀 하나를 데이터·스크립트·그림까지 넣은 한 파일짜리 HTML로. 인터넷이 없으면 글꼴만 기본 글꼴.
    외국어판: 틀의 한국어 고정 글자를 바꾸고, 시간 이름(낮·저녁·밤)은 보이는 글자만 바꾼다(틀 안 판정은 한국어 그대로)."""
    from app.단계4_홍보검토.낱말 import 언어코드
    kind, item = 시안찾기(tid)
    code = 언어코드(language)
    course, _ = 코스자료(b, language)
    page = _코드번역((틀폴더 / item['template']).read_text(encoding='utf-8'), language)
    names = {'porong-day.webp', 'porong-night.webp', 'yeouri-day.webp', 'yeouri-night.webp'}
    assets = {n: _그림자료(n) for n in names}
    # 같은 사진(표지·장소)이 두 번 들어가지 않게 한 번만 싣고 이름으로 부른다.
    seen = {}
    for part in [course['cover'], *course['stops']]:
        if str(part.get('photo') or '').startswith('data:'):
            key = seen.setdefault(part['photo'], f'photo-{len(seen)}')
            assets[key] = part['photo']
            part['photo'] = key
    data = json.dumps(course, ensure_ascii=False).replace('</', '<\\/')
    page = page.replace('<script src="course.js"></script>', '<script>window.COURSE=' + data + ';</script>', 1)
    times = {t: 틀말(t, language) for t in ['낮', '점심', '저녁', '밤']} if code != 'ko' else {}
    for js in re.findall(r'<script src="([\w-]+\.js)"></script>', page):
        js_code = _코드번역((틀폴더 / js).read_text(encoding='utf-8'), language)
        if js == 'common.js':
            # 그림은 파일 대신 문서 안 자료로. 외국어판은 시간 이름만 보이는 글자로 바꾸고 글자 수 검사(한국어 기준)는 뺀다.
            js_code += '\n;T.asset=function(f){return window.__ASSETS[f]||f;};'
            if times:
                js_code += ('\n;(function(){var M=' + json.dumps(times, ensure_ascii=False) + ',e=T.esc;'
                            # '저녁 · 밤'처럼 시간 이름만 묶인 글자도 바꾼다(리플릿 칸 제목).
                            'T.esc=function(s){var p=String(s==null?"":s).split(" · ");'
                            'return e(p.every(function(w){return Object.prototype.hasOwnProperty.call(M,w);})?p.map(function(w){return M[w];}).join(" · "):s);};'
                            'var v=T.validate;T.validate=function(m){return v(m).filter(function(x){return !/자 이하|9자/.test(x);});};})();')
        obj = {'leaflet-common.js': 'L', 'poster-common.js': 'P', 'stamp-common.js': 'K'}.get(js)
        if times and obj:
            # 리플릿·포스터·스탬프 북의 글자 수 검사도 한국어 기준이라 외국어판에서는 뺀다(폭은 틀이 맞춘다).
            js_code += ('\n;(function(){var o=window.' + obj + ',v=o.validate;o.validate=function(){'
                        'return v.apply(o,arguments).filter(function(x){return !/자 이하|자 이내/.test(x);});};})();')
        page = page.replace(f'<script src="{js}"></script>', '<script>' + js_code.replace('</script', '<\\/script') + '</script>', 1)
    for css in re.findall(r'<link rel="stylesheet" href="([\w-]+\.css)">', page):
        page = page.replace(f'<link rel="stylesheet" href="{css}">', '<style>' + (틀폴더 / css).read_text(encoding='utf-8') + '</style>', 1)
    if code != 'ko':
        page = page.replace('<html lang="ko">', f'<html lang="{code}">', 1)
    head = '<script>window.__ASSETS=' + json.dumps(assets) + ';</script>'
    return page.replace('<script>window.COURSE=', head + '<script>window.COURSE=', 1)


def 썸네일(tid):
    _, item = 시안찾기(tid)
    return (틀폴더 / item['thumb']).read_bytes()


테마톤 = ('탑승권', '에디토리얼', '여행계정')   # 12/03 사용자 확정 테마: SNS·포스터·리플릿 한 벌


def 목록(b, 홍보물, 홍보id):
    """담당자 화면용: 이번에 만든 홍보물 종류마다 고를 수 있는 시안과 안내. 언어는 화면이 주소 뒤에 &lang=으로 붙인다."""
    from urllib.parse import urlencode
    course, notes = 코스자료(b)
    n = len(course['stops'])
    out = []
    톤 = (b.get('확인') or {}).get('톤앤매너') or 'A+B'
    테마 = 톤 in 테마톤
    for kind in 홍보물:
        if 테마 and kind in ('포스터', '리플릿'):
            # 12/03 사용자: 테마(탑승권 등)를 골랐으면 포스터·리플릿도 SNS와 같은 테마로(테마_인쇄.py). 예전 시안 고르기 카드는 내지 않는다.
            from app.단계4_홍보검토.디자인 import SNS톤틀
            이름, _ = SNS톤틀[톤]
            out.append({'종류': kind, '안내': [], '시안': [], '톤틀': {
                '톤': 톤, '이름': 이름, '설명': f'SNS 카드뉴스와 같은 {이름} 디자인의 {kind}',
                '주소': '/plan/design?' + urlencode({'id': 홍보id, 'kind': kind})}})
            continue
        if kind == 'SNS 카드뉴스':
            # 12/02 예진 요청: SNS 카드뉴스는 톤마다 틀 하나(디자인.py). 고를 카드 없이 고른 톤의 틀만 보여 준다.
            from app.단계4_홍보검토.디자인 import SNS톤틀
            이름, 설명 = SNS톤틀.get(톤, SNS톤틀['A+B'])
            out.append({'종류': kind, '안내': [], '시안': [], '톤틀': {
                '톤': 톤, '이름': 이름, '설명': 설명,
                '주소': '/plan/design?' + urlencode({'id': 홍보id, 'kind': kind})}})
            continue
        items = 시안목록().get(kind)
        if not items:
            continue
        out.append({'종류': kind, '안내': notes, '시안': [
            {'id': x['id'], '이름': x['name'], '설명': x.get('desc', ''), '크기': x.get('size', ''),
             '썸네일': '/plan/design/thumb?' + urlencode({'t': x['id']}),
             '주소': '/plan/design/tpl?' + urlencode({'id': 홍보id, 't': x['id']}),
             '쪽': n + 2 if kind == 'SNS 카드뉴스' else 1,
             '가능': x.get('min_stops', 1) <= n <= x.get('max_stops', 최대장소),
             '이유': '' if x.get('min_stops', 1) <= n else f"장소가 {x.get('min_stops')}곳 이상이어야 해요"}
            for x in items]})
    return out
