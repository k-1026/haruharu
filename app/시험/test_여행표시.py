import copy
import unittest
from unittest.mock import patch


class 여행표시시험(unittest.TestCase):
    def test_확정시각만_고정하고_예상시각은_시간대로(self):
        from app.공통.여행표시 import 시간표시
        self.assertEqual(시간표시({'시간칸':'저녁','시각':{'값':'18:00','종류':'가정'}}),'저녁')
        self.assertEqual(시간표시({'시간칸':'낮','시각':{'값':'14:20','종류':'가정'}}),'오후')
        self.assertEqual(시간표시({'시간칸':'낮','시각':{'값':'14:20','종류':'확정'}}),'14:20 · 고정')

    def test_자동후보는_소수이고_치킨포함_오류후보와_먼후보를_우선하지않는다(self):
        from app.단계3_코스검토.식사선택 import 자동후보
        reports=[{'장소명':str(i),'치킨':i==6,'권역거리m':i*30,'오류':[],'후보이동':[{'분':10}]} for i in range(8)]
        before=copy.deepcopy(reports)
        names=자동후보(reports)
        self.assertEqual(names,['6','0','1'])  # 4-F1(11/30): 치킨 1~2 + 다른 음식 1~2, 총 3~4곳(치킨이 하나뿐이면 3곳)
        self.assertIn('6',names)
        self.assertEqual(reports,before)
        far={'장소명':'먼치킨','치킨':True,'권역거리m':3000,'오류':[],'후보이동':[{'분':50}]}
        self.assertNotIn('먼치킨',자동후보(reports+[far]))

    def test_4F1_자동후보는_치킨1에서2_다른음식1에서2_가까운후보를_먼저(self):
        from app.단계3_코스검토.식사선택 import 자동후보
        def r(name,chicken,before,after,m=300):
            return {'장소명':name,'치킨':chicken,'권역거리m':m,'오류':[],'후보이동':[{'분':before},{'분':after}]}
        # 11/30 실측 A안: 찜갈비 2곳이 저녁 뒤 21·22분이라 '대중교통 확인' 경고가 났다
        실측=[r('원주통닭',True,8,8),r('삼덕통닭',True,8,15),r('국일따로국밥',False,13,3),
              r('산호찜갈비',False,9,21),r('봉산찜갈비',False,10,22)]
        self.assertEqual(자동후보(실측),['원주통닭','삼덕통닭','국일따로국밥'])
        # 가까운 다른 음식이 둘이면 4곳까지
        self.assertEqual(자동후보(실측+[r('대백손칼국수',False,10,12)]),['원주통닭','삼덕통닭','대백손칼국수','국일따로국밥'])  # 다른 음식도 가까운 순
        # 두 번째 치킨이 멀면 넣지 않는다. 첫 치킨은 멀어도 넣는다(치킨 포함 선택형)
        먼치킨=[r('먼통닭1',True,25,10),r('먼통닭2',True,26,10),r('국밥',False,5,5),r('칼국수',False,6,6)]
        self.assertEqual(자동후보(먼치킨),['먼통닭1','국밥','칼국수'])
        # 다른 음식이 모두 멀면 가장 가까운 한 곳만
        먼음식=[r('통닭',True,5,5),r('찜갈비1',False,25,5),r('찜갈비2',False,30,5)]
        self.assertEqual(자동후보(먼음식),['통닭','찜갈비1'])
        # 치킨이 없으면 억지로 채우지 않는다
        self.assertEqual(자동후보([r('국밥',False,5,5),r('칼국수',False,6,6),r('찜갈비',False,7,7)]),['국밥','칼국수'])

    def test_사람확인전_API수집_이동값은_관광객_안내에_쓰지않는다(self):
        # ODsay 수집·직선거리 추정값은 담당자 화면 참고용. 구매자 화면에는 노선·출처·확인일을 내보내지 않는다.
        from app.공통.여행표시 import 이동목록, 이동영역
        rows=[{'칸ID':'a','일차':1,'시간칸':'낮','장소명':'근대골목'},{'칸ID':'b','일차':1,'시간칸':'밤','장소명':'서문시장 야시장'}]
        api={'노선':'급행2','출처':'ODsay API','확인일':'2026-11-30','대중교통분':17,'도보분':49,'상태':'API수집','도보추정':True}
        with patch('app.단계3_코스검토.장소정보.좌표',return_value=(35.8,128.6)), patch('app.단계3_코스검토.장소정보.이동안내',return_value=api):
            legs=이동목록({'칸목록':rows});page=이동영역({'칸목록':rows})
        self.assertEqual((legs[0]['노선'],legs[0]['출처'],legs[0]['대중교통분'],legs[0]['도보분']),('','',None,None))
        self.assertNotIn('ODsay',page);self.assertNotIn('급행2',page)

    def test_이동안내는_같은날_실제장소만_연결하고_원본보존(self):
        from app.공통.여행표시 import 이동목록, 이동영역
        rows=[{'칸ID':'a','일차':1,'시간칸':'낮','장소명':'근대골목'},
              {'칸ID':'b','일차':1,'시간칸':'밤','장소명':'서문시장 야시장'},
              {'칸ID':'c','일차':1,'시간칸':'숙박','장소명':'숙박 미정'}]
        before=copy.deepcopy(rows)
        with patch('app.단계3_코스검토.장소정보.좌표',side_effect=lambda n:None if '미정' in n else (35.8,128.6)), patch('app.단계3_코스검토.장소정보.이동안내',return_value={'노선':'급행2','출처':'지도','확인일':'2026-11-20','대중교통분':20}):
            legs=이동목록({'칸목록':rows})
            page=이동영역({'칸목록':rows})
        self.assertEqual(len(legs),1)
        self.assertIn('/link/by/traffic/',legs[0]['대중교통길찾기'])
        self.assertIn('/link/by/walk/',legs[0]['도보길찾기'])
        # 11/30 관광객 지도는 네이버지도 앱으로 통일, 앱이 없으면 카카오 웹
        self.assertTrue(legs[0]['네이버대중교통'].startswith('nmap://route/public?'))
        self.assertTrue(legs[0]['네이버도보'].startswith('nmap://route/walk?'))
        self.assertIn('nmap://route/public?',page);self.assertIn('앱이 없으면',page)
        self.assertIn('급행2',page)
        self.assertIn('2026-11-20',page)
        self.assertNotIn('숙박 미정',page)
        self.assertEqual(rows,before)

    def test_공개시간은_정확한시각문자열만으로_확정하지않는다(self):
        from app.단계5_산출물.공개자료 import 공개묶음
        b={'시간표':[{'칸ID':'d','시간칸':'저녁','시각':'18:00','장소':'저녁 자유식'}]}
        self.assertEqual(공개묶음(b)['시간표'][0]['시각'],'저녁')

    def test_공개표시를_반복해도_확정시각을_보존한다(self):
        from app.단계5_산출물.공개자료 import 공개묶음
        b={'시간표':[{'칸ID':'a','시간칸':'낮','시각':'14:20','시각종류':'확정','장소':'예약 체험'}]}
        once=공개묶음(b)
        self.assertEqual(once['시간표'][0]['시각'],'14:20 · 고정')
        self.assertEqual(공개묶음(once)['시간표'][0]['시각'],'14:20 · 고정')

    def test_이전묶음은_원본확정코스로_시각보강한다(self):
        from app.공통.여행표시 import 시각보강, 시간표시
        b={'시간표':[{'칸ID':'a','시각':'14:20','시간칸':'낮'}]}
        c={'칸목록':[{'칸ID':'a','시각':{'값':'14:20','종류':'확정'}}]}
        before=copy.deepcopy(c);시각보강(b,c)
        self.assertEqual(시간표시(b['시간표'][0]),'14:20 · 고정')
        self.assertEqual(c,before)


if __name__=='__main__':unittest.main()
