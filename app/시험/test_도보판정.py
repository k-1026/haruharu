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

    def test_사람확인전_API수집_도보값은_판정에_쓰지않는다(self):
        # ODsay 수집·직선거리 추정값은 담당자 화면 참고용. 판정은 수기 이동표 → OSM 거리 순서를 지킨다.
        from unittest.mock import patch
        api={'도보분':29,'대중교통분':10,'상태':'API수집','도보추정':True,'출처':'ODsay API','확인일':'2026-11-30'}
        with patch('app.단계3_코스검토.식사선택.이동안내',return_value=api):
            leg=self._넣기('원주통닭 (치킨 옵션)','계산성당',1000)
        self.assertEqual((leg['분'],leg['시간근거']),(18,'자동 계산(OSM 거리×1.2)'))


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


class 저장창구연결시험(unittest.TestCase):
    def setUp(self):
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        from app.단계3_코스검토 import 이동캐시
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup)
        p=patch.object(이동캐시,'기본파일',Path(d.name)/'c.json');p.start();self.addCleanup(p.stop)
        from app.단계3_코스검토 import 식사선택 as _m
        q=patch.object(_m,'_캐시',return_value={});q.start();self.addCleanup(q.stop)

    def test_공식값도_경로도_없으면_저장창구의_자동값을_쓴다(self):
        from app.단계3_코스검토 import 식사선택,이동캐시
        이동캐시.쓰기('김해통닭 (치킨 옵션)','계산성당',14,800,파일=이동캐시.기본파일)
        leg=식사선택.구간('김해통닭 (치킨 옵션)','계산성당')
        self.assertEqual((leg['분'],leg['시간근거'],leg['사람확인']),(14,'자동 계산(OSM 거리×1.2)',True))

    def test_코스의_긴_장소이름으로도_저장창구_값을_찾는다(self):
        from app.단계3_코스검토 import 식사선택,이동캐시
        이동캐시.쓰기('국채보상운동기념관','삼덕통닭 동성로점 (치킨 옵션)',8,416,파일=이동캐시.기본파일)
        leg=식사선택.구간('대구광역시 중구 국채보상운동기념관','삼덕통닭 동성로점 (치킨 옵션)')
        self.assertEqual(leg['분'],8)

    def test_배포모드에서는_경로보완이_외부_길찾기를_부르지_않는다(self):
        from unittest.mock import patch
        from app.단계3_코스검토 import 식사선택
        with patch('app.단계3_코스검토.도로경로.경로수집',side_effect=AssertionError('외부 호출')),patch.dict('os.environ',{'HARUHARU_TRAVEL_AUTOCALC':'off'}):
            식사선택.경로보완(_코스(),'d','삼덕통닭 동성로점 (치킨 옵션)',{})

    def test_경로보완은_계산한_값을_저장창구에_남긴다(self):
        from unittest.mock import patch
        from app.단계3_코스검토 import 식사선택,이동캐시
        from app.단계3_코스검토.도로경로 import 키
        def fake(stops,cache,**k):
            a,b=stops[0]['좌표'],stops[1]['좌표']
            return {'routes':{키(a,b):{'points':[a,b],'distance':1000,'snapDistances':[3,4],'durationSeconds':600}}}
        with patch('app.단계3_코스검토.도로경로.경로수집',side_effect=fake),patch.dict('os.environ',{'HARUHARU_TRAVEL_AUTOCALC':'on'}):
            식사선택.경로보완(_코스('계산성당'),'d','삼덕통닭 동성로점 (치킨 옵션)',{})
        식사선택.추가경로.clear()
        self.assertEqual(이동캐시.읽기('삼덕통닭 동성로점 (치킨 옵션)','계산성당',파일=이동캐시.기본파일)['도보분'],18)


def _시각코스(다음시각,종류='가정',다음='경상감영공원'):
    return {'칸목록':[{'칸ID':'d','시간칸':'저녁','일차':1,'장소명':'원주통닭 (치킨 옵션)','시각':{'값':'18:00','종류':'가정'},'종료시각':{'값':'19:00','종류':'가정'}},
                    {'칸ID':'n','시간칸':'밤','일차':1,'장소명':다음,'시각':{'값':다음시각,'종류':종류}}],
            '식사목록':[{'칸ID':'d','식사기준장소':'원주통닭 (치킨 옵션)'}]}


class 가정시각시험(unittest.TestCase):
    def test_다음_일정이_가정_시각이면_오류대신_뒤로_미룬다고_안내한다(self):
        from app.단계3_코스검토.식사선택 import 비교
        r=비교(_시각코스('19:05'),'d','삼덕통닭 동성로점 (치킨 옵션)',{})
        self.assertNotIn('다음 일정 시작까지 이동시간 부족',r['오류'])
        self.assertTrue(any('늦게 시작' in w for w in r['확인필요']),r['확인필요'])

    def test_다음_일정이_확정_시각이면_그대로_오류다(self):
        from app.단계3_코스검토.식사선택 import 비교
        r=비교(_시각코스('19:05','확정'),'d','삼덕통닭 동성로점 (치킨 옵션)',{})
        self.assertIn('다음 일정 시작까지 이동시간 부족',r['오류'])

    def test_미뤄도_다음_장소_운영이_끝나면_오류다(self):
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        from app.단계3_코스검토 import 이동캐시
        from app.단계3_코스검토.식사선택 import 비교
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup)
        p=patch.object(이동캐시,'기본파일',Path(d.name)/'c.json');p.start();self.addCleanup(p.stop)
        이동캐시.쓰기('삼덕통닭 동성로점 (치킨 옵션)','서문시장 야시장',39,2500,파일=이동캐시.기본파일)
        late=_시각코스('22:50',다음='서문시장 야시장');late['칸목록'][0]['종료시각']={'값':'22:45','종류':'가정'};late['칸목록'][0]['시각']={'값':'21:45','종류':'가정'}
        r=비교(late,'d','삼덕통닭 동성로점 (치킨 옵션)',{})
        self.assertIn('다음 일정 운영 종료 후 도착',r['오류'])


if __name__=='__main__':
    unittest.main()
