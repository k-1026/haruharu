"""실시간 홍보 작성판(12/02): 값을 먼저 홍보_진행.json에 저장한 뒤 알림을 보내고, 새로고침해도 같은 값이 나오는지 본다."""
import json
import unittest
from unittest import mock

from app.시험 import test_홍보실행 as 원본   # 클래스를 직접 가져오면 원본 시험이 여기서 한 번 더 돈다
from app.단계4_홍보검토 import 홍보실행 as 모듈
from app.단계4_홍보검토.홍보실행 import 장면값, 장면자리


class 장면값시험(unittest.TestCase):
    def test_담당장면만_공개문구와_말풍선_번역제목을_꺼낸다(self):
        홍보 = {'코스카드': {'대상문장': '가을 여행자라면', '한눈에': ['근대골목', '동성로']},
              '홍보물문구': [{'홍보물': 'SNS 카드뉴스', '칸': '해시태그', '문구': ['#대구', '#근대골목']},
                         {'홍보물': 'SNS 카드뉴스', '칸': '표지한줄', '문구': '낮부터 밤까지'}],
              '문구목록': [{'장면ID': '낮-1', '제목': '골목 산책', '본문': '천천히 걸어요', '말풍선': {'너구리': '와!', '여울이': '1900년대 건물'},
                         '사실근거': {'출처ID': 'S1'}, '경고': 'W1'},
                        {'장면ID': '낮-2', '제목': '둘째 날', '본문': '다른 요청 몫'}],
              '번역목록': [{'장면ID': '낮-1', '언어': '일본어', '번역': '【タイトル】路地散歩 【本文】ゆっくり'},
                        {'장면ID': '낮-1', '언어': '영어', '번역': 'Alley walk'}]}
        값 = dict((k, v) for k, v, _ in 장면값(홍보, {'낮-1'}, '일본어'))
        self.assertEqual(값['표지.대상'], '가을 여행자라면')
        self.assertEqual(값['표지.한눈에'], '근대골목 / 동성로')
        self.assertEqual(값['표지.해시태그'], '#대구 #근대골목')
        self.assertEqual(값['표지.한줄'], '낮부터 밤까지')
        self.assertEqual(값['장면.낮-1.포롱이'], '와!')          # 너구리 → 포롱이로 맞춤
        self.assertEqual(값['장면.낮-1.번역'], '路地散歩')       # 번역은 제목만
        self.assertNotIn('장면.낮-2.제목', 값)                   # 다른 일차 몫은 안 씀
        self.assertFalse(any('W1' in v or 'S1' in v for v in 값.values()))   # 내부 경고·출처는 안 씀
        self.assertNotIn('표지.대상', dict((k, v) for k, v, _ in 장면값(홍보, {'낮-2'}, None, 표지=False)))

    def test_장면자리는_코스순서와_시간칸을_붙인다(self):
        자리 = 장면자리({'칸목록': [{'칸ID': '낮-1', '일차': 1, '시간칸': '낮', '장소명': '대구광역시 중구 근대골목 (청라언덕)'},
                               {'칸ID': '저녁-1', '일차': 1, '시간칸': '저녁', '장소명': ''}]})
        self.assertEqual(자리[0], ('장면.낮-1.장소', '근대골목', {'일차': 1, '시간칸': '낮', '순서': 0}))
        self.assertEqual(자리[1][1], '저녁 후보 · 치킨 포함')

    def test_저녁칸은_대표식당이름_대신_치킨포함_후보로_보인다(self):
        # 12/03 사용자: 저녁은 치킨 포함 선택형 후보. 코스의 대표 후보(지도 계산용) 가게 이름을 정류장에 고정하지 않는다
        자리 = 장면자리({'칸목록': [{'칸ID': '저녁-1', '일차': 1, '시간칸': '저녁', '장소명': '대구광역시 중구 삼덕통닭 동성로점'}]})
        self.assertEqual(자리[0][1], '저녁 후보 · 치킨 포함')


