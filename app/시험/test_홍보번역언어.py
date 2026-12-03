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

    def test_머리말_없이_첫줄이_제목인_번역도_나눈다(self):
        # 12/02 13:48 실제 AI 영어 결과: '제목 줄\n본문'. 안 나누면 캐릭터 지도 소개에 제목이 붙어 나왔다.
        s = {'장소': '대구광역시 중구 근대골목', '번역': [{'언어': '영어', '번역': 'Alley in Autumn\nWalk slowly.\nLook around.'}]}
        self.assertEqual(_원문(s, '영어권'), ('Alley in Autumn', 'Walk slowly.\nLook around.'))
        s['번역'][0]['번역'] = 'Only one paragraph.'
        self.assertEqual(_원문(s, '영어권'), ('Modern Cultural Alley', 'Only one paragraph.'))

    def test_캐릭터지도_소개에_제목이_붙지_않는다(self):
        # 공개 사본이 줄바꿈을 지우면 '제목 본문'이 붙어 여울이 소개에 나왔다(12/02 13:48 실제 AI).
        from app.시험.test_공개자료 import 공개자료시험
        from app.단계4_홍보검토.디자인 import 미리보기번역
        b = 공개자료시험().bundle()
        for s in b['장면']:
            s['번역'] = [{'언어': '영어', '번역': 'Title Line\nBody one. Body two.'}]
        소개 = [v['소개'] for v in 미리보기번역(b, '영어권').values() if v['소개']]
        self.assertTrue(소개)
        self.assertTrue(all(x == 'Body one. Body two.' for x in 소개), 소개)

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


class 짧은글자리시험(unittest.TestCase):
    """12/02 실제 AI: SNS 02 소개가 줄마다 자리보다 길어 4줄 → 공개 사본에서 빠졌다. 검사가 잡아 다시 쓰게 하고, 요청에 줄 길이를 알린다."""

    def test_자리보다_긴_소개는_검사에_걸린다(self):
        from app.단계4_홍보검토.홍보검사 import _홍보물문구검사
        긴 = {'홍보물문구': [{'홍보물': 'SNS 카드뉴스', '칸': '소개', '문구': '근대골목의 고즈넉한 풍경부터 밤공원의 은은한 빛까지.\n가을빛 물든 대구 중구를 1박 2일 동안 느긋하게 둘러보세요.',
                         '번역': {'영어': 'From modern alleyways to peaceful night park lights.\nExperience the autumn charm of Jung-gu, Daegu over 2 days.'}}]}
        문제 = _홍보물문구검사(긴)
        self.assertEqual(len([p for p in 문제 if '자리보다 김' in p]), 2)
        짧은 = {'홍보물문구': [{'홍보물': 'SNS 카드뉴스', '칸': '소개', '문구': '단풍 든 근대골목을 걷고\n밤에는 공원 불빛을 봐요',
                          '번역': {'영어': 'Walk the autumn alleys\nand see the park lights'}}]}
        self.assertEqual(_홍보물문구검사(짧은), [])

    def test_요청의_줄길이는_자리표에서_계산한다(self):
        from app.단계4_홍보검토.홍보검사 import 칸글자안내, 홍보물칸
        w, size, most = 홍보물칸['SNS 카드뉴스']['소개']
        self.assertIn(f'소개 {most}줄(줄마다 한국어 {int(w // size)}자', 칸글자안내())


class 식당상호번역시험(unittest.TestCase):
    """12/02 실제 AI(영어): '삼덕통닭 동성로점'을 'Samdeok Chicken Dongseong-ro Branch'로 뜻 번역 → 검사가 '동성로 거리 이름'으로 잘못 잡았다."""
    course = {'식사목록': [{'추천후보': ['대구광역시 중구 삼덕통닭 동성로점', '서문시장 주변']}]}

    def 문제(self, 번역, 언어='영어'):
        from app.단계4_홍보검토.홍보검사 import 내용검사
        promo = {'문구목록': [{'장면ID': '저녁-1', '제목': '저녁', '본문': '삼덕통닭 동성로점에서 저녁을 골라요.'}],
                 '번역목록': [{'장면ID': '저녁-1', '언어': 언어, '번역': 번역}]}
        return [p for p in 내용검사(promo, self.course) if '상호' in p or '용어집' in p]

    def test_상호를_뜻으로_옮기면_읽기_표기로_다시_쓰게_한다(self):
        문제 = self.문제('Dinner\nPick Samdeok Chicken Dongseong-ro Branch.')
        self.assertEqual(len(문제), 1, 문제)
        self.assertIn('Samdeoktongdak Dongseongnojeom', 문제[0])
        self.assertNotIn('Dongseong-ro Street', 문제[0])   # 상호 안 '동성로'는 거리 이름이 아니다

    def test_읽기_표기를_쓰면_통과한다(self):
        self.assertEqual(self.문제('Dinner\nPick 삼덕통닭 동성로점 (Samdeoktongdak Dongseongnojeom).'), [])
        self.assertEqual(self.문제('晚餐\n选择 Samdeok-tongdak Dongseongno-jeom。', '중국어 간체'), [])
        self.assertEqual(self.문제('夕食\nサムドクトンダク 東城路店で選びます。', '일본어'), [])

    def test_요청_안내는_주소를_빼고_화면과_같은_표기(self):
        from app.단계4_홍보검토.홍보검사 import 상호표기안내
        from app.단계4_홍보검토.낱말 import 식당이름들
        안내 = 상호표기안내(self.course, ['영어권'])
        self.assertEqual(안내, '삼덕통닭 동성로점 → 영어권 ' + 식당이름들('삼덕통닭 동성로점')['en'])


