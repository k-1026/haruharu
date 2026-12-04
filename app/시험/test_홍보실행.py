"""4단계 홍보 실행 · 5단계 산출물 시험. 실제 AI·네트워크 없이 가짜 응답으로 확인한다."""
import json
import tempfile
import time
import unittest
from unittest import mock
from pathlib import Path

from app.공통 import 기획기록 as 기록모듈
from app.서버.관리자조회 import 결과저장소
from app.서버.관리자실행 import 코스시험
from app.공통.기획실행 import 기획실행
from app.단계4_홍보검토.홍보실행 import 홍보실행
from app.단계5_산출물 import 산출물

시험id = '20261125_100000/01회차/통합시험_100001_000001'


def 코스():
    return {'확정조건': {'시작종료확정': False, '겹침처리': False, '2일차오전선택': False},
            '코스시작종료': {'시작지점': '미확인', '시작시각': '미확인', '종료지점': '미확인', '종료시각': '미확인'},
            '시작종료후보': {'시작': {'장소': '근대골목 (코스 첫 장소)', '시각': '10:00'}},
            '칸목록': [{'칸ID': '낮-1', '일차': 1, '시간칸': '낮', '안': '공통', '장소명': '근대골목 (대구광역시 중구)', '시각': {'값': '10:00', '종류': '가정'}, '근거ID': ['R01'], '운영주체후보': ['O1']},
                    {'칸ID': '저녁-1', '일차': 1, '시간칸': '저녁', '안': '공통', '장소명': '자유식 · 동성로 권역', '시각': {'값': '18:00', '종류': '가정'}, '근거ID': [], '운영주체후보': []}],
            '식사목록': [{'칸ID': '저녁-1', '방식': '자유식', '시각': {'값': '18:00', '종류': '가정'}, '권역': '동성로', '식당': '', '추천후보': ['산호찜갈비'], '식비포함': '미정'}],
            '운영방식': '미정', '2일차오전구성': '해당없음', '장소스토리': [], '대체이력': [], '담당자결정': [],
            '겹침이력': [{'장소': '근대골목', '상품ID': 'G2', '선택': '미선택', '문구': '골목투어와 겹침'}],
            '남은경고': [{'경고ID': 'W1', '적용근거ID': ['R01'], '문구': '대구 전체 자료'}], '미확인사항': [], '체크리스트': []}


def 입력2():
    return {'조건': {'방문객': '외국인', '계절': '가을', '언어권': ['일본어'], '지역': ['중구'], '체류기간': '당일'},
            '확정체류기간': '당일', '요약': '가을 일본 방문객 근거는 간접 근거입니다.',
            '근거목록': [{'근거ID': 'R01', '항목': '좋았던 점', '수치_원문': '23.0%', '출처': 'S12', '표본': 'n=83'}],
            '경고목록': [{'경고ID': 'W1', '종류': '간접 근거', '문구': '대구 전체 자료', '적용근거ID': ['R01']}],
            '담당자선택_E3': '경고를남기고진행'}


def 가짜홍보(번역='大邱近代通りを歩く', 경고='근거 없음'):
    def fn(agent, req):
        d = json.loads(req.split('입력 JSON:\n', 1)[1].split('\n\n이전 결과')[0])
        칸 = d['확정코스']['칸목록']
        out = {'코스카드': {'대상문장': '가을 일본어권 당일 여행자라면 → 이 코스', '코스이름': d['담당자선택']['코스이름'],
                         '한눈에': '근대골목 → 자유식 · 동성로', '식사안내': '저녁-1 자유식 · 추천 후보 외 선택 가능', '남은경고': ['W1 대구 전체 자료']},
               '대응표': [{'장면ID': r['칸ID'], '장소': r['장소명'], '홍보물': 'SNS 카드뉴스', '상태': '초안'} for r in 칸],
               '문구목록': [{'장면ID': r['칸ID'], '제목': '근대골목 산책' if r['칸ID'] == '낮-1' else '동성로 저녁', '본문': '약 10:00 출발',
                          '사실근거': {'출처ID': 'S12', '근거ID목록': ['R01']} if r['근거ID'] else '연결문장', '경고': '없음' if r['근거ID'] else 경고} for r in 칸],
               '번역목록': [{'장면ID': r['칸ID'], '언어': '일본어', '번역': 번역 if r['칸ID'] == '낮-1' else '東城路で夕食', '역번역': '근대골목 걷기', '상태': 'AI초안'} for r in 칸],
               '표현필터': [{'장면ID': '낮-1', '표현': '인기', '종류': '근거 없는 스토리', '처리': '미처리'}],
               '코스변경': [], '시안': {'톤앤매너': 'A', '장면별': [{'장면ID': r['칸ID'], '주연': '너구리', '배치세트': '발견', '포즈': '새 포즈 필요'} for r in 칸], '배치점검': '없음'}}
        fn.호출 += 1
        return '```json\n' + json.dumps(out, ensure_ascii=False) + '\n```'
    fn.호출 = 0
    return fn


