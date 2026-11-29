import unittest
from app.단계3_코스검토.도보판정 import 도보판정, 묶음판정


class 도보판정시험(unittest.TestCase):
    def test_경계값(self):
        self.assertEqual(도보판정(15)['단계'],'통과')
        self.assertEqual(도보판정(16)['단계'],'주의')
        self.assertEqual(도보판정(20)['단계'],'주의')
        self.assertEqual(도보판정(21)['단계'],'대중교통 확인 필요')
        self.assertEqual(도보판정(None)['단계'],'미확인')
        self.assertEqual(도보판정(0)['단계'],'통과')
        self.assertEqual(도보판정(True)['단계'],'미확인')
        self.assertEqual(도보판정(-3)['단계'],'미확인')
        self.assertEqual(도보판정(16)['문구'],'걸어서 16분 · 조금 걸어요')

    def test_가족은_주의구간을_경고로(self):
        self.assertEqual(도보판정(18,가족=True)['단계'],'경고')
        self.assertEqual(도보판정(15,가족=True)['단계'],'통과')
        self.assertEqual(도보판정(21,가족=True)['단계'],'대중교통 확인 필요')

    def test_묶음은_가장_먼_후보(self):
        r=묶음판정({'원주통닭':8,'삼덕통닭':15,'국일따로국밥':3})
        self.assertEqual((r['최대분'],r['가장먼후보'],r['단계']),(15,'삼덕통닭','통과'))
        r=묶음판정({'원주통닭':16,'뉴욕통닭':5})
        self.assertEqual((r['단계'],r['가장먼후보']),('주의','원주통닭'))

    def test_미확인이_섞이면_통과아님(self):
        r=묶음판정({'원주통닭':8,'봉산찜갈비':None})
        self.assertEqual(r['단계'],'미확인')
        self.assertEqual(r['미확인후보'],['봉산찜갈비'])
        self.assertEqual(r['최대분'],8)
        r=묶음판정({'원주통닭':24,'봉산찜갈비':None})
        self.assertEqual(r['단계'],'대중교통 확인 필요')
        self.assertEqual(묶음판정({'a':None})['최대분'],None)
        self.assertEqual(묶음판정({})['단계'],'미확인')


def _코스(다음일정='대구 동성로거리',기준='원주통닭 (치킨 옵션)'):
    return {'칸목록':[{'칸ID':'d','시간칸':'저녁','일차':1,'장소명':기준,'시각':{'값':'19:00'},'종료시각':{'값':'20:30'}},
                    {'칸ID':'n','시간칸':'밤','일차':1,'장소명':다음일정,'시각':{'값':'21:00'}}],
            '식사목록':[{'칸ID':'d','식사기준장소':기준}]}


class 자동도보계산시험(unittest.TestCase):
    def _넣기(self,a,b,distance):
        from app.단계3_코스검토 import 식사선택
        from app.단계3_코스검토.도로경로 import 키
        pa,pb=식사선택.위치(a),식사선택.위치(b)
        식사선택.추가경로[키(pa,pb)]={'points':[list(pa),list(pb)],'distance':distance,'snapDistances':[5,30],'durationSeconds':600}
        self.addCleanup(식사선택.추가경로.clear)
        return 식사선택.구간(a,b)

    def test_자동계산은_거리기준_1_2배(self):
        leg=self._넣기('원주통닭 (치킨 옵션)','계산성당',1000)
        self.assertEqual(leg['분'],18)
        self.assertEqual(leg['시간근거'],'자동 계산(OSM 거리×1.2)')
        self.assertTrue(leg['사람확인'])

    def test_보유이동표가_자동값보다_우선(self):
        leg=self._넣기('국일따로국밥','국채보상운동기념도서관 4층 인문자료실',2000)
        self.assertEqual(leg['분'],15)
        self.assertFalse(leg['사람확인'])


class 저녁비교시험(unittest.TestCase):
    def test_삼덕_저녁비교_익일마감_충돌없음(self):
        from app.단계3_코스검토.식사선택 import 비교
        r=비교(_코스(),'d','삼덕통닭 동성로점 (치킨 옵션)',{})
        self.assertNotIn('식사 시간과 영업시간 충돌',r['오류'])
        self.assertNotIn('영업시간 상세 확인 필요',r['확인필요'])


class 판정연결시험(unittest.TestCase):
    def test_이동안내에_판정(self):
        from app.단계3_코스검토.장소정보 import 이동안내
        self.assertEqual(이동안내('국일따로국밥','국채보상운동기념도서관 4층 인문자료실')['판정']['단계'],'통과')
        self.assertEqual(이동안내('뉴욕통닭 (치킨 옵션)','국채보상운동기념공원')['판정']['단계'],'대중교통 확인 필요')
        self.assertEqual(이동안내('국일따로국밥','국채보상운동기념도서관 4층 인문자료실')['도보기준분'],20)

    def test_묶음이동판정_가장먼후보(self):
        from app.단계3_코스검토.식사선택 import 묶음이동판정
        names=['원주통닭 (치킨 옵션)','삼덕통닭 동성로점 (치킨 옵션)','국일따로국밥']
        r=묶음이동판정(_코스(),'d',names,{})
        self.assertEqual(r['다음일정'],'대구 동성로거리')
        self.assertEqual((r['판정']['최대분'],r['판정']['가장먼후보'],r['판정']['단계']),(15,'삼덕통닭 동성로점 (치킨 옵션)','통과'))
        r=묶음이동판정(_코스(),'d',names+['김해통닭 (치킨 옵션)'],{})
        self.assertEqual(r['판정']['단계'],'대중교통 확인 필요')

    def test_가족조건은_비교판정에_반영(self):
        from app.단계3_코스검토.식사선택 import 비교
        r=비교(_코스('경상감영공원'),'d','삼덕통닭 동성로점 (치킨 옵션)',{'동행':'가족'})
        leg=r['후보이동'][-1]
        self.assertEqual((leg['분'],leg['판정']['단계']),(19,'경고'))
        r=비교(_코스('경상감영공원'),'d','삼덕통닭 동성로점 (치킨 옵션)',{'동행':'친구'})
        self.assertEqual(r['후보이동'][-1]['판정']['단계'],'주의')


if __name__=='__main__':
    unittest.main()
