"""SNS 카드뉴스 → 인스타 저장소 보내기 시험(12/01, 12/02 저장 뒤 '지금 올려' 신호 추가).
실제 GitHub·AI를 부르지 않는다(가짜 저장소 응답)."""
import base64
import json
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock
from urllib.parse import unquote

from app.공통 import 기획기록 as 기록모듈
from app.공통.기획실행 import 기획실행
from app.서버.관리자실행 import 코스시험
from app.서버.관리자조회 import 결과저장소
from app.단계4_홍보검토 import 인스타보내기 as 인스타
from app.단계4_홍보검토.홍보실행 import 홍보실행
from app.시험.test_홍보실행 import 시험id, 코스, 입력2, 가짜홍보
from app.시험.test_홍보물문구 import 묶음, 짧은글


class 가짜GitHub:
    """GitHub API 흉내. 호출 순서와 올린 파일을 기록한다."""
    def __init__(self, 있는폴더=(), 신호응답=204, 갱신응답=200):
        self.있는폴더 = set(있는폴더)
        self.신호응답 = 신호응답
        self.갱신응답 = 갱신응답
        self.호출 = []
        self.올린것 = {}
        self.신호 = None

    def __call__(self, method, url, token, body=None):
        path = url.split('/repos/', 1)[1].split('/', 2)[2]
        bare = path.split('?')[0]
        self.호출.append((method, '/'.join(bare.split('/')[:2])))
        if method == 'GET' and bare.startswith('contents/'):
            folder = unquote(bare[len('contents/'):]).split('/', 1)[1]
            return (200, []) if folder in self.있는폴더 else (404, None)
        if method == 'GET' and bare.startswith('git/ref/'):
            return 200, {'object': {'sha': 'parent'}}
        if method == 'GET' and bare.startswith('git/commits/'):
            return 200, {'tree': {'sha': 'basetree'}}
        if method == 'POST' and bare == 'git/blobs':
            sha = f'blob{len(self.올린것)}'
            self.올린것[sha] = body['content']
            return 201, {'sha': sha}
        if method == 'POST' and bare == 'git/trees':
            self.트리 = body
            return 201, {'sha': 'newtree'}
        if method == 'POST' and bare == 'git/commits':
            self.커밋 = body
            return 201, {'sha': 'newcommit'}
        if method == 'PATCH' and bare.startswith('git/refs/heads/'):
            self.갱신 = body
            return self.갱신응답, {}
        if method == 'POST' and bare == 'actions/workflows/post.yml/dispatches':
            self.신호 = body
            return self.신호응답, None
        return 500, None


def 올린캡션(fake):
    entry = next(t for t in fake.트리['tree'] if t['path'].endswith('캡션.txt'))
    return base64.b64decode(fake.올린것[entry['sha']]).decode('utf-8')


def _카드(*texts):
    return {'svg': '<svg xmlns="http://www.w3.org/2000/svg">' + ''.join(f'<text>{t}</text>' for t in texts) + '</svg>'}


