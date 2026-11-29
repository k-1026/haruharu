import json
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from app.단계3_코스검토 import 이동캐시


class 이동캐시시험(unittest.TestCase):
    def setUp(self):
        self.dir=tempfile.TemporaryDirectory();self.addCleanup(self.dir.cleanup)
        self.path=Path(self.dir.name)/'자동이동시간.json'

    def test_구간당_한줄로_덮어쓴다(self):
        이동캐시.쓰기('김광석길','삼덕통닭',18,1100,파일=self.path)
        이동캐시.쓰기('김광석길','삼덕통닭',19,1150,파일=self.path)
        rows=json.loads(self.path.read_text(encoding='utf-8'))['구간']
        self.assertEqual(len(rows),1)
        self.assertEqual(이동캐시.읽기('김광석길','삼덕통닭',파일=self.path)['도보분'],19)
        self.assertIsNone(이동캐시.읽기('삼덕통닭','김광석길',파일=self.path))

    def test_90일이_지나면_없는_것으로_본다(self):
        old=(datetime.now().astimezone()-timedelta(days=91)).isoformat(timespec='seconds')
        이동캐시.쓰기('가','나',10,600,파일=self.path,계산일=old)
        self.assertIsNone(이동캐시.읽기('가','나',파일=self.path))
        이동캐시.쓰기('가','다',10,600,파일=self.path)
        self.assertEqual(이동캐시.읽기('가','다',파일=self.path)['계산방식'],'OSM 거리×1.2')

    def test_잘못된_값은_저장하지_않는다(self):
        for m in [None,0,-1,True,float('nan')]:
            이동캐시.쓰기('가','나',m,600,파일=self.path)
        self.assertIsNone(이동캐시.읽기('가','나',파일=self.path))

    def test_자동계산_켜짐은_설정으로_끌수있다(self):
        self.assertTrue(이동캐시.자동계산({}))
        self.assertFalse(이동캐시.자동계산({'HARUHARU_TRAVEL_AUTOCALC':'off'}))


if __name__=='__main__':unittest.main()
