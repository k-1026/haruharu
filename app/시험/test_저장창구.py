import tempfile
import unittest
from pathlib import Path

from app.공통 import 저장창구


class 저장창구시험(unittest.TestCase):
    def test_json_쓰고_읽기(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / '가' / '나.json'
            저장창구.쓰기_json(p, {'코스': '대구'})
            self.assertEqual(저장창구.읽기_json(p), {'코스': '대구'})
            self.assertEqual([x.name for x in p.parent.iterdir()], ['나.json'])  # 임시 파일 안 남음

    def test_없으면_기본값(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / '없음.json'
            self.assertEqual(저장창구.읽기_json(p, 기본={'오류': []}), {'오류': []})
            self.assertFalse(저장창구.있음(p))
            with self.assertRaises(FileNotFoundError):
                저장창구.읽기_json(p)

    def test_글(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / '결과.md'
            저장창구.쓰기_글(p, '첫 줄', 안전=False)
            self.assertEqual(저장창구.읽기_글(p), '첫 줄')


if __name__ == '__main__':
    unittest.main()