class 고르기시험(unittest.TestCase):
    def test_카드뉴스만_한국어판만_고른다(self):
        pages = [{'종류': 'SNS 카드뉴스', '언어': '한국어', '이름': 'sns_01.svg', 'svg': '<svg/>'},
                 {'종류': '포스터', '언어': '한국어', '이름': 'poster_01.svg', 'svg': '<svg/>'},
                 {'종류': 'SNS 카드뉴스', '언어': '일본어', '이름': 'sns_01.svg', 'svg': '<svg/>'},
                 {'종류': 'SNS 카드뉴스', '언어': '한국어', '이름': 'sns_02.svg', 'svg': '<svg/>'}]
        self.assertEqual([p['이름'] for p in 인스타.카드뉴스(pages)], ['sns_01.svg', 'sns_02.svg'])
        with self.assertRaisesRegex(ValueError, 'SNS 카드뉴스가 없'):
            인스타.카드뉴스(pages[1:2])

    def test_10장이_넘으면_꼭_필요한_장을_남기고_장소카드를_고르게_고른다(self):
        # 12/02: 1박2일 카드뉴스 12장 → 인스타 한도 10장. 표지·소개·흐름·저녁·마지막 장은 꼭, 장소는 고르게.
        svg = lambda i: '<svg>저녁은 골라요</svg>' if i in (6, 10) else f'<svg>{i}</svg>'
        pages = [{'종류': 'SNS 카드뉴스', '언어': '한국어', '이름': f'sns_{i+1:02d}.svg', 'svg': svg(i)} for i in range(13)]
        out = 인스타.카드뉴스(pages)
        self.assertEqual(len(out), 10)
        글 = [p['svg'] for p in out]
        for i in (0, 1, 2, 6, 10, 12):
            self.assertIn(svg(i), 글)
        self.assertEqual([p['이름'] for p in out], [f'sns_{n:02d}.svg' for n in range(1, 11)])
        self.assertEqual(pages[12]['이름'], 'sns_13.svg')  # 원본(ZIP용)은 바꾸지 않는다
        self.assertEqual(len(인스타.카드뉴스(pages[:10])), 10)

    def test_캡션은_예진_본문틀_계절_AI해시태그이고_사진출처는_넣지않는다(self):
        b = 묶음(짧은글())
        b['조건']['계절'] = '가을'
        cards = [_카드('사진: 대구광역시 남구 · 공공누리 제1유형(출처표시)'), _카드('그냥 글'),
                 _카드('사진: hyolee2 · Wikimedia Commons · CC BY-SA 4.0 · 잘라 씀', '원본: commons.wikimedia.org/x')]
        text = 인스타.캡션(b, cards)
        self.assertTrue(text.startswith('가을 대구에서, 낮부터 밤까지 🌙\n'))
        self.assertIn('점심 · 저녁은 각자 골라 결제해요. 운영시간 · 휴무는 방문 전 확인해 주세요.\n\n#대구여행', text)
        for credit in ['사진 출처', '사진:', 'hyolee2', 'CC BY-SA', 'commons.wikimedia.org', 'creativecommons']:
            self.assertNotIn(credit, text)
        self.assertTrue(text.endswith('\n\n#대구여행 #근대골목 #대구야경'))
        self.assertNotIn('{계절}', text)
        no_season = 묶음([])
        no_season['조건']['계절'] = ''
        plain = 인스타.캡션(no_season, cards[1:2])
        self.assertTrue(plain.startswith('대구에서, 낮부터 밤까지'))
        self.assertNotIn('사진 출처', plain)
        self.assertNotIn('#', plain)

    def test_고른_언어의_카드와_캡션을_보낸다(self):
        # 12/04: 일본어를 골라도 한국어판이 올라가던 문제
        pages = [{'종류': 'SNS 카드뉴스', '언어': '한국어', '이름': 'sns_01.svg', 'svg': '<svg>ko</svg>'},
                 {'종류': 'SNS 카드뉴스', '언어': '일본어', '이름': 'sns_01.svg', 'svg': '<svg>ja</svg>'}]
        self.assertEqual([p['svg'] for p in 인스타.카드뉴스(pages, '일본어')], ['<svg>ja</svg>'])
        b = 묶음(짧은글())
        b['조건']['계절'] = '겨울'
        ja = 인스타.캡션(b, [], '일본어')
        self.assertTrue(ja.startswith('冬の大邱で、昼から夜まで'))
        self.assertNotIn('대구에서', ja)
        self.assertIn('ポロンとヨウリ', ja)
        en = 인스타.캡션(b, [], '영어')
        self.assertTrue(en.startswith('Daegu in winter, from day to night'))
        self.assertTrue(인스타.캡션(b, [], '중국어 간체').startswith('冬天在大邱'))
        for text in (ja, en):
            self.assertNotIn('{계절}', text)
        with self.assertRaisesRegex(ValueError, '인스타 본문이 아직 없어요'):
            인스타.캡션(b, [], '스페인어')

    def test_외국어판_폴더는_언어를_붙인다(self):
        b = 묶음(짧은글())
        pages = [{'종류': 'SNS 카드뉴스', '언어': '일본어', '이름': 'sns_01.svg', 'svg': '<svg>ja</svg>'}]
        out = 인스타.준비(b, pages, '20261204', '일본어')
        self.assertTrue(out['폴더'].startswith('20261204_') and out['폴더'].endswith('_일본어'))
        self.assertEqual(out['언어'], '일본어')
        self.assertTrue(out['캡션'].startswith('大邱で') or 'の大邱で' in out['캡션'])

    def test_캡션이_길면_해시태그부터_줄인다(self):
        b = 묶음(짧은글())
        with mock.patch.object(인스타, '본문틀', '가' * 2190):
            text = 인스타.캡션(b, [])
        self.assertLessEqual(len(text), 2200)
        self.assertTrue(text.startswith('가' * 2190))
        self.assertIn('#대구여행', text)
        self.assertNotIn('#대구야경', text)

    def test_폴더이름은_예시모양이고_금지문자를_뺀다(self):
        self.assertEqual(인스타.폴더이름('20261201', '근대골목과 치킨 밤산책'), '20261201_근대골목과-치킨-밤산책')
        self.assertEqual(인스타.폴더이름('20261201', '대구: 낮/밤 *여행*?'), '20261201_대구-낮밤-여행')
        self.assertEqual(인스타.폴더이름('20261201', '  '), '20261201_코스')


