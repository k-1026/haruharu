"""11/30 홍보물 종류별 짧은 글(SNS 표지·마지막 장·해시태그, 포스터 큰/작은 문장, 스탬프북 표지). 실제 AI를 부르지 않는다."""
import copy
import json
import unittest

from app.시험.test_홍보실행 import 코스, 입력2, 가짜홍보
from app.단계4_홍보검토.홍보검사 import 내용검사
from app.단계4_홍보검토.홍보실행 import 홍보실행
from app.단계4_홍보검토.디자인 import 만들기
from app.단계5_산출물.산출물 import 묶기
from app.단계5_산출물.공개자료 import 공개묶음


def 짧은글():
    return [
        {'홍보물': 'SNS 카드뉴스', '칸': '표지한줄', '문구': '골목에서 시작하는 하루', '번역': {'일본어': '路地から始まる一日'}, '사실근거': '연결문장'},
        {'홍보물': 'SNS 카드뉴스', '칸': '마지막한줄', '문구': '낮의 골목, 밤의 불빛까지', '번역': {'일본어': '昼の路地から夜の灯りまで'}, '사실근거': '연결문장'},
        {'홍보물': 'SNS 카드뉴스', '칸': '해시태그', '문구': ['#대구여행', '#근대골목', '#대구야경'], '번역': {'일본어': ['#大邱旅行', '#大邱近代通り']}, '사실근거': '연결문장'},
        {'홍보물': '포스터', '칸': '큰문장', '문구': '골목 끝에서 만나는 밤', '번역': {'일본어': '路地の先で出会う夜'}, '사실근거': '연결문장'},
        {'홍보물': '포스터', '칸': '작은문장', '문구': '근대골목을 걷고 저녁은 마음 가는 곳에서 골라요', '번역': {}, '사실근거': '연결문장'},
        {'홍보물': '스탬프 투어 북', '칸': '표지한줄', '문구': '나의 대구 하루 기록', '번역': {}, '사실근거': '연결문장'},
    ]


def 홍보(rows=None):
    h = json.loads(가짜홍보()('', '입력 JSON:\n' + json.dumps({'확정코스': 코스(), '담당자선택': {'코스이름': '골목 여행'}})).split('```json\n')[1].split('```')[0])
    if rows is not None:
        h['홍보물문구'] = rows
    return h


def 묶음(rows=None, 종류=('SNS 카드뉴스', '포스터', '스탬프 투어 북')):
    return 묶기(입력2()['조건'], 입력2(), 코스(), 홍보(rows), {'코스이름': '골목 여행', '홍보물': list(종류), '톤앤매너': 'A'})


class 검사시험(unittest.TestCase):
    def test_규칙에_맞는_짧은글은_통과한다(self):
        self.assertEqual([p for p in 내용검사(홍보(짧은글()), 코스(), 입력2()['근거목록']) if '홍보물문구' in p], [])

    def test_예전_결과처럼_칸이_없어도_문제가_아니다(self):
        self.assertEqual([p for p in 내용검사(홍보(), 코스()) if '홍보물문구' in p], [])

    def test_금지_해시태그_한글섞인_번역_없는칸_약속표현을_잡는다(self):
        rows = 짧은글()
        rows[2]['문구'] = ['#대구여행', '#치킨의수도', '#치킨최초', '#3대치킨']
        rows[2]['번역'] = {'일본어': ['#大邱旅行', '#チキンの首都']}
        rows[0]['번역'] = {'일본어': '골목から始まる'}
        rows[3]['문구'] = '식사 포함 골목 여행'
        rows.append({'홍보물': '스탬프 투어 북', '칸': '장면이름', '문구': '근대골목'})
        rows.append({'홍보물': '리플릿', '칸': '표지한줄', '문구': '리플릿 표지'})
        문제 = '\n'.join(내용검사(홍보(rows), 코스()))
        for 기대 in ['#치킨의수도', '#치킨최초', '#3대치킨', '#チキンの首都', '한글이 섞임', '식사·혜택', '스탬프 투어 북/장면이름', '리플릿/표지한줄']:
            self.assertIn(기대, 문제)
        self.assertNotIn('쓸 수 없는 해시태그 #대구여행', 문제)

    def test_해시태그는_3에서_5개(self):
        rows = 짧은글()
        rows[2]['문구'] = ['#대구여행']
        self.assertIn('홍보물문구: 해시태그는 3~5개', 내용검사(홍보(rows), 코스()))

    def test_짧은글의_사실근거도_출처ID_검사를_받는다(self):
        rows = 짧은글()
        rows[0]['사실근거'] = {'출처ID': '연結문장'}
        self.assertTrue(any('허용되지 않은 출처ID' in p for p in 내용검사(홍보(rows), 코스(), 입력2()['근거목록'])))


