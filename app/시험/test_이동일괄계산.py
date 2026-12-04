import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


class 이동일괄계산시험(unittest.TestCase):
    def setUp(self):
        from app.단계3_코스검토 import 이동캐시
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup)
        p=patch.object(이동캐시,'기본파일',Path(d.name)/'c.json');p.start();self.addCleanup(p.stop)
        self.places=[{'장소명':'관광A','코스칸':'낮'},{'장소명':'식당B','코스칸':'저녁'},{'장소명':'식당C','코스칸':'점심·저녁'},
                     {'장소명':'밤D','코스칸':'밤'},{'장소명':'실내E','코스칸':'대체(실내)'},{'장소명':'점심F','코스칸':'점심'}]

    def test_저녁식당_앞뒤_구간만_고르고_공식값이나_저장값이_있으면_뺀다(self):
        from app.단계3_코스검토 import 이동일괄계산,이동캐시
        이동캐시.쓰기('식당B','밤D',9,600,파일=이동캐시.기본파일)
        공식={('관광A','식당C')}
        pairs=이동일괄계산.빈구간(self.places,공식있음=lambda a,b:(a,b) in 공식)
        self.assertIn(('관광A','식당B'),pairs);self.assertIn(('식당C','실내E'),pairs)
        self.assertNotIn(('식당B','밤D'),pairs);self.assertNotIn(('관광A','식당C'),pairs)
        self.assertFalse(any('점심F' in p for p in pairs))

    def test_일괄계산은_좌표가_있는_구간만_계산해_저장하고_요약을_돌려준다(self):
        from app.단계3_코스검토 import 이동일괄계산,이동캐시
        def fake(stops,cache,**k):
            from app.단계3_코스검토.도로경로 import 키
            a,b=stops[0]['좌표'],stops[1]['좌표'];return {'routes':{키(a,b):{'distance':1000,'points':[a,b]}}}
        위치={'관광A':(35.80,128.50),'식당B':(35.81,128.51)}
        r=이동일괄계산.일괄계산([('관광A','식당B'),('관광A','없는곳')],위치=위치.get,수집=fake,설정={})
        self.assertEqual((r['계산'],r['위치없음'],r['실패']),(1,1,0))
        self.assertEqual(이동캐시.읽기('관광A','식당B',파일=이동캐시.기본파일)['도보분'],18)

    def test_배포모드에서는_일괄계산을_하지_않는다(self):
        from app.단계3_코스검토 import 이동일괄계산
        with self.assertRaisesRegex(ValueError,'꺼져'):
            이동일괄계산.일괄계산([('관광A','식당B')],위치=lambda n:None,수집=None,설정={'HARUHARU_TRAVEL_AUTOCALC':'off'})


if __name__=='__main__':unittest.main()
