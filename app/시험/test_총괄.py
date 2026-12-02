import json
import unittest
from pathlib import Path
from app.공통 import 기획기록 as 기록모듈
from app.공통 import 총괄


def rec():
    return 기록모듈.새_기록({'체류기간':'당일','코스작성조건':{}},'사람:담당자',기록id='t')


def 코스(r,v):
    기록모듈.추가(r,'코스안',{'안id':'A','코스':{'칸목록':[],'식사목록':[]},'버전':v},'에이전트:코스')


class 규칙시험(unittest.TestCase):
    def test_코스없으면_코스(self):
        self.assertEqual(총괄.다음_할일(rec())['행동'],'코스')

    def test_점검없으면_점검_있으면_검증(self):
        r=rec();코스(r,1);self.assertEqual(총괄.다음_할일(r)['행동'],'점검')
        기록모듈.추가(r,'경고',{'종류':'코드점검','안id':'A','버전':1},'코드:점검')
        self.assertEqual(총괄.다음_할일(r)['행동'],'검증')

    def test_반려_수집이면_수집_뒤에_코스(self):
        r=rec();코스(r,1);기록모듈.추가(r,'경고',{'종류':'코드점검','안id':'A','버전':1},'코드:점검')
        기록모듈.실행_기록(r,'에이전트:검증','검증','A','x','반려')
        기록모듈.추가(r,'경고',{'종류':'검증','안id':'A','버전':1,'되돌릴곳':'수집','문구':'평일 밤 후보 없음'},'에이전트:검증')
        기록모듈.추가(r,'경고',{'종류':'검증결과','안id':'A','버전':1,'통과':False},'에이전트:검증')
        d=총괄.다음_할일(r);self.assertEqual(d['행동'],'수집');self.assertIn('평일 밤',d['대상'])
        기록모듈.실행_기록(r,'에이전트:수집','수집','평일 밤','x','성공')
        self.assertEqual(총괄.다음_할일(r)['행동'],'담당자에게')  # 찾은 후보가 없으면 다시 써도 소용없음 → 자료 부족으로 넘김
        기록모듈.추가(r,'후보',{'이름':'향촌문화관','출처ID':'S70'},'에이전트:수집')
        self.assertEqual(총괄.다음_할일(r)['행동'],'코스')  # 찾은 후보가 있으면 코스에 반영

    def test_반려_담당자면_담당자에게_통과도_담당자에게(self):
        점검=lambda r:기록모듈.추가(r,'경고',{'종류':'코드점검','안id':'A','버전':1},'코드:점검')
        r=rec();코스(r,1);점검(r)
        기록모듈.추가(r,'경고',{'종류':'검증','안id':'A','버전':1,'되돌릴곳':'담당자','문구':'?'},'에이전트:검증')
        기록모듈.추가(r,'경고',{'종류':'검증결과','안id':'A','버전':1,'통과':False},'에이전트:검증')
        self.assertEqual(총괄.다음_할일(r)['행동'],'담당자에게')
        r=rec();코스(r,1);점검(r);기록모듈.추가(r,'경고',{'종류':'검증결과','안id':'A','버전':1,'통과':True},'에이전트:검증')
        self.assertEqual(총괄.다음_할일(r)['행동'],'담당자에게')


class 돌리기시험(unittest.TestCase):
    def test_모의흐름_되돌아갔다가_통과(self):
        r=rec();steps=총괄.돌리기(r,Path('.'),실행함수=총괄.모의응답())
        self.assertEqual([s['행동'] for s in steps],['코스','점검','검증','수집','코스','점검','검증','담당자에게'])
        self.assertEqual(r['결정이력'][-1]['행동'],'담당자에게')
        self.assertEqual(len(r['후보']),1)

    def test_계속반려면_한도로_멈춤(self):
        def fn(p,i):
            if p.endswith('코스주문.md'):return '{"안":{"칸":[],"식사":[]}}'
            return json.dumps({'통과':False,'문제':[{'종류':'운영','대상':'x','내용':'y','되돌릴곳':'코스'}]},ensure_ascii=False)
        r=rec();steps=총괄.돌리기(r,Path('.'),실행함수=fn)
        self.assertLessEqual(len(steps),20);self.assertEqual(steps[-1]['행동'],'담당자에게')
        self.assertIn('최대 4버전',steps[-1]['이유']);self.assertEqual(기록모듈.버전목록(r,'A'),[1,2,3,4])