class 공개사본시험(unittest.TestCase):
    def test_공개사본은_근거를_빼고_자리에_안맞는_글은_기본문장으로_돌린다(self):
        rows = 짧은글()
        rows[3]['문구'] = '골목과 시장과 강변을 모두 지나 밤까지 이어지는 아주 긴 하루'  # 1줄 자리를 넘음
        rows[2]['문구'] = ['#대구여행', '#근대골목', '#대구맛집']
        b = 묶음(rows)
        원본 = copy.deepcopy(b)
        p = 공개묶음(b)
        self.assertEqual(b, 원본)  # 내부 묶음은 그대로
        self.assertNotIn('사실근거', json.dumps(p['홍보물문구'], ensure_ascii=False))
        칸 = {(r['홍보물'], r['칸']): r['글'] for r in p['홍보물문구']}
        self.assertNotIn('한국어', 칸.get(('포스터', '큰문장'), {}))
        self.assertEqual(칸[('포스터', '큰문장')]['일본어'], '路地の先で出会う夜')
        self.assertEqual(칸[('SNS 카드뉴스', '해시태그')]['한국어'], ['#대구여행', '#근대골목'])
        제외 = '\n'.join(p['_공개제외'])
        self.assertIn('포스터 큰문장 한국어: 자리에 맞지 않아 기본 문장 사용', 제외)
        self.assertIn('#대구맛집', 제외)