class 저장소시험(unittest.TestCase):
    out = {'폴더': '20261201_골목', '장수': 1, '캡션': 'c', '파일': {'sns_01.svg': b'x', '캡션.txt': b'c'}}

    def test_토큰이_없으면_아무것도_보내지않는다(self):
        fake = 가짜GitHub()
        with self.assertRaisesRegex(ValueError, '인스타 연결 설정이 없어요'):
            인스타.GitHub저장소('', 'me/insta-test', fake)
        self.assertEqual(fake.호출, [])

    def test_커밋하나로_올리고_같은폴더는_거절한다(self):
        fake = 가짜GitHub()
        repo = 인스타.GitHub저장소('t', 'me/insta-test', fake)
        repo.올리기('20261201_골목', {'sns_01.svg': b'<svg/>', 'sns_02.svg': b'<svg/>', '캡션.txt': '안녕'.encode()}, 'msg')
        self.assertEqual([m for m, _ in fake.호출], ['GET', 'GET', 'GET', 'POST', 'POST', 'POST', 'POST', 'POST', 'PATCH'])
        self.assertEqual(sum(1 for m, p in fake.호출 if (m, p) == ('POST', 'git/commits')), 1)
        self.assertEqual([t['path'] for t in fake.트리['tree']],
                         ['올릴것/20261201_골목/sns_01.svg', '올릴것/20261201_골목/sns_02.svg', '올릴것/20261201_골목/캡션.txt'])
        self.assertEqual(fake.트리['base_tree'], 'basetree')
        self.assertEqual(fake.커밋['parents'], ['parent'])
        self.assertFalse(fake.갱신['force'])
        again = 가짜GitHub(있는폴더={'20261201_골목'})
        with self.assertRaisesRegex(ValueError, '이미 보냈어요'):
            인스타.GitHub저장소('t', 'me/insta-test', again).올리기('20261201_골목', {'sns_01.svg': b'x'}, 'msg')
        self.assertEqual([m for m, _ in again.호출], ['GET'])

    def test_신호는_저장이_성공한_뒤에만_보낸다(self):
        fake = 가짜GitHub()
        done = 인스타.보내기(인스타.GitHub저장소('t', 'me/insta-test', fake), self.out)
        self.assertEqual(fake.호출[-2][0], 'PATCH')
        self.assertEqual(fake.호출[-1], ('POST', 'actions/workflows'))
        self.assertEqual(fake.신호, {'ref': 'main', 'inputs': {'folder': '20261201_골목'}})
        self.assertTrue(done['바로올리기'])
        self.assertEqual(done['안내'], '보냈어요. 3~5분 뒤 인스타에 올라가요.')
        self.assertEqual(done['진행링크'], 'https://github.com/me/insta-test/actions/workflows/post.yml')
        dup = 가짜GitHub(있는폴더={'20261201_골목'})
        with self.assertRaisesRegex(ValueError, '이미 보냈어요'):
            인스타.보내기(인스타.GitHub저장소('t', 'me/insta-test', dup), self.out)
        self.assertIsNone(dup.신호)
        broken = 가짜GitHub(갱신응답=500)
        with self.assertRaises(ValueError):
            인스타.보내기(인스타.GitHub저장소('t', 'me/insta-test', broken), self.out)
        self.assertIsNone(broken.신호)

    def test_신호만_실패하면_파일은_보냈고_오전10시에_올라간다고_안내(self):
        late = 인스타.보내기(인스타.GitHub저장소('t', 'me/insta-test', 가짜GitHub(신호응답=404)), self.out)
        self.assertFalse(late['바로올리기'])
        self.assertEqual(late['안내'], '파일은 보냈어요. 바로 올리기는 실패해서 다음 오전 10시에 올라가요.')

    def test_GitHub_오류는_쉬운_안내로_바꾼다(self):
        repo = 인스타.GitHub저장소('t', 'me/insta-test', lambda *a: (401, None))
        with self.assertRaisesRegex(ValueError, '토큰이 맞지 않거나'):
            repo.올리기('f', {'a.svg': b'x'}, 'm')


