import json
from pathlib import Path
from tempfile import TemporaryDirectory
import threading
import unittest
from unittest import mock

from app.서버.관리자조회 import 결과저장소
from app.서버.관리자실행 import 코스시험
from app.공통 import 기획기록 as 기록모듈
from app.공통 import 기획실행 as 모듈

견본 = Path(__file__).resolve().parents[1] / 'runs' / '검사예제_코스' / '01회차'
견본있음 = (견본 / '2단계_결과.md').is_file() and (견본 / '통합시험_235320_982315' / '3단계_결과.md').is_file()

좋은입력 = {'계절': '봄', '언어권': ['일본어'], '지역': ['중구'], '체류기간': '1박2일',
         '목표': '저녁까지 머물게', '희망': ['저녁은 동성로', ' ', '야경'], '자동진행동의': True}


class 입력검사시험(unittest.TestCase):
    def test_정상_입력은_정리된다(self):
        조건, 목표, 희망 = 모듈.입력_검사(좋은입력)
        self.assertEqual(조건, {'계절': '봄', '언어권': ['일본어'], '지역': ['중구'], '체류기간': '1박2일'})
        self.assertEqual((목표, 희망), ('저녁까지 머물게', ['저녁은 동성로', '야경']))

    def test_동의없거나_조건빠지면_거부(self):
        for 바꿈, 문구 in [({'자동진행동의': False}, '동의'), ({'지역': []}, '지역'), ({'체류기간': '추천받기'}, '체류 기간'),
                         ({'계절': '장마'}, '계절'), ({'언어권': ['독일어']}, '언어권')]:
            with self.subTest(바꿈=바꿈), self.assertRaisesRegex(ValueError, 문구):
                모듈.입력_검사({**좋은입력, **바꿈})

    def test_빈_코스조건은_관리자_조건검사를_통과(self):
        from app.서버.관리자실행 import 조건_검사
        for 체류 in ['당일', '1박2일']:
            결과 = 조건_검사(모듈.빈_코스조건(체류), 체류)
            self.assertEqual(결과['시작지점'], '미확인')
            self.assertTrue(all(m['방식'] == '미선택' for m in 결과['식사목록']))


