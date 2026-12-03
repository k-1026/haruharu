import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest import mock

from app.단계3_코스검토 import 보행경로


def 응답():
    return {'type': 'FeatureCollection', 'features': [
        {'type': 'Feature', 'geometry': {'type': 'Point', 'coordinates': [128.5879, 35.8677]},
         'properties': {'pointType': 'SP', 'totalDistance': 120, 'totalTime': 95}},
        {'type': 'Feature', 'geometry': {'type': 'LineString', 'coordinates': [[128.5879, 35.8677], [128.5885, 35.8680]]}, 'properties': {}},
        {'type': 'Feature', 'geometry': {'type': 'LineString', 'coordinates': [[128.5885, 35.8680], [128.5890, 35.8684]]}, 'properties': {}}]}


class 보행경로시험(unittest.TestCase):
    def test_TMAP_경도위도를_위도경도로_바꾸고_겹친점은_한번만(self):
        길 = 보행경로.길정리(응답())
        self.assertEqual(길['points'], [[35.8677, 128.5879], [35.868, 128.5885], [35.8684, 128.589]])
        self.assertEqual((길['distance'], 길['durationSeconds']), (120, 95))

    def test_선이_없으면_오류(self):
        with self.assertRaises(ValueError):
            보행경로.길정리({'features': []})

    def test_한번_받은_길은_저장하고_다시_묻지_않는다(self):
        물음 = []
        with TemporaryDirectory() as d:
            파일 = Path(d) / 'tmap.json'
            묻기 = lambda a, b: 물음.append((a, b)) or 응답()
            첫째 = 보행경로.보행경로((35.8677, 128.5879), (35.8684, 128.589), 묻기, 파일)
            둘째 = 보행경로.보행경로((35.8677, 128.5879), (35.8684, 128.589), 묻기, 파일)
            저장 = json.loads(파일.read_text(encoding='utf-8'))
        self.assertEqual(len(물음), 1)
        self.assertEqual(첫째['points'], 둘째['points'])
        self.assertEqual(첫째['source'], 'TMAP 보행자 경로안내')
        self.assertIn('35.867700,128.587900;35.868400,128.589000', 저장)

    def test_대구밖이나_틀린_좌표는_받지_않는다(self):
        self.assertEqual(보행경로.좌표읽기('35.8677,128.5879'), (35.8677, 128.5879))
        for 글 in ['37.5,127.0', 'abc', '35.8', '', 'nan,128.5']:
            with self.assertRaises(ValueError):
                보행경로.좌표읽기(글)

    def test_파일에_없는_길은_supabase_표에서_찾는다(self):
        행 = {'route_key': '35.867700,128.587900;35.868400,128.589000', 'from_lat': 35.8677, 'from_lng': 128.5879,
              'to_lat': 35.8684, 'to_lng': 128.589, 'points': [[35.8677, 128.5879], [35.8684, 128.589]],
              'distance_m': 120, 'duration_s': 95, 'source': 'TMAP 보행자 경로안내', 'fetched_at': '2026-12-01T15:00:00+09:00'}
        설정 = {'HARUHARU_STORE': 'supabase', 'SUPABASE_URL': 'https://x.supabase.co', 'SUPABASE_SECRET_KEY': 'k'}
        with TemporaryDirectory() as d, \
             mock.patch.object(보행경로, '저장파일_기본', Path(d) / '없음.json'), \
             mock.patch.object(보행경로, '설정_읽기', return_value=설정), \
             mock.patch.dict(보행경로._원격, {'시각': 0.0, '길': {}}), \
             mock.patch.object(보행경로, '_원격요청', return_value=[행]) as 요청:
            첫째 = 보행경로.저장된길((35.8677, 128.5879), (35.8684, 128.589))
            둘째 = 보행경로.저장된길((35.8677, 128.5879), (35.8684, 128.589))
        self.assertEqual(첫째['points'], 행['points'])
        self.assertEqual((첫째['distance'], 첫째['durationSeconds']), (120, 95))
        self.assertEqual(요청.call_count, 1)  # 10분 동안은 다시 읽지 않는다
        self.assertEqual(둘째, 첫째)

    def test_새로_물은_길은_supabase에도_올린다(self):
        설정 = {'HARUHARU_STORE': 'supabase', 'SUPABASE_URL': 'https://x.supabase.co', 'SUPABASE_SECRET_KEY': 'k'}
        올림 = []
        with TemporaryDirectory() as d, \
             mock.patch.object(보행경로, '저장파일_기본', Path(d) / 'tmap.json'), \
             mock.patch.object(보행경로, '설정_읽기', return_value=설정), \
             mock.patch.dict(보행경로._원격, {'시각': 9e18, '길': {}}), \
             mock.patch.object(보행경로, '_원격올리기', side_effect=lambda rows, conf=None: 올림.extend(rows) or len(rows)), \
             mock.patch.object(보행경로.threading, 'Thread', side_effect=lambda target, **k: mock.Mock(start=target)):
            보행경로.보행경로((35.8677, 128.5879), (35.8684, 128.589), lambda a, b: 응답())
        self.assertEqual(len(올림), 1)
        self.assertEqual(올림[0]['route_key'], '35.867700,128.587900;35.868400,128.589000')
        self.assertEqual((올림[0]['from_lat'], 올림[0]['to_lng'], 올림[0]['duration_s']), (35.8677, 128.589, 95))

    def test_supabase_설정이_없으면_원격을_보지_않는다(self):
        with TemporaryDirectory() as d, \
             mock.patch.object(보행경로, '저장파일_기본', Path(d) / '없음.json'), \
             mock.patch.object(보행경로, '설정_읽기', return_value={'HARUHARU_STORE': '파일'}), \
             mock.patch.object(보행경로, '_원격요청') as 요청:
            self.assertIsNone(보행경로.저장된길((35.8677, 128.5879), (35.8684, 128.589)))
        요청.assert_not_called()

    def test_키가_없으면_분명히_알린다(self):
        with mock.patch.object(보행경로, '설정_읽기', return_value={}):
            with self.assertRaisesRegex(ValueError, 'TMAP_APP_KEY'):
                보행경로.TMAP묻기((35.8677, 128.5879), (35.8684, 128.589))


if __name__ == '__main__':
    unittest.main()
