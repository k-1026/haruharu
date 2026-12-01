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

    def test_키가_없으면_분명히_알린다(self):
        with mock.patch.object(보행경로, '설정_읽기', return_value={}):
            with self.assertRaisesRegex(ValueError, 'TMAP_APP_KEY'):
                보행경로.TMAP묻기((35.8677, 128.5879), (35.8684, 128.589))


if __name__ == '__main__':
    unittest.main()
