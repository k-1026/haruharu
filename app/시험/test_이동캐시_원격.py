"""이동캐시의 Supabase 읽기·내보내기 시험. 실제 네트워크는 부르지 않는다."""
import csv
import io
import json
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock

from app.단계3_코스검토 import 이동캐시


class _응답(io.BytesIO):
    def __enter__(self): return self
    def __exit__(self, *a): return False


class 원격읽기시험(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup)
        self.파일 = Path(d.name) / 'c.json'
        이동캐시._원격.update({'시각': 0.0, '행': {}})
        self.addCleanup(lambda: 이동캐시._원격.update({'시각': 0.0, '행': {}}))

    def _설정(self, **값):
        return mock.patch('app.공통.설정.설정_읽기', return_value=값)

    def test_설정이_없으면_원격을_부르지_않는다(self):
        with self._설정(), mock.patch('urllib.request.urlopen', side_effect=AssertionError('네트워크')):
            self.assertIsNone(이동캐시.읽기('가', '나', 파일=self.파일))

    def test_로컬에_없으면_supabase_표를_읽는다(self):
        행 = [{'from_place': '가', 'to_place': '나', 'walk_min': 8, 'distance_m': 416, 'method': 'OSM 거리×1.2',
              'computed_at': datetime.now().astimezone().isoformat(), 'check_status': '자동'}]
        설정 = dict(HARUHARU_STORE='supabase', SUPABASE_URL='https://x.supabase.co', SUPABASE_ANON_KEY='k')
        with self._설정(**설정), mock.patch('urllib.request.urlopen',
                                          return_value=_응답(json.dumps(행).encode())) as 열기:
            self.assertEqual(이동캐시.읽기('가', '나', 파일=self.파일)['도보분'], 8)
            self.assertEqual(이동캐시.읽기('가', '나', 파일=self.파일)['거리m'], 416)
            self.assertEqual(열기.call_count, 1)  # 10분 동안 다시 부르지 않음
            self.assertIn('/rest/v1/travel_auto', 열기.call_args[0][0].full_url)

    def test_서버전용_키만_있어도_같은_스위치로_읽는다(self):
        설정 = dict(HARUHARU_STORE='supabase', SUPABASE_URL='https://x.supabase.co', SUPABASE_SECRET_KEY='s')
        with self._설정(**설정), mock.patch('urllib.request.urlopen', return_value=_응답(b'[]')) as 열기:
            self.assertIsNone(이동캐시.읽기('가', '나', 파일=self.파일))
            self.assertEqual(열기.call_args[0][0].get_header('Apikey'), 's')

    def test_원격이_실패해도_멈추지_않고_미확인(self):
        설정 = dict(HARUHARU_STORE='supabase', SUPABASE_URL='https://x.supabase.co', SUPABASE_ANON_KEY='k')
        with self._설정(**설정), mock.patch('urllib.request.urlopen', side_effect=OSError('끊김')):
            self.assertIsNone(이동캐시.읽기('가', '나', 파일=self.파일))

    def test_내보내기는_원격표_칸과_확인권장을_쓴다(self):
        이동캐시.쓰기('가', '나', 8, 416, 파일=self.파일)
        이동캐시.쓰기('가', '다', 20, 1100, 파일=self.파일)
        out = self.파일.with_name('t.csv')
        self.assertEqual(이동캐시.내보내기(out, 파일=self.파일), 2)
        rows = list(csv.DictReader(out.open(encoding='utf-8')))
        self.assertEqual(list(rows[0]), 이동캐시.머리)
        self.assertEqual([(r['to_place'], r['check_status']) for r in rows], [('나', '자동'), ('다', '확인 권장')])


if __name__ == '__main__':
    unittest.main()
