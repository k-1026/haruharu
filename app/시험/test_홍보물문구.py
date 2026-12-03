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

    def test_리플릿은_저녁_고르기_상세면이_없고_코스줄에는_남는다(self):
        # 12/02 사용자(홍보물 담당): 리플릿 저녁 고르기 상세 면은 뺀다. '코스 한눈에 보기' 줄은 남긴다.
        import re
        b = 묶음(짧은글(), 종류=('리플릿',))
        글 = ''.join(re.sub(r'href="data:[^"]*"', '', p['svg']) for p in 만들기(b, 'http://localhost/tour?c=t') if p['종류'] == '리플릿')
        self.assertIn('저녁 고르기 · 동성로', 글)          # 코스 한눈에 보기
        self.assertNotIn('· 1일차 · 저녁 · ', 글)          # 저녁 상세 면 머리말 없음
        self.assertIn('01 · 1일차 · ', 글)                # 남은 상세 면 번호는 1부터

    def test_SNS는_표지_소개_장소_밤엔딩_순서이고_저녁후보와_점심카드는_없다(self):
        # 12/1 밤 팀장: 저녁 후보(식당 이름)는 SNS에 넣지 않는다. 점심 자유시간 · 숙박은 카드 없음.
        # 12/1 디자인 담당: 일정 장은 소개 장에 합친다. 소개에 지도 미리 보기는 넣지 않는다.
        import re
        b = 묶음(짧은글(), 종류=('SNS 카드뉴스',))
        b['저녁후보'] = [{'day': 1, '이름': ['원주통닭', '산호찜갈비'],
                       '후보': [{'이름': '원주통닭', '치킨': True, '도보': 8, '멀다': False},
                              {'이름': '산호찜갈비', '치킨': False, '도보': None, '멀다': False}]}]
        sns = self.svg(만들기(b, 'http://localhost/tour?c=t'), 'SNS 카드뉴스')
        글 = [re.sub(r'href="data:[^"]*"|url\(data:[^)]*\)', '', x) for x in sns]  # 사진 · 글꼴 데이터는 빼고 글만 본다
        self.assertIn('대구를 걷다', 글[0])  # 12/02 시안 3번 일러스트 표지
        self.assertIn('이런 여행이에요', 글[1])
        for 있음 in ['고르기', '저녁 · 밤 산책', '후보 중에 골라요', '근대골목', '각자 골라 결제']:
            self.assertIn(있음, 글[1])
        self.assertIn('밤 산책까지', 글[-1])
        for x in 글:
            for 없음 in ['하루는 이렇게 흘러가요', '1박 2일, 이렇게 흘러가요', '미리 보는 것', '캐릭터 지도']:
                self.assertNotIn(없음, x)
            self.assertNotIn('원주통닭', x)
            self.assertNotIn('산호찜갈비', x)
            self.assertNotIn('저녁은 골라요', x)
            self.assertNotIn('QR', x)
            for 금지 in ['할인', '예약하세요', '혜택', '보상']:
                self.assertNotIn(금지, x)
        self.assertTrue(all('viewBox="0 0 1080 1350"' in x for x in sns))

    def test_SNS_표지는_가을만_단풍사진을_쓰고_사진마다_출처를_적는다(self):
        # 일러스트가 없을 때(톤 B · 파일 없음)의 예전 표지. 톤 B로 일러스트를 끈다.
        import re
        b = 묶음(짧은글(), 종류=('SNS 카드뉴스',))
        b['확인'] = {**b['확인'], '톤앤매너': 'B'}
        b['조건'] = {**b['조건'], '계절': '여름'}
        cover = self.svg(만들기(b, 'http://localhost/tour?c=t'), 'SNS 카드뉴스')[0]
        self.assertIn('여름 대구,', cover)
        self.assertNotIn('대구광역시 남구', cover)  # 단풍 사진(고산골) 출처가 없어야 한다
        b['조건'] = {**b['조건'], '계절': '가을'}
        cover = self.svg(만들기(b, 'http://localhost/tour?c=t'), 'SNS 카드뉴스')[0]
        self.assertIn('대구광역시 남구', cover)
        사진 = len(re.findall(r'href="data:image/jpeg', cover))
        self.assertEqual(사진, 1)
        self.assertEqual(사진, len(re.findall(r'>사진: ', cover)))

    def test_SNS_표지_일러스트가_있으면_새_제목_톤B는_예전_표지(self):
        # 12/02 예진 시안 3번: 일러스트 파일이 있을 때만 '오늘, 대구를 걷다'. 일러스트엔 출처 띠 · 포롱이 스티커가 없다.
        from unittest import mock
        from app.단계4_홍보검토 import 디자인
        원래 = 디자인._원본사진
        가짜 = lambda name: 'data:image/png;base64,ILLUSTxx' if name.startswith('표지_일러스트') else 원래(name)  # noqa: E731
        b = 묶음(짧은글(), 종류=('SNS 카드뉴스',))
        with mock.patch.object(디자인, '_원본사진', 가짜):
            cover = self.svg(만들기(b, 'http://localhost/tour?c=t'), 'SNS 카드뉴스')[0]
            for 글 in ['오늘,', '대구를 걷다', '골목의 시간부터 시장의 온기까지', 'data:image/png;base64,ILLUSTxx', 'AI로 만든 이미지']:
                self.assertIn(글, cover)
            self.assertNotIn('사진:', cover)
            ja = self.svg(만들기(b, 'http://localhost/tour?c=t', '일본어'), 'SNS 카드뉴스')[0]
            for 글 in ['今日、', '大邱を歩く', '路地の時間から市場のぬくもりまで', 'AI生成イメージ']:
                self.assertIn(글, ja)
            b['확인'] = {**b['확인'], '톤앤매너': 'B'}
            cover = self.svg(만들기(b, 'http://localhost/tour?c=t'), 'SNS 카드뉴스')[0]
            self.assertNotIn('대구를 걷다', cover)
            self.assertNotIn('ILLUSTxx', cover)

    def test_SNS_표지_그림은_코스_첫_장소를_따르고_없으면_공통(self):
        from unittest import mock
        from app.단계4_홍보검토 import 디자인
        with mock.patch.object(디자인, '_원본사진', lambda name: name if name != '표지_일러스트_동성로.jpg' else None):
            고르기 = 디자인._표지그림
            self.assertEqual(고르기([{'장소': '청라언덕'}, {'장소': '서문시장'}]), '표지_일러스트_근대골목.jpg')
            self.assertEqual(고르기([{'장소': '저녁 고르기 · 권역'}, {'장소': '김광석 다시그리기길'}]), '표지_일러스트_김광석길.jpg')
            self.assertEqual(고르기([{'장소': '수성못'}]), '표지_일러스트_공통.jpg')
            self.assertEqual(고르기([{'장소': '동성로'}]), '표지_일러스트_공통.jpg')  # 파일이 없으면 공통

    def test_SNS_톤_A_B_C_AB는_서로_다르게_그린다(self):
        # 12/02 사용자 승인: A+B 낮→밤 · B 모두 밤 · A 낮/노을만(별랜턴 없음) · C 옅은 하늘(장식 없음) + 큰 정보 칩
        def 그리기(tone):
            b = 묶음(짧은글(), 종류=('SNS 카드뉴스',))
            b['확인'] = {**b['확인'], '톤앤매너': tone}
            return self.svg(만들기(b, 'http://localhost/tour?c=t'), 'SNS 카드뉴스')
        판 = {t: 그리기(t) for t in ['A', 'B', 'C', 'A+B']}
        self.assertEqual(len({''.join(p) for p in 판.values()}), 4)
        밤 = '#191846'
        self.assertIn('#3b3080', 판['A+B'][-1])  # ① 밤 남보라
        self.assertTrue(all(밤 in x or '#3b3080' in x for x in 판['B']))  # 장소 카드는 ① 밤색
        self.assertFalse(any(밤 in x or '#3b3080' in x for x in 판['A']))
        self.assertNotIn('별랜턴', 판['A'][-1])
        self.assertIn('밤 산책도 골라요', 판['A'][-1])
        self.assertTrue(all(밤 not in x for x in 판['C']))
        self.assertIn('#7cc24f', 판['C'][1])  # 소개도 초록 틀
        # 12/02 장소 카드는 톤마다 예진 시안 틀: A 손그림 일기 · B 액자 카드 · C 초록 · A+B ① 파스텔
        self.assertIn('#fde3d3', 판['A'][2])
        self.assertIn('#fff8ea', 판['B'][2])
        self.assertIn('#7cc24f', 판['C'][2])
        self.assertIn('#f7d6e2', 판['A+B'][2])
        self.assertIn('font-size:34px', 판['C'][2])  # 장소 카드 큰 정보 칩

    def test_SNS_사진없는_장소는_빈칸이_아니라_캐릭터_그림(self):
        from app.단계4_홍보검토.디자인 import _SNS장소
        import xml.etree.ElementTree as ET
        b = 묶음(짧은글(), 종류=('SNS 카드뉴스',))
        b['확인'] = {**b['확인'], '톤앤매너': 'A+B'}  # ① 파스텔 틀
        scene = {'시간칸': '낮', '장소': '사진없는 시험 장소', '문구': {'제목': '시험 제목', '본문': '시험 본문', '말풍선': {'여울이': '시험 말풍선이야.'}}}
        svg = ET.tostring(_SNS장소(b, scene, '한국어', {'일차': 1, '시각': '낮', '머무는시간': 60}), encoding='unicode')
        self.assertIn('image/webp', svg)       # 캐릭터 그림
        self.assertNotIn('사진:', svg)         # 사진이 없으니 출처도 없다
        for 글 in ['시험 제목', '시험 본문', '시험 말풍선이야.']:
            self.assertIn(글, svg)
        for 글 in ['머무는 시간', '약 60분']:  # 12/03: 머무는 분(AI 가정값)은 홍보물에 넣지 않는다
            self.assertNotIn(글, svg)
        # 12/02 예진 시안 ①: 낮 파스텔 바탕 · 점선 시간줄(낮 · 점심 · 저녁 · 밤) · 한마디 이름표
        for 글 in ['#f7d6e2', '>점심<', '>저녁<', '>밤<', '>여울이<']:
            self.assertIn(글, svg)

    def test_SNS_바탕은_시간대_하늘이고_톤B는_모두_밤하늘(self):
        # 12/1 밤 팀장: 크림 · 남색 단색 바탕 빼기 → 낮 파란 하늘 · 저녁 노을 · 밤 보랏빛 하늘.
        def 첫색(톤):
            b = 묶음(짧은글(), 종류=('SNS 카드뉴스',))
            b['확인'] = {**b['확인'], '톤앤매너': 톤}
            return [x['svg'] for x in 만들기(b, 'http://localhost/tour?c=t') if x['종류'] == 'SNS 카드뉴스']
        a = 첫색('A+B')  # 12/02: 시간대 하늘은 A+B. A는 밤 없이 낮/노을(톤 시험)
        self.assertIn('#f7d6e2', a[1])        # 소개 = ① 파스텔 낮        # 소개 = 낮 하늘
        self.assertIn('#3b3080', a[-1])       # 밤 엔딩 = ① 밤 남보라
        self.assertTrue(all('#191846' in x or '#3b3080' in x for x in 첫색('B')))  # 장소 카드는 ① 밤색
        for x in a:
            self.assertNotIn('fill="#fff8ea"', x)    # 크림 바탕 없음
            self.assertIn('fill="url(#sky)"', x)     # 바탕은 하늘 그라데이션

    def test_SNS_소개는_사진_캐릭터_없이_장소목록(self):
        import re
        b = 묶음(짧은글(), 종류=('SNS 카드뉴스',))
        소개 = self.svg(만들기(b, 'http://localhost/tour?c=t'), 'SNS 카드뉴스')[1]
        self.assertEqual(len(re.findall(r'href="data:image/jpeg', 소개)), 0)
        self.assertEqual(len(re.findall(r'href="data:image/webp', 소개)), 1)  # 머리띠 얼굴만

    def test_SNS는_최대_10장이고_장소는_앞_7곳만(self):
        # 12/1 디자인 담당: 표지 1 + 소개 1 + 장소 최대 7 + 마지막 1 = 인스타 캐러셀 10장 한도.
        import copy, re
        b = 묶음(짧은글(), 종류=('SNS 카드뉴스',))
        s0, r0 = b['장면'][0], b['시간표'][0]
        b['장면'] = [{**copy.deepcopy(s0), '장소': f'시험장소{n}', '장면ID': f'낮-{n}'} for n in range(1, 10)] + b['장면'][1:]
        b['시간표'] = [{**copy.deepcopy(r0), '장소': f'시험장소{n}', '칸ID': f'낮-{n}', '순서': n} for n in range(1, 10)] + b['시간표'][1:]
        from unittest import mock
        from app.단계4_홍보검토 import 디자인 as D
        # 가짜 장소에도 사진이 있다고 치고 장 수만 본다(사진 없는 장소는 카드를 빼므로).
        with mock.patch.object(D, '_v3장소사진', return_value=('data:image/jpeg;base64,', '사진: 시험')):
            sns = [re.sub(r'href="data:[^"]*"', '', x) for x in self.svg(만들기(b, 'http://localhost/tour?c=t'), 'SNS 카드뉴스')]
        self.assertEqual(len(sns), 10)
        for n in range(1, 8):
            self.assertIn(f'시험장소{n}', sns[1])      # 소개 목록 = 카드로 만든 7곳
            self.assertIn(f'시험장소{n}', sns[n + 1])  # 장소 카드도 같은 순서
        for n in (8, 9):
            self.assertNotIn(f'시험장소{n}', sns[1])
        self.assertIn('10 / 10', sns[-1])

    def test_SNS_사진_없는_장소는_카드없이_소개목록에만(self):
        # 12/03 사용자 결정: 확인된 사진이 없는 장소는 장소 카드를 만들지 않고 02 소개 목록에만 남긴다.
        import copy, re
        b = 묶음(짧은글(), 종류=('SNS 카드뉴스',))
        s0, r0 = b['장면'][0], b['시간표'][0]
        b['장면'] = [{**copy.deepcopy(s0), '장소': 장소, '장면ID': f'낮-{n}'} for n, 장소 in enumerate(['서상돈고택', '이상화고택'], 1)] + b['장면'][1:]
        b['시간표'] = [{**copy.deepcopy(r0), '장소': 장소, '칸ID': f'낮-{n}', '순서': n} for n, 장소 in enumerate(['서상돈고택', '이상화고택'], 1)] + b['시간표'][1:]
        from unittest import mock
        from app.단계4_홍보검토 import 디자인 as D
        sns = [re.sub(r'href="data:[^"]*"', '', x) for x in self.svg(만들기(b, 'http://localhost/tour?c=t'), 'SNS 카드뉴스')]
        with mock.patch.object(D, '_v3장소사진', return_value=('data:image/jpeg;base64,', '사진: 시험')):
            모두 = self.svg(만들기(b, 'http://localhost/tour?c=t'), 'SNS 카드뉴스')
        self.assertIn('이상화고택', sns[1])  # 소개 목록에는 남음
        self.assertEqual(len(sns), len(모두) - 1)  # 이상화고택 카드 한 장만 빠짐
        self.assertIn('서상돈고택', sns[2])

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
        self.assertTrue(any('말풍선 번역에 한글이 섞임' in p for p in 내용검사(h, 코스())))
        # 12/03: 규칙대로 쓴 식당 상호(국문 상호 + 로마자)는 한글이어도 걸지 않는다(이 충돌로 매번 AI가 두 날을 다시 썼음)
        for t in h.get('번역목록', []):
            t['말풍선'] = {'여울이': 'Dinner option: 산호찜갈비 (Sanhojjimgalbi).'}
        self.assertFalse(any('말풍선 번역에 한글이 섞임' in p for p in 내용검사(h, 코스())))
        for t in h.get('번역목록', []):
            t['말풍선'] = {'여울이': '산호찜갈비 맛있어 (Sanhojjimgalbi).'}
        self.assertTrue(any('말풍선 번역에 한글이 섞임' in p for p in 내용검사(h, 코스())))
        for t in h.get('번역목록', []):
            t['말풍선'] = '포롱이: 글'
        self.assertTrue(any('말풍선은 {"포롱이": 글' in p for p in 내용검사(h, 코스())))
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

    def test_리플릿은_저녁_고르기_상세면이_없고_코스줄에는_남는다(self):
        # 12/02 사용자(홍보물 담당): 리플릿 저녁 고르기 상세 면은 뺀다. '코스 한눈에 보기' 줄은 남긴다.
        import re
        b = 묶음(짧은글(), 종류=('리플릿',))
        글 = ''.join(re.sub(r'href="data:[^"]*"', '', p['svg']) for p in 만들기(b, 'http://localhost/tour?c=t') if p['종류'] == '리플릿')
        self.assertIn('저녁 고르기 · 동성로', 글)          # 코스 한눈에 보기
        self.assertNotIn('· 1일차 · 저녁 · ', 글)          # 저녁 상세 면 머리말 없음
        self.assertIn('01 · 1일차 · ', 글)                # 남은 상세 면 번호는 1부터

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

    def test_짧은글이_없으면_일본어판_표지도_일본어(self):
        일본어 = 만들기(묶음(), 'http://localhost/tour?c=t', '일본어')
        표지 = self.svg(일본어, 'SNS 카드뉴스')[0]
        self.assertNotIn('대구의 낮과 밤을 만나요', 표지)
        self.assertIn('大邱の昼と夜に出会う', 표지)