class 홍보시험(unittest.TestCase):
    def test_중간수정후에는_최신버전을_확정해야_그코스로_홍보를_만든다(self):
        import copy
        s=self.서비스(가짜홍보())
        record=기록모듈.읽기(self.runs,시험id.split('/')[-1])
        changed=copy.deepcopy(record['코스안'][0]['코스'])
        changed['칸목록'][0]['머무는시간']=45
        기록모듈.추가(record,'코스안',{'안id':'A','버전':2,'코스':changed},'에이전트:시험')
        기록모듈.저장(record,self.runs)
        for version in [1,2]:
            with self.assertRaises(ValueError):s.시작(self.값(버전=version))
        s.코스확정(self.값(버전=2))
        before=기록모듈.읽기(self.runs,시험id.split('/')[-1])
        hid=s.시작({'시험id':시험id,'안id':'A','버전':2,'톤앤매너':'B','홍보물':['리플릿']})['홍보id']
        self.기다리기(s,hid)
        self.assertEqual(json.loads((self.runs/hid/'3단계_확정.json').read_text(encoding='utf8')),changed)
        self.assertEqual(기록모듈.읽기(self.runs,시험id.split('/')[-1]),before)

    def test_확정코스를_중복입력없이_그대로_홍보에_전달한다(self):
        import copy
        fn=가짜홍보();s=self.서비스(fn)
        s.코스확정({'시험id':시험id,'안id':'A','버전':1,'확인동의':True})
        before=기록모듈.읽기(self.runs,시험id.split('/')[-1])
        original=copy.deepcopy(before['코스안'][0]['코스'])
        hid=s.시작({'시험id':시험id,'안id':'A','버전':1,'톤앤매너':'A','홍보물':['SNS 카드뉴스'],
                  '시작지점':'무시할 입력','종료시각':'23:59','2일차오전구성':'후보일정추가','겹침처리':'피하기'})['홍보id']
        self.기다리기(s,hid)
        snapshot=json.loads((self.runs/hid/'3단계_확정.json').read_text(encoding='utf8'))
        agent_input=json.loads((self.runs/hid/'4단계_입력.json').read_text(encoding='utf8'))
        self.assertEqual(snapshot,original)
        # 12/02: AI에 보내는 확정코스는 남은경고의 적용근거ID(긴 근거 목록)만 빠지고 나머지는 원본 그대로다.
        self.assertEqual(agent_input['확정코스'],{**original,'남은경고':[{k:v for k,v in w.items() if k!='적용근거ID'} for w in original['남은경고']]})
        self.assertEqual(기록모듈.읽기(self.runs,시험id.split('/')[-1]),before)
        self.assertFalse(snapshot['확정조건']['시작종료확정'])

    def test_확정하지않은_코스는_홍보입력으로_자동확정하지않는다(self):
        s=self.서비스(가짜홍보())
        record=기록모듈.읽기(self.runs,시험id.split('/')[-1])
        record.pop('홍보코스확정',None);record.pop('홍보코스확정이력',None)
        기록모듈.저장(record,self.runs)
        with self.assertRaisesRegex(ValueError,'확정'):
            s.시작(self.값())
        self.assertFalse(list((self.runs/시험id.split('/')[0]/'01회차').glob('홍보_*')))

    def test_표현_미처리는_최종파일을_막고_파일갱신은_AI를_호출하지않는다(self):
        fn=가짜홍보();s=self.서비스(fn)
        hid=s.시작(self.값())['홍보id'];self.기다리기(s,hid)
        raw=(self.runs/hid/'4단계_구조화.json').read_bytes()
        key=s.결과(hid)['필터키'][0]
        for decision in [{},{key:'미처리'},{key:'고침필요'}]:
            with self.assertRaisesRegex(ValueError,'홍보 표현'):
                s.산출물({'홍보id':hid,'홍보확인':True,'표현처리':decision})
        self.assertFalse((self.runs/hid/'산출물').exists())
        args={'홍보id':hid,'홍보확인':True,'표현처리':{key:'그대로둠'}}
        s.산출물(args);s.산출물(args)
        self.assertEqual(fn.호출,1)
        self.assertEqual(s.결과(hid)['산출물선택']['표현처리'],{key:'그대로둠'})
        self.assertEqual((self.runs/hid/'4단계_구조화.json').read_bytes(),raw)

    def test_랜딩_실제장소는_유지하며_짧은표기와_단위와_빈칩을_정리한다(self):
        from app.단계4_홍보검토.디자인 import 랜딩
        c=코스();c['칸목록'][0].update({'장소명':'대구광역시 중구 김광석길','머무는시간':60,'시각':{'값':'13:01','종류':'가정'}})
        b=산출물.묶기(입력2()['조건'],입력2(),c,{'문구목록':[],'번역목록':[]},self.값())
        b['언어']=['한국어','일본어']  # 12/02: 1단계에서 일본어를 고른 코스만 랜딩에 일본어 칸·버튼이 생긴다
        page=랜딩(b,'layout-test')
        data=json.loads(page.split('const COURSE = ',1)[1].split(';\nconst PLACES',1)[0])
        first=data['places'][0]
        self.assertEqual(first['ko']['name'],'김광석 다시그리기길')
        self.assertEqual(first['ja']['name'],'金光石の路')
        self.assertEqual(first['ko']['stay'],'')  # 12/03: 머무는 분은 관광객 화면에 안 보임
        self.assertEqual(first['ja']['stay'],'')
        self.assertEqual(first['ko']['hl'],[])
        self.assertEqual(first['short']['ko'],'김광석길')
        self.assertEqual(first['ko']['time'],'오후')
        self.assertEqual(first['원본시각'],'오후')
        self.assertNotIn("p[lang].name;\n  const lp",page)

    def test_확정은_동시식사수정의_잠금을_기다리고_새버전을_덮어쓰지않는다(self):
        import threading
        s=self.서비스(가짜홍보());started=threading.Event();done=threading.Event();errors=[]
        def confirm():
            started.set()
            try:s.코스확정({'시험id':시험id,'안id':'A','버전':1,'코스이름':'확정 이름','확인동의':True})
            except ValueError as e:errors.append(str(e))
            finally:done.set()
        with s.기획.잠금:
            t=threading.Thread(target=confirm);t.start();started.wait(1)
            self.assertFalse(done.wait(.1),'식사 수정 잠금 중 확정이 먼저 저장됨')
            record=기록모듈.읽기(self.runs,시험id.split('/')[-1])
            기록모듈.추가(record,'코스안',{'안id':'A','버전':2,'코스':코스()},'코드:시험')
            기록모듈.저장(record,self.runs)
        t.join(2)
        self.assertTrue(errors)
        self.assertEqual(기록모듈.버전목록(기록모듈.읽기(self.runs,시험id.split('/')[-1]),'A'),[1,2])

    def test_이름미정인_기존홍보는_확정전_새산출물을_만들지않는다(self):
        s=self.서비스(가짜홍보());hid=s.시작(self.값())['홍보id'];self.기다리기(s,hid)
        record=기록모듈.읽기(self.runs,시험id.split('/')[-1])
        record.pop('홍보코스확정',None);record.pop('홍보코스확정이력',None);기록모듈.저장(record,self.runs)
        with self.assertRaisesRegex(ValueError,'확정'):
            s.산출물({'홍보id':hid,'홍보확인':True,'표현처리':{k:'그대로둠' for k in s.결과(hid)['필터키']}})

    def test_코스확정은_이름과_안버전을_저장하고_AI없이_다음단계에_전달한다(self):
        fn=가짜홍보(); s=self.서비스(fn)
        auto=s.코스확정({'시험id':시험id,'안id':'A','버전':1,'코스이름':'','확인동의':True})
        self.assertEqual(auto['코스이름'],'중구 가을 당일 여행')
        before=기록모듈.읽기(self.runs,시험id.split('/')[-1])
        saved=s.코스확정({'시험id':시험id,'안id':'A','버전':1,'코스이름':'내가 정한 코스','확인동의':True})
        self.assertEqual(saved['코스이름'],'내가 정한 코스')
        self.assertEqual(fn.호출,0)
        after=기록모듈.읽기(self.runs,시험id.split('/')[-1])
        self.assertEqual(before['코스안'],after['코스안'])
        self.assertEqual(s.준비(시험id,'A')['기본값']['코스이름'],'내가 정한 코스')
        기록모듈.추가(after,'코스안',{'안id':'A','버전':2,'코스':코스()},'코드:시험')
        기록모듈.저장(after,self.runs)
        self.assertIsNone(s.준비(시험id,'A')['코스확정'])
        with self.assertRaises(ValueError):
            s.코스확정({'시험id':시험id,'안id':'A','버전':1,'코스이름':'옛 버전','확인동의':True})

    def test_기존미정홍보도_명시적인코스이름확정후_원문보존하며_표시한다(self):
        s=self.서비스(가짜홍보())
        hid=s.시작(self.값())['홍보id'];self.기다리기(s,hid)
        before=(self.runs/hid/'4단계_구조화.json').read_bytes()
        s.코스확정({'시험id':시험id,'안id':'A','버전':1,'코스이름':'담당자가 정한 이름','확인동의':True})
        self.assertEqual(s.결과(hid)['확인']['코스이름'],'담당자가 정한 이름')
        b,_=s._디자인자료(hid)
        self.assertEqual(b['코스카드']['코스이름'],'담당자가 정한 이름')
        self.assertEqual((self.runs/hid/'4단계_구조화.json').read_bytes(),before)
        s.산출물({'홍보id':hid,'홍보확인':True,'표현처리':{k:'그대로둠' for k in s.결과(hid)['필터키']}})
        bundle=json.loads((self.runs/hid/'산출물/5단계_묶음.json').read_text(encoding='utf8'))
        self.assertEqual(bundle['코스카드']['코스이름'],'담당자가 정한 이름')

    def test_최신디자인은_실제문구를_유지하고_구매자주소와_QR을_넣지않는다(self):
        from app.단계4_홍보검토.디자인 import 만들기
        홍보 = json.loads(가짜홍보()('', '입력 JSON:\n' + json.dumps({'확정코스': 코스(), '담당자선택': {'코스이름': '실제 코스'}})).split('```json\n')[1].split('```')[0])
        확인 = self.값(코스이름='실제 코스', 홍보물=['SNS 카드뉴스', '리플릿', '포스터', '스탬프 투어 북'])
        b = 산출물.묶기(입력2()['조건'], 입력2(), 코스(), 홍보, 확인)
        원본 = json.dumps(b, ensure_ascii=False)
        from unittest.mock import patch
        with patch('app.단계4_홍보검토.디자인.QR',side_effect=AssertionError('홍보물 QR 생성 금지')):
            결과 = 만들기(b, 'http://127.0.0.1:8790/tour?id=course-A-v1')
        self.assertEqual({x['종류'] for x in 결과}, set(확인['홍보물']))
        for x in 결과:
            self.assertNotIn('랜딩주소', x)
            self.assertNotIn('course-A-v1', x['svg'])
            self.assertNotIn('crispEdges', x['svg'])
            self.assertNotIn('QR에서', x['svg'])
            self.assertIn('<svg', x['svg'])
            self.assertNotIn('평화시장', x['svg'])
            self.assertNotIn('memorismo3o-glitch', x['svg'])
        self.assertIn('실제 코스', ''.join(x['svg'] for x in 결과))
        self.assertIn('근대골목 산책', ''.join(x['svg'] for x in 결과))
        self.assertEqual(json.dumps(b, ensure_ascii=False), 원본)

    def test_관광객_저녁후보는_확정때_저장한것을_어느컴퓨터서나_그대로쓴다(self):
        # 12/1: 열 때마다 다시 계산하면 컴퓨터마다 길 자료가 달라 후보가 달라졌다. 홍보 시작(코스 확정) 때 한 번 저장한다.
        s = self.서비스(가짜홍보())
        s.코스확정(self.값())
        hid = s.시작(self.값())['홍보id']; self.기다리기(s, hid)
        path = self.runs / hid / '저녁후보_확정.json'
        saved = json.loads(path.read_text(encoding='utf8'))
        self.assertIsInstance(saved['저녁'], list)
        고정 = [{'id': '저녁-1', 'day': 1, 'candidates': [{'id': '원주통닭', 'name': '원주통닭', 'chicken': True, 'available': True}]}]
        path.write_text(json.dumps({**saved, '저녁': 고정}, ensure_ascii=False), encoding='utf8')
        다른컴퓨터 = [{'id': '저녁-1', 'day': 1, 'candidates': []}]  # 길 자료가 적어 후보가 빠진 컴퓨터
        with mock.patch('app.단계4_홍보검토.여행자식사.저녁목록', return_value=다른컴퓨터) as live:
            # 12/02: 후보·순서·판정은 저장한 그대로이고, 일본어 화면 이름(용어집 v0.14)만 읽을 때 덧붙인다. 저장 파일은 그대로.
            보기 = s.관광객저녁(hid, {}, {})
            self.assertEqual(보기[0]['candidates'][0].pop('nameJa'), '원주통닭（ウォンジュトンダク）')
            # 12/02: 영어·중국어 화면 이름(국문 상호 + 로마자 읽기)도 읽을 때만 덧붙인다.
            self.assertEqual(보기[0]['candidates'][0].pop('nameI18n')['en'], '원주통닭 (Wonjutongdak)')
            self.assertEqual(보기, 고정)
            self.assertNotIn('nameJa', path.read_text(encoding='utf8'))
            self.assertNotIn('nameI18n', path.read_text(encoding='utf8'))
            b, _ = s._디자인자료(hid)
            self.assertEqual(b['저녁후보'][0]['이름'], ['원주통닭'])
            live.assert_not_called()
            self.assertIsInstance(saved.get('점심'), list)  # 12/01: 점심 후보도 함께 고정
            점심고정 = [{'id': '점심-1', 'day': 1, 'candidates': [{'id': '서영', 'name': '서영', 'available': True}]}]
            path.write_text(json.dumps({**saved, '저녁': 고정, '점심': 점심고정}, ensure_ascii=False), encoding='utf8')
            with mock.patch('app.단계4_홍보검토.여행자식사.점심목록', return_value=[]) as live점심:
                점심보기 = s.관광객점심(hid, {}, {})
                self.assertEqual(점심보기[0]['candidates'][0].pop('nameI18n')['en'], '서영 (Seoyeong)')  # 12/02 로마자 읽기만 덧붙임
                self.assertEqual(점심보기, 점심고정)
                live점심.assert_not_called()
            path.unlink()  # 이 기능 전에 만든 홍보 기록은 예전처럼 그때 계산
            self.assertEqual(s.관광객저녁(hid, {}, {}), 다른컴퓨터)
        self.assertFalse(path.exists())  # 조회는 파일을 새로 쓰지 않는다

    def test_화면과_내려받기는_같은코스의_디자인과_랜딩으로_연결된다(self):
        import io
        import zipfile
        s = self.서비스(가짜홍보())
        s.코스확정(self.값(코스이름='연결된 실제 코스'))
        hid = s.시작(self.값(코스이름='연결된 실제 코스'))['홍보id']
        self.기다리기(s, hid)
        result = s.결과(hid)
        self.assertIn('디자인', result)
        self.assertTrue(result['디자인']['판매시안'].startswith('/product?c='))
        self.assertNotEqual(result['디자인']['판매시안'],result['디자인']['랜딩'])
        sales=s.판매시안문서(hid).decode()
        self.assertIn('판매가 미정',sales)
        self.assertNotIn('/tour?',sales)
        from urllib.parse import parse_qs, urlsplit
        key = parse_qs(urlsplit(result['디자인']['랜딩']).query)['c'][0]
        self.assertEqual(s.랜딩기록(key), hid)
        before = (self.runs / hid / '4단계_구조화.json').read_bytes()
        preview = s.디자인문서(hid, 'http://127.0.0.1:8790').decode()
        self.assertIn('data:image/svg+xml;base64,', preview)
        with zipfile.ZipFile(io.BytesIO(s.디자인묶음(hid, 'http://127.0.0.1:8790'))) as z:
            self.assertIn('홍보물.html', z.namelist())
            self.assertNotIn('랜딩페이지.html', z.namelist())
            self.assertTrue(any(n.endswith('.svg') for n in z.namelist()))
            self.assertIn('연결된 실제 코스', z.read('코스와_문구.json').decode())
        self.assertEqual((self.runs / hid / '4단계_구조화.json').read_bytes(), before)
        unsafe=json.loads(before)
        unsafe['번역목록'].append({**unsafe['번역목록'][0],'언어':'../외부'})
        (self.runs/hid/'4단계_구조화.json').write_text(json.dumps(unsafe,ensure_ascii=False),encoding='utf8')
        with zipfile.ZipFile(io.BytesIO(s.디자인묶음(hid,'http://127.0.0.1:8790'))) as z:
            self.assertTrue(all('..' not in Path(n).parts and not n.startswith('/') for n in z.namelist()))

    def test_랜딩은_실제일정과_번역을_사용하고_예시코스를_남기지않는다(self):
        from app.단계4_홍보검토.디자인 import 랜딩
        b = 산출물.묶기(입력2()['조건'], 입력2(), 코스(), {'문구목록': [], '번역목록': []}, self.값(코스이름='현재 코스 </script><script>bad()</script>'))
        b['언어']=['한국어','일본어']  # 12/02: 1단계에서 일본어를 고른 코스만 랜딩에 일본어 칸·버튼이 생긴다
        저녁 = next(r for r in b['시간표'] if r['시간칸'] == '저녁')  # 제출 파일 시간표도 같은 말
        self.assertEqual(저녁['장소'], '저녁 고르기 · 동성로')
        self.assertIn('저녁 고르기 (치킨 포함 후보 중 선택', 저녁['식사'])
        page = 랜딩(b, 'course-A-v1')
        self.assertIn('저녁 고르기 · 동성로', page)  # 11/30: 저녁 칸은 직원·관광객 화면과 같은 말
        self.assertIn('夕食えらび・', page)
        self.assertNotIn('대구 저녁 고르기', page)  # 권역 이름으로 지도 검색하지 않음
        self.assertNotIn('bad()</script>', page)
        self.assertNotIn("id:'p7'", page)
        # 11/30 예진 새 틀: 예시 코스(PLACES)와 예시 저녁 후보는 남지 않는다. 치킨 이야기 원고 속
        # '평화시장 닭똥집골목'(대구 전체 배경, 중구 일정 아님이라고 밝힘)은 예진 원고라 그대로 둔다.
        self.assertNotIn("id:'pyeonghwa'", page)
        self.assertNotIn("id:'wonju'", page)
        self.assertNotIn('서문시장 야시장', page.split('const COURSE = ')[1].split(';\nconst PLACES')[0])
        self.assertIn('course-A-v1', page)
        self.assertIn('랜딩_이미지', page)
        self.assertNotIn('if(day===1) rows.push', page)

    def test_랜딩_점심칸마다_점심후보를_고르기로_채우고_후보가_없으면_자유시간만(self):
        # 12/01 사용자 결정: 랜딩에도 점심 후보. 칸마다(1·2일차) 따로, 저녁과 같은 기기 메모 키(칸 id로 구분).
        from app.단계4_홍보검토.디자인 import 랜딩
        b = 산출물.묶기(입력2()['조건'], 입력2(), 코스(), {'문구목록': [], '번역목록': []}, self.값(코스이름='점심 고르기 코스'))
        # 시험 코스에는 점심 칸이 없어 첫 낮 칸을 점심 자유시간 칸으로 바꿔 쓴다.
        b['시간표'][0].update({'시간칸': '점심', '칸ID': '점심-1'}); b['장면'][0].update({'시간칸': '점심', '장면ID': '점심-1'})
        칸 = [r['칸ID'] for r in b['시간표'] if r['시간칸'] == '점심']
        self.assertEqual(칸, ['점심-1'])
        점심 = [{'id': 칸[0], 'day': 1, 'candidates': [
            {'id': '서영', 'name': '서영', 'chicken': False, 'available': True, 'walk': 5},
            {'id': '먼 곳', 'name': '먼 곳', 'chicken': False, 'available': False, 'walk': 30}]}]
        page = 랜딩(b, 'promo-key', '', None, 점심)
        data = json.loads(page.split('const COURSE = ', 1)[1].split(';\nconst PLACES', 1)[0])
        lunch = [p for p in data['places'] if p.get('pick') == 'lunch']
        self.assertEqual(len(lunch), 1)
        self.assertEqual(lunch[0]['mealId'], 칸[0])
        self.assertTrue(lunch[0]['freeTime'])
        self.assertEqual([(c['id'], c['tag'], c['ko']) for c in lunch[0]['candidates']], [('서영', 'tagLunch', '앞 일정에서 도보 약 5분')])
        self.assertIn("lunch: DINNER_KEY", page)
        없음 = 랜딩(b, 'promo-key', '', None, [{'id': 칸[0], 'day': 1, 'candidates': []}])
        self.assertNotIn('"pick": "lunch"', 없음)

    def test_랜딩_저녁칸에_실제_저녁후보를_고르기로_채우고_같은_메모키를_쓴다(self):
        from app.단계4_홍보검토.디자인 import 랜딩
        b = 산출물.묶기(입력2()['조건'], 입력2(), 코스(), {'문구목록': [], '번역목록': []}, self.값(코스이름='저녁 고르기 코스'))
        저녁 = [{'id': '저녁-1', 'day': 1, 'candidates': [
            {'id': '원주통닭 (대구광역시 중구)', 'name': '원주통닭', 'chicken': True, 'available': True, 'walk': 9},
            {'id': '산호찜갈비 (대구광역시 중구)', 'name': '산호찜갈비', 'chicken': False, 'available': True, 'walk': None},
            {'id': '먼 곳', 'name': '먼 곳', 'chicken': False, 'available': False}]}]
        page = 랜딩(b, 'promo-key', '', 저녁)
        data = json.loads(page.split('const COURSE = ', 1)[1].split(';\nconst PLACES', 1)[0])
        dinner = next(p for p in data['places'] if p.get('pick') == 'dinner')
        self.assertEqual(dinner['mealId'], '저녁-1')  # 관광객 하루 미리보기와 같은 메모 칸
        self.assertEqual([c['tag'] for c in dinner['candidates']], ['tagChicken', 'tagOther'])  # 고를 수 없는 후보는 뺌
        self.assertEqual(dinner['candidates'][0]['id'], '원주통닭 (대구광역시 중구)')
        self.assertEqual(dinner['candidates'][0]['ko'], '앞 일정에서 도보 약 9분')
        self.assertIsNone(dinner.get('mapQ'))
        self.assertIn("const DINNER_KEY = 'haruharu:dinner:'+COURSE_KEY;", page)
        self.assertEqual(data['key'], 'promo-key')
        self.assertNotIn('id="dinner"', page)  # 예전 별도 저녁 칸은 끼우지 않음
        self.assertIn('&& !p.lodging;', page)  # 숙소는 다녀온 곳 체크에서 뺌
        없음 = 랜딩(b, 'promo-key')
        self.assertNotIn('"pick"', 없음.split('const COURSE = ', 1)[1].split(';\nconst PLACES', 1)[0])

    def test_랜딩_일본어_식당이름과_캐릭터버튼_글자를_넘긴다(self):
        # 12/02: 용어집 v0.14 식당 상호(국문 + 가타카나)는 nameJa로, 서버가 끼우는 버튼은 data-t(walkGo·transportGo)로 언어를 따른다.
        from app.단계4_홍보검토.디자인 import 랜딩
        from app.단계4_홍보검토.여행자식사 import 일본어상호
        ja = 일본어상호()
        self.assertEqual(ja['원주통닭'], '원주통닭（ウォンジュトンダク）')
        self.assertEqual(ja['삼덕통닭 동성로점'], '삼덕통닭 동성로점（サムドクトンダク 東城路店）')
        self.assertNotIn('서영', ja)  # 용어집에 없는 식당은 가타카나를 지어내지 않는다
        b = 산출물.묶기(입력2()['조건'], 입력2(), 코스(), {'문구목록': [], '번역목록': []}, self.값(코스이름='일본어 이름 코스'))
        b['언어']=['한국어','일본어']  # 12/02: 1단계에서 일본어를 고른 코스만 랜딩에 일본어 칸·버튼이 생긴다
        저녁 = [{'id': '저녁-1', 'day': 1, 'candidates': [
            {'id': '원주통닭', 'name': '원주통닭', 'nameJa': ja['원주통닭'], 'chicken': True, 'available': True, 'walk': 9},
            {'id': '서영', 'name': '서영', 'chicken': False, 'available': True, 'walk': 5}]}]
        page = 랜딩(b, 'promo-key', '', 저녁)
        data = json.loads(page.split('const COURSE = ', 1)[1].split(';\nconst PLACES', 1)[0])
        dinner = next(p for p in data['places'] if p.get('pick') == 'dinner')
        self.assertEqual([c.get('nameJa') for c in dinner['candidates']], ['원주통닭（ウォンジュトンダク）', None])
        self.assertEqual(data['walkGo'], {'ko': '캐릭터와 저녁·밤 고르기', 'ja': 'キャラクターと夕食・夜を選ぶ'})
        self.assertIn("labels.walkGo=pick(COURSE.walkGo)", page)  # 12/02: 언어별 칸에서 꺼냄
        self.assertEqual(json.loads(랜딩(b, 'promo-key').split('const COURSE = ', 1)[1].split(';\nconst PLACES', 1)[0])['walkGo']['ja'],
                         'キャラクターとコースを見てまわる')

    def test_포스터에도_에이전트문구와_선택언어와_톤을_반영한다(self):
        from app.단계4_홍보검토.디자인 import 만들기
        h = {'코스카드': {'코스이름':'문구 연결'}, '문구목록':[{'장면ID':'낮-1','제목':'실제 장면 제목','본문':'에이전트가 만든 실제 본문'}],
             '번역목록':[{'장면ID':'낮-1','언어':'일본어','번역':'【タイトル】日本語見出し【本文】本当の本文'}]}
        b = 산출물.묶기(입력2()['조건'], 입력2(), 코스(), h, self.값(홍보물=['포스터'], 톤앤매너='C'))
        korean = 만들기(b, 'http://localhost/tour?c=abc')[0]['svg']
        japanese = 만들기(b, 'http://localhost/tour?c=abc', '일본어')[0]['svg']
        self.assertIn('실제 장면 제목', korean)
        self.assertIn('에이전트가 만든 실제 본문', korean)
        self.assertIn('日本語見出し', japanese)
        self.assertIn('本当の本文', japanese)
        b['확인']['톤앤매너'] = 'B'
        self.assertNotEqual(korean, 만들기(b, 'http://localhost/tour?c=abc')[0]['svg'])

    def test_새시안틀은_같은데이터로_그리고_고른시안을_저장해_ZIP에_넣는다(self):
        # 12/02 예진 시안 틀(PR #41): AI를 다시 돌리지 않고 같은 문구로 다른 틀을 연다. 한도 넘는 글은 줄이고, QR·주소는 넣지 않는다.
        import io
        import zipfile
        from app.단계4_홍보검토 import 시안틀
        s = self.서비스(가짜홍보())
        s.코스확정(self.값(코스이름='새 시안 코스'))
        hid = s.시작(self.값(코스이름='새 시안 코스', 홍보물=['SNS 카드뉴스', '리플릿']))['홍보id']
        self.기다리기(s, hid)
        before = (self.runs / hid / '4단계_구조화.json').read_bytes()
        result = s.결과(hid)
        kinds = [k['종류'] for k in result['디자인']['새시안']]
        self.assertEqual(kinds, ['SNS 카드뉴스', '리플릿'])
        self.assertEqual(result['디자인']['시안선택'], {})
        card = result['디자인']['새시안'][0]
        # 12/02 예진 요청: SNS 카드뉴스는 톤마다 틀 하나 → 고를 카드 없이 고른 톤의 틀만 보여 준다.
        from app.단계4_홍보검토.디자인 import SNS톤틀
        self.assertEqual(card['시안'], [])
        self.assertEqual(card['톤틀']['톤'], 'A+B')
        self.assertEqual(card['톤틀']['이름'], SNS톤틀['A+B'][0])
        self.assertIn('kind=SNS', card['톤틀']['주소'])
        self.assertEqual([x['id'] for x in result['디자인']['새시안'][1]['시안']], ['leaflet-a', 'leaflet-b'])
        sns = s.디자인문서(hid, 'http://127.0.0.1:8790', '한국어', 'SNS 카드뉴스').decode()
        self.assertIn('<h2>SNS 카드뉴스</h2>', sns)
        self.assertNotIn('<h2>리플릿</h2>', sns)
        b, _ = s._디자인자료(hid)
        from app.단계5_산출물.공개자료 import 공개묶음
        course, _ = 시안틀.코스자료(공개묶음(b))
        self.assertTrue(1 <= len(course['stops']) <= 6)
        for stop in course['stops']:
            self.assertTrue(all(len(line) <= 9 for line in stop['title'].split('\n')), stop['title'])
            self.assertLessEqual(len(stop['react']), 13)
            self.assertLessEqual(len(stop['fact']), 64)
            self.assertLessEqual(len(stop['short']), 8)
            self.assertIn(stop['time'], ['낮', '저녁', '밤'])
        self.assertIsNone(course['leaflet']['qr']); self.assertIsNone(course['poster']['qr'])
        page = s.시안틀문서(hid, 'cardnews-a').decode()
        self.assertIn('window.COURSE=', page)
        self.assertNotIn('src="course.js"', page); self.assertNotIn('src="common.js"', page)
        self.assertNotIn('/tour?', page)
        self.assertIn('새 시안', page)
        with self.assertRaises(ValueError):
            s.시안틀문서(hid, 'poster-a')  # 이번에 만들지 않은 종류
        with self.assertRaises(ValueError):
            s.시안선택({'홍보id': hid, '시안id': '없는시안'})
        with self.assertRaises(ValueError):
            s.시안선택({'홍보id': hid, '시안id': 'stampbook-a'})
        with self.assertRaises(ValueError):
            s.시안선택({'홍보id': hid, '시안id': 'cardnews-e'})  # SNS는 톤 틀 하나라 고르지 않는다
        self.assertEqual(s.시안선택({'홍보id': hid, '시안id': 'leaflet-b'})['시안선택'], {'리플릿': 'leaflet-b'})
        self.assertEqual(s.결과(hid)['디자인']['시안선택'], {'리플릿': 'leaflet-b'})
        with zipfile.ZipFile(io.BytesIO(s.디자인묶음(hid, 'http://127.0.0.1:8790'))) as z:
            names = z.namelist()
        self.assertIn('새시안/리플릿_하루의 길.html', names)  # 고른 시안
        self.assertFalse([n for n in names if n.startswith('새시안/SNS')])  # SNS 톤 틀은 위 SVG 장들로 이미 들어 있다
        self.assertIn('sns_01.svg', names)
        self.assertEqual((self.runs / hid / '4단계_구조화.json').read_bytes(), before)

    def test_테마를_고르면_포스터_리플릿도_같은_테마로_보여주고_ZIP에_넣는다(self):
        # 12/03 사용자: '여행 탑승권'을 골랐는데 포스터·리플릿은 예전 시안 고르기 카드(다른 디자인)가 나왔다.
        import io
        import zipfile
        s = self.서비스(가짜홍보())
        s.코스확정(self.값(코스이름='탑승권 코스'))
        hid = s.시작(self.값(코스이름='탑승권 코스', 톤앤매너='탑승권', 홍보물=['SNS 카드뉴스', '포스터', '리플릿']))['홍보id']
        self.기다리기(s, hid)
        새시안 = s.결과(hid)['디자인']['새시안']
        self.assertEqual([k['종류'] for k in 새시안], ['SNS 카드뉴스', '포스터', '리플릿'])
        for k in 새시안:
            self.assertEqual(k['시안'], [], k['종류'])
            self.assertEqual(k['톤틀']['톤'], '탑승권')
            self.assertEqual(k['톤틀']['이름'], '여행 탑승권')
        self.assertIn('kind=%ED%8F%AC%EC%8A%A4%ED%84%B0', 새시안[1]['톤틀']['주소'])
        with zipfile.ZipFile(io.BytesIO(s.디자인묶음(hid, 'http://127.0.0.1:8790'))) as z:
            names = z.namelist()
        self.assertFalse([n for n in names if n.startswith('새시안/')], names)  # 예전 시안 틀은 넣지 않는다

    def test_새시안틀_번역본은_틀의_고정글자와_시간이름도_바꾼다(self):
        from app.단계4_홍보검토 import 시안틀
        b = {'장면': [{'장면ID': '낮-1', '시간칸': '낮', '장소': '대구광역시 중구 근대골목',
                     '문구': {'제목': '근대골목 걷기', '본문': '본문', '말풍선': {'여울이': '사실 문장이야.', '포롱이': '우와!'}},
                     '번역': [{'언어': '일본어', '번역': '近代通りを歩こう 最初の場所です。', '말풍선': {'여울이': '事実の文です。', '포롱이': 'わあ!'}}]},
                    {'장면ID': '밤-1', '시간칸': '밤', '장소': '대구광역시 중구 동성로거리', '문구': {'제목': '밤 산책', '본문': '', '말풍선': {}}, '번역': []}],
             '시간표': [{'일차': 1}, {'일차': 1}], '조건': {'체류기간': '당일'}, '코스카드': {'코스이름': '중구 여행'}, '확인': {}, '홍보물문구': []}
        course, _ = 시안틀.코스자료(b, '일본어')
        first, night = course['stops']
        self.assertEqual((first['title'], first['fact'], first['react']), ('近代通りを歩こう', '事実の文です。', 'わあ!'))
        self.assertEqual(night['place'], '東城路')  # '동성로거리' → 용어집 '동성로'
        self.assertEqual(course['closing']['save'], '保存して、歩く日にまた開いてね')
        page = 시안틀.문서(b, 'stampbook-a', '일본어')
        self.assertIn('<html lang="ja">', page)
        for ko in ['도장 장소 후보', '내가 고른 저녁', '사진 자리', '오늘의 순서']:
            self.assertNotIn(ko, page.split('window.COURSE=')[0] + page.split('</script>', 3)[-1])
        self.assertIn('夜', page)  # 시간 이름은 보이는 글자만 바꾼다
        self.assertEqual(시안틀.코스자료(b)[0]['stops'][0]['title'], '근대골목 걷기')  # 한국어판은 그대로

    def test_문구_직접_고치기는_원본을_두고_겹쳐쓰며_검사를_다시하고_되돌릴수있다(self):
        # 12/02 담당자 직접 수정: 글자만 바꾼다. AI 원본 파일은 그대로, 고친 칸은 직접수정.json. 만든 최종 파일은 보관 폴더로 옮긴다.
        from app.단계5_산출물.공개자료 import 공개묶음
        s = self.서비스(가짜홍보())
        s.코스확정(self.값(코스이름='직접 수정 코스'))
        hid = s.시작(self.값(코스이름='직접 수정 코스'))['홍보id']
        self.기다리기(s, hid)
        원본 = (self.runs / hid / '4단계_구조화.json').read_bytes()
        s.산출물({'홍보id': hid, '홍보확인': True, '표현처리': {k: '그대로둠' for k in s.결과(hid)['필터키']}})
        self.assertEqual(s.상태(hid)['상태'], '산출물완료')
        r = s.문구고치기({'홍보id': hid, '종류': '장면', '장면ID': '낮-1', '언어': '한국어',
                         '제목': '담당자가 고친 제목', '본문': '담당자가 고친 본문이에요.', '말풍선': {'포롱이': '가 보자!', '여울이': ''}})
        scene = next(c for c in r['결과']['홍보']['문구목록'] if c['장면ID'] == '낮-1')
        self.assertEqual((scene['제목'], scene['본문'], scene['말풍선'], scene['담당자수정']),
                         ('담당자가 고친 제목', '담당자가 고친 본문이에요.', {'포롱이': '가 보자!'}, True))
        self.assertEqual((self.runs / hid / '4단계_구조화.json').read_bytes(), 원본)  # AI 원본 그대로
        self.assertEqual(s.상태(hid)['상태'], '홍보완료')  # 최종 파일은 다시 만들어야 함
        self.assertFalse((self.runs / hid / '산출물').exists())
        self.assertEqual(len(list((self.runs / hid).glob('산출물_수정전_*'))), 1)
        b, _ = s._디자인자료(hid)
        self.assertIn('담당자가 고친 제목', json.dumps(공개묶음(b), ensure_ascii=False))
        # 번역본은 따로 고친다. 제목\n본문으로 저장하고 상태 칸(AI 초안)은 그대로 둔다.
        r = s.문구고치기({'홍보id': hid, '종류': '장면', '장면ID': '낮-1', '언어': '일본어', '제목': '新しいタイトル', '본문': '新しい本文です。'})
        tr = next(t for t in r['결과']['홍보']['번역목록'] if t['장면ID'] == '낮-1')
        self.assertEqual((tr['번역'], tr['상태']), ('新しいタイトル\n新しい本文です。', 'AI 초안'))
        self.assertEqual(r['결과']['직접수정']['장면'], {'공통|낮-1': ['일본어', '한국어']})
        # 약속 표현은 저장하되 다시 돌린 검사에 새로 걸린 점으로 알린다.
        r = s.문구고치기({'홍보id': hid, '종류': '장면', '장면ID': '낮-1', '언어': '한국어', '제목': '시식권 무료', '본문': 'QR을 찍어요.'})
        self.assertNotIn('통과', r['결과']['검사']['검사결과'])
        for bad in [{'종류': '장면', '장면ID': '없음', '제목': 'a', '본문': 'b'},
                    {'종류': '장면', '장면ID': '낮-1', '언어': '영어', '제목': 'a', '본문': 'b'},
                    {'종류': '장면', '장면ID': '낮-1', '제목': '', '본문': 'b'},
                    {'종류': '장면', '장면ID': '낮-1', '제목': 'a', '본문': '가' * 401},
                    {'종류': '모름'}]:
            with self.assertRaises(ValueError, msg=bad):
                s.문구고치기({'홍보id': hid, **bad})
        # 되돌리면 AI가 쓴 글로 돌아오고, 모두 되돌리면 AI 결과 검사로 돌아간다.
        s.문구고치기({'홍보id': hid, '종류': '장면', '장면ID': '낮-1', '언어': '한국어', '되돌리기': True})
        r = s.문구고치기({'홍보id': hid, '종류': '장면', '장면ID': '낮-1', '언어': '일본어', '되돌리기': True})
        self.assertEqual(r['결과']['홍보'], json.loads(원본.decode('utf-8')) | {'코스카드': r['결과']['홍보']['코스카드']})
        self.assertEqual(r['결과']['검사'], json.loads((self.runs / hid / '4단계_검사.json').read_text(encoding='utf-8')))

    def test_새시안틀_글자수_맞추기(self):
        from app.단계4_홍보검토.시안틀 import _제목, _감탄, _사실
        self.assertEqual(_제목('근대골목에서 대구의 하루를 열어요', '근대골목'), '대구의 하루를\n열어요')
        self.assertEqual(_제목('시인이 살던 집을 만나요', '이상화고택'), '시인이 살던 집을\n만나요')
        self.assertEqual(_감탄('우와, 골목마다 뭐가 있을까?'), '골목마다 뭐가 있을까?')
        self.assertEqual(_감탄('대구에서 시작된 일이래? 궁금해!'), '대구에서 시작된 일이래?')
        self.assertEqual(_감탄('여기가 시인이 살던 집이야?'), '')  # 못 줄이면 빈 값 → 부르는 쪽이 그 언어의 고정 감탄
        self.assertEqual(_사실('짧은 사실이야.'), '짧은 사실이야.')
        self.assertEqual(_사실('가' * 70), '')

    def test_디자인다운로드와_짧은QR의_실제HTTP응답(self):
        import http.client
        import threading
        from http.server import ThreadingHTTPServer
        from urllib.parse import urlencode, quote
        from app.서버.관리자조회 import 핸들러
        s = self.서비스(가짜홍보())
        hid = s.시작(self.값())['홍보id']; self.기다리기(s, hid)
        server = ThreadingHTTPServer(('127.0.0.1', 0), 핸들러(결과저장소(self.runs), 홍보서비스=s))
        threading.Thread(target=server.serve_forever, kwargs={'poll_interval':.01}, daemon=True).start()
        self.addCleanup(server.server_close); self.addCleanup(server.shutdown)
        def read(path):
            c = http.client.HTTPConnection('127.0.0.1', server.server_port)
            c.request('GET', path); r=c.getresponse(); data=r.read(); c.close()
            return r.status, dict(r.getheaders()), data
        query=urlencode({'id':hid})
        code, headers, body=read('/plan/design?'+query)
        self.assertEqual(code, 200); self.assertIn(b'data:image/svg+xml;base64,',body)
        code, headers, body=read('/plan/design.zip?'+query)
        self.assertEqual(code,200);self.assertEqual(headers['Content-Type'],'application/zip')
        self.assertIn('attachment',headers['Content-Disposition'])
        code, _, page=read(s.랜딩주소(hid))
        self.assertEqual(code,200);self.assertIn(hid.encode(),page)
        self.assertEqual(read('/tour?c=bad')[0],400)
        code, headers, body=read('/plan/design/tpl?'+urlencode({'id':hid,'t':'cardnews-a'}))
        self.assertEqual(code,200);self.assertIn(b'window.COURSE=',body);self.assertIn("img-src data:",headers['Content-Security-Policy'])
        self.assertEqual(read('/plan/design/tpl?'+urlencode({'id':hid,'t':'nope'}))[0],400)
        code, headers, body=read('/plan/design/thumb?t=cardnews-a')
        self.assertEqual(code,200);self.assertEqual(headers['Content-Type'],'image/png');self.assertTrue(body.startswith(b'\x89PNG'))
        self.assertEqual(read('/plan/design/thumb?t=../../.env')[0],400)
        self.assertEqual(read('/'+quote('랜딩_이미지/얼굴_포롱이.webp'))[0],200)
        self.assertEqual(read('/'+quote('랜딩_이미지/../../.env'))[0],400)

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        runs = Path(self.tmp.name) / 'runs'
        폴더 = runs / 시험id
        폴더.mkdir(parents=True)
        (폴더 / '3단계_입력.json').write_text(json.dumps(입력2(), ensure_ascii=False), encoding='utf-8')
        (폴더 / '통합시험_상태.json').write_text('{}', encoding='utf-8')
        기록 = 기록모듈.새_기록(입력2()['조건'], '사람:시험', 기록id=시험id.split('/')[-1])
        기록모듈.추가(기록, '코스안', {'안id': 'A', '버전': 1, '코스': 코스()}, '에이전트:코스')
        기록모듈.저장(기록, runs)
        self.runs = runs

    def tearDown(self):
        self.tmp.cleanup()

    def 서비스(self, fn, 확정=True):
        service=홍보실행(기획실행(코스시험(결과저장소(self.runs))), fn)
        if 확정: service.코스확정(self.값())
        return service

    def 값(self, **바꿈):
        return {'시험id': 시험id, '안id': 'A', '버전':1, '코스이름':'시험 코스', '시작지점': '근대골목', '시작시각': '10:00', '종료지점': '동성로', '종료시각': '20:00',
                '겹침처리': '연결하기', '톤앤매너': 'A+B', '홍보물': ['SNS 카드뉴스'], '확인동의': True, **바꿈}

    def 기다리기(self, s, hid):
        for _ in range(100):
            st = s.상태(hid)
            if st['상태'] != '진행중':
                return st
            time.sleep(0.05)
        self.fail('끝나지 않음')

    def test_확인없이는_시작하지_않음(self):
        s = self.서비스(가짜홍보(), 확정=False)
        with self.assertRaisesRegex(ValueError,'확정'):
            s.시작(self.값())
        s.코스확정(self.값())
        for change in [{'버전':None},{'톤앤매너':''},{'홍보물':[]}]:
            with self.assertRaises(ValueError):
                s.시작(self.값(**change))

    def test_준비값은_숙소를_끝으로_쓰지_않음(self):
        p = self.서비스(가짜홍보()).준비(시험id, 'A')
        self.assertEqual(p['기본값']['시작지점'], '근대골목')
        self.assertEqual(p['체류기간'], '당일')
        self.assertEqual(len(p['겹침이력']), 1)

    def test_홍보에도_설문원문과_해석범위를_전달한다(self):
        s = self.서비스(가짜홍보())
        원문 = {'원자료항목명': '동성로/중구 시내 일원', '표본_대상': '일본 n=83',
              '파일_행위치': '원본.csv:243', '경고': ['개별 시설 수치 아님'], '기준연도': '2024', '연도': '2024'}
        입력 = 입력2()
        입력['근거목록'][0].update(원문)
        _, 데이터 = s._요청(코스(), 입력, {'톤앤매너': 'A', '홍보물': ['SNS 카드뉴스'], '코스이름': '시험'})
        for k, v in 원문.items():
            self.assertEqual(데이터['근거목록'][0].get(k), v, k)

    def test_홍보_AI에는_코스에_쓴_근거만_보내고_경고의_근거ID_긴목록은_뺀다(self):
        # 12/02: 경고 하나가 근거 362개 전부를 가리켜 요청이 약 13만 토큰이 됐다. 칸·장소별근거에 연결된 근거만 보낸다.
        import copy
        s = self.서비스(가짜홍보())
        확정 = 코스()
        확정['남은경고'] = [{'경고ID': 'W1', '종류': '간접 근거', '적용근거ID': ['R01', 'R02', 'R03'],
                         '문구': '대구 전체 자료 (적용 근거: R01 · R02 · R03)'}]
        확정['장소별근거'] = [{'칸ID': '낮-1', '연결근거ID': ['R03']}]
        입력 = 입력2()
        입력['근거목록'] = [{'근거ID': r, '항목': r} for r in ['R01', 'R02', 'R03', 'R04']]
        원본 = copy.deepcopy(확정)
        요청, 데이터 = s._요청(확정, 입력, {'톤앤매너': 'A', '홍보물': ['SNS 카드뉴스'], '코스이름': '시험'})
        self.assertEqual([r['근거ID'] for r in 데이터['근거목록']], ['R01', 'R03'])  # 칸 R01 + 장소별근거 R03, 경고만의 R02 · R04는 뺌
        self.assertEqual(데이터['확정코스']['남은경고'], [{'경고ID': 'W1', '종류': '간접 근거', '문구': '대구 전체 자료'}])
        self.assertNotIn('적용 근거:', 요청)
        self.assertEqual(확정, 원본)  # 확정 코스 원본은 그대로

    def test_코스가_바뀌면_옛_홍보는_조회만_가능하고_산출물은_재확인한다(self):
        s = self.서비스(가짜홍보())
        hid = s.시작(self.값())['홍보id']
        self.기다리기(s, hid)
        s.산출물({'홍보id': hid, '홍보확인': True, '표현처리':{k:'그대로둠' for k in s.결과(hid)['필터키']}})
        옛문서 = s.문서(hid, '결재')
        기록 = 기록모듈.읽기(self.runs, 시험id.split('/')[-1])
        기록모듈.추가(기록, '코스안', {'안id': 'A', '버전': 2, '코스': 코스()}, '코드:시험')
        기록모듈.저장(기록, self.runs)
        self.assertTrue(s.결과(hid).get('다시확인필요'))
        self.assertEqual(s.결과(hid)['현재코스버전'], 2)
        self.assertEqual(s.문서(hid, '결재'), 옛문서)
        with self.assertRaisesRegex(ValueError, '코스.*버전'):
            s.산출물({'홍보id': hid, '홍보확인': True, '표현처리':{k:'그대로둠' for k in s.결과(hid)['필터키']}})

    def test_다른안의_새버전은_현재홍보를_무효화하지않는다(self):
        s = self.서비스(가짜홍보())
        hid = s.시작(self.값())['홍보id']
        self.기다리기(s, hid)
        기록 = 기록모듈.읽기(self.runs, 시험id.split('/')[-1])
        기록모듈.안_추가(기록, 'B', '시험 대안', '코드:시험')
        기록모듈.추가(기록, '코스안', {'안id': 'B', '버전': 2, '코스': 코스()}, '코드:시험')
        기록모듈.저장(기록, self.runs)
        self.assertIs(s.결과(hid).get('다시확인필요'), False)

    def test_AI오류는_실패로_남기고_5단계로_넘기지않는다(self):
        def 오류(agent, req):
            raise TimeoutError('시험용 응답 시간 초과')
        s = self.서비스(오류)
        hid = s.시작(self.값())['홍보id']
        self.assertEqual(self.기다리기(s, hid)['상태'], '실패')
        self.assertTrue((self.runs / hid / 'AI_오류.json').is_file())
        with self.assertRaises(ValueError):
            s.산출물({'홍보id': hid, '홍보확인': True})

    def test_실패한_홍보는_자세히_못읽어도_목록에_남는다(self):
        """12/04 배포판: 실패한 홍보가 /api/promo/list에서 조용히 빠졌다. 상태()가 막혀도 저장된 값으로 남긴다."""
        def 오류(agent, req):
            raise TimeoutError('시험용 응답 시간 초과')
        s = self.서비스(오류)
        hid = s.시작(self.값())['홍보id']
        self.assertEqual(self.기다리기(s, hid)['상태'], '실패')
        기획id = '/'.join(hid.split('/')[:2])
        self.assertEqual([x['상태'] for x in s.목록(기획id)], ['실패'])
        원래 = s.상태
        def 막힘(_):
            raise ValueError('저장된 시험이 없습니다.')
        s.상태 = 막힘
        try:
            목록 = s.목록(기획id)
        finally:
            s.상태 = 원래
        self.assertEqual([(x['홍보id'], x['상태'], x['안id']) for x in 목록], [(hid, '실패', 'A')])
        self.assertIn('저장된 시험', 목록[0]['읽기오류'])

    def test_1부터5까지_기존실행기를_연결하고_원본과_경고를_보존한다(self):
        """실제 CSV·실행·검사·저장, AI 응답과 사람 입력만 시험값. 실제 승인 아님."""
        호출 = []

        def 단계(agent, req):
            호출.append(agent)
            if agent.endswith('수요요약.md'):
                return '{"요약":"자료의 조사 범위와 한계를 구분한 시험용 요약입니다."}'
            if agent.endswith('검증.md'):
                return '{"통과":true,"문제":[]}'
            if agent.endswith('총괄.md'):
                return '{"행동":"담당자에게","대상":"A","이유":"연결 시험 종료"}'
            raise AssertionError(agent)

        def 주문(agent, req):
            호출.append(agent)
            장소 = {r.split('|')[1]: r.split('|')[0] for r in req.splitlines()
                  if r.startswith('P') and '|' in r}
            def 칸(id, 시간칸, 이름):
                p = next(v for k, v in 장소.items() if 이름 in k)
                return {'칸ID': id, '일차': 1, '시간칸': 시간칸, '장소': p,
                        '머무는분': 60, '근거': [], '운영': [], '이유': '연결 시험용'}
            return json.dumps({'A': {'칸': [칸('낮-1', '낮', '근대골목'), 칸('점심-1', '점심', '서문시장'),
                                           칸('저녁-1', '저녁', '산호찜갈비')], '식사': []},
                               'B': None, '대안불가이유': '이 시험은 A안의 단계 연결만 확인'}, ensure_ascii=False)

        기획 = 기획실행(코스시험(결과저장소(self.runs), 실행함수=주문), 단계함수=단계)
        with mock.patch('app.공통.run_stage.단계_실행', side_effect=AssertionError('자동시험의 실제 AI 호출 금지')):
            p = 기획.시작({'계절': '가을', '언어권': ['일본어'], '지역': ['중구'], '체류기간': '당일',
                         '목표': '단계 연결 시험 (실제 승인 아님)', '희망': [], '자동진행동의': True})
            기획.작업.join(15)
            self.assertFalse(기획.작업.is_alive())
            p = 기획.상태(p['기획id'])
            self.assertEqual(p['상태'], '완료', p.get('안내'))
            sid = p['기획id'] + '/' + p['기록id']
            원본 = 기록모듈.읽기(self.runs, p['기록id'])
            self.assertIsNone(원본['선택'])
            홍보 = 홍보실행(기획, 가짜홍보())
            확인 = self.값(시험id=sid, 겹침처리='겹침 확인 후 그대로 진행', 코스이름='자동시험 전용')
            with self.assertRaises(ValueError):
                홍보.시작({**확인, '확인동의': False})
            확인['버전']=max(기록모듈.버전목록(원본,'A'))
            홍보.코스확정(확인)
            hid = 홍보.시작(확인)['홍보id']
            self.assertEqual(self.기다리기(홍보, hid)['상태'], '홍보완료')
            out = 홍보.산출물({'홍보id': hid, '홍보확인': True, '표현처리':{k:'그대로둠' for k in 홍보.결과(hid)['필터키']}})
        이후 = 기록모듈.읽기(self.runs, p['기록id'])
        self.assertEqual(원본['코스안'], 이후['코스안'])
        self.assertEqual(원본['근거'], 이후['근거'])
        self.assertEqual(len(out['산출물']['문서']), 3)
        self.assertIn('.claude/agents/수요요약.md', 호출)
        self.assertIn('.claude/agents/코스주문.md', 호출)
        self.assertIn('.claude/agents/검증.md', 호출)
        for 이름 in ['결재파일.html', '제안서.html', '홍보물묶음.html']:
            글 = (self.runs / hid / '산출물' / 이름).read_text(encoding='utf-8')
            self.assertNotIn('근거 없음', 글)
            self.assertNotIn('<script', 글)

    def test_4단계부터_5단계까지(self):
        fn = 가짜홍보()
        s = self.서비스(fn)
        hid = s.시작(self.값(코스이름='시험 코스'))['홍보id']
        st = self.기다리기(s, hid)
        self.assertEqual(st['상태'], '홍보완료', st)
        self.assertEqual(fn.호출, 1)  # 검사 통과면 다시 부르지 않는다
        폴더 = self.runs / hid
        확정 = json.loads((폴더 / '3단계_확정.json').read_text(encoding='utf-8'))
        self.assertEqual(확정,코스())
        self.assertEqual(확정['코스시작종료']['종료지점'], '미확인')
        원본 = 기록모듈.읽기(self.runs, 시험id.split('/')[-1])
        self.assertEqual(원본['코스안'][0]['코스']['코스시작종료']['시작지점'], '미확인')  # 원래 초안은 그대로
        self.assertEqual(원본['선택']['안id'], 'A')
        r = s.결과(hid)
        self.assertEqual(r['홍보']['번역목록'][0]['상태'], 'AI 초안')
        with self.assertRaises(ValueError):
            s.산출물({'홍보id': hid, '홍보확인': False})
        with self.assertRaises(ValueError):
            s.산출물({'홍보id': hid, '홍보확인': True, '표현처리': {r['필터키'][0]: '고침필요'}})
        out = s.산출물({'홍보id': hid, '홍보확인': True, '표현처리': {r['필터키'][0]: '그대로둠'}, '받는쪽': 'O1 대구광역시 중구청 관광과'})
        self.assertEqual(s.상태(hid)['상태'], '산출물완료')
        self.assertEqual({x['항목']: x['결과'] for x in out['산출물']['대조']['항목']}['코스'], '같음')
        for name in ['결재파일.html', '제안서.html', '홍보물묶음.html']:
            text = (폴더 / '산출물' / name).read_text(encoding='utf-8')
            self.assertNotIn('W1', __import__('re').sub(r'data:image/[^"\s]+','',text))  # 경고는 내부 묶음에만 보관한다
            self.assertNotIn('[미확인: 식비 포함 여부]', text)
            self.assertNotIn('<script', text)
        self.assertIn('인기', (폴더 / '산출물/5단계_묶음.json').read_text(encoding='utf-8'))  # 내부 기록은 보존

    def test_용어집_표기만_걸리면_다시_부르지_않고_담당자_확인으로_남김(self):
        # 12/03: 단어 하나 때문에 두 날을 통째로 다시 쓰느라 약 3분이 더 걸렸다.
        fn = 가짜홍보(번역='近代の路地')  # 용어집 표기 大邱近代通り 없음
        s = self.서비스(fn)
        hid = s.시작(self.값())['홍보id']
        st = self.기다리기(s, hid)
        self.assertEqual(fn.호출, 1)
        self.assertEqual(st['상태'], '홍보완료')
        self.assertIn('1건이 남았습니다', st['안내'])
        self.assertTrue(any('용어집' in x for x in s.결과(hid)['검사']['검사결과']))
        self.assertFalse((self.runs / hid / '4단계_결과_2회.md').exists())

    def test_대조는_빠진_장면과_근거없음_경고를_찾음(self):
        홍보 = json.loads(가짜홍보(경고='없음')('', '입력 JSON:\n' + json.dumps({'확정코스': 코스(), '담당자선택': {'코스이름': 'x'}})).split('\n', 1)[1].rsplit('\n', 1)[0])
        홍보['대응표'] = 홍보['대응표'][:1]
        b = 산출물.묶기(입력2()['조건'], 입력2(), 코스(), 홍보, {'톤앤매너': 'A'})
        결과 = {x['항목']: x['결과'] for x in b['대조']['항목']}
        self.assertEqual(결과['코스'], '다름')
        self.assertEqual(결과['미확인 표시'], '다름')
        self.assertTrue(any(x['단계'] == '5단계' for x in b['남은경고']))


