import copy
import unittest
from app.단계4_홍보검토.판매시안 import 문서


class 판매시안시험(unittest.TestCase):
    def fixture(self, period='1박2일'):
        b={'조건':{'체류기간':period},'확인':{'코스이름':'대구 <여행>'},'코스카드':{},'시작종료':{},'언어':[],
           '시간표':[{'칸ID':'a','안':'공통','일차':1,'시간칸':'낮','시각':'오전','장소':'향촌문화관'}],
           '장면':[{'장면ID':'a','안':'공통','시간칸':'낮','장소':'향촌문화관','문구':{},'번역':[]}]}
        c={'칸목록':[{'칸ID':'a','일차':1,'시간칸':'낮','장소명':'향촌문화관'},
                    {'칸ID':'l','일차':1,'시간칸':'점심','장소명':'과거지정식당'},
                    {'칸ID':'d','일차':1,'시간칸':'저녁','장소명':'식당'},
                    {'칸ID':'s','일차':1,'시간칸':'숙박','장소명':'미확인 호텔 후보'}]}
        return b,c

    def test_판매시안은_숙박가격을_확정하지않고_구매자페이지와_구분한다(self):
        b,c=self.fixture();before=copy.deepcopy((b,c));page=문서(b,c)
        for text in ['향촌문화관','점심 자유시간','치킨을 포함한 식당 후보','판매가 미정','숙박 조건 미정','실제 예약·결제는 제공하지 않습니다']:
            self.assertIn(text,page)
        for text in ['미확인 호텔 후보','과거지정식당','<form','<script','/tour?','/tour/walk?','type="submit"']:
            self.assertNotIn(text,page)
        self.assertIn('대구 &lt;여행&gt;',page)
        self.assertEqual((b,c),before)

    def test_당일원본을_숙박확정상품으로_바꾸지않는다(self):
        b,c=self.fixture('당일');page=문서(b,c)
        self.assertIn('현재 원본 코스는 당일입니다',page)
        self.assertIn('숙박 포함형 전환 검토',page)


if __name__=='__main__':unittest.main()