def 반려(r,v,곳='수집',문구='평일 밤 후보 없음'):
    기록모듈.추가(r,'경고',{'종류':'코드점검','안id':'A','버전':v,'문구':'점검'},'코드:점검')
    기록모듈.추가(r,'경고',{'종류':'검증','안id':'A','버전':v,'되돌릴곳':곳,'문구':문구},'에이전트:검증')
    기록모듈.추가(r,'경고',{'종류':'검증결과','안id':'A','버전':v,'통과':False,'문구':'검증 반려'},'에이전트:검증')


class 속도시험(unittest.TestCase):
    """11/30 속도 피드백: 검증·검사는 빼지 않고 헛도는 AI 호출만 줄인다."""
    def test_C4_실패한_자료수집은_다음버전에서도_반복하지않는다(self):
        r=rec();코스(r,1);반려(r,1)
        self.assertEqual(총괄.다음_할일(r)['행동'],'수집')
        기록모듈.실행_기록(r,'에이전트:수집','수집','평일 밤','응답에 JSON 없음','실패')
        코스(r,2);반려(r,2)
        self.assertNotEqual(총괄.다음_할일(r)['행동'],'수집')
        상황값=총괄.상황(r)
        self.assertNotIn('수집',상황값['할수있는일'])
        self.assertIn('반복',총괄._검사(r,{'행동':'수집','지시':'평일 밤'},{**상황값,'할수있는일':총괄.행동목록}))

    def test_C3_수집뒤_코스재작성은_AI판단없이_진행한다(self):
        불린=[]
        def fn(p,i):
            불린.append(Path(p).name)
            if p.endswith('코스주문.md'):return '{"안":{"칸":[],"식사":[]}}'
            if p.endswith('수집.md'):return json.dumps({'후보':[{'이름':'향촌문화관','출처ID':'S70','출처등급':'공식'}]},ensure_ascii=False)
            if p.endswith('총괄.md'):
                if '검증.md' not in 불린:return json.dumps({'행동':'코스','대상':'A','이유':'코스안 없음'},ensure_ascii=False)
                return json.dumps({'행동':'수집','대상':'A','지시':'평일 밤 후보','이유':'자료 부족'},ensure_ascii=False)
            if len([x for x in 불린 if x=='검증.md'])==1:
                return json.dumps({'통과':False,'문제':[{'종류':'자료','대상':'밤','내용':'평일 밤 후보 없음','되돌릴곳':'수집'}]},ensure_ascii=False)
            return '{"통과":true,"문제":[]}'
        r=rec();steps=총괄.돌리기(r,Path('.'),실행함수=fn,AI판단=True,빠른진행=True)
        행동=[s['행동'] for s in steps]
        self.assertEqual(행동,['코스','점검','검증','수집','코스','점검','검증','담당자에게'])
        # 첫 '코스'는 안이 없어서, '수집'은 AI가 판단. 수집 직후 '코스'는 규칙이 하나로 정하므로 AI 판단을 생략한다.
        self.assertEqual(불린.count('총괄.md'),2)
        self.assertEqual(steps[4].get('판단','규칙'),'규칙')

    def test_C6_자료수집을_끄면_수집하지않고_AI가_골라도_거절한다(self):
        불린=[]
        def fn(p,i):
            불린.append(Path(p).name)
            if p.endswith('총괄.md'):return json.dumps({'행동':'수집','대상':'A','지시':'평일 밤 후보','이유':'자료 부족'},ensure_ascii=False)
            return '{"통과":true,"문제":[]}'
        r=rec();코스(r,1);반려(r,1)
        steps=총괄.돌리기(r,Path('.'),실행함수=fn,AI판단=True,빠른진행=True,자료수집=False)
        self.assertNotIn('수집',[s['행동'] for s in steps])
        self.assertNotIn('자료수집.md',불린)          # 30초씩 끊기던 수집 AI를 부르지 않는다
        self.assertEqual(steps[-1]['행동'],'담당자에게')  # 자료 부족은 담당자 확인으로 넘긴다
        self.assertEqual(총괄.다음_할일(r)['행동'],'수집')  # 끄지 않은 기본값은 그대로

    def test_화면_코스생성은_자료수집을_끄고_총괄을_돌린다(self):
        import inspect
        from app.공통 import 기획실행
        self.assertIn('자료수집=False',inspect.getsource(기획실행))

    def test_C5_코스재작성이_두번_실패하면_그안은_더_고쳐쓰지않는다(self):
        r=rec();코스(r,1);반려(r,1,'코스','점심 식사 장소 확인')
        self.assertEqual(총괄.다음_할일(r)['행동'],'코스')
        기록모듈.실행_기록(r,'에이전트:코스','코스','A안 2버전','주문서 문제: 안 점심-2: 식사 장소 반복 P2','실패')
        d=총괄.다음_할일(r)
        self.assertEqual((d['행동'],d['대상']),('코스','A'))  # 한 번은 다시 시도하되
        self.assertTrue(any('직전 시도 실패' in x and '반복 P2' in x for x in 총괄._보완요청(r,'A')))  # 실패 이유를 알려 준다
        기록모듈.실행_기록(r,'에이전트:코스','코스','A안 2버전','주문서 문제: 안 점심-2: 식사 장소 반복 P2','실패')
        d=총괄.다음_할일(r)
        self.assertEqual(d['행동'],'담당자에게');self.assertIn('2번 실패',d['이유'])
        상황값=총괄.상황(r)
        self.assertIn('실패',총괄._검사(r,{'행동':'코스','대상':'A'},상황값))

    def test_C5_실패뒤_재시도와_멈춤은_AI판단없이_진행한다(self):
        from unittest import mock
        r=rec();코스(r,1);반려(r,1,'코스','점심 식사 장소 확인')
        불린=[]
        def fn(p,i):
            불린.append(Path(p).name)
            return json.dumps({'행동':'코스','대상':'A','지시':'점심 고치기','이유':'AI 수정 남음'},ensure_ascii=False)
        def 실패하는_코스짜기(기록,안id,runs루트,보완요청,실행함수=None,**k):
            기록모듈.실행_기록(기록,'에이전트:코스','코스',f'{안id}안 2버전','주문서 문제: 안 점심-2: 식사 장소 반복 P2','실패')
            return False
        with mock.patch.object(총괄.처리기,'코스짜기',실패하는_코스짜기):
            steps=총괄.돌리기(r,Path('.'),실행함수=fn,AI판단=True,빠른진행=True)
        self.assertEqual([s['행동'] for s in steps],['코스','코스','담당자에게'])
        self.assertEqual(불린.count('총괄.md'),1)  # 첫 결정만 AI, 실패 뒤 재시도·멈춤은 규칙