class 홍보연결시험(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.runs = Path(self.tmp.name) / 'runs'
        폴더 = self.runs / 시험id
        폴더.mkdir(parents=True)
        (폴더 / '3단계_입력.json').write_text(json.dumps(입력2(), ensure_ascii=False), encoding='utf-8')
        (폴더 / '통합시험_상태.json').write_text('{}', encoding='utf-8')
        기록 = 기록모듈.새_기록(입력2()['조건'], '사람:시험', 기록id=시험id.split('/')[-1])
        기록모듈.추가(기록, '코스안', {'안id': 'A', '버전': 1, '코스': 코스()}, '에이전트:코스')
        기록모듈.저장(기록, self.runs)

    def tearDown(self):
        self.tmp.cleanup()

    def 값(self, **바꿈):
        return {'시험id': 시험id, '안id': 'A', '버전': 1, '코스이름': '골목 여행', '톤앤매너': 'A', '홍보물': ['SNS 카드뉴스', '포스터'],
                '확인동의': True, **바꿈}

    def 홍보(self):
        s = 홍보실행(기획실행(코스시험(결과저장소(self.runs))), 가짜홍보())
        s.코스확정(self.값())
        hid = s.시작(self.값())['홍보id']
        for _ in range(100):
            if s.상태(hid)['상태'] != '진행중':
                break
            time.sleep(0.05)
        return s, hid

    def test_확정코스의_카드뉴스만_보내고_응답에_폴더_장수_캡션(self):
        s, hid = self.홍보()
        fake = 가짜GitHub()
        with mock.patch.object(인스타, '설정', return_value=('', 'me/insta-test')):
            미리 = s.인스타미리보기(hid)
        self.assertFalse(미리['연결됨'])
        self.assertNotIn('파일', 미리)
        out = s.인스타보내기({'홍보id': hid}, 저장소=인스타.GitHub저장소('t', 'me/insta-test', fake))
        self.assertEqual(out['폴더'], 미리['폴더'])
        self.assertRegex(out['폴더'], r'^\d{8}_골목-여행$')
        names = [t['path'].rsplit('/', 1)[1] for t in fake.트리['tree'] if not t['path'].endswith('캡션.txt')]
        self.assertEqual(len(names), out['장수'])
        self.assertTrue(names and all(n.startswith('sns_') and n.endswith('.svg') for n in names))
        self.assertEqual(set(out), {'폴더', '장수', '캡션', '저장소', '바로올리기', '안내', '진행링크'})
        self.assertTrue(out['바로올리기'])
        self.assertEqual(올린캡션(fake), out['캡션'])
        self.assertEqual(out['캡션'], 미리['캡션'])

    def test_코스가_바뀌면_거절한다(self):
        s, hid = self.홍보()
        기록 = 기록모듈.읽기(self.runs, 시험id.split('/')[-1])
        기록모듈.추가(기록, '코스안', {'안id': 'A', '버전': 2, '코스': 코스()}, '코드:시험')
        기록모듈.저장(기록, self.runs)
        fake = 가짜GitHub()
        with self.assertRaisesRegex(ValueError, '버전'):
            s.인스타보내기({'홍보id': hid}, 저장소=인스타.GitHub저장소('t', 'me/insta-test', fake))
        self.assertEqual(fake.호출, [])

    def test_토큰이_없으면_서비스도_안내만_한다(self):
        s, hid = self.홍보()
        with mock.patch.object(인스타, '설정', return_value=('', 'me/insta-test')):
            with self.assertRaisesRegex(ValueError, '인스타 연결 설정이 없어요'):
                s.인스타보내기({'홍보id': hid})


if __name__ == '__main__':
    unittest.main()
