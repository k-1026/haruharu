import copy
import json
import unittest
from unittest.mock import patch
from app.단계4_홍보검토.여행자식사 import 저녁목록, 선택영역


class 여행자식사시험(unittest.TestCase):
    def test_미저장저녁은_자동후보3에서4곳이고_직원저장목록을_보존한다(self):
        course={'칸목록':[{'칸ID':'d','시간칸':'저녁','일차':1}],'식사목록':[]}
        reports=[{'장소명':str(i),'이름':str(i),'치킨':i==6,'좌표':[35,128],'권역거리m':100+i,'오류':[]} for i in range(8)]
        with patch('app.단계3_코스검토.식사선택.후보목록',return_value=reports):
            result=저녁목록(course,{})[0]['candidates']
            self.assertEqual(len(result),3)  # 4-F1: 치킨 1 + 다른 음식 2(이동 자료 없음 = 가까움으로 봄)
            self.assertTrue(result[0]['chicken'])
            course['식사목록']=[{'칸ID':'d','후보묶음':{'후보':['6','7']}}]
            before=copy.deepcopy(course)
            self.assertEqual([r['id'] for r in 저녁목록(course,{})[0]['candidates']],['6','7'])
            self.assertEqual(course,before)
        # 11/30: 관광객 저녁 후보 위치도 네이버지도 앱으로, 앱이 없으면 카카오 웹
        from app.단계4_홍보검토 import 여행자식사 as 모듈
        import inspect
        src=inspect.getsource(모듈)
        self.assertIn('nmap://place?lat=',src);self.assertIn('appname=haruharu',src);self.assertIn('map.kakao.com/link/map/',src)

    def test_공개점심은_시간블록이고_야간기록은_저녁식당과_분리된다(self):
        from app.단계4_홍보검토.디자인 import 랜딩
        slots=[('l','점심','서문시장'),('d','저녁','산호찜갈비'),('n','밤','서문시장 야시장')]
        b={'조건':{'체류기간':'당일'},'확인':{'코스이름':'시험'},'코스카드':{},'시작종료':{},'언어':[],
           '시간표':[{'칸ID':i,'일차':1,'시간칸':slot,'장소':name,'시각':'18:00','식사':'자유식' if slot!='밤' else ''} for i,slot,name in slots],
           '장면':[{'장면ID':i,'시간칸':slot,'장소':name,'문구':{'제목':name,'본문':'둘러보세요'},'번역':[]} for i,slot,name in slots]}
        before=copy.deepcopy(b);page=랜딩(b,'test')
        data=json.loads(page.split('const COURSE = ',1)[1].split(';\nconst PLACES',1)[0])
        self.assertEqual([p['stampEligible'] for p in data['places']],[False,False,True])
        self.assertTrue(data['places'][0]['freeTime'])
        self.assertIsNone(data['places'][0]['mapQ'])
        self.assertEqual(data['places'][0]['ko']['name'],'점심 자유시간')
        self.assertIn("PLACES.filter(p=>p.stampEligible)",page)
        self.assertEqual(b,before)

    def test_당일과_숙박모두_점심후보없이_치킨과_다른음식을_제공한다(self):
        course={'칸목록':[{'칸ID':'l','시간칸':'점심','일차':1},{'칸ID':'d','시간칸':'저녁','일차':1}],
                '식사목록':[{'칸ID':'l','후보묶음':{'후보':['점심식당']}}]}
        before=copy.deepcopy(course)
        reports=[{'장소명':'식당A','이름':'식당A','오류':[],'좌표':[35,128]},
                 {'장소명':'치킨B','이름':'치킨B','치킨':True,'오류':[],'좌표':[35,128]}]
        for period in ['당일','1박2일']:
            with patch('app.단계3_코스검토.식사선택.후보목록',return_value=reports) as query:
                rows=저녁목록(course,{'체류기간':period})
                self.assertEqual(query.call_count,1)
                self.assertEqual(rows[0]['id'],'d')
                self.assertTrue(rows[0]['candidates'][0]['chicken'])
                self.assertEqual(len(rows[0]['candidates']),2)
        self.assertEqual(course,before)

    def test_모바일영역은_자유식과_개인메모만_제공하고_충돌을_선택가능으로_바꾸지않는다(self):
        course={'칸목록':[{'칸ID':'d','시간칸':'저녁','일차':1}]}
        reports=[{'장소명':'치킨B','이름':'치킨B','치킨':True,'오류':['내부경고'],'좌표':[35,128]}]
        with patch('app.단계3_코스검토.식사선택.후보목록',return_value=reports):
            rows=저녁목록(course,{})
            html=선택영역(course,{},'</script>')
        self.assertFalse(rows[0]['candidates'][0]['available'])
        self.assertNotIn('내부경고',html)
        self.assertIn('다른 곳에서 자유롭게 식사',html)
        self.assertIn('localStorage.setItem',html)
        self.assertNotIn('fetch(',html)
        self.assertIn('\\u003c/script>',html)


if __name__=='__main__':unittest.main()
