"""원격보관(기획 기록 Supabase 복사) 시험. 실제 네트워크 대신 가짜 표(사전)를 쓴다."""
import base64
import json
import tempfile
import unittest
import urllib.parse
from pathlib import Path
from unittest import mock

from app.공통 import 원격보관, 저장창구


class _가짜표:
    def __init__(self):
        self.행 = {}

    def __call__(self, 방법, 주소, 본문=None, 머리=None, 시간=60):
        이름, _, 물음 = 주소.partition('?')
        assert 이름 == 'run_files'
        q = dict(urllib.parse.parse_qsl(물음))
        if 방법 == 'POST':
            self.행[본문['path']] = dict(본문)
            return None
        if 방법 == 'DELETE':
            self.행.pop(q['path'][3:], None)
            return None
        if q.get('path', '').startswith('in.('):
            이름들 = json.loads('[' + q['path'][4:-1] + ']')
            return [dict(self.행[n]) for n in 이름들 if n in self.행]
        if 'path' in q:
            r = self.행.get(q['path'][3:])
            return [r] if r else []
        rows = sorted(self.행.values(), key=lambda r: r['path'])
        s = int(q.get('offset', 0)); n = int(q.get('limit', 1000))
        return [{'path': r['path'], 'size': r['size']} for r in rows[s:s + n]]


