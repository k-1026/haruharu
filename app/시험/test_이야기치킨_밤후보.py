import unittest

from app.단계3_코스검토.식사선택 import 자동후보
from app.단계4_홍보검토.디자인 import _밤후보


def _r(name, chicken, minutes, meters, **extra):
    return {'장소명': name, '치킨': chicken, '후보이동': [{'분': minutes}], '권역거리m': meters, **extra}


class 이야기치킨_밤후보(unittest.TestCase):
    def test_원주통닭이_치킨_첫자리(self):
        got = 자동후보([_r('뉴욕통닭 (치킨 옵션)', True, 3, 100), _r('원주통닭 (치킨 옵션)', True, 12, 400),
                     _r('산호찜갈비', False, 10, 300)])
        self.assertEqual(got[0], '원주통닭 (치킨 옵션)')
        self.assertIn('뉴욕통닭 (치킨 옵션)', got)

    def test_원주통닭이_불가면_앞세우지_않음(self):
        got = 자동후보([_r('뉴욕통닭 (치킨 옵션)', True, 3, 100), _r('원주통닭 (치킨 옵션)', True, 12, 400, 분류='불가')])
        self.assertEqual(got[0], '뉴욕통닭 (치킨 옵션)')

    def test_원주통닭이_20분_넘으면_앞세우지_않음(self):
        got = 자동후보([_r('뉴욕통닭 (치킨 옵션)', True, 12, 100), _r('원주통닭 (치킨 옵션)', True, 23, 400)])
        self.assertEqual(got[0], '뉴욕통닭 (치킨 옵션)')

    def test_밤후보_중구는_야외_산책을_붙임(self):
        names = [c['name'] for c in _밤후보('서문시장 야시장', '대구 중구')]
        self.assertEqual(names[0], '서문시장 야시장')
        self.assertEqual(len(names), 4)

    def test_밤후보_같은곳은_한번만_다른구는_코스장소만(self):
        self.assertEqual([c['name'] for c in _밤후보('동성로 거리', '중구')].count('동성로 거리'), 1)
        self.assertEqual([c['name'] for c in _밤후보('어느 밤 장소', '동구')], ['어느 밤 장소'])

    def test_예전저장본_저녁칸도_공개에서_남음(self):
        from app.단계5_산출물.공개자료 import 공개묶음
        b = {'조건': {}, '장면': [], '시간표': [
            {'칸ID': '저녁-1', '일차': 1, '시간칸': '저녁', '식사': '',
             '장소': '저녁 고르기 · 식사 방식 미선택 · 권역 후보: 대구광역시 중구 산호찜갈비'}]}
        rows = 공개묶음(b)['시간표']
        self.assertEqual([r['장소'] for r in rows], ['저녁 고르기 · 중구'])

    def test_저녁_앞이_점심이면_그_앞_관광지에서_잰다(self):
        from app.단계3_코스검토.식사선택 import _행
        course = {'칸목록': [{'칸ID': '낮-1', '일차': 1, '시간칸': '낮', '장소명': '근대골목'},
                           {'칸ID': '점심-1', '일차': 1, '시간칸': '점심', '장소명': '서문시장'},
                           {'칸ID': '저녁-1', '일차': 1, '시간칸': '저녁', '장소명': '봉산찜갈비'}]}
        self.assertEqual(_행(course, '저녁-1')[2]['장소명'], '근대골목')


if __name__ == '__main__':
    unittest.main()
