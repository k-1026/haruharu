"""최종 산출물 → 메일(Resend) 보내기 시험(12/02). 실제 Resend·AI를 부르지 않는다(가짜 응답)."""
import base64
import json
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from app.공통 import 기획기록 as 기록모듈
from app.공통.기획실행 import 기획실행
from app.서버.관리자실행 import 코스시험
from app.서버.관리자조회 import 결과저장소
from app.단계5_산출물 import 메일보내기 as 메일
from app.단계4_홍보검토.홍보실행 import 홍보실행
from app.시험.test_홍보실행 import 시험id, 코스, 입력2, 가짜홍보


class 가짜Resend:
    def __init__(self, status=200, data=None):
        self.status, self.data, self.body = status, data if data is not None else {'id': 'mail-1'}, None

    def __call__(self, key, body):
        self.key, self.body = key, body
        return self.status, self.data


class 메일모듈시험(unittest.TestCase):
    def test_받는사람은_쉼표로_나누고_중복을_뺀다(self):
        self.assertEqual(메일.받는사람('a@x.kr, b@y.kr;a@x.kr'), ['a@x.kr', 'b@y.kr'])
        with self.assertRaisesRegex(ValueError, '모양'):
            메일.받는사람('a@x.kr, 이상한주소')
        with self.assertRaisesRegex(ValueError, '적어'):
            메일.받는사람(' , ')
        with self.assertRaisesRegex(ValueError, '10명'):
            메일.받는사람([f'u{i}@x.kr' for i in range(11)])

    def test_열쇠가_없으면_보내지_않는다(self):
        fake = 가짜Resend()
        with self.assertRaisesRegex(ValueError, 'RESEND_API_KEY'):
            메일.보내기('', 'a <a@x.kr>', ['b@y.kr'], '제목', '<p>x</p>', [('a.html', b'x')], fake)
        self.assertIsNone(fake.body)

    def test_시험주소_거절은_쉬운_안내로(self):
        fake = 가짜Resend(403, {'message': 'You can only send testing emails to your own email address'})
        with self.assertRaisesRegex(ValueError, '본인 메일로만'):
            메일.보내기('k', 메일.시험보내는곳, ['b@y.kr'], '제목', '<p>x</p>', [('a.html', b'x')], fake)

    def test_무료메일_보내는주소는_쉬운_안내로(self):
        self.assertTrue(메일.무료메일인가('나 <me@gmail.com>'))
        self.assertFalse(메일.무료메일인가(메일.시험보내는곳))
        fake = 가짜Resend(403, {'message': 'The gmail.com domain is not verified. Please, add and verify your domain'})
        with self.assertRaisesRegex(ValueError, '무료 메일 주소는'):
            메일.보내기('k', '나 <me@gmail.com>', ['b@y.kr'], '제목', '<p>x</p>', [('a.html', b'x')], fake)

    def test_본문은_메모를_안전하게_넣는다(self):
        html = 메일.본문('골목 <여행>', ['결재 파일'], '<script>x</script>')
        self.assertNotIn('<script>', html)
        self.assertIn('골목 &lt;여행&gt;', html)


