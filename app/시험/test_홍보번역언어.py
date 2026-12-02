"""12/02 홍보물 번역 언어: '한국어가 아니면 일본어'로 그리던 문제를 막는 시험.

- 화면낱말표.json의 고정 글자는 일본어·영어·중국어 간체·번체 칸이 모두 차 있어야 한다.
- 디자인.py가 꺼내 쓰는 한국어 열쇠는 모두 낱말표에 있어야 한다(빠지면 외국어판에 한국어가 섞인다).
- 조건의 '영어권'과 AI 번역의 '영어'는 같은 언어로 본다.
"""
import ast
import unittest
from pathlib import Path

from app.단계4_홍보검토 import 낱말 as N
from app.단계4_홍보검토.디자인 import _원문, _v3조건, _v3칩

ROOT = Path(__file__).resolve().parents[2]


class 낱말표시험(unittest.TestCase):
    def test_모든_고정글자에_네_언어가_있다(self):
        for 묶음 in ('홍보물', '낱말'):
            for ko, 칸 in N.표()[묶음].items():
                for code in N.외국어:
                    self.assertTrue(칸.get(code), f'{묶음} "{ko}" {code} 빈칸')

    def test_디자인이_쓰는_열쇠가_모두_표에_있다(self):
        tree = ast.parse((ROOT / 'app/단계4_홍보검토/디자인.py').read_text(encoding='utf-8'))
        keys = set()

        def lits(n):
            if isinstance(n, ast.Constant) and isinstance(n.value, str):
                return [n.value]
            if isinstance(n, ast.IfExp):
                return lits(n.body) + lits(n.orelse)
            return []
        for n in ast.walk(tree):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in ('L', '말') and n.args:
                keys.update(lits(n.args[0]))
        self.assertGreater(len(keys), 60)
        없는것 = sorted(k for k in keys if k not in N.표()['홍보물'])
        self.assertEqual(없는것, [])

    def test_언어이름이_달라도_같은언어(self):
        self.assertEqual(N.언어코드('영어권'), 'en')
        self.assertTrue(N.같은언어('영어권', '영어'))
        self.assertEqual(N.언어코드('중국어 간체'), 'zh-Hans')
        self.assertEqual(N.언어코드('중국어 번체'), 'zh-Hant')
        self.assertFalse(N.같은언어('일본어', '영어'))

    def test_영어를_고르면_일본어가_아니라_영어(self):
        b = {'조건': {'계절': '가을', '체류기간': '1박2일'}}
        self.assertEqual(_v3칩(_v3조건(b, '영어권')), 'Daegu 2-day trip')
        self.assertEqual(_v3칩(_v3조건(b, '일본어')), '大邱 1泊2日の旅')
        self.assertEqual(_v3칩(_v3조건(b, '중국어 번체')), '大邱兩天一夜遊')
        self.assertEqual(_v3칩(_v3조건(b, '한국어')), '대구 1박 2일 여행')

    def test_영어_번역_제목과_본문을_나눈다(self):
        # 12/02 실제 AI 영어 결과 모양: '제목: … / 본문: …', 언어 이름은 '영어'
        s = {'장소': '대구광역시 중구 근대골목', '번역': [{'언어': '영어', '번역': '제목: Start in the alley / 본문: Walk slowly.'}]}
        self.assertEqual(_원문(s, '영어권'), ('Start in the alley', 'Walk slowly.'))
        # 번역이 없으면 한국어 주소 대신 용어집 장소 이름
        self.assertEqual(_원문({'장소': '대구광역시 중구 근대골목', '번역': []}, '영어권')[0], 'Modern Cultural Alley')

    def test_장소와_칸_이름(self):
        self.assertEqual(N.장소이름('서문시장', '중국어 간체'), '西门市场')
        self.assertEqual(N.장소이름('저녁 고르기 · 중구', '영어권'), 'Pick dinner · Jung-gu')
        self.assertEqual(N.장소이름('없는장소', '영어권', '없는장소'), '없는장소')  # 용어집에 없으면 지어내지 않는다
        self.assertEqual(N.코스이름('중구 가을 1박2일 여행', '영어권'), 'Jung-gu Autumn 2 Days, 1 Night Trip')
        self.assertEqual(N.코스이름('중구 가을 1박2일 여행', '일본어'), '中区・秋・1泊2日の旅')