class 작성판흐름시험(unittest.TestCase):
    setUp = 원본.홍보나눠쓰기시험.setUp
    tearDown = 원본.홍보나눠쓰기시험.tearDown
    서비스 = 원본.홍보나눠쓰기시험.서비스
    값 = 원본.홍보나눠쓰기시험.값
    기다리기 = 원본.홍보나눠쓰기시험.기다리기

    def test_저장한_뒤_알리고_새로고침해도_같은값(self):
        s = self.서비스(원본.나눠쓰는가짜())
        받은 = []
        원래 = 모듈._알림

        def 엿보기(종류, 값):
            if 종류 == 'ui.patch':   # 알림을 보내는 순간 파일에 이미 같은 값이 저장돼 있어야 한다
                저장 = json.loads((self.runs / 값['홍보id'] / '홍보_진행.json').read_text(encoding='utf-8'))
                self.assertEqual(저장['화면'][값['대상']]['값'], 값['값'])
            받은.append((종류, 값))
            원래(종류, 값)

        with mock.patch.object(모듈, '_알림', 엿보기), mock.patch('app.공통.화면알림.맞춰기다리기'):
            hid = s.시작(self.값())['홍보id']
            st = self.기다리기(s, hid)
        self.assertEqual(st['상태'], '홍보완료', st)
        종류들 = [k for k, _ in 받은]
        self.assertEqual(받은[0], ('ui.navigate', {'홍보id': hid, '화면': '홍보작업'}))
        self.assertEqual(받은[-1], ('ui.navigate', {'홍보id': hid, '화면': '홍보결과'}))
        패치 = [v for k, v in 받은 if k == 'ui.patch']
        대상 = [v['대상'] for v in 패치]
        # 코드가 아는 장소가 먼저, AI 문구는 그 뒤, 검사 결과는 마지막
        self.assertLess(대상.index('장면.낮-1.장소'), 대상.index('장면.낮-1.제목'))
        self.assertEqual(대상[-1], '검사.결과')
        self.assertEqual(패치[-1]['값'], '통과')
        self.assertFalse(next(v for v in 패치 if v['대상'] == '장면.낮-1.장소')['AI'])
        self.assertTrue(next(v for v in 패치 if v['대상'] == '장면.낮-1.제목')['AI'])
        self.assertIn('agent.item', 종류들)
        self.assertIn('agent.status', 종류들)
        # 새로고침(결과 조회)하면 마지막으로 알린 값과 같은 값이 나온다
        화면 = s.결과(hid)['진행']['화면']
        마지막 = {v['대상']: v['값'] for v in 패치}
        self.assertEqual({k: v['값'] for k, v in 화면.items()}, 마지막)
        self.assertEqual(len(대상), len(set(대상)))   # 같은 값은 다시 보내지 않는다

    def test_AI가_쓰는_대로_장면을_답이_끝나기_전에_채운다(self):
        # 12/02: 일차 답 전체(약 1분)를 기다리지 않고 장면 행 하나가 끝나면 바로 작성판에 보낸다.
        from app.공통.run_stage import 글조각_받기
        가짜 = 원본.나눠쓰는가짜()
        끝나기전 = {}

        def 흘려쓰기(agent, req):
            답 = 가짜(agent, req)
            받기 = 글조각_받기.get()
            self.assertIsNotNone(받기)
            from app.단계4_홍보검토.홍보실행 import _완성행
            첫장면끝 = next(i for i in range(답.index('"문구목록"'), len(답)) if _완성행(답[:i], '문구목록'))
            for k in range(0, 첫장면끝, 7):          # 글조각을 조금씩 넘긴다
                받기(답[k:min(k + 7, 첫장면끝)])
            # 파일을 직접 읽으면 다른 일차 스레드의 저장과 부딪힌다(Windows). 이미 보낸 화면 알림으로 본다.
            끝나기전.update({v['대상']: v['값'] for k, v in list(알림) if k == 'ui.patch' and v['대상'].endswith('.제목')})
            받기(답[첫장면끝:])
            return 답

        s = self.서비스(흘려쓰기)
        알림 = []
        with mock.patch.object(모듈, '_알림', lambda 종류, 값: 알림.append((종류, 값))), \
                mock.patch('app.공통.화면알림.맞춰기다리기'):
            hid = s.시작(self.값())['홍보id']
            st = self.기다리기(s, hid)
        self.assertEqual(st['상태'], '홍보완료', st)
        self.assertTrue(끝나기전, '답이 끝나기 전에 장면 제목이 작성판에 있어야 한다')
        self.assertIsNone(글조각_받기.get())            # 호출이 끝나면 꺼진다


class 완성행시험(unittest.TestCase):
    def test_쓰는_중인_JSON에서_다_쓴_행만_꺼낸다(self):
        from app.단계4_홍보검토.홍보실행 import _완성행
        글 = '{"코스카드": {}, "문구목록": [{"장면ID": "낮-1", "제목": "괄호 } 와 \\" 따옴표"}, {"장면ID": "낮-2", "제목": "쓰는 중'
        self.assertEqual([r['장면ID'] for r in _완성행(글, '문구목록')], ['낮-1'])
        self.assertEqual(_완성행(글, '문구목록')[0]['제목'], '괄호 } 와 " 따옴표')
        self.assertEqual(_완성행('{"코스카드": {', '문구목록'), [])


if __name__ == '__main__':
    unittest.main()
