import unittest
from app.서버.코스산책 import 문서


class 산책시험(unittest.TestCase):
    def test_관광객은_공유엔진과_별도정보카드를_사용하고_권역의_공개필드만_전달한다(self):
        rows=[{'순번':1,'시간칸':'점심','일차':1,'장소명':'점심 자유시간',
               '자유권역':{'이름':'관광지 주변','중심':[35,128],'설명':'내부 검토 비밀','근거ID':'R123'}}]
        page=문서(rows).decode()
        self.assertIn('/plan/tour-map.js',page)
        self.assertIn('/plan/map-model.js',page)
        self.assertIn('id="tourRest"',page)
        self.assertIn('id="tourNext"',page)
        self.assertIn('"이름": "관광지 주변"',page)
        self.assertNotIn('내부 검토 비밀',page)
        self.assertNotIn('R123',page)
        self.assertNotIn('position:absolute',page)

    def test_공개화면은_내부검토를_제외하고_스크립트문자를_이스케이프한다(self):
        page=문서([{'장소명':'</script>','내부경고':'내부비밀','권역표시':{'중심':[35,128],'근거':'내부비밀'},
                  '다음이동':{'도보분':10,'출처':'내부비밀'},'이전연결없음':True}]).decode()
        self.assertNotIn('내부비밀',page)
        self.assertIn('\\u003c/script>',page)
        self.assertIn('"도보분": 10',page)
        self.assertIn('"이전연결없음": true',page)


if __name__=='__main__':unittest.main()