class 새언어와_AI글시험(unittest.TestCase):
    def setUp(self):
        import shutil, tempfile
        self.옛경로 = N.표경로
        self.tmp = Path(tempfile.mkdtemp()) / '화면낱말표.json'
        shutil.copy(self.옛경로, self.tmp)
        N.표경로 = self.tmp
        N.표.cache_clear()

    def tearDown(self):
        N.표경로 = self.옛경로
        N.표.cache_clear()

    def test_새_언어는_AI가_한번_옮겨_표에_저장(self):
        import json
        빈 = N.빈칸('베트남어')
        self.assertIn('저녁 고르기', 빈['홍보물'])
        self.assertIn('베트남어', N.빈칸요청('베트남어'))
        답 = {'번역': {묶음: {ko: ('Chọn bữa tối' if ko == '저녁 고르기' else 'x' + ''.join(__import__('re').findall(r'\{[^}]+\}', ko.split('#')[0])))
                            for ko in 칸} for 묶음, 칸 in 빈.items()}}
        답['번역']['홍보물']['넘겨 보세요 '] = '한글 섞임'  # 걸러져야 함
        저장, 문제 = N.빈칸저장('베트남어', '```json\n' + json.dumps(답, ensure_ascii=False) + '\n```')
        self.assertIn('홍보물/넘겨 보세요 ', 문제)
        self.assertGreater(저장, 50)
        self.assertEqual(N.말('저녁 고르기', '베트남어'), 'Chọn bữa tối')
        self.assertEqual(N.표()['번역상태']['베트남어'], 'AI 초안 · 사람 확인 전')
        self.assertEqual(list(N.빈칸('베트남어')['홍보물']), ['넘겨 보세요 '])  # 다음엔 빈 칸만 다시
        self.assertEqual(N.빈칸('영어권'), {})  # 이미 찬 언어는 AI를 부르지 않는다


class 말풍선과_소개시험(unittest.TestCase):
    def test_번역_말풍선을_외국어판에(self):
        from app.단계4_홍보검토.디자인 import _말풍선
        s = {'문구': {'말풍선': {'포롱이': '와!', '여울이': '1932년 건물이야.'}},
             '번역': [{'언어': '영어', '번역': 'x', '말풍선': {'포롱이': 'Wow!', '여울이': 'Built in 1932.'}}]}
        self.assertEqual(_말풍선(s, '영어권'), {'포롱이': 'Wow!', '여울이': 'Built in 1932.'})
        self.assertEqual(_말풍선(s, '일본어'), {})  # 일본어 번역이 없으면 캐릭터만
        self.assertEqual(_말풍선(s, '한국어')['포롱이'], '와!')

    def test_말풍선_번역_검사(self):
        from app.단계4_홍보검토.홍보검사 import 내용검사
        promo = {'문구목록': [], '번역목록': [{'장면ID': '낮-1', '언어': '영어', '번역': 'x', '말풍선': {'포롱이': '와 Wow'}}]}
        self.assertTrue(any('말풍선 번역에 한글' in p for p in 내용검사(promo, {})))

    def test_SNS_소개는_AI글_없으면_예전_두줄(self):
        from app.단계4_홍보검토.디자인 import _SNS소개
        import xml.etree.ElementTree as ET
        b = {'조건': {'계절': '가을', '체류기간': '1박2일'}, '홍보물문구': []}
        글 = lambda root: ' '.join(t.text or '' for t in root.iter() if t.tag.endswith('text'))
        self.assertIn('Follow Porong & Yeouri', 글(_SNS소개(b, '영어권')))
        b['홍보물문구'] = [{'홍보물': 'SNS 카드뉴스', '칸': '소개', '글': {'한국어': '단풍 든 근대골목을 걸어요', '영어': 'Walk the autumn alleys'}}]
        self.assertIn('Walk the autumn alleys', 글(_SNS소개(b, '영어권')))
        self.assertIn('단풍 든 근대골목을 걸어요', 글(_SNS소개(b, '한국어')))