if __name__ == '__main__':
    unittest.main()


_원래코스 = 코스


def 이틀코스():
    c = _원래코스()
    c['칸목록'].append({'칸ID': '낮-2', '일차': 2, '시간칸': '낮', '안': '공통', '장소명': '근대골목 (대구광역시 중구)',
                     '시각': {'값': '10:00', '종류': '가정'}, '근거ID': ['R01'], '운영주체후보': ['O1']})
    return c


def 나눠쓰는가짜(지연=0.3, 실패일차=None, 깨진일차=None):
    """담당장면ID만 쓰는 가짜 홍보 AI. 동시에 몇 개가 돌았는지 센다."""
    import threading
    기본 = 가짜홍보()
    잠금 = threading.Lock()
    def fn(agent, req):
        d = json.loads(req.split('입력 JSON:\n', 1)[1].split('\n\n이전 결과')[0])
        담당 = d.get('담당장면ID')
        일차 = d.get('담당일차')
        with 잠금:
            fn.호출 += 1
            fn.동시 += 1
            fn.최대동시 = max(fn.최대동시, fn.동시)
            fn.요청.append(d)
        try:
            time.sleep(지연)
            if 일차 == 실패일차:
                raise TimeoutError('시험용 시간 초과')
            if 일차 == 깨진일차 and fn.호출 <= 2:
                return '형식이 깨진 응답'
            원문 = 기본(agent, req)
            out = json.loads(원문.split('```json\n', 1)[1].rsplit('\n```', 1)[0])
            if 담당 is not None:
                for 이름 in ['대응표', '문구목록', '번역목록', '표현필터']:
                    out[이름] = [r for r in out[이름] if r['장면ID'] in 담당]
                out['시안']['장면별'] = [r for r in out['시안']['장면별'] if r['장면ID'] in 담당]
                if '코스카드는 빈 객체 {}' in req:  # 12/03: 공통값은 마지막 날 요청만 쓴다(1일차 일 줄이기)
                    out['코스카드'] = {}
                    out['홍보물문구'] = []
                    out['시안'] = {'장면별': out['시안']['장면별']}
            return '```json\n' + json.dumps(out, ensure_ascii=False) + '\n```'
        finally:
            with 잠금:
                fn.동시 -= 1
    fn.호출 = fn.동시 = fn.최대동시 = 0
    fn.요청 = []
    return fn