@unittest.skipUnless(견본있음, '저장된 1~3단계 견본이 필요합니다')
class 끝까지시험(unittest.TestCase):
    def 준비(self, 단계함수, 코스함수):
        self.d = TemporaryDirectory()
        self.addCleanup(self.d.cleanup)
        저장소 = 결과저장소(self.d.name)
        self.코스 = 코스시험(저장소, 실행함수=코스함수)
        self.서비스 = 모듈.기획실행(self.코스, 단계함수=단계함수)
        self.guard = mock.patch('app.공통.run_stage.단계_실행', side_effect=AssertionError('자동시험에서 실제 AI 호출 금지'))
        self.guard.start()
        self.addCleanup(self.guard.stop)

    def 기다리기(self):
        self.서비스.작업.join(timeout=30)
        self.assertFalse(self.서비스.작업.is_alive())

    def test_조건만_넣으면_터미널_입력없이_초안과_기록까지(self):
        본 = []

        def 단계(에이전트, 입력):
            본.append((에이전트, 입력))
            if 에이전트.endswith('수요요약.md'):
                return '{"요약":"선택한 근거를 참고하며 자료별 한계를 구분합니다."}'
            if 에이전트.endswith('검증.md'):
                return '{"통과":true,"문제":[]}'
            if 에이전트.endswith('총괄.md'):
                return '{"행동":"담당자에게","대상":"A","이유":"모의 검증 완료"}'
            raise AssertionError('예상하지 않은 에이전트: ' + 에이전트)

        def 코스(에이전트, 요청):
            본.append((에이전트, 요청))
            칸 = lambda id, 일차, 시간칸, p: {'칸ID': id, '일차': 일차, '시간칸': 시간칸, '장소': p, '머무는분': 60, '근거': [], '운영': [], '이유': ''}
            return json.dumps({'A': {'칸': [칸('낮-1', 1, '낮', 'P1'), 칸('저녁-1', 1, '저녁', 'P6'), 칸('낮-2', 2, '낮', 'P11')], '식사': []}}, ensure_ascii=False)
        self.준비(단계, 코스)
        시작 = self.서비스.시작(좋은입력)
        self.assertEqual(시작['상태'], '진행중')
        self.기다리기()
        p = self.서비스.상태(시작['기획id'])
        self.assertEqual(p['상태'], '완료', p.get('안내'))
        self.assertEqual([s['상태'] for s in p['단계']], ['완료'] * 5)
        self.assertFalse(p['단계'][0]['AI'])
        self.assertTrue(all(s.get('시작') and s.get('끝') for s in p['단계']))
        self.assertIsNone(p['일하는중'])
        # 12/01 ②: 저녁 동선 다듬기는 코드가 해서 코스 AI는 첫 주문서와 B안 보완 두 번만 부른다.
        self.assertEqual([a for a, _ in 본], ['.claude/agents/수요요약.md'] + ['.claude/agents/코스주문.md'] * 2 + ['.claude/agents/검증.md'])
        self.assertEqual(sum('저녁동선보완' in r for _, r in 본[1:3]), 0)
        self.assertEqual(sum('B안보완요청' in r for _, r in 본[1:3]), 1)  # 예전 A-only 저장 응답에는 B만 한 번 보완한다
        폴더 = Path(self.d.name) / 시작['기획id']
        for 이름 in ['1단계_선택.json', '2단계_선택.json']:
            self.assertIn('자동 진행', json.loads((폴더 / 이름).read_text(encoding='utf-8'))['자동처리'])
        self.assertIn('저녁은 동성로', 본[1][1])   # 희망이 코스 작성 입력에 들어감
        self.assertTrue((폴더 / '근거_추출.json').is_file())
        기록 = 기록모듈.읽기(self.d.name, p['기록id'])
        self.assertEqual(기록['원래요청']['희망'][0]['내용'], '저녁은 동성로')
        self.assertEqual(기록모듈.버전목록(기록, 'A'), [1])
        self.assertIsNone(기록['선택'])  # 사람이 고르기 전에는 선택 없음
        self.assertEqual(self.서비스.최근()['기획id'], 시작['기획id'])

    def test_첫_코스가_저장되면_검사중에도_먼저_볼_수_있고_수정은_막힌다(self):
        # 12/01 먼저 보여 주기: 검증(총괄 단계) 중에 상태를 보면 초안보기가 켜져 있고 기록id가 있다
        본 = {}

        def 단계(에이전트, 입력):
            if 에이전트.endswith('수요요약.md'):
                return '{"요약":"선택한 근거를 참고합니다."}'
            if 에이전트.endswith('검증.md'):
                p = self.서비스.상태(self.서비스.현재id)
                본['검사중'] = (p['상태'], p.get('초안보기'), bool(p.get('기록id')))
                try:
                    self.서비스.수정시작({'기획id': p['기획id'], '안id': 'A', '요청': '저녁 바꾸기'})
                except ValueError as e:
                    본['수정'] = str(e)
                return '{"통과":true,"문제":[]}'
            if 에이전트.endswith('총괄.md'):
                본['총괄AI'] = True
                return '{"행동":"담당자에게","대상":"A","이유":"모의 검증 완료"}'
            raise AssertionError(에이전트)

        요청들 = []
        from app.단계3_코스검토 import 저녁동선

        def 다듬기(*a, **k):
            # ② 다듬기(12/01부터 코드가 하는 저녁 동선 보완) 중: 첫 코스 기록이 이미 화면에 열려 있어야 한다
            if '다듬는중' in 본:
                return None
            # 실제 AI처럼 시간이 걸리는 동안 기획 쪽(0.5초마다 확인)이 초안을 알아챌 틈을 준다.
            # 파일을 너무 자주 읽으면 Windows가 교체를 막으므로 화면처럼 띄엄띄엄 읽는다
            for _ in range(15):
                threading.Event().wait(0.3)
                p = self.서비스.상태(self.서비스.현재id)
                if p.get('초안보기'):break
            본['다듬는중'] = (p['상태'], p.get('초안보기'), p.get('기록id'), p['단계'][2]['상태'])
            r = 기록모듈.읽기(self.d.name, p['기록id'])
            본['초안출처'] = any('3단계_결과_초안.md' in str(x.get('근거')) for x in r['결정이력'])
            return None

        def 코스(에이전트, 요청):
            요청들.append(요청)
            칸 = lambda id, 일차, 시간칸, p: {'칸ID': id, '일차': 일차, '시간칸': 시간칸, '장소': p, '머무는분': 60, '근거': [], '운영': [], '이유': ''}
            return json.dumps({'A': {'칸': [칸('낮-1', 1, '낮', 'P1'), 칸('저녁-1', 1, '저녁', 'P6'), 칸('낮-2', 2, '낮', 'P11')], '식사': []}}, ensure_ascii=False)
        self.준비(단계, 코스)
        다듬기패치 = unittest.mock.patch.object(저녁동선, '코드로_다듬기', side_effect=다듬기)
        다듬기패치.start();self.addCleanup(다듬기패치.stop)
        시작 = self.서비스.시작(좋은입력)
        self.assertFalse(시작.get('초안보기'))   # 코스가 나오기 전에는 꺼져 있다
        self.기다리기()
        p = self.서비스.상태(시작['기획id'])
        self.assertEqual(p['상태'], '완료', p.get('안내'))
        # ② 다듬기 전에 첫 코스 기록이 만들어지고, 끝나면 같은 기록id를 다듬은 결과로 바꿔 쓴다
        self.assertEqual(본['다듬는중'][:2], ('진행중', True))
        self.assertEqual(본['다듬는중'][2], p['기록id'])
        self.assertEqual(본['다듬는중'][3], '진행중')
        self.assertTrue(본['초안출처'])
        최종 = 기록모듈.읽기(self.d.name, p['기록id'])
        self.assertTrue(any('3단계_결과.md' in str(x.get('근거')) for x in 최종['결정이력']))
        self.assertFalse(any('3단계_결과_초안.md' in str(x.get('근거')) for x in 최종['결정이력']))
        self.assertEqual(본['검사중'], ('진행중', True, True))
        self.assertIn('진행 중', 본['수정'])     # 검사 중 수정 요청은 기존 '작업 중' 검사로 막힌다
        # ① 코스 AI는 요약 대기 문구로 짜고, 요약은 도착 뒤 2단계 결과·전달·3단계 입력에 채워진다
        self.assertIn(모듈.요약대기문구[:20], 요청들[0])
        self.assertNotIn('선택한 근거를 참고합니다', 요청들[0])
        폴더 = Path(self.d.name) / 시작['기획id']
        self.assertIn('선택한 근거를 참고합니다', (폴더 / '2단계_결과.md').read_text(encoding='utf-8'))
        for 경로 in [폴더 / '3단계_전달_준비.json', Path(self.d.name) / p['시험id'] / '3단계_입력.json']:
            값 = json.loads(경로.read_text(encoding='utf-8'))
            self.assertIn('선택한 근거를 참고합니다', 값['요약'])
            self.assertEqual(값['수요요약동시진행']['코스작성때_수요요약'], '없음(근거표만 사용)')
        self.assertEqual([s['상태'] for s in p['단계']], ['완료'] * 5)
        self.assertNotIn('총괄AI', 본)   # ④ 다음 할 일은 규칙이 정한다(AI 총괄 판단 호출 없음)

    def test_진행중에_다시_누르면_같은_기획을_돌려준다(self):
        풀림 = threading.Event()
        진입 = threading.Event()
        self.addCleanup(풀림.set)

        def 단계(에이전트, 입력):
            진입.set()
            풀림.wait(10)
            raise TimeoutError('AI(claude)가 300초 동안 응답하지 않아 중단했습니다.')
        self.준비(단계, None)
        첫 = self.서비스.시작(좋은입력)
        self.assertTrue(진입.wait(2))
        둘 = self.서비스.시작(좋은입력)
        for _ in range(50):
            지금 = self.서비스.상태(첫['기획id'])
            if 지금.get('일하는중'):break
            threading.Event().wait(0.05)
        # 12/01 ①: 수요 요약이 끝나지 않아도 코스 작성이 함께 시작된다. 수요 단계는 진행중으로 남는다
        self.assertIn(지금['일하는중']['에이전트'], ['수요 근거 에이전트', '코스 검토 에이전트'])
        self.assertEqual(지금['단계'][1]['상태'], '진행중')
        self.assertEqual(첫['기획id'], 둘['기획id'])
        self.assertTrue(둘['중복'])
        풀림.set()
        self.기다리기()
        p = self.서비스.상태(첫['기획id'])
        self.assertEqual(p['상태'], '멈춤')
        # 12/04: 요약만 늦은 것은 경고로 남기고, 멈춘 곳은 코스 작성(이 시험은 코스 AI도 없음)
        self.assertEqual(p['단계'][1]['상태'], '완료')
        self.assertIn('응답하지 않아 중단', p['단계'][1]['경고'])   # 기다리기만 하지 않고 이유를 남김
        self.assertEqual(p['단계'][2]['상태'], '실패')

    def test_수요요약만_늦어도_멈추지_않고_코스까지_완료(self):
        # 12/04 배포 사이트: 수요 요약 AI가 제한 시간을 넘겨 코스가 다 됐는데도 기획 전체가 멈췄던 일
        def 단계(에이전트, 입력):
            if 에이전트.endswith('수요요약.md'):
                raise TimeoutError('AI(gemini)가 60초 동안 응답하지 않아 중단했습니다.')
            if 에이전트.endswith('검증.md'):
                return '{"통과":true,"문제":[]}'
            if 에이전트.endswith('총괄.md'):
                return '{"행동":"담당자에게","대상":"A","이유":"모의 검증 완료"}'
            raise AssertionError('예상하지 않은 에이전트: ' + 에이전트)

        def 코스(에이전트, 요청):
            칸 = lambda id, 일차, 시간칸, p: {'칸ID': id, '일차': 일차, '시간칸': 시간칸, '장소': p, '머무는분': 60, '근거': [], '운영': [], '이유': ''}
            return json.dumps({'A': {'칸': [칸('낮-1', 1, '낮', 'P1'), 칸('저녁-1', 1, '저녁', 'P6'), 칸('낮-2', 2, '낮', 'P11')], '식사': []}}, ensure_ascii=False)
        self.준비(단계, 코스)
        시작 = self.서비스.시작(좋은입력)
        self.기다리기()
        p = self.서비스.상태(시작['기획id'])
        self.assertEqual(p['상태'], '완료', p.get('안내'))
        self.assertEqual([s['상태'] for s in p['단계']], ['완료'] * 5)
        self.assertIn('응답하지 않아', p['단계'][1]['경고'])
        self.assertIn('응답하지 않아', p['수요요약경고'])
        self.assertTrue(p.get('기록id'))
        결과2 = (Path(self.d.name) / 시작['기획id'] / '2단계_결과.md').read_text(encoding='utf-8')
        self.assertIn('받지 못해', 결과2)

    def test_서버가_다시_켜지면_진행중은_중단됨으로_보인다(self):
        self.준비(lambda a, i: '', None)
        폴더 = Path(self.d.name) / '20260101_000000' / '01회차'
        폴더.mkdir(parents=True)
        (폴더 / 모듈.진행파일).write_text(json.dumps({'기획id': '20260101_000000/01회차', '상태': '진행중', '단계': []}), encoding='utf-8')
        self.assertEqual(self.서비스.상태('20260101_000000/01회차')['상태'], '중단됨')


