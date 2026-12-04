"""TMAP 보행 자동 조회(12/01 사용자 결정): 수집 대상 고르기·행 만들기·후보표 합치기·직원 검토 표시."""
import unittest

from app.단계3_코스검토 import 보행시간수집 as 수집, 코스조립
from app.시험.test_코스조립 import 시험입력, 시험장소, 시험이동, 이동


def 자동(출발, 도착, 분='8', 상태='API수집'):
    return {'출발장소': 출발, '도착장소': 도착, '도보_분': 분, '대중교통_분': '', '도구': 수집.출처,
            '확인일': '2026-12-01', '상태': 상태, '비고': 수집.비고}


class 수집시험(unittest.TestCase):
    def test_가까운_쌍만_방향별로_묻고_사람_확인_구간과_이미_모은_구간은_건너뛴다(self):
        점 = [('가', [35.8700, 128.5900], '시설대표점'), ('나', [35.8705, 128.5905], '시설대표점'),
             ('먼곳', [35.9000, 128.6500], '시설대표점')]
        쌍 = 수집.묻을쌍(점, [이동('가', '나')], [자동('나', '가')], 거리=2000)
        self.assertEqual([(s['출발장소'], s['도착장소']) for s in 쌍], [])
        쌍 = 수집.묻을쌍(점, [], [], 거리=2000)
        self.assertEqual(sorted((s['출발장소'], s['도착장소']) for s in 쌍), [('가', '나'), ('나', '가')])
        self.assertTrue(all(s['직선거리_m'] < 2000 for s in 쌍))

    def test_걷는_시간은_경로_거리를_4km_시속으로_나눠_올리고_사람_확인_전으로_남긴다(self):
        s = {'출발장소': '가', '도착장소': '나', '출발좌표': [35.87, 128.59], '도착좌표': [35.871, 128.591],
             '좌표기준': '시설대표점 → 시설대표점', '직선거리_m': 140}
        r = 수집.행만들기(s, {'durationSeconds': 421, 'distance': 547}, 오늘='2026-12-01')
        # 547m ÷ 66.7m/분 = 8.2 → 9분 (TMAP 자체 421초=7분보다 길게, 카카오맵 기준과 맞춤)
        self.assertEqual((r['도보_분'], r['상태'], r['도구'], r['API도보_m'], r['도보권장']), (9, 'API수집', 'TMAP 보행자 경로안내', 547, 'O'))
        self.assertEqual(r['대중교통_분'], '')
        self.assertIn('사람 확인 전', r['비고'])
        self.assertEqual(수집.행만들기(s, {'distance': 1400})['도보_분'], 21)
        self.assertEqual(수집.행만들기(s, {'distance': 1400})['도보권장'], '')
        with self.assertRaises(ValueError):
            수집.행만들기(s, {'durationSeconds': 60, 'distance': None})


class 후보표합치기시험(unittest.TestCase):
    def test_수기_이동표에_없는_구간만_자동값으로_채우고_수기_값이_우선한다(self):
        표 = 코스조립.후보표_만들기(시험입력(), None, 시험장소(), 시험이동(), 자동이동행=[
            자동('근대골목', '서문시장', '99'),        # 수기 구간이 있으므로 무시
            자동('약령시 한의약박물관', '대구근대역사관', '8'),
            자동('대구근대역사관', '향촌문화관', '6', 상태='확인'),  # 자동 파일의 다른 상태는 쓰지 않음
            자동('없는장소', '서문시장', '5')])
        번호 = {r['장소명']: k for k, r in 표['장소'].items()}
        수기 = 코스조립.이동찾기(표, 번호['근대골목'], 번호['서문시장'])
        self.assertEqual(수기[:2], (11, '대중교통'))
        자 = 코스조립.이동찾기(표, 번호['약령시 한의약박물관'], 번호['대구근대역사관'])
        self.assertEqual(자[:2], (8, '도보'))
        self.assertEqual(자[2]['상태'], 'API수집')
        self.assertIsNone(코스조립.이동찾기(표, 번호['대구근대역사관'], 번호['향촌문화관']))
        self.assertIsNone(코스조립.이동찾기(표, 번호['향촌문화관'], 번호['약령시 한의약박물관']))  # 역방향 추정 안 함

    def test_직접_넘긴_이동행에는_자동_파일을_섞지_않는다(self):
        표 = 코스조립.후보표_만들기(시험입력(), None, 시험장소(), 시험이동())
        self.assertFalse([x for x in 표['이동'] if x.get('자동')])