class 요청시험(unittest.TestCase):
    확인 = {'톤앤매너': 'A', '홍보물': ['SNS 카드뉴스', '포스터'], '코스이름': '골목 여행'}

    def test_AI요청에_홍보물문구_규칙과_6_2칸이_들어간다(self):
        요청, _ = 홍보실행._요청(홍보실행, 코스(), 입력2(), self.확인)
        self.assertIn('- 홍보물문구:', 요청)
        self.assertIn('#치킨의수도', 요청)
        self.assertIn('| 홍보물문구 | 객체 목록 |', 요청)

    def test_나눠쓰기에서는_마지막날만_표지_홍보물문구를_쓴다(self):
        # 12/03 사용자 결정(1일차 일 줄이기): 1일차가 먼저 끝나도록 공통 칸은 마지막 날 요청이 쓴다
        c = 코스()
        c['칸목록'][1]['일차'] = 2
        첫째, _ = 홍보실행._요청(홍보실행, c, 입력2(), self.확인, 담당=(1, ['낮-1']))
        둘째, _ = 홍보실행._요청(홍보실행, c, 입력2(), self.확인, 담당=(2, ['저녁-1']))
        self.assertIn('마지막 날 요청이 쓰므로 코스카드는 빈 객체 {}, 홍보물문구는 빈 목록 []', 첫째)
        self.assertIn('코스카드·홍보물문구와 시안의 공통 칸은 전체 코스 기준으로 이 요청에서 씁니다', 둘째)


if __name__ == '__main__':
    unittest.main()