class 홍보나눠쓰기시험(unittest.TestCase):
    """P1: 1박2일은 일차별로 장면을 나눠 동시에 쓰고, 합친 뒤 기존 검사를 그대로 한다."""
    def setUp(self):
        with mock.patch(__name__ + '.코스', 이틀코스):
            홍보시험.setUp(self)

    tearDown = 홍보시험.tearDown if hasattr(홍보시험, 'tearDown') else (lambda self: self.tmp.cleanup())
    서비스 = 홍보시험.서비스
    값 = 홍보시험.값
    기다리기 = 홍보시험.기다리기

    def test_일차별로_동시에_부르고_합친뒤_검사한다(self):
        fn = 나눠쓰는가짜()
        s = self.서비스(fn)
        hid = s.시작(self.값())['홍보id']
        st = self.기다리기(s, hid)
        self.assertEqual(st['상태'], '홍보완료', st)
        self.assertEqual(fn.호출, 2)
        self.assertEqual(fn.최대동시, 2)  # 두 일차가 동시에 돌았다
        self.assertEqual(sorted(tuple(d['담당장면ID']) for d in fn.요청), [('낮-1', '저녁-1'), ('낮-2',)])
        for d in fn.요청:  # 전체 코스·말투 지침은 양쪽에 같이 준다
            self.assertEqual(len(d['확정코스']['칸목록']), 3)
        r = s.결과(hid)
        self.assertEqual([x['장면ID'] for x in r['홍보']['문구목록']], ['낮-1', '저녁-1', '낮-2'])  # 코스 순서
        self.assertEqual(r['검사']['검사결과'], ['통과'])
        폴더 = self.runs / hid
        for 일차 in [1, 2]:
            self.assertTrue((폴더 / f'4단계_결과_1회_{일차}일차.md').is_file())
        self.assertTrue((폴더 / '4단계_결과_1회.md').is_file())  # 합친 결과도 같은 이름으로 남김
        입력 = json.loads((폴더 / '4단계_입력.json').read_text(encoding='utf-8'))
        self.assertNotIn('담당장면ID', 입력)

    def test_표지_홍보물문구는_마지막날_요청만_써서_1일차가_가볍다(self):
        fn = 나눠쓰는가짜(지연=0.05)
        s = self.서비스(fn)
        hid = s.시작(self.값())['홍보id']
        self.assertEqual(self.기다리기(s, hid)['상태'], '홍보완료')
        r = s.결과(hid)
        self.assertTrue(r['홍보']['코스카드'])  # 합친 결과에는 마지막 날이 쓴 표지 값이 남는다
        self.assertEqual(r['검사']['검사결과'], ['통과'])
        폴더 = self.runs / hid
        첫날 = __import__('app.단계4_홍보검토.홍보실행', fromlist=['x']).JSON_찾기((폴더 / '4단계_결과_1회_1일차.md').read_text(encoding='utf-8'))
        self.assertEqual(첫날['코스카드'], {})
        self.assertEqual(첫날['홍보물문구'], [])

    def test_한쪽이_멈추면_실패로_남기고_5단계로_넘기지않는다(self):
        fn = 나눠쓰는가짜(실패일차=2)
        s = self.서비스(fn)
        hid = s.시작(self.값())['홍보id']
        self.assertEqual(self.기다리기(s, hid)['상태'], '실패')
        self.assertTrue((self.runs / hid / 'AI_오류.json').is_file())
        with self.assertRaises(ValueError):
            s.산출물({'홍보id': hid, '홍보확인': True})

    def test_한쪽_형식이_깨지면_문제를_알려_한번만_다시_부른다(self):
        fn = 나눠쓰는가짜(지연=0.05, 깨진일차=2)
        s = self.서비스(fn)
        hid = s.시작(self.값())['홍보id']
        st = self.기다리기(s, hid)
        self.assertEqual(st['상태'], '홍보완료', st)
        self.assertEqual(fn.호출, 4)
        self.assertTrue((self.runs / hid / '4단계_결과_2회_2일차.md').is_file())


class 랜딩일본어제목시험(unittest.TestCase):
    def test_지역계절기간_낱말만_일본어로_바꾸고_그밖은_그대로(self):
        from app.단계4_홍보검토.디자인 import _일본어코스명, _일본어기간
        self.assertEqual(_일본어코스명('중구 가을 1박2일 여행'), '中区・秋・1泊2日の旅')
        self.assertEqual(_일본어기간('당일'), '日帰り')
        # 담당자가 지은 이름은 지어내 번역하지 않는다.
        self.assertEqual(_일본어코스명('치킨 수도 하룻밤'), '치킨 수도 하룻밤')