class 코스구간시험(unittest.TestCase):
    """12/02 사용자 결정: 모든 쌍을 미리 모으지 않고 코스에 필요한데 모르는 구간만 묻는다."""
    코스 = {'칸목록': [
        {'칸ID': '낮-1', '일차': 1, '시간칸': '낮', '장소명': '가'},
        {'칸ID': '점심-1', '일차': 1, '시간칸': '점심', '장소명': '가 주변'},
        {'칸ID': '오후-1', '일차': 1, '시간칸': '오후', '장소명': '나'},
        {'칸ID': '낮-2', '일차': 2, '시간칸': '낮', '장소명': '다'}]}
    위치 = {'가': (35.8700, 128.5900), '가 주변': (35.8701, 128.5901), '나': (35.8710, 128.5910),
           '식당1': (35.8702, 128.5902), '먼식당': (35.9500, 128.7000), '다': (35.8800, 128.6000)}

    def 고르기(self, 아는구간=()):
        from unittest.mock import patch
        from app.단계3_코스검토 import 식사선택 as 식사
        아는 = set(아는구간)
        with patch.object(식사, '위치', side_effect=lambda n: self.위치.get(n)),              patch.object(식사, '_등록후보', return_value=[{'장소명': '식당1'}, {'장소명': '먼식당'}]),              patch.object(식사, '구간', side_effect=lambda a, b: {'분': 5} if (a, b) in 아는 else None):
            return [(s['출발장소'], s['도착장소']) for s in 수집.코스쌍([self.코스])]

    def test_이어지는_일정과_반경_안_식당_후보의_앞뒤만_고르고_날이_바뀌는_구간은_뺀다(self):
        self.assertEqual(self.고르기(), [('가', '가 주변'), ('가', '식당1'), ('식당1', '나'), ('가 주변', '나')])

    def test_이미_시간을_아는_구간은_묻지_않는다(self):
        self.assertEqual(self.고르기({('가', '가 주변'), ('식당1', '나')}), [('가', '식당1'), ('가 주변', '나')])

    def test_고른_구간만_묻고_TMAP_파일에_쌓는다(self):
        import tempfile, os
        from unittest.mock import patch
        from app.단계3_코스검토 import 식사선택 as 식사
        물은 = []
        def 묻기(a, b):
            물은.append((a, b))
            return {'features': [{'geometry': {'type': 'LineString', 'coordinates': [[a[1], a[0]], [b[1], b[0]]]},
                                  'properties': {'pointType': 'SP', 'totalDistance': 300, 'totalTime': 240}}]}
        with tempfile.TemporaryDirectory() as d,              patch.object(식사, '위치', side_effect=lambda n: self.위치.get(n)),              patch.object(식사, '_등록후보', return_value=[{'장소명': '식당1'}]),              patch.object(식사, '구간', return_value=None):
            새, 실패 = 수집.코스수집([self.코스], 묻기=묻기, 쉬기=0, path=os.path.join(d, 't.csv'),
                                    길파일=os.path.join(d, '길.json'))
            저장 = 수집._csv(os.path.join(d, 't.csv'))
        self.assertEqual((len(새), 실패, len(물은)), (4, [], 4))
        self.assertEqual({r['상태'] for r in 저장}, {'API수집'})
        self.assertEqual(저장[0]['도보_분'], '5')  # 300m ÷ 4km/h = 4.5 → 5분

    def test_한도_초과면_바로_멈추고_파일을_다시_쓰지_않는다(self):
        import tempfile, os, urllib.error
        from unittest.mock import patch
        from app.단계3_코스검토 import 식사선택 as 식사
        물은 = []
        def 묻기(a, b):
            물은.append(1)
            raise urllib.error.HTTPError('u', 429, 'Limit Exceeded', {}, None)
        with tempfile.TemporaryDirectory() as d,              patch.object(식사, '위치', side_effect=lambda n: self.위치.get(n)),              patch.object(식사, '_등록후보', return_value=[{'장소명': '식당1'}]),              patch.object(식사, '구간', return_value=None):
            새, 실패 = 수집.코스수집([self.코스], 묻기=묻기, 쉬기=0, path=os.path.join(d, 't.csv'),
                                    길파일=os.path.join(d, '길.json'))
            self.assertFalse(os.path.exists(os.path.join(d, 't.csv')))
        self.assertEqual((len(새), len(물은), len(실패)), (0, 1, 4))
        self.assertEqual(실패[-1][2], '한도초과')

    def test_자동시험에서는_뒤쪽_수집을_시작하지_않는다(self):
        from unittest.mock import patch
        with patch.object(수집, '코스수집', side_effect=AssertionError('밖에 물음')):
            수집.코스수집_뒤에서([self.코스])


if __name__ == '__main__':
    unittest.main()
