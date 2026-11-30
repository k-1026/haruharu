"""12/1 장소 사진 자동 찾기: 인터넷 없이 가짜 위키미디어 응답으로 시험한다."""
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from app.단계4_홍보검토 import 사진찾기 as 찾기

JPEG = b'\xff\xd8\xff' + b'0' * 100


def 메타(작가='Kim', 조건='CC BY-SA 4.0', 설명='', 분류='Daegu'):
    return {'Artist': {'value': f'<a href="x">{작가}</a>'}, 'LicenseShortName': {'value': 조건},
            'LicenseUrl': {'value': 'https://creativecommons.org/licenses/by-sa/4.0'},
            'ImageDescription': {'value': 설명}, 'Categories': {'value': 분류}}


def 가짜(files):
    """files: {제목: (너비, 높이, 메타, mime)} → 위키미디어 API 흉내."""
    def 읽기(params):
        if params.get('list') == 'search':
            return {'query': {'search': [{'title': t} for t in files]}}
        pages = {}
        for i, t in enumerate(params['titles'].split('|')):
            w, h, meta, mime = files[t]
            pages[str(i)] = {'title': t, 'imageinfo': [{'width': w, 'height': h, 'mime': mime, 'extmetadata': meta,
                             'thumburl': f'https://upload.example/{i}.jpg?x=1', 'descriptionurl': f'https://commons.example/{t}'}]}
        return {'query': {'pages': pages}}
    return 읽기