if __name__ == '__main__':
    unittest.main()


class 혼잡재시도시험(unittest.TestCase):
    """12/04: 배포 서버에서 Gemini 503(붐빔) 한 번에 수요 근거 단계가 바로 멈췄다. 기획·홍보 AI 호출도 공용 혼잡 재시도를 거친다."""

    class 붐빔(Exception):
        code = 503

    def setUp(self):
        p = mock.patch('app.공통.에이전트실행.time.sleep')
        self.잠 = p.start()
        self.addCleanup(p.stop)
        d = TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.폴더 = d.name

    def test_기획실행은_503이면_쉬었다_다시_묻는다(self):
        횟수 = []

        def 단계(에이전트, 입력):
            횟수.append(1)
            if len(횟수) < 3:
                raise self.붐빔("503 UNAVAILABLE. This model is currently experiencing high demand.")
            return '{"요약":"됨"}'
        서비스 = 모듈.기획실행(코스시험(결과저장소(self.폴더)), 단계함수=단계)
        self.assertEqual(서비스._부르기('.claude/agents/수요요약.md', '{}'), '{"요약":"됨"}')
        self.assertEqual(len(횟수), 3)
        self.assertEqual(self.잠.call_count, 2)

    def test_붐빔이_아닌_오류는_다시_묻지_않는다(self):
        횟수 = []

        def 단계(에이전트, 입력):
            횟수.append(1)
            raise RuntimeError('API key not valid')
        서비스 = 모듈.기획실행(코스시험(결과저장소(self.폴더)), 단계함수=단계)
        with self.assertRaises(RuntimeError):
            서비스._부르기('.claude/agents/수요요약.md', '{}')
        self.assertEqual(len(횟수), 1)

    def test_홍보실행도_503이면_다시_묻는다(self):
        from app.단계4_홍보검토.홍보실행 import 홍보실행
        횟수 = []

        def 단계(에이전트, 입력):
            횟수.append(1)
            if len(횟수) < 2:
                raise self.붐빔('503 UNAVAILABLE')
            return '됨'
        홍보 = 홍보실행(모듈.기획실행(코스시험(결과저장소(self.폴더))))
        홍보.단계함수 = 단계
        self.assertEqual(홍보._부르기('.claude/agents/홍보검토.md', '{}'), '됨')
        self.assertEqual(len(횟수), 2)

    def test_멈춤안내는_붐빔과_다른_오류를_구분한다(self):
        from app.공통.오류기록 import 멈춤안내
        붐빔글 = 멈춤안내('수요 근거 정리', self.붐빔('503 UNAVAILABLE'))
        self.assertIn('붐벼서', 붐빔글)
        self.assertNotIn('로그인', 붐빔글)
        self.assertIn('로그인', 멈춤안내('수요 근거 정리', RuntimeError('x')))
        self.assertEqual(멈춤안내('수요 근거 정리', ValueError('입력이 잘못됨')), '입력이 잘못됨')