class 치킨용어집시험(unittest.TestCase):
    """12/04 사용자 "SEASONED FRIED CHICKEN 문구가 왜 들어가 있어야 하는 거야?": 용어집 '치킨 (양념치킨)' 줄은
    양념치킨 항목이라('치킨' 단독 항목 없음) 그냥 '치킨'에는 Seasoned Fried Chicken을 요구하지 않는다."""

    def 문제(self, 본문, 번역):
        from app.단계4_홍보검토.홍보검사 import 내용검사
        promo = {'문구목록': [{'장면ID': '저녁-1', '제목': '저녁', '본문': 본문}],
                 '번역목록': [{'장면ID': '저녁-1', '언어': '영어권', '번역': 번역}]}
        return [p for p in 내용검사(promo, {}) if '용어집' in p]

    def test_그냥_치킨은_Chicken으로_통과(self):
        self.assertEqual(self.문제('저녁은 치킨으로 골라요.', 'Dinner Pick chicken for dinner.'), [])

    def test_양념치킨이라고_쓰면_용어집_이름을_요구(self):
        문제 = self.문제('저녁은 양념치킨으로 골라요.', 'Dinner Pick chicken for dinner.')
        self.assertEqual(len(문제), 1, 문제)
        self.assertIn('Seasoned Fried Chicken', 문제[0])

    def test_막창은_그대로_돼지막창_이름을_요구(self):
        문제 = self.문제('막창 골목을 걸어요.', 'Walk the alley.')
        self.assertTrue(any('Grilled Pork Intestine' in p for p in 문제), 문제)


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


class 테마틀번역시험(unittest.TestCase):
    """12/03 사용자: 탑승권 SNS 영어판에 일본어 장소 이름·출처가 나오고, 테마 고정 글자는 한국어로 남았다."""

    def test_테마_틀이_쓰는_열쇠도_모두_표에_있다(self):
        keys = set()
        for 이름 in ('테마_탑승권.py', '테마_에디토리얼.py', '테마_여행계정.py', '테마_공통.py', '테마_인쇄.py'):
            tree = ast.parse((ROOT / 'app/단계4_홍보검토' / 이름).read_text(encoding='utf-8'))
            for n in ast.walk(tree):
                if not (isinstance(n, ast.Call) and n.args and isinstance(n.args[0], ast.Constant) and isinstance(n.args[0].value, str)):
                    continue
                f = n.func
                if (isinstance(f, ast.Name) and f.id == 'L') or (isinstance(f, ast.Subscript) and isinstance(f.slice, ast.Constant) and f.slice.value == 'L'):
                    keys.add(n.args[0].value)
        self.assertGreater(len(keys), 80)
        없는것 = sorted(k for k in keys if any('가' <= ch <= '힣' for ch in k) and not any(N.표()[묶음].get(k) for 묶음 in ('홍보물', '랜딩', '낱말')))
        self.assertEqual(없는것, [])

    def test_영어판_장소이름과_사진출처는_일본어가_아니다(self):
        from app.단계4_홍보검토.디자인 import _d이름, _d출처, _d조건, _외국곳
        c = _d조건({'조건': {'계절': '봄', '체류기간': '1박2일'}, '확인': {}}, '영어권')
        self.assertEqual(_d이름(c, '대구광역시 중구 근대골목'), 'Modern Cultural Alley')
        self.assertEqual(_d출처('사진: 대구광역시 · 공공누리 제1유형', c['code']), 'Photo: Daegu Metropolitan City · KOGL Type 1')
        self.assertEqual(_d출처('AI로 만든 이미지', 'ja'), 'AI生成イメージ')
        self.assertEqual(_외국곳('서문시장 주변', 'en'), 'Seomun Market area')
        self.assertIsNone(_외국곳('국채보상운동기념관', 'en'))   # 용어집 '미확인'은 지어내지 않고 한국어로 둔다
        일본어판 = _d조건({'조건': {}, '확인': {}}, '일본어')
        self.assertEqual(_d이름(일본어판, '대구광역시 중구 근대골목'), '大邱近代通り')


class 인쇄일본어시험(unittest.TestCase):
    """12/03: 탑승권·에디토리얼·여행계정 테마의 일본어 포스터·리플릿에 지역('중구')·사진 출처가 한글로 남던 문제."""

    def test_테마_포스터_리플릿_일본어판에_지역과_출처가_한글로_남지_않는다(self):
        import re
        from app.시험.test_홍보물문구 import 묶음
        from app.단계4_홍보검토.디자인 import 만들기
        from app.단계4_홍보검토 import 테마_공통
        한글 = re.compile(r'[가-힣]+')
        for tone in ['탑승권', '에디토리얼', '여행계정']:
            b = 묶음(종류=('포스터', '리플릿'))
            b['확인']['톤앤매너'] = tone
            for x in 만들기(b, 'http://localhost/tour?c=t', '일본어'):
                글 = re.sub(r'(href|src)="[^"]*"', '', x['svg'])
                with self.subTest(tone=tone, 종류=x['종류']):
                    self.assertNotIn('중구', 글)
                    self.assertNotIn('사진:', 글)
                    self.assertNotIn('공공누리', 글)
        self.assertEqual(테마_공통.지역글({'조건': {'지역': ['중구', '동구']}}, {'code': 'ja'}), '中区 · 東区')
        self.assertEqual(테마_공통.지역글({'조건': {'지역': '중구'}}), '중구')