class 디자인시험(unittest.TestCase):
    def svg(self, 결과, 종류):
        return [x['svg'] for x in 결과 if x['종류'] == 종류]

    def test_짧은글이_고정문장_자리에_들어가고_SNS_마지막장이_생긴다(self):
        b = 묶음(짧은글())
        ko = 만들기(b, 'http://localhost/tour?c=t')
        기본 = 만들기(묶음(), 'http://localhost/tour?c=t')
        poster = self.svg(ko, '포스터')[0]
        self.assertIn('골목 끝에서 만나는 밤', poster)
        self.assertIn('근대골목을 걷고', poster)
        self.assertNotIn('대구의 밤도 함께', poster)
        sns = self.svg(ko, 'SNS 카드뉴스')
        self.assertIn('골목에서 시작하는 하루', sns[0])
        self.assertEqual(len(sns), len(self.svg(기본, 'SNS 카드뉴스')))  # 12/1 v3: 밤 엔딩은 늘 마지막 장, AI 글이 있으면 그 안에
        self.assertIn('낮의 골목, 밤의 불빛까지', sns[-1])
        self.assertIn('#대구여행 #근대골목 #대구야경', sns[-1])
        self.assertIn('나의 대구 하루 기록', self.svg(ko, '스탬프 투어 북')[0])
        for x in ko:
            self.assertNotIn('연결문장', x['svg'])

    def test_SNS는_예진_v3_순서로_그리고_점심은_카드가_없고_저녁카드는_실제_후보만(self):
        import re
        b = 묶음(짧은글(), 종류=('SNS 카드뉴스',))
        b['저녁후보'] = [{'day': 1, '이름': ['원주통닭', '산호찜갈비'],
                       '후보': [{'이름': '원주통닭', '치킨': True, '도보': 8, '멀다': False},
                              {'이름': '산호찜갈비', '치킨': False, '도보': None, '멀다': False}]}]
        sns = self.svg(만들기(b, 'http://localhost/tour?c=t'), 'SNS 카드뉴스')
        글 = [re.sub(r'href="data:[^"]*"', '', x) for x in sns]
        self.assertIn('낮부터 밤', 글[0])
        self.assertIn('이런 여행이에요', 글[1])
        self.assertIn('하루는 이렇게 흘러가요', 글[2])
        저녁 = [x for x in 글 if '저녁은 골라요' in x]
        self.assertEqual(len(저녁), 1)
        self.assertIn('원주통닭', 저녁[0])
        self.assertIn('대구 치킨', 저녁[0])
        self.assertIn('앞 일정에서 도보 약 8분', 저녁[0])
        self.assertIn('밤 산책까지', 글[-1])
        self.assertFalse(any('점심 자유시간' in x for x in 글))
        장소 = 글[3:-1]
        self.assertTrue(장소 and all('viewBox="0 0 1080 1350"' in x for x in sns))
        for x in 글:
            self.assertNotIn('QR', x)
            for 금지 in ['할인', '예약하세요', '혜택', '보상']:
                self.assertNotIn(금지, x)

    def test_SNS_표지는_가을만_단풍사진을_붙이고_사진마다_출처를_적는다(self):
        # 12/1 여행 다이어리 디자인: 표지에 폴라로이드 사진(가을이면 단풍 + 코스 장소 사진, 두 장까지). 출처는 사진 아래 여백에.
        import re
        b = 묶음(짧은글(), 종류=('SNS 카드뉴스',))
        b['조건'] = {**b['조건'], '계절': '여름'}
        cover = self.svg(만들기(b, 'http://localhost/tour?c=t'), 'SNS 카드뉴스')[0]
        self.assertIn('여름 대구,', cover)
        self.assertNotIn('대구광역시 남구', cover)  # 단풍 사진(고산골) 출처가 없어야 한다
        b['조건'] = {**b['조건'], '계절': '가을'}
        cover = self.svg(만들기(b, 'http://localhost/tour?c=t'), 'SNS 카드뉴스')[0]
        self.assertIn('대구광역시 남구', cover)
        사진 = len(re.findall(r'<image href="data:image/(?:jpeg|webp)', cover)) - 2  # 포롱이 그림 · 머리띠 얼굴 빼기
        출처 = len(re.findall(r'>사진: ', cover))
        self.assertTrue(1 <= 사진 <= 2)
        self.assertEqual(사진, 출처)

    def test_SNS_사진없는_장소는_남색_빈바탕이_아니라_캐릭터_폴라로이드(self):
        from app.단계4_홍보검토.디자인 import _SNS장소
        import xml.etree.ElementTree as ET
        b = 묶음(짧은글(), 종류=('SNS 카드뉴스',))
        scene = {'시간칸': '낮', '장소': '사진없는 시험 장소', '문구': {'제목': '시험 제목', '본문': '시험 본문', '말풍선': {'여울이': '시험 말풍선이야.'}}}
        svg = ET.tostring(_SNS장소(b, scene, '한국어', {'일차': 1, '시각': '낮', '머무는시간': 60}), encoding='unicode')
        self.assertIn('#f1f0ec', svg)          # 다이어리 = 연한 회색 종이
        self.assertIn('#ffc93c', svg)          # 노란 폴라로이드 칸
        self.assertIn('image/webp', svg)       # 캐릭터 그림
        self.assertNotIn('사진:', svg)         # 사진이 없으니 출처도 없다
        for 글 in ['시험 제목', '시험 본문', '시험 말풍선이야.', '머무는 시간', '약 60분']:
            self.assertIn(글, svg)

    def test_SNS는_톤앤매너대로_종이색이_바뀐다(self):
        # 12/1 밤 팀장: 다이어리(A · A+B · C)와 밤 잡지(B) 두 가지만. 첫 rect가 종이 바탕.
        import re
        def 바탕(톤):
            b = 묶음(짧은글(), 종류=('SNS 카드뉴스',))
            b['확인'] = {**b['확인'], '톤앤매너': 톤}
            b['저녁후보'] = [{'day': 1, '후보': [{'이름': '원주통닭', '치킨': True}]}]
            return [re.search(r'<rect width="1080" height="1350" fill="([^"]+)"', x)[1] for x in self.svg(만들기(b, 'http://localhost/tour?c=t'), 'SNS 카드뉴스')]
        self.assertEqual(set(바탕('A')), {'#f1f0ec'})  # 크림 대신 연한 회색
        self.assertEqual(set(바탕('B')), {'#141414'})  # 남색 대신 검정
        self.assertEqual(set(바탕('C')), {'#f1f0ec'})  # C도 다이어리
        self.assertEqual(set(바탕('A+B')), {'#f1f0ec'})  # 한 묶음 한 테마: A+B도 다이어리(크림) 하나로

    def test_SNS_캐릭터는_줄이고_소개는_코스사진_저녁은_고정말풍선_없음(self):
        # 12/1 밤 팀장: 캐릭터가 모든 장에 나올 필요는 없다 → 소개는 코스 사진(출처), 저녁은 후보만, 장소는 말풍선 있을 때만.
        import re
        b = 묶음(짧은글(), 종류=('SNS 카드뉴스',))
        b['저녁후보'] = [{'day': 1, '후보': [{'이름': '원주통닭', '치킨': True, '도보': 8}]}]
        글 = [re.sub(r'href="data:[^"]*"', '', x) for x in self.svg(만들기(b, 'http://localhost/tour?c=t'), 'SNS 카드뉴스')]
        저녁 = next(x for x in 글 if '저녁은 골라요' in x)
        self.assertNotIn('킁킁', 저녁)
        소개 = self.svg(만들기(b, 'http://localhost/tour?c=t'), 'SNS 카드뉴스')[1]
        사진 = len(re.findall(r'href="data:image/jpeg', 소개))
        그림 = len(re.findall(r'href="data:image/webp', 소개))  # 머리띠 얼굴 1 + 캐릭터
        self.assertEqual(그림, 1 if 사진 else 2)          # 코스 사진이 있으면 캐릭터는 빠진다
        self.assertEqual(사진, len(re.findall(r'>사진: ', 소개)))  # 사진마다 출처

    def test_SNS는_1박2일_일정과_장마다_머리띠_장번호(self):
        import re
        b = 묶음(짧은글(), 종류=('SNS 카드뉴스',))
        sns = [re.sub(r'href="data:[^"]*"', '', x) for x in self.svg(만들기(b, 'http://localhost/tour?c=t'), 'SNS 카드뉴스')]
        for i, x in enumerate(sns):
            self.assertIn('포롱이와 여울이의', x)
            if i:
                self.assertIn(f'{i + 1} / {len(sns)}', x)

    def test_SNS_일본어판_말풍선은_AI_번역을_쓰고_없으면_캐릭터만(self):
        from app.단계4_홍보검토.디자인 import _SNS장소
        import xml.etree.ElementTree as ET
        b = 묶음(짧은글(), 종류=('SNS 카드뉴스',))
        scene = {'시간칸': '낮', '장소': '사진없는 시험 장소', '문구': {'제목': '제목', '본문': '본문', '말풍선': {'여울이': '시험 말풍선이야.'}},
                 '번역': [{'언어': '일본어', '번역': 'タイトル：題 本文：本文', '말풍선': {'여울이': 'テストの吹き出しだよ。'}}]}
        svg = ET.tostring(_SNS장소(b, scene, '일본어', {'일차': 1, '시각': '낮'}), encoding='unicode')
        self.assertIn('テストの吹き出しだよ。', svg)
        self.assertNotIn('시험 말풍선이야.', svg)
        scene['번역'][0].pop('말풍선')
        svg = ET.tostring(_SNS장소(b, scene, '일본어', {'일차': 1, '시각': '낮'}), encoding='unicode')
        self.assertNotIn('시험 말풍선이야.', svg)  # 번역이 없으면 한국어를 대신 넣지 않는다

    def test_말풍선_번역은_공개사본에_남고_한글이_섞이면_검사에_걸린다(self):
        h = 홍보(짧은글())
        for t in h.get('번역목록', []):
            t['말풍선'] = {'여울이': '한글 섞인 吹き出し'}
        self.assertTrue(any('번역 말풍선에 한글이 섞임' in p for p in 내용검사(h, 코스())))
        for t in h.get('번역목록', []):
            t['말풍선'] = '포롱이: 글'
        self.assertTrue(any('번역 말풍선 형식' in p for p in 내용검사(h, 코스())))
        # 공개 사본: 원문 말풍선이 있는 캐릭터의 번역만 남는다
        b = 묶음(짧은글(), 종류=('SNS 카드뉴스',))
        scene = next(s for s in b['장면'] if s.get('번역') and s.get('문구'))
        who = '여울이'
        scene['문구']['말풍선'] = {'여울이': '사실 한 줄이야.'}
        scene['번역'][0]['말풍선'] = {who: '吹き出し', '포롱이': '原文がないので消える'}
        p = 공개묶음(b)
        out = next(s for s in p['장면'] if s.get('장면ID') == scene['장면ID'])
        self.assertEqual(out['번역'][0]['말풍선'], {who: '吹き出し'})

    def test_일본어는_번역을_쓰고_번역이_없으면_예전_문장을_쓴다(self):
        ja = 만들기(묶음(짧은글()), 'http://localhost/tour?c=t', '일본어')
        poster = self.svg(ja, '포스터')[0]
        self.assertIn('路地の先で出会う夜', poster)
        self.assertNotIn('근대골목을 걷고', poster)  # 작은문장은 일본어 번역이 없어 비움
        self.assertIn('#大邱旅行 #大邱近代通り', self.svg(ja, 'SNS 카드뉴스')[-1])
        self.assertIn('大邱の昼と夜に出会う', self.svg(ja, '스탬프 투어 북')[0])  # 스탬프북 v2 일본어 기본 문장

    def test_스탬프북은_v2_두면으로_실제코스를_그리고_스탬프는_밤칸만(self):
        b = 묶음(짧은글(), 종류=('스탬프 투어 북',))
        b['저녁후보'] = [{'day': 1, '이름': ['원주통닭', '산호찜갈비']}]
        pages = self.svg(만들기(b, 'http://localhost/tour?c=t'), '스탬프 투어 북')
        self.assertEqual(len(pages), 2)
        left, right = pages
        self.assertIn('대구 탐험 스탬프북', left)
        self.assertIn('근대골목', left)
        self.assertIn('그림 지도예요', left)
        self.assertIn('다녀온 곳 체크', right)
        self.assertIn('1 근대골목', right)          # 낮 장소는 체크 칸
        self.assertIn('이 코스에는 야간', right)  # 시험 코스에는 밤 칸이 없음(문장은 두 줄로 나뉨)
        self.assertIn('원주통닭', right)
        self.assertIn('다른 곳 :', right)
        import re
        for page in pages:
            글자 = re.sub(r'href="data:[^"]*"', '', page)  # 그림 데이터 안의 우연한 글자는 빼고 본다
            self.assertNotIn('QR', 글자)
            self.assertNotIn('crispEdges', page)
            for 금지 in ['할인', '예약하세요', '혜택', '보상']:
                self.assertNotIn(금지, page)

    def test_해시태그는_태그_중간에서_줄을_바꾸지_않는다(self):
        from app.단계4_홍보검토.디자인 import 태그줄, _줄
        tags = ['#大邱中区', '#秋の旅', '#1泊2日', '#大邱近代通り', '#東城路']  # 11/30 실제 AI 결과
        text = 태그줄(tags, 364, 15)
        self.assertEqual(text.replace('\n', ' ').split(' '), tags)
        self.assertTrue(all(len(_줄(line, 364, 15)) == 1 for line in text.split('\n')))
        self.assertIn('\n#東城路', text)

    def test_짧은글이_없으면_예전과_같다(self):
        기본 = 만들기(묶음(), 'http://localhost/tour?c=t')
        self.assertIn('대구의 밤도 함께', self.svg(기본, '포스터')[0])
        self.assertIn('대구의 낮과 밤을 만나요', self.svg(기본, 'SNS 카드뉴스')[0])
        self.assertEqual(만들기(묶음([]), 'http://localhost/tour?c=t'), 기본)


