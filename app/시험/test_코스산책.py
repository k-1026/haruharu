import unittest
from app.서버.코스산책 import 문서


class 산책시험(unittest.TestCase):
    def test_관광객은_공유엔진과_별도정보카드를_사용하고_권역의_공개필드만_전달한다(self):
        rows=[{'순번':1,'시간칸':'점심','일차':1,'장소명':'점심 자유시간',
               '자유권역':{'이름':'관광지 주변','중심':[35,128],'설명':'내부 검토 비밀','근거ID':'R123'}}]
        page=문서(rows).decode()
        self.assertIn('/plan/tour-map.js',page)
        self.assertIn('/plan/map-model.js',page)
        self.assertIn('id="tourRest"',page)
        self.assertIn('id="tourNext"',page)
        self.assertIn('"이름": "관광지 주변"',page)
        self.assertNotIn('내부 검토 비밀',page)
        self.assertNotIn('R123',page)
        self.assertNotIn('position:absolute',page)

    def test_공개화면은_내부검토를_제외하고_스크립트문자를_이스케이프한다(self):
        page=문서([{'장소명':'</script>','내부경고':'내부비밀','권역표시':{'중심':[35,128],'근거':'내부비밀'},
                  '다음이동':{'도보분':10,'출처':'내부비밀'},'이전연결없음':True}]).decode()
        self.assertNotIn('내부비밀',page)
        self.assertIn('\\u003c/script>',page)
        self.assertIn('"도보분": 10',page)
        self.assertIn('"이전연결없음": true',page)


def _페이지자료(html):
    import json
    raw=html.decode('utf-8').split('<script id="tourData" type="application/json">',1)[1].split('</script>',1)[0]
    return json.loads(raw)


class 하루미리보기자료시험(unittest.TestCase):
    def test_저녁후보에_앞뒤_도보분을_넣는다(self):
        from unittest.mock import patch
        from app.단계4_홍보검토.여행자식사 import 저녁목록
        course={'칸목록':[{'칸ID':'d','시간칸':'저녁','일차':1}],'식사목록':[]}
        reports=[{'장소명':'원주통닭 (치킨 옵션)','이름':'원주통닭','치킨':True,'좌표':[35.8,128.5],'권역거리m':100,'오류':[],
                   '후보이동':[{'출발':'김광석길','도착':'원주통닭 (치킨 옵션)','분':12},{'출발':'원주통닭 (치킨 옵션)','도착':'동성로','분':8}]}]
        with patch('app.단계3_코스검토.식사선택.후보목록',return_value=reports):
            c=저녁목록(course,{})[0]['candidates'][0]
        self.assertEqual((c['walk'],c['night']),(12,8))

    def test_산책_페이지는_저녁후보와_메모키와_장소소개를_담고_내부정보는_뺀다(self):
        import json
        일정=[{'순번':1,'일차':1,'장소명':'근대골목','시간칸':'오전','좌표':[35.8,128.5],'장소안내':{'소개':'근대 골목이에요.','출처URL':'https://x'},'검토메모':'비밀'},
              {'순번':2,'일차':1,'칸ID':'d','장소명':'자유식','시간칸':'저녁','식사권역':True}]
        저녁=[{'id':'d','day':1,'candidates':[{'id':'원주통닭','name':'원주통닭','chicken':True,'available':True,'walk':12,'night':8}]}]
        data=_페이지자료(문서(일정,저녁=저녁,메모키='haruharu:dinner:abc'))
        self.assertEqual(data['메모키'],'haruharu:dinner:abc')
        self.assertEqual(data['저녁'][0]['candidates'][0]['night'],8)
        self.assertEqual(data['일정'][0]['소개'],'근대 골목이에요.')
        self.assertNotIn('비밀',json.dumps(data,ensure_ascii=False))
        self.assertNotIn('출처URL',json.dumps(data,ensure_ascii=False))


if __name__=='__main__':unittest.main()
