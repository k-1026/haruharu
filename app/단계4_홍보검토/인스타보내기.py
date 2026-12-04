"""SNS 카드뉴스를 인스타 저장소(insta-cardnews)의 올릴것/<폴더>/에 커밋 하나로 넣고, '지금 올려' 신호를 보낸다.

12/01 처음 만듦(다음 날 오전 10시 게시) → 12/02 요청 변경: 저장한 뒤 post.yml 실행 신호를 보내 3~5분 뒤 바로 게시.
- 폴더 하나 = 게시물 하나. 안에 sns_01.svg … (최대 10장, 이름 순서 = 캐러셀 순서)와 캡션.txt(UTF-8).
- 같은 이름의 폴더가 이미 있으면 보내지 않는다(받는 쪽이 폴더 이름으로 게시 여부를 기록함).
- 파일을 나눠 올리면 일부 장만 게시될 수 있어 blob→tree→commit→ref 순서로 한 번에 올린다.
- 신호는 커밋이 성공한 뒤에만 보낸다. 신호만 실패하면 파일은 이미 저장된 것이라 다음 오전 10시 게시로 안내한다.
- 캡션 틀은 디자인 담당(예진)이 고른 '인스타 본문 A + C 안'(이예진 브랜치 정리본/홍보물/SNS카드뉴스_원고코스/인스타_본문_초안_1130.md).
  사진 출처 블록은 빼지 않는다(CC BY-SA는 출처·라이선스 표기가 조건).
토큰은 .env의 INSTA_GITHUB_TOKEN에서만 읽고 화면·응답·기록에 내보내지 않는다.
"""
import base64
import json
import re
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

종류 = 'SNS 카드뉴스'
최대장수 = 10
캡션최대 = 2200
태그최대 = 30
올릴곳 = '올릴것'
기본저장소 = 'memorismo3o-glitch/insta-cardnews'
게시실행 = 'post.yml'
_금지 = re.compile(r'[/\\:*?"<>|\x00-\x1f]')

# 예진 인스타 본문 A + C 안. {계절} = 1단계 조건의 계절. 카드에 없는 사실은 넣지 않는다.
본문틀 = """{계절}대구에서, 낮부터 밤까지 🌙
저녁은 정해 주지 않아요. 하루를 내가 골라요.

낮엔 대구 구경,
저녁엔 치킨도 후보에 있어요. 다른 음식도 좋아요.
밤엔 별랜턴 켜고 산책하며 별 하나 모아요.

포롱이와 여울이가 하루 흐름을 미리 보여 줄게요.
넘겨 보고, 여행 계획할 때 꺼내 보게 저장해 두세요.

점심 · 저녁은 각자 골라 결제해요. 운영시간 · 휴무는 방문 전 확인해 주세요."""

# CC BY-SA 사진은 원본 주소까지 적어야 한다(예진 본문 초안의 사진 출처 블록).
원본주소 = {
    '향촌문화관_외관_위키.jpg': 'commons.wikimedia.org/wiki/File:Daegu_Literature_Museum_and_Hyangchon_Cultural_Center.JPG',
    '서문시장_입구_위키.jpg': 'commons.wikimedia.org/wiki/File:Seomun_Market_Gate.JPG',
}
CC라이선스 = 'creativecommons.org/licenses/by-sa/4.0'

# 12/04 외국어판 캡션: 위 한국어 본문틀을 뜻 그대로 옮긴 것(새 사실 없음). {계절} 자리에는 낱말표의 계절 번역이 들어간다.
본문틀_외국어 = {
    'ja': """{계절}大邱で、昼から夜まで 🌙
夕食は決めておきません。一日を自分で選びます。

昼は大邱をめぐって、
夜はチキンも候補にあります。ほかの料理でも大丈夫。
夜は星のランタンを灯して散歩しながら、星をひとつ集めましょう。

ポロンとヨウリが一日の流れを先に見せてくれます。
めくって見て、旅の計画を立てるときに見返せるよう保存してください。

昼食・夕食はそれぞれ選んでお支払いください。営業時間・休業日は訪問前にご確認ください。""",
    'en': """Daegu{계절}, from day to night 🌙
We don't pick your dinner for you. You choose your own day.

Explore Daegu by day,
and chicken is one of the dinner options. Other food is fine too.
At night, light a star lantern, take a walk and collect a star.

Porong and Yeouri will show you the flow of the day first.
Swipe through and save it to look back on when you plan your trip.

You choose and pay for lunch and dinner yourself. Please check opening hours and closing days before you visit.""",
    'zh-Hans': """{계절}在大邱，从白天到夜晚 🌙
晚餐不替你决定。一天由你自己选择。

白天逛逛大邱，
晚上炸鸡也在候选里。其他美食也可以。
夜晚点亮星星灯笼散步，收集一颗星星。

Porong和Yeouri会先带你看看一天的行程。
翻一翻，收藏起来，计划旅行时再拿出来看。

午餐和晚餐请自行选择并付款。营业时间和休息日请在出发前确认。""",
    'zh-Hant': """{계절}在大邱，從白天到夜晚 🌙
晚餐不替你決定。一天由你自己選擇。

白天逛逛大邱，
晚上炸雞也在候選裡。其他美食也可以。
夜晚點亮星星燈籠散步，收集一顆星星。

Porong和Yeouri會先帶你看看一天的行程。
翻一翻，收藏起來，計畫旅行時再拿出來看。

午餐和晚餐請自行選擇並付款。營業時間和公休日請在出發前確認。""",
}