class 대안고쳐쓰기시험(unittest.TestCase):
    def test_첫생성에서는_B안을_고쳐쓰지않고_검증결과만_남긴다(self):
        # 12/01 ④ 뒤 실측: 규칙 총괄이 A·B 둘 다 고쳐 써 약 35초 더 걸림. 화면 첫 생성은 A만 고친다.
        r=rec();코스(r,2)
        기록모듈.안_추가(r,'B','시험용 대안','에이전트:총괄')
        기록모듈.추가(r,'코스안',{'안id':'B','코스':{'칸목록':[],'식사목록':[]},'버전':1},'에이전트:코스')
        for 안,v in [('A',2),('B',1)]:
            기록모듈.추가(r,'경고',{'종류':'코드점검','안id':안,'버전':v},'코드:점검')
        기록모듈.추가(r,'경고',{'종류':'검증결과','안id':'A','버전':2,'통과':True},'에이전트:검증')
        기록모듈.추가(r,'경고',{'종류':'검증','안id':'B','버전':1,'되돌릴곳':'코스','문구':'[운영] 낮-2 이동 부족'},'에이전트:검증')
        기록모듈.추가(r,'경고',{'종류':'검증결과','안id':'B','버전':1,'통과':False},'에이전트:검증')
        self.assertEqual((총괄.다음_할일(r)['행동'],총괄.다음_할일(r)['대상']),('코스','B'))  # 기본값은 그대로
        설정=총괄._대안고쳐쓰기끔.set(True)
        try:
            self.assertEqual(총괄.다음_할일(r)['행동'],'담당자에게')
        finally:
            총괄._대안고쳐쓰기끔.reset(설정)

    def test_화면_코스생성은_대안고쳐쓰기를_끈다(self):
        import inspect
        from app.공통 import 기획실행
        self.assertIn('대안고쳐쓰기=False',inspect.getsource(기획실행))