class 메일연결시험(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.runs = Path(self.tmp.name) / 'runs'
        폴더 = self.runs / 시험id
        폴더.mkdir(parents=True)
        (폴더 / '3단계_입력.json').write_text(json.dumps(입력2(), ensure_ascii=False), encoding='utf-8')
        (폴더 / '통합시험_상태.json').write_text('{}', encoding='utf-8')
        기록 = 기록모듈.새_기록(입력2()['조건'], '사람:시험', 기록id=시험id.split('/')[-1])
        기록모듈.추가(기록, '코스안', {'안id': 'A', '버전': 1, '코스': 코스()}, '에이전트:코스')
        기록모듈.저장(기록, self.runs)

    def tearDown(self):
        self.tmp.cleanup()

    def 홍보(self, 산출물=True):
        값 = {'시험id': 시험id, '안id': 'A', '버전': 1, '코스이름': '골목 여행', '톤앤매너': 'A', '홍보물': ['SNS 카드뉴스'], '확인동의': True}
        s = 홍보실행(기획실행(코스시험(결과저장소(self.runs))), 가짜홍보())
        s.코스확정(값)
        hid = s.시작(값)['홍보id']
        for _ in range(100):
            if s.상태(hid)['상태'] != '진행중':
                break
            time.sleep(0.05)
        if 산출물:
            s.산출물({'홍보id': hid, '홍보확인': True, '표현처리': {k: '그대로둠' for k in s.결과(hid)['필터키']}})
        return s, hid

    def test_산출물_전에는_보낼_수_없다(self):
        s, hid = self.홍보(산출물=False)
        with self.assertRaisesRegex(ValueError, '최종 산출물을 만든 뒤'):
            s.메일미리보기(hid)

    def test_미리보기는_첨부_크기만_주고_열쇠는_주지_않는다(self):
        s, hid = self.홍보()
        with mock.patch.object(메일, '설정', return_value=('비밀열쇠', 메일.시험보내는곳)):
            p = s.메일미리보기(hid)
        self.assertTrue(p['연결됨'])
        self.assertTrue(p['시험주소'])
        self.assertEqual([f['키'] for f in p['첨부']], ['결재', '제안서', '홍보물', '디자인'])
        self.assertTrue(all(f['크기'] > 0 for f in p['첨부']))
        self.assertNotIn('비밀열쇠', json.dumps(p, ensure_ascii=False))

    def test_고른_파일만_첨부해_보낸다(self):
        s, hid = self.홍보()
        fake = 가짜Resend()
        with mock.patch.object(메일, '설정', return_value=('k', 'a <a@x.kr>')):
            out = s.메일보내기({'홍보id': hid, '받는사람': ['b@y.kr'], '제목': '', '메모': '검토 부탁',
                             '첨부': ['결재', '제안서']}, 요청=fake)
        self.assertEqual(out['받는사람'], ['b@y.kr'])
        self.assertEqual(out['첨부'], ['결재 파일', '제안서'])
        names = [a['filename'] for a in fake.body['attachments']]
        self.assertEqual(len(names), 2)
        self.assertTrue(names[0].endswith('결재파일.docx') and names[1].endswith('제안서.docx'))
        self.assertIn('골목 여행', fake.body['subject'])
        self.assertIn('검토 부탁', fake.body['html'])
        self.assertTrue(base64.b64decode(fake.body['attachments'][0]['content']).startswith(b'PK'))   # Word(.docx)

    def test_워드는_결재란이_맨위이고_고쳐쓸_수_있는_파일이다(self):
        import io, zipfile
        s, hid = self.홍보()
        z = zipfile.ZipFile(io.BytesIO(s.문서워드(hid, '결재')))
        doc = z.read('word/document.xml').decode('utf-8')
        self.assertIn('word/footer1.xml', z.namelist())
        self.assertLess(doc.index('결재</w:t>'), doc.index('결재 파일</w:t>'))   # 결재란 → 제목
        self.assertIn('기획명', doc)
        self.assertIn('골목 여행', doc)
        self.assertIn('제안 대상', zipfile.ZipFile(io.BytesIO(s.문서워드(hid, '제안서'))).read('word/document.xml').decode('utf-8'))
        with self.assertRaisesRegex(ValueError, 'Word로는'):
            s.문서워드(hid, '홍보물')

    def test_파일을_안_고르면_거절(self):
        s, hid = self.홍보()
        with self.assertRaisesRegex(ValueError, '하나 이상'):
            s.메일보내기({'홍보id': hid, '받는사람': ['b@y.kr'], '첨부': []}, 요청=가짜Resend())


if __name__ == '__main__':
    unittest.main()
