"""실제 저장 응답의 B 누락 형태를 재현한다. 외부 AI 호출 없음."""
import copy
import json
import unittest
from tempfile import TemporaryDirectory

from app.공통 import 기획기록 as 기록
from app.단계3_코스검토 import 대안비교


def 칸(id,일차,시간칸,p):
    return {'칸ID':id,'일차':일차,'시간칸':시간칸,'장소':p,'머무는분':60,'근거':[],'운영':[],'이유':''}


class 보완시험(unittest.TestCase):
    def 준비(self):
        r = 기록.새_기록({'계절':'가을','언어권':['일본어'],'지역':['중구'],'체류기간':'1박2일'},
                       '사람:담당자', '일본인 커플', 기록id='demo')
        r['실행정책']={'모드':'자율이용','대안비교':True}
        a={'칸목록':[{'일차':1,'시간칸':'낮','장소명':'대구광역시 중구 근대골목'},
                     {'일차':2,'시간칸':'오전','장소명':'대구광역시 중구 향촌문화관'}]}
        기록.추가(r,'코스안',{'안id':'A','코스':a},'에이전트:코스')
        대안비교.등록(r,None,'')
        return r,a

    def test_누락시_B만_한번_보완하고_A와_조건을_보존(self):
        r,a=self.준비();before=copy.deepcopy(a);calls=[]
        b={'안':{'칸':[칸('낮-1',1,'낮','P2'),칸('낮-2',2,'낮','P10')],'식사':[]},'이유':'시장 중심으로 이동 축소','무엇을':'첫날 낮 관광 변경'}
        def ai(path,text):
            calls.append(json.loads(text))
            return json.dumps(b,ensure_ascii=False)
        with TemporaryDirectory() as root:
            self.assertTrue(대안비교.보완(r,root,ai))
            대안비교.보완(r,root,ai)
        self.assertEqual(len(calls),1)
        self.assertEqual(calls[0]['조건']['지역'],['중구'])
        self.assertEqual(calls[0]['원래요청']['목표'],'일본인 커플')
        self.assertEqual(a,before)
        self.assertEqual(r['대안상태']['상태'],'생성')

    def test_만들수없다는_이유를_보존하고_반복하지않음(self):
        r,_=self.준비();calls=[]
        def ai(*args):
            calls.append(1);return '{"안":null,"대안불가이유":"중구 안에서 확인된 대체 후보가 부족합니다."}'
        with TemporaryDirectory() as root:
            self.assertFalse(대안비교.보완(r,root,ai))
            대안비교.보완(r,root,ai)
        self.assertEqual(len(calls),1)
        self.assertIn('후보가 부족',r['대안상태']['이유'])
        self.assertEqual(len(r['코스안']),1)

    def test_첫판단이_만들수없다여도_한번더_요청하고_앞선이유를_전한다(self):
        # 12/03: 첫 코스에서 AI가 B안을 비워도(대안명시불가 아님) 보완을 한 번 더 부르고, 앞선 이유를 지시에 넣는다
        r,_=self.준비();r['첫대안불가이유']='A안이 이미 걷는 구간을 짧게 묶었다';calls=[]
        b={'안':{'칸':[칸('낮-1',1,'낮','P2'),칸('낮-2',2,'낮','P10')],'식사':[]},'이유':'시장 중심','무엇을':'첫날 낮 변경'}
        def ai(path,text):
            calls.append(json.loads(text));return json.dumps(b,ensure_ascii=False)
        with TemporaryDirectory() as root:
            self.assertTrue(대안비교.보완(r,root,ai))
        self.assertEqual(len(calls),1)
        self.assertIn('걷는 구간을 짧게',calls[0]['B안보완요청']['지시'])
        self.assertIn('다시 시도',calls[0]['B안보완요청']['지시'])
        self.assertEqual(r['대안상태']['상태'],'생성')

    def test_보완요청에_쓸_볼거리_후보와_개수를_콕_집어준다(self):
        # 12/03 실측(11:30): '절반 이상'만 말하자 AI가 A안 순서만 바꿨다 → 후보 이름과 최소 개수를 지시에 넣는다
        r,_=self.준비();calls=[]
        def ai(path,text):
            calls.append(json.loads(text));return '{"안":null,"대안불가이유":"없음"}'
        with TemporaryDirectory() as root:
            대안비교.보완(r,root,ai)
        지시=calls[0]['B안보완요청']['지시']
        self.assertRegex(지시,r'최소 \d+곳')
        self.assertIn('쓸 후보:',지시)
        self.assertIn('순서·날짜만 바꾼 것은 바꾼 것으로 세지 않는다',지시)

    def test_중구밖이나_둘째날이없는_보완안은_거절(self):
        for p,day in [('P8',True),('P2',False)]:  # P8 = 동구 평화시장(후보표 밖), 둘째 날 없음
            r,a=self.준비();칸들=[칸('낮-1',1,'낮',p)]+([칸('낮-2',2,'낮','P10')] if day else [])
            b={'안':{'칸':칸들,'식사':[]},'이유':'조정'}
            with TemporaryDirectory() as root:
                self.assertFalse(대안비교.보완(r,root,lambda *args:json.dumps(b,ensure_ascii=False)))
            self.assertTrue(r['대안상태']['이유'])

    def test_연결실패도_이유가_남고_A는_볼수있음(self):
        r,_=self.준비()
        def ai(*args):raise ValueError('연결 실패')
        with TemporaryDirectory() as root:self.assertFalse(대안비교.보완(r,root,ai))
        self.assertIn('실패',r['대안상태']['이유'])
        self.assertEqual(len(r['코스안']),1)