class 원격보관시험(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup)
        self.루트 = Path(d.name) / 'runs'
        self.표 = _가짜표()
        self.addCleanup(lambda: 원격보관._상태.update({'루트': None, '본것': {}}))
        p1 = mock.patch.object(원격보관, '_요청', self.표)
        p2 = mock.patch.object(원격보관, '_설정', return_value=('https://x.supabase.co', 'sb_secret_가짜'))
        p1.start(); p2.start(); self.addCleanup(p1.stop); self.addCleanup(p2.stop)

    def _켜기(self, **kw):
        self.assertTrue(원격보관.연결(self.루트, 둘러보기켜기=False, **kw))

    def test_설정이_없으면_꺼져서_파일만_쓴다(self):
        with mock.patch.object(원격보관, '_설정', return_value=None):
            self.assertFalse(원격보관.연결(self.루트, 둘러보기켜기=False))
        저장창구.쓰기_json(self.루트 / '기획' / 'a' / '기획기록.json', {'목표': '대구'})
        원격보관._줄.join()
        self.assertEqual(self.표.행, {})

    def test_저장하면_runs_안_파일만_복사된다(self):
        self._켜기()
        저장창구.쓰기_json(self.루트 / '기획' / 'a' / '기획기록.json', {'목표': '대구'})
        저장창구.쓰기_글(self.루트.parent / 'runs밖.md', '밖')
        원격보관._줄.join()
        self.assertEqual(list(self.표.행), ['기획/a/기획기록.json'])
        r = self.표.행['기획/a/기획기록.json']
        self.assertEqual((r['encoding'], '대구' in r['content']), ('utf8', True))

    def test_글이_아닌_파일은_base64로(self):
        self._켜기()
        저장창구.쓰기_바이트(self.루트 / '묶음.zip', b'\x00\xff\x10')
        원격보관._줄.join()
        r = self.표.행['묶음.zip']
        self.assertEqual((r['encoding'], base64.b64decode(r['content']), r['size']), ('base64', b'\x00\xff\x10', 3))

    def test_켜기_전_옛_기록은_올리지_않고_바뀌면_올린다(self):
        옛 = self.루트 / '20261201_1' / '01회차' / '1단계_결과.md'
        옛.parent.mkdir(parents=True); 옛.write_text('옛', encoding='utf-8')
        self._켜기()
        원격보관.둘러보기(); 원격보관._줄.join()
        self.assertEqual(self.표.행, {})
        옛.write_text('옛 고침, 길이 다름', encoding='utf-8')
        원격보관.둘러보기(); 원격보관._줄.join()
        self.assertIn('20261201_1/01회차/1단계_결과.md', self.표.행)

    def test_저장창구_밖에서_쓰고_지운_파일도_따라간다(self):
        self._켜기()
        p = self.루트 / '홍보_1' / '산출물.html'
        p.parent.mkdir(parents=True); p.write_text('<p>홍보</p>', encoding='utf-8')
        원격보관.둘러보기(); 원격보관._줄.join()
        self.assertIn('홍보_1/산출물.html', self.표.행)
        p.unlink()
        원격보관.둘러보기(); 원격보관._줄.join()
        self.assertNotIn('홍보_1/산출물.html', self.표.행)

    def test_켜질_때_없는_파일만_되살린다(self):
        self.표.행['기획/b/기획기록.json'] = {'path': '기획/b/기획기록.json', 'encoding': 'utf8', 'content': '{"목표": "원격"}', 'size': 1}
        self.표.행['있음.md'] = {'path': '있음.md', 'encoding': 'utf8', 'content': '원격판', 'size': 1}
        self.표.행['../밖.md'] = {'path': '../밖.md', 'encoding': 'utf8', 'content': '나쁨', 'size': 1}
        self.루트.mkdir(parents=True); (self.루트 / '있음.md').write_text('내 판', encoding='utf-8')
        self._켜기()
        self.assertEqual(저장창구.읽기_json(self.루트 / '기획' / 'b' / '기획기록.json'), {'목표': '원격'})
        self.assertEqual((self.루트 / '있음.md').read_text(encoding='utf-8'), '내 판')
        self.assertFalse((self.루트.parent / '밖.md').exists())
        self.assertEqual(원격보관.상태()['되살림'], 1)
        원격보관.둘러보기(); 원격보관._줄.join()  # 되살린 파일을 다시 올리지 않는다
        self.assertEqual(self.표.행['기획/b/기획기록.json']['size'], 1)

    def test_뒤에서_되살려도_파일이_생긴다(self):
        for i in range(120):  # 묶음(50개)을 여러 번 넘기게
            k = f'기획/c/{i}.md'
            self.표.행[k] = {'path': k, 'encoding': 'utf8', 'content': f'내용{i}', 'size': 1}
        self.assertTrue(원격보관.연결(self.루트, 둘러보기켜기=False, 뒤에서=True))
        for t in [t for t in __import__('threading').enumerate() if t.name == '원격보관-되살리기']:
            t.join(10)
        self.assertEqual((self.루트 / '기획' / 'c' / '119.md').read_text(encoding='utf-8'), '내용119')
        self.assertEqual(원격보관.상태()['되살림'], 120)

    def test_올리기가_실패해도_앱은_계속되고_다음에_다시_올린다(self):
        self._켜기()
        진짜 = self.표
        with mock.patch.object(원격보관, '_요청', side_effect=OSError('끊김')):
            저장창구.쓰기_글(self.루트 / 'a.md', '가')
            원격보관._줄.join()
        self.assertGreaterEqual(원격보관.상태()['오류'], 1)
        self.assertEqual(진짜.행, {})
        원격보관.둘러보기(); 원격보관._줄.join()
        self.assertIn('a.md', 진짜.행)

class 꺼진이유시험(unittest.TestCase):
    def _이유(self, **값):
        with mock.patch('app.공통.설정.설정_읽기', return_value=값):
            return 원격보관.꺼진이유()

    def test_이름만_알려주고_값은_숨긴다(self):
        self.assertEqual(self._이유(), [])
        self.assertEqual(self._이유(HARUHARU_STORE='supabase', SUPABASE_URL='https://x.supabase.co', SUPABASE_SECRET_KEY='sb_secret_abc'), [])
        이유 = self._이유(HARUHARU_STORE='Supabase ', SUPABASE_URL='x.supabase.co', SUPABASE_SECRET_KEY='sb_publishable_QQZZ')
        self.assertEqual(len(이유), 2)
        self.assertNotIn('QQZZ', ' '.join(이유))
        self.assertIn('HARUHARU_STORE 없음', self._이유(SUPABASE_URL='https://x', SUPABASE_SECRET_KEY='sb_secret_a'))


if __name__ == '__main__':
    unittest.main()