class 식당상호로마자시험(unittest.TestCase):
    """12/02 사용자 결정: 영어·중국어 화면 식당 이름 = 국문 상호 + (로마자 읽기). 손으로 적지 않고 국어 로마자 표기법 규칙으로."""

    def test_표준_표기와_같게_읽는다(self):
        for ko, roman in [('원주통닭', 'Wonjutongdak'), ('국일따로국밥', 'Gugilttarogukbap'), ('신라', 'Silla'),
                          ('종로', 'Jongno'), ('독립문', 'Dongnimmun'), ('한라산', 'Hallasan'), ('설날', 'Seollal'),
                          ('삼덕통닭 동성로점', 'Samdeoktongdak Dongseongnojeom')]:
            self.assertEqual(N.로마자(ko), roman, ko)

    def test_국문_상호를_앞에_두고_읽기를_붙인다(self):
        self.assertEqual(N.식당이름들('원주통닭'), {'en': '원주통닭 (Wonjutongdak)', 'zh-Hans': '원주통닭（Wonjutongdak）',
                                               'zh-Hant': '원주통닭（Wonjutongdak）'})
        self.assertEqual(N.식당이름들('Cafe A'), {})  # 한글이 없으면 그대로 쓴다
        self.assertEqual(N.로마자('원주통닭(본점)'), 'Wonjutongdak(bonjeom)')  # 한글 뒤 괄호에서 멈추지 않음
        self.assertEqual(N.로마자('카페B'), 'KapeB')


class 화면언어단추시험(unittest.TestCase):
    """12/02 사용자 결정: 1단계에서 영어권을 골랐으면 관광객 화면·캐릭터 지도 단추는 한국어·English만(일본어를 늘 켜지 않음)."""

    def test_고른_언어만_켠다(self):
        from app.단계4_홍보검토.디자인 import 화면언어들
        self.assertEqual(화면언어들({'언어': ['한국어', '영어권']}), ['ko', 'en'])
        self.assertEqual(화면언어들({'언어': ['한국어', '일본어']}), ['ko', 'ja'])
        self.assertEqual(화면언어들({'언어': ['한국어']}), ['ko'])

    def test_캐릭터지도_글자는_네_언어_칸이_다_있다(self):
        표 = N.표()['캐릭터지도']
        self.assertGreater(len(표), 50)
        빈칸 = [k for k, v in 표.items() for code in ('en', 'zh-Hans', 'zh-Hant') if not v.get(code)]
        self.assertEqual(빈칸, [])
        # 화면 코드(tour-map.js)가 L('한국어', …)로 부르는 글은 표에 열쇠가 있어야 영어·중국어로 바뀐다.
        import re
        js = (Path(__file__).resolve().parents[1] / '담당자화면/tour-map.js').read_text(encoding='utf-8')
        쓰는글 = set(re.findall(r"L\('([^']+)'", js)) - {'b.text'}
        self.assertEqual(sorted(쓰는글 - set(표)), [])

    def test_캐릭터지도_문서에_언어목록과_글자를_넘긴다(self):
        import json
        from app.서버.코스산책 import 문서
        page = 문서([], 언어들=['ko', 'en'], 번역={'en': {'a': {'이름': 'Modern Alley', '소개': ''}}},
                  글자={'en': {'하루 미리보기': 'Day preview'}}).decode()
        data = json.loads(page.split('type="application/json">', 1)[1].split('</script>', 1)[0])
        self.assertEqual(data['언어들'], ['ko', 'en'])
        self.assertEqual(data['번역']['en']['a']['이름'], 'Modern Alley')
        self.assertEqual(data['글자']['en']['하루 미리보기'], 'Day preview')
        self.assertEqual(data['일본어'], {})


if __name__ == '__main__':
    unittest.main()
