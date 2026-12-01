"""화면 알림 통로: 저장 먼저 → 이벤트, 다시 붙을 때 놓친 이벤트 재전송, 칸 값 만들기."""
import json
import tempfile
import unittest
from pathlib import Path

from app.공통 import 화면알림
from app.공통.기획실행 import 코스칸값, 기획실행, 진행파일


class 버스시험(unittest.TestCase):
    def test_구독자에게_순서대로_보내고_다시_붙으면_놓친_것만_보낸다(self):
        버스 = 화면알림.알림버스()
        q = 버스.구독()
        a = 버스.보내기('ui.patch', {'대상': 'A.낮-1', '값': '계산성당'})
        버스.보내기('ui.patch', {'대상': 'A.낮-2', '값': '근대골목'})
        self.assertEqual([q.get_nowait()['값']['값'] for _ in range(2)], ['계산성당', '근대골목'])
        다시 = 버스.구독(마지막=a['id'])
        self.assertEqual(다시.get_nowait()['값']['값'], '근대골목')
        self.assertTrue(다시.empty())
        버스.해지(q); 버스.해지(다시)
        self.assertEqual(버스.연결수(), 0)

    def test_SSE_글_형식(self):
        글 = 화면알림.sse글({'id': 3, '종류': 'ui.patch', '값': {'값': '서문시장'}})
        self.assertEqual(글, 'id: 3\nevent: ui.patch\ndata: {"값": "서문시장"}\n\n')


class 칸값시험(unittest.TestCase):
    def test_점심은_자유시간_권역으로_저녁은_선택형_후보로(self):
        코스 = {'칸목록': [{'칸ID': '낮-1', '일차': 1, '시간칸': '낮', '장소명': '대구광역시 중구 근대골목'},
                        {'칸ID': '점심-1', '일차': 1, '시간칸': '점심', '장소명': '대구광역시 중구 서문시장'},
                        {'칸ID': '저녁-1', '일차': 1, '시간칸': '저녁', '장소명': '대구광역시 중구 국일따로국밥'}],
              '식사목록': [{'칸ID': '점심-1', '권역': '서문시장 주변'}]}
        값 = {k: v for k, v, _ in 코스칸값(코스, 'A')}
        self.assertEqual(값, {'A.낮-1': '근대골목', 'A.점심-1': '식당 후보 · 서문시장 주변', 'A.저녁-1': '선택형 후보 · 국일따로국밥'})


class 저장먼저시험(unittest.TestCase):
    def test_이벤트가_올_때_파일에는_이미_값이_있다(self):
        with tempfile.TemporaryDirectory() as d:
            폴더 = Path(d)
            진행 = {'기획id': '20260101_000000/01회차', '상태': '진행중'}
            본값 = []
            원래 = 화면알림.버스.보내기

            def 보내기(종류, 값):
                if 종류 == 'ui.patch':
                    본값.append(json.loads((폴더 / 진행파일).read_text(encoding='utf-8'))['화면'][값['대상']]['값'])
                return 원래(종류, 값)
            화면알림.버스.보내기 = 보내기
            try:
                실행 = 기획실행.__new__(기획실행)
                실행._화면(폴더, 진행, [('자료.근거', '근거 3건', None)], '자료 확인', False)
                실행._화면(폴더, 진행, [('자료.근거', '근거 3건', None)], '자료 확인', False)   # 같은 값은 다시 보내지 않음
            finally:
                화면알림.버스.보내기 = 원래
            self.assertEqual(본값, ['근거 3건'])


if __name__ == '__main__':
    unittest.main()
