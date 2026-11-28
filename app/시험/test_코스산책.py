import unittest
from app.서버.코스산책 import 문서


class 산책시험(unittest.TestCase):
    def test_공개화면은_내부검토를_제외하고_스크립트문자를_이스케이프한다(self):
        page=문서([{'장소명':'</script>','내부경고':'내부비밀','권역표시':{'중심':[35,128],'근거':'내부비밀'},
                  '다음이동':{'도보분':10,'출처':'내부비밀'},'이전연결없음':True}]).decode()
        self.assertNotIn('내부비밀',page)
        self.assertIn('\\u003c/script>',page)
        self.assertIn('"도보분": 10',page)
        self.assertIn('"이전연결없음": true',page)


if __name__=='__main__':unittest.main()
