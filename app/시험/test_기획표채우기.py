"""기획표_채우기: 기획 기록 하나를 표별 줄로 나눌 때 표끼리 이어지는 값이 맞는지 본다(네트워크 없음)."""
import unittest

from app.공통 import 기획표_채우기 as 채


def _기록():
    return {'버전': 2, '기록id': 'P1', '생성시각': '2026-12-03T10:00:00+09:00', '목표': '',
            '조건': {'계절': '봄', '지역': ['중구'], '언어권': ['일본'], '체류기간': '1박2일'},
            '안': [{'안id': 'A', '설명': '원래 안'}],
            '코스안': [{'안id': 'A', '코스': {'칸목록': [{'칸ID': '낮-1', '일차': 1, '장소명': '근대골목', '시각': {'값': '10:00', '종류': '가정'}, '근거ID': ['R1']}],
                                         '식사목록': [{'칸ID': '점심-1', '방식': '자유식', '권역': '서문시장 주변'}]},
                       '출처시험id': '20261203_1/01회차/P1'},
                      {'안id': 'B', '버전': 2, '코스': {}, '출처시험id': '20261203_1/01회차/P1'}],
            '근거': [{'id': '근거-1', '근거ID': 'R1', '수치': '11.1'}, {'id': '근거-1', '근거ID': 'R1'}],
            '경고': [{'id': '경고-1', '경고ID': 'W1', '안id': 'B', '버전': 2, '적용근거ID': ['R1']}],
            '결정이력': [{'행동': '생성'}], '실행': [{'id': '실행-1', 'AI호출': 2}],
            '홍보코스확정': {'안id': 'A', '버전': 1}, '홍보코스확정이력': [{'안id': 'A', '버전': 1}]}


class 기획표채우기시험(unittest.TestCase):
    def test_표끼리_이어지는_값(self):
        표, 버전들, 폴더 = 채.기획행(_기록(), '기획/P1/기획기록.json')
        self.assertEqual(버전들, {'P1:A:1', 'P1:B:2'})
        self.assertEqual(폴더, {'20261203_1/01회차'})
        self.assertEqual({r['option_id'] for r in 표['plan_options']}, {'A', 'B'})  # 코스안에만 있는 B안도 안으로 채움
        self.assertEqual(표['course_stops'][0]['course_version_id'], 'P1:A:1')
        self.assertEqual(표['warnings'][0]['course_version_id'], 'P1:B:2')
        self.assertEqual(len(표['evidence']), 1)  # 겹친 근거는 하나만
        self.assertEqual(표['evidence'][0]['value'], 11.1)
        self.assertTrue(표['course_confirmations'][0]['is_latest'])
        self.assertEqual(표['agent_runs'][0]['ai_calls'], 2)

    def test_홍보는_기획과_코스버전에_이어진다(self):
        r = 채.홍보행({'시험id': '20261203_1/01회차/P1', '안id': 'A', '버전': 1}, '20261203_1/01회차/홍보_1/홍보_진행.json', {'P1': {'P1:A:1'}})
        self.assertEqual((r['plan_id'], r['course_version_id'], len(r['public_id'])), ('P1', 'P1:A:1', 20))
        self.assertIsNone(채.홍보행({'시험id': 'x/y/없는기획'}, 'x/y/홍보_1/홍보_진행.json', {}))


if __name__ == '__main__':
    unittest.main()