class 인스타오류(ValueError):
    """담당자 화면에 그대로 보여 줄 수 있는 안내(토큰·응답 원문은 담지 않는다)."""


def _이언어(p, 언어):
    from app.단계4_홍보검토.낱말 import 언어코드
    return 언어코드(p.get('언어', '한국어')) == 언어코드(언어)


def 카드뉴스(pages, 언어='한국어'):
    """디자인.만들기() 결과에서 고른 언어(기본 한국어)의 SNS 카드뉴스만 순서대로 고른다.
    12/04: 예전엔 한국어만 골라, 일본어를 골라도 한국어판이 올라갔다."""
    out = [p for p in pages if p.get('종류') == 종류 and _이언어(p, 언어)]
    if not out:
        raise 인스타오류('이 홍보에는 SNS 카드뉴스가 없어요. 홍보물 종류에 SNS 카드뉴스를 넣어 다시 만들어 주세요.')
    return _열장(out)


def _열장(cards):
    """12/02: 1박2일은 카드가 10장을 넘는다(인스타 한도). ZIP은 그대로 두고 인스타에 보낼 때만 고른다.
    표지·소개·하루 흐름(앞 3장)·저녁 고르기·마지막 장은 꼭 넣고, 남는 자리에 장소 카드를 코스 전체에서 고르게 넣는다.
    파일 이름은 인스타 순서대로 sns_01… 로 다시 붙인다."""
    if len(cards) <= 최대장수:
        return cards
    꼭 = {0, 1, 2, len(cards) - 1} | {i for i, p in enumerate(cards) if '저녁은 골라요' in p.get('svg', '')}
    꼭 = set(sorted(꼭)[:최대장수])
    장소 = [i for i in range(len(cards)) if i not in 꼭]
    자리 = 최대장수 - len(꼭)
    if 자리 > 0 and 장소:
        k = min(자리, len(장소))
        꼭 |= {장소[round(j * (len(장소) - 1) / (k - 1))] if k > 1 else 장소[len(장소) // 2] for j in range(k)}
    out = [dict(cards[i]) for i in sorted(꼭)]
    for n, p in enumerate(out, 1):
        p['이름'] = f'sns_{n:02d}.svg'
    return out


def _글(b, 칸, 언어='한국어'):
    for row in b.get('홍보물문구') or []:
        if row.get('홍보물') == 종류 and row.get('칸') == 칸:
            글 = row.get('글') or {}
            return 글.get(언어) or 글.get('한국어')
    return None


def 해시태그(b, 언어='한국어'):
    """고른 언어의 해시태그. 그 언어 번역이 없으면 한국어 해시태그를 쓴다."""
    from app.단계5_산출물.공개자료 import 공개묶음
    tags = _글(공개묶음(b), '해시태그', 언어) or []
    if isinstance(tags, str):
        tags = tags.split()
    return [str(t).strip() for t in tags if str(t).strip()][:태그최대]


def 사진출처(cards):
    """카드에 실제로 들어간 사진의 출처 줄. 카드 아래 '사진: …' 글과 사진 원본 파일로 찾는다."""
    from app.단계4_홍보검토 import 디자인
    lines, cc = [], False
    for no, page in enumerate(cards, 1):
        texts = [''.join(t.itertext()).strip() for t in ET.fromstring(page['svg']).iter() if str(t.tag).endswith('text')]
        credits = [t for t in texts if t.startswith('사진:')]
        if not credits:
            continue
        where = '표지' if no == 1 else ''
        url = ''
        for key, file, _ in 디자인._V3사진:
            data = 디자인._원본사진(file)
            if data and data in page['svg']:
                where, url = {'김광석': '김광석길'}.get(key, key), 원본주소.get(file, '')
        url = url or next((t.split(':', 1)[1].strip() for t in texts if t.startswith('원본:')), '')
        for credit in credits:
            body = credit.split(':', 1)[1].strip()
            cc = cc or 'CC BY-SA' in body
            lines.append(f"{no:02d} {where or '카드'}: {body}")
            if url:
                lines.append(f' · {url}')
    if cc:
        lines += [f' · 라이선스 {CC라이선스}', ' · CC BY-SA 사진이 든 카드는 같은 CC BY-SA 4.0으로 공개해요']
    return ('사진 출처\n' + '\n'.join(lines)) if lines else ''


def 캡션(b, cards, 언어='한국어'):
    """예진 A + C 본문 + AI 해시태그. 2,200자를 넘으면 해시태그부터 줄인다.
    12/02 사용자 결정: 인스타 본문에는 사진 출처를 넣지 않는다(출처는 카드 그림 안 각 사진 아래에 이미 적혀 있음).
    cards는 예전 호출 모양을 지키려고 받기만 한다."""
    from app.단계4_홍보검토.낱말 import 언어코드, 낱말
    code = 언어코드(언어)
    season = str((b.get('조건') or {}).get('계절') or '').strip()
    if code == 'ko':
        틀 = 본문틀
    else:
        if code not in 본문틀_외국어:
            raise 인스타오류(f'{언어} 인스타 본문이 아직 없어요. 한국어·일본어·영어·중국어(간체·번체)만 보낼 수 있어요.')
        틀 = 본문틀_외국어[code]
        season = (낱말(season, 언어) or '') if season else ''
    # 계절 자리 말투: 한국어 '겨울 대구에서' · 일본어 '冬の大邱で' · 영어 'Daegu in winter' · 중국어 '冬天在大邱'
    자리 = {'ko': '{} ', 'ja': '{}の', 'en': ' in {}'}.get(code, '{}')
    parts = [틀.replace('{계절}', 자리.format(season) if season else '')]
    tags = 해시태그(b, 언어)
    while tags and len('\n\n'.join(parts + [' '.join(tags)])) > 캡션최대:
        tags.pop()
    if tags:
        parts.append(' '.join(tags))
    text = '\n\n'.join(parts)
    if len(text) > 캡션최대:
        raise 인스타오류('캡션이 2,200자를 넘어요. 본문을 줄인 뒤 다시 보내 주세요.')
    return text


def 폴더이름(날짜, 코스이름):
    """'날짜_코스이름'(예: 20261201_근대골목과-치킨-밤산책). 금지 문자(/ \\ : * ? " < > |)는 빼고 띄어쓰기는 -로."""
    name = _금지.sub('', str(코스이름 or '').strip())
    name = re.sub(r'\s+', '-', name).strip('-.') or '코스'
    return f'{날짜}_{name[:60].rstrip("-.")}'


def 설정():
    from app.공통.설정 import 설정_읽기
    values = 설정_읽기()
    return (values.get('INSTA_GITHUB_TOKEN') or '').strip(), (values.get('INSTA_GITHUB_REPO') or 기본저장소).strip()


def _기본요청(method, url, token, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={
        'Authorization': f'Bearer {token}', 'Accept': 'application/vnd.github+json',
        'X-GitHub-Api-Version': '2022-11-28', 'User-Agent': 'haruharu-app',
        **({'Content-Type': 'application/json'} if data else {})})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read() or b'null')
    except urllib.error.HTTPError as e:
        return e.code, None
    except (urllib.error.URLError, TimeoutError, OSError):
        return 0, None


class GitHub저장소:
    def __init__(self, token, repo, 요청=None, branch='main'):
        if not token:
            raise 인스타오류('인스타 연결 설정이 없어요. .env의 INSTA_GITHUB_TOKEN을 채운 뒤 다시 보내 주세요.')
        if not re.fullmatch(r'[\w.-]+/[\w.-]+', repo or ''):
            raise 인스타오류('인스타 저장소 이름(INSTA_GITHUB_REPO)을 "아이디/저장소" 모양으로 적어 주세요.')
        self.token, self.repo, self.branch = token, repo, branch
        self.요청 = 요청 or _기본요청

    @property
    def 진행링크(self):
        return f'https://github.com/{self.repo}/actions/workflows/{게시실행}'

    def _api(self, method, path, body=None, 허용=(200, 201)):
        status, data = self.요청(method, f'https://api.github.com/repos/{self.repo}/{path}', self.token, body)
        if status in 허용:
            return status, data
        안내 = {0: '인스타 저장소에 연결하지 못했어요. 인터넷 연결을 확인하고 다시 보내 주세요.',
               401: '인스타 저장소 토큰이 맞지 않거나 만료됐어요.', 403: '인스타 저장소에 쓸 권한이 없어요(토큰 권한 Contents: Read and write 확인).',
               404: '인스타 저장소나 main 브랜치를 찾지 못했어요(저장소 이름·토큰 대상 저장소 확인).',
               409: '인스타 저장소가 비어 있어요. main에 파일 하나를 먼저 커밋해 주세요.',
               422: '그 사이 인스타 저장소가 바뀌었어요. 잠시 뒤 다시 보내 주세요.'}.get(status)
        raise 인스타오류(안내 or f'인스타 저장소에 보내지 못했어요(GitHub 응답 {status}). 잠시 뒤 다시 보내 주세요.')

    def 있나(self, folder):
        path = urllib.parse.quote(f'{올릴곳}/{folder}')
        status, _ = self._api('GET', f'contents/{path}?ref={self.branch}', 허용=(200, 404))
        return status == 200

    def 올리기(self, folder, files, message):
        """files: {파일이름: bytes}. 커밋 하나로 올릴것/<folder>/에 넣는다."""
        if self.있나(folder):
            raise 인스타오류(f'이미 보냈어요. 인스타 저장소에 "{folder}" 폴더가 있어요.')
        _, ref = self._api('GET', f'git/ref/heads/{self.branch}')
        parent = ref['object']['sha']
        _, commit = self._api('GET', f'git/commits/{parent}')
        tree = []
        for name, content in files.items():
            _, blob = self._api('POST', 'git/blobs', {'content': base64.b64encode(content).decode(), 'encoding': 'base64'})
            tree.append({'path': f'{올릴곳}/{folder}/{name}', 'mode': '100644', 'type': 'blob', 'sha': blob['sha']})
        _, new_tree = self._api('POST', 'git/trees', {'base_tree': commit['tree']['sha'], 'tree': tree})
        _, new_commit = self._api('POST', 'git/commits', {'message': message, 'tree': new_tree['sha'], 'parents': [parent]})
        self._api('PATCH', f'git/refs/heads/{self.branch}', {'sha': new_commit['sha'], 'force': False})
        return new_commit['sha']

    def 지금올려(self, folder):
        """post.yml 실행 신호. 204면 성공. 실패해도 예외를 내지 않고 False(파일은 이미 저장됨)."""
        status, _ = self.요청('POST', f'https://api.github.com/repos/{self.repo}/actions/workflows/{게시실행}/dispatches',
                            self.token, {'ref': self.branch, 'inputs': {'folder': folder}})
        return status == 204


def 준비(b, pages, 날짜, 언어='한국어'):
    """보낼 폴더 이름·파일·캡션. 아무것도 보내지 않는다(확인 단계 미리보기용).
    12/04: 외국어판은 폴더 이름 끝에 언어를 붙인다(같은 폴더는 다시 안 보내므로, 한국어판을 올린 뒤에도 보낼 수 있게)."""
    from app.단계4_홍보검토.디자인 import _코스명
    cards = 카드뉴스(pages, 언어)
    text = 캡션(b, cards, 언어)
    files = {p['이름']: p['svg'].encode('utf-8') for p in cards}
    files['캡션.txt'] = text.encode('utf-8')
    전체 = len([p for p in pages if p.get('종류') == 종류 and _이언어(p, 언어)])
    폴더 = 폴더이름(날짜, _코스명(b))
    if 언어 != '한국어':
        폴더 = f'{폴더}_{_금지.sub("", 언어).replace(" ", "-")}'
    return {'폴더': 폴더, '장수': len(cards), '전체장수': 전체, '캡션': text, '파일': files, '언어': 언어}


def 보내기(저장소, out):
    """저장 → (성공했을 때만) 지금 올려 신호. 화면에 보여 줄 결과."""
    저장소.올리기(out['폴더'], out['파일'], f"올릴것: {out['폴더']} (카드뉴스 {out['장수']}장)")
    signal = 저장소.지금올려(out['폴더'])
    안내 = ('보냈어요. 3~5분 뒤 인스타에 올라가요.' if signal else
          '파일은 보냈어요. 바로 올리기는 실패해서 다음 오전 10시에 올라가요.')
    return {'폴더': out['폴더'], '장수': out['장수'], '캡션': out['캡션'], '저장소': 저장소.repo,
            '바로올리기': signal, '안내': 안내, '진행링크': 저장소.진행링크}