class 사진찾기시험(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        폴더 = Path(self.tmp.name)
        self.patch = mock.patch.multiple(찾기, 폴더=폴더, 목록파일=폴더 / '목록.json')
        self.patch.start()
        찾기._사진자료.cache_clear()

    def tearDown(self):
        self.patch.stop()
        self.tmp.cleanup()

    def test_조건이_분명하고_이름이_맞는_사진만_고르고_세로_외관을_먼저(self):
        files = {
            'File:국채보상운동기념관 정면.jpg': (2000, 2600, 메타(설명='정면'), 'image/jpeg'),
            'File:국채보상운동기념관 내부 전시.jpg': (3000, 4000, 메타(), 'image/jpeg'),
            'File:국채보상운동기념관 가로.jpg': (4000, 3000, 메타(), 'image/jpeg'),
            'File:국채보상운동기념관 비상업.jpg': (2000, 2600, 메타(조건='CC BY-NC 4.0'), 'image/jpeg'),
            'File:국채보상운동기념관 작가없음.jpg': (2000, 2600, 메타(작가=''), 'image/jpeg'),
            'File:다른 박물관.jpg': (2000, 2600, 메타(), 'image/jpeg'),
            'File:국채보상운동기념관.png': (2000, 2600, 메타(), 'image/png'),
        }
        후보 = 찾기.후보찾기('대구 국채보상운동기념관', 가짜(files))
        제목 = [c['제목'] for c in 후보]
        self.assertEqual(제목[0], 'File:국채보상운동기념관 정면.jpg')
        self.assertEqual(제목[-1], 'File:국채보상운동기념관 내부 전시.jpg')  # 실내 사진은 맨 뒤
        for 빠짐 in ['비상업', '작가없음', '다른 박물관', '.png']:
            self.assertFalse(any(빠짐 in t for t in 제목), 빠짐)
        self.assertEqual(후보[0]['받을주소'], 'https://upload.example/0.jpg')
        self.assertEqual(후보[0]['작가'], 'Kim')

    def test_찾아두면_인터넷_없이_카드에_출처와_함께_쓴다(self):
        files = {'File:약령시 한의약박물관.jpg': (2000, 2600, 메타(작가='Lee', 조건='CC BY 4.0'), 'image/jpeg')}
        item = 찾기.찾아두기('약령시 한의약박물관', 가짜(files), lambda url: JPEG, 오늘='2026-12-01')
        self.assertEqual(item['상태'], '자동')
        그림, 출처 = 찾기.저장된사진('대구 중구 약령시 한의약박물관')
        self.assertTrue(그림.startswith('data:image/jpeg;base64,'))
        self.assertEqual(출처, '사진: Lee · Wikimedia Commons · CC BY 4.0 · 잘라 씀')
        # 두 번째는 묻지 않는다
        찾기.찾아두기('약령시 한의약박물관', lambda p: self.fail('다시 물으면 안 됨'), 오늘='2026-12-02')

    def test_못_찾으면_넣지_않고_30일_동안_다시_묻지_않는다(self):
        item = 찾기.찾아두기('없는장소', 가짜({}), 오늘='2026-12-01')
        self.assertEqual(item['상태'], '없음')
        self.assertEqual(찾기.저장된사진('없는장소'), (None, ''))
        찾기.찾아두기('없는장소', lambda p: self.fail('30일 안에는 다시 묻지 않음'), 오늘='2026-12-20')
        calls = []
        찾기.찾아두기('없는장소', lambda p: calls.append(p) or {}, 오늘='2027-01-05')
        self.assertTrue(calls)

    def test_직원이_다른_후보로_바꾸고_빼고_되돌린다(self):
        files = {'File:이상화고택 정면.jpg': (2000, 2600, 메타(작가='A'), 'image/jpeg'),
                 'File:이상화고택 마당.jpg': (2000, 2600, 메타(작가='B'), 'image/jpeg')}
        찾기.찾아두기('이상화고택', 가짜(files), lambda url: JPEG, 오늘='2026-12-01')
        self.assertIn('A', 찾기.저장된사진('이상화고택')[1])
        요약 = 찾기.바꾸기('이상화고택', '다음', 받기=lambda url: JPEG)
        self.assertEqual(요약['선택'], 2)
        self.assertIn('B', 찾기.저장된사진('이상화고택')[1])
        찾기.바꾸기('이상화고택', '빼기')
        self.assertEqual(찾기.저장된사진('이상화고택'), (None, ''))
        찾기.바꾸기('이상화고택', '되돌리기')
        self.assertIn('B', 찾기.저장된사진('이상화고택')[1])
        self.assertEqual(찾기.바꾸기('이상화고택', '확정')['상태'], '확정')
        with self.assertRaises(ValueError):
            찾기.바꾸기('이상화고택', '지우기')

    def test_인터넷이_꺼져_있으면_채우기는_아무것도_묻지_않는다(self):
        with mock.patch.dict('os.environ', {'HARUHARU_PHOTO_SEARCH': '0'}), mock.patch.object(찾기, '_읽기', side_effect=AssertionError):
            self.assertEqual(찾기.채우기(['계산성당', '이상화고택']), [])

    def test_직접_고른_사진이_있으면_자동_사진보다_먼저(self):
        from app.단계4_홍보검토.디자인 import _v3장소사진
        files = {'File:계산성당 다른사진.jpg': (2000, 2600, 메타(작가='Other'), 'image/jpeg')}
        찾기.찾아두기('계산성당', 가짜(files), lambda url: JPEG, 오늘='2026-12-01')
        self.assertIn('Posiguy', _v3장소사진('계산성당')[1])
        files = {'File:서상돈고택.jpg': (2000, 2600, 메타(작가='Seo'), 'image/jpeg')}
        찾기.찾아두기('서상돈고택', 가짜(files), lambda url: JPEG, 오늘='2026-12-01')
        self.assertIn('Seo', _v3장소사진('서상돈고택')[1])

    def test_자료_장소에서_식당과_해설_프로그램은_빠진다(self):
        places = 찾기.자료장소()
        self.assertIn('계산성당', places)
        self.assertNotIn('원주통닭 (치킨 옵션)', places)
        self.assertNotIn('근대골목 해설 투어', places)

    def test_다른_도시_같은_이름과_대구가_붙은_이름(self):
        self.assertEqual(찾기.이름정리('대구근대역사관'), '대구근대역사관')
        self.assertEqual(찾기.이름정리('대구 중구 계산성당'), '계산성당')
        self.assertEqual(찾기.이름정리('대구광역시 중구 대구 동성로거리'), '동성로거리')
        from app.단계4_홍보검토.디자인 import 손으로고른사진
        self.assertIsNotNone(손으로고른사진('대구광역시 중구 대구 동성로거리'))
        files = {'File:익산 근대역사관.jpg': (2000, 2600, 메타(설명='익산 근대역사관', 분류='Iksan'), 'image/jpeg'),
                 'File:대구근대역사관 외관.jpg': (2000, 2600, 메타(분류=''), 'image/jpeg')}
        self.assertNotIn('File:익산 근대역사관.jpg', [c['제목'] for c in 찾기.후보찾기('근대역사관', 가짜(files))])
        self.assertEqual([c['제목'] for c in 찾기.후보찾기('대구근대역사관', 가짜(files))], ['File:대구근대역사관 외관.jpg'])

    def test_위키미디어가_막으면_사진없음으로_기록하지_않는다(self):
        def 막힘(params):
            raise OSError('429 Too Many Requests')
        with self.assertRaises(찾기.조회오류):
            찾기.찾아두기('경상감영공원', 막힘, 오늘='2026-12-01')
        self.assertNotIn('경상감영공원', 찾기.목록())
    def test_용어집_영어_이름으로도_찾고_작가는_링크_이름만(self):
        self.assertEqual(찾기.영어이름('약령시 한의약박물관'), 'Yangnyeongsi Museum of Oriental Medicine')
        self.assertEqual(찾기.영어이름('국채보상운동기념관'), '')  # 용어집에 '미확인'이면 쓰지 않는다
        files = {'File:Yangnyeongsi Oriental Medicine Museum (Daegu) 001.jpg': (2000, 2600, 메타(분류=''), 'image/jpeg'),
                 'File:경상감영공원 버스도착안내기.jpg': (2000, 2600, 메타(), 'image/jpeg')}
        self.assertEqual(len(찾기.후보찾기('약령시 한의약박물관', 가짜(files))), 1)
        self.assertEqual(찾기.후보찾기('경상감영공원', 가짜(files)), [])  # 안내판 사진은 장소 사진이 아님
        meta = 메타()
        meta['Artist'] = {'value': '<a href="//commons.example/User:S">Syonsi</a> This photo was taken with Nexus One'}
        self.assertEqual(찾기._작가(meta), 'Syonsi')


if __name__ == '__main__':
    unittest.main()