class 요청시험(unittest.TestCase):
    확인 = {'톤앤매너': 'A', '홍보물': ['SNS 카드뉴스', '포스터'], '코스이름': '골목 여행'}

    def test_AI요청에_홍보물문구_규칙과_6_2칸이_들어간다(self):
        요청, _ = 홍보실행._요청(홍보실행, 코스(), 입력2(), self.확인)
        self.assertIn('- 홍보물문구:', 요청)
        self.assertIn('#치킨의수도', 요청)
        self.assertIn('| 홍보물문구 | 객체 목록 |', 요청)

    def test_나눠쓰기에서는_첫째날만_홍보물문구를_쓴다(self):
        c = 코스()
        c['칸목록'][1]['일차'] = 2
        첫째, _ = 홍보실행._요청(홍보실행, c, 입력2(), self.확인, 담당=(1, ['낮-1']))
        둘째, _ = 홍보실행._요청(홍보실행, c, 입력2(), self.확인, 담당=(2, ['저녁-1']))
        self.assertIn('홍보물문구도 전체 코스 기준으로 이 요청에서 씁니다', 첫째)
        self.assertIn('홍보물문구는 첫째 날 요청이 쓰므로 빈 목록으로 두세요', 둘째)


if __name__ == '__main__':
    unittest.main()
