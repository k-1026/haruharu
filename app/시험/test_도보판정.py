import unittest
from app.단계3_코스검토.도보판정 import 도보판정, 묶음판정


class 도보판정시험(unittest.TestCase):
    def test_경계값(self):
        self.assertEqual(도보판정(15)['단계'],'통과')
        self.assertEqual(도보판정(16)['단계'],'주의')
        self.assertEqual(도보판정(20)['단계'],'주의')
        self.assertEqual(도보판정(21)['단계'],'대중교통 확인 필요')
        self.assertEqual(도보판정(None)['단계'],'미확인')
        self.assertEqual(도보판정(0)['단계'],'통과')
        self.assertEqual(도보판정(True)['단계'],'미확인')
        self.assertEqual(도보판정(-3)['단계'],'미확인')
        self.assertEqual(도보판정(16)['문구'],'걸어서 16분 · 조금 걸어요')

    def test_가족은_주의구간을_경고로(self):
        self.assertEqual(도보판정(18,가족=True)['단계'],'경고')
        self.assertEqual(도보판정(15,가족=True)['단계'],'통과')
        self.assertEqual(도보판정(21,가족=True)['단계'],'대중교통 확인 필요')

    def test_묶음은_가장_먼_후보(self):
        r=묶음판정({'원주통닭':8,'삼덕통닭':15,'국일따로국밥':3})
        self.assertEqual((r['최대분'],r['가장먼후보'],r['단계']),(15,'삼덕통닭','통과'))
        r=묶음판정({'원주통닭':16,'뉴욕통닭':5})
        self.assertEqual((r['단계'],r['가장먼후보']),('주의','원주통닭'))

    def test_미확인이_섞이면_통과아님(self):
        r=묶음판정({'원주통닭':8,'봉산찜갈비':None})
        self.assertEqual(r['단계'],'미확인')
        self.assertEqual(r['미확인후보'],['봉산찜갈비'])
        self.assertEqual(r['최대분'],8)
        r=묶음판정({'원주통닭':24,'봉산찜갈비':None})
        self.assertEqual(r['단계'],'대중교통 확인 필요')
        self.assertEqual(묶음판정({'a':None})['최대분'],None)
        self.assertEqual(묶음판정({})['단계'],'미확인')


if __name__=='__main__':
    unittest.main()