class 동시검증시험(unittest.TestCase):
    def 두안(self):
        r=rec();코스(r,1)
        기록모듈.안_추가(r,'B','시험용 대안','에이전트:총괄')
        기록모듈.추가(r,'코스안',{'안id':'B','코스':{'칸목록':[{'칸ID':'낮-1','장소명':'B만'}],'식사목록':[]},'버전':1},'에이전트:코스')
        return r

    def test_C1_A검증중에_B검증AI를_동시에보내고_기록은_차례로_남긴다(self):
        import threading
        import time
        r=self.두안();진행=[];최대=[0];lock=threading.Lock()
        def fn(p,i):
            with lock:진행.append(1);최대[0]=max(최대[0],len(진행))
            time.sleep(0.2)
            with lock:진행.pop()
            return '{"통과":true,"문제":[]}'
        steps=총괄.돌리기(r,Path('.'),실행함수=fn)
        self.assertEqual([s['행동'] for s in steps][:4],['점검','점검','검증','검증'])  # 코드 점검을 먼저 끝내 두 검증을 붙인다
        self.assertEqual(최대[0],2)          # 두 검증 AI 호출이 실제로 겹쳤다
        검증=[x for x in r['실행'] if x['에이전트']=='에이전트:검증'][:2]
        self.assertEqual([x['대상'] for x in 검증],['A안 1버전','B안 1버전'])
        self.assertEqual(sum(int(x.get('AI호출',0)) for x in 검증),2)
        self.assertEqual([x['통과'] for x in r['경고'] if x.get('종류')=='검증결과'][:2],[True,True])

    def test_C1_미리보낸_호출이_실패하면_평소처럼_다시부른다(self):
        r=self.두안();불린=[]
        def fn(p,i):
            안=json.loads(i).get('안id');불린.append(안)
            if 안=='B' and 불린.count('B')==1:raise ValueError('형식 오류')
            return '{"통과":true,"문제":[]}'
        총괄.돌리기(r,Path('.'),실행함수=fn)
        # 미리 보낸 B 호출의 오류는 B 차례에 평소와 같은 '실패'로 남고, A 검증은 영향받지 않는다
        self.assertTrue(any(x['에이전트']=='에이전트:검증' and x['결과']=='성공' and x['대상']=='A안 1버전' for x in r['실행']))
        self.assertTrue(any(x['에이전트']=='에이전트:검증' and x['결과']=='실패' and x['대상']=='B안 1버전' for x in r['실행']))


if __name__=='__main__':unittest.main()
