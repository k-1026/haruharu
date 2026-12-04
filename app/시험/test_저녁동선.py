import copy
import unittest
from unittest.mock import Mock


def course(last='관광B'):
    return {'칸목록':[
        {'칸ID':'낮-1','일차':1,'시간칸':'낮','장소명':'관광A','머무는시간':120},
        {'칸ID':'점심-1','일차':1,'시간칸':'점심','장소명':'점심 권역'},
        {'칸ID':'낮-2','일차':1,'시간칸':'낮','장소명':last,'머무는시간':120},
        {'칸ID':'저녁-1','일차':1,'시간칸':'저녁','장소명':'저녁 권역'},
        {'칸ID':'밤-1','일차':1,'시간칸':'밤','장소명':'밤 산책'}]}


# 직전 관광지 이름 → (직전→후보 분, 후보→밤 분). 실제 길찾기 대신 시험용 값.
거리표={'관광B':({'통닭1':29,'국밥':22},{'통닭1':12,'국밥':10}),
        '가까운관광':({'통닭1':9,'국밥':12},{'통닭1':12,'국밥':10}),
        '조금가까운관광':({'통닭1':24,'국밥':18},{'통닭1':12,'국밥':10})}


def 측정(c,row,conditions):
    prev=[r for r in c['칸목록'] if r['시간칸']=='낮'][-1]['장소명']
    before,after=거리표[prev]
    return {'앞장소':prev,'뒤장소':'밤 산책','앞':before,'뒤':after,'후보수':len(before)}


class 저녁동선시험(unittest.TestCase):
    def test_가장먼후보가_20분을넘으면_보완필요와_원인을_낸다(self):
        from app.단계3_코스검토.저녁동선 import 점검
        r=점검(course(),{},측정=측정)[0]
        self.assertTrue(r['보완필요'])
        self.assertEqual(r['앞']['최대분'],29)
        self.assertIn('관광B',r['원인']);self.assertIn('통닭1',r['원인']);self.assertIn('29분',r['원인'])
        self.assertFalse(점검(course('가까운관광'),{},측정=측정)[0]['보완필요'])

    def test_보완은_한번만_하고_나아진결과만_채택한다(self):
        from app.단계3_코스검토.저녁동선 import 보완
        c=course();before=copy.deepcopy(c)
        better=course('가까운관광');callback=Mock(return_value=better)
        result,record=보완(c,{},callback,측정=측정)
        self.assertEqual(callback.call_count,1);self.assertTrue(record['반영'])
        self.assertEqual(result,better);self.assertEqual(c,before)
        self.assertFalse(any(x['보완필요'] for x in record['점검']))

    def test_그래도경고면_더나은쪽을_쓰고_원인과_다음행동을_남긴다(self):
        from app.단계3_코스검토.저녁동선 import 보완
        partly=course('조금가까운관광')
        result,record=보완(course(),{},lambda _:partly,측정=측정)
        self.assertEqual(result,partly);self.assertTrue(record['반영'])
        self.assertTrue(record['점검'][0]['보완필요'])
        self.assertIn('일정 시간 조정 요청',record['안내'])

    def test_나빠지거나_실패한보완은_버리고_초안을_유지한다(self):
        from app.단계3_코스검토.저녁동선 import 보완
        c=course('조금가까운관광')
        for bad in [None,{'칸목록':[]},course('관광B')]:
            result,record=보완(c,{},lambda _,b=bad:b,측정=측정)
            self.assertEqual(result,c);self.assertTrue(record['시도']);self.assertFalse(record['반영'])
            self.assertIn('일정 시간 조정 요청',record['안내'])

    def test_경고가없거나_비활성이면_AI를_부르지않는다(self):
        from app.단계3_코스검토.저녁동선 import 보완
        callback=Mock()
        보완(course('가까운관광'),{},callback,측정=측정)
        보완(course(),{},callback,enabled=False,측정=측정)
        callback.assert_not_called()

    def test_확정방문과_저녁칸을_잃거나_낮구성을_망친보완은_채택하지않는다(self):
        from app.단계3_코스검토.저녁동선 import 보완
        c=course();c['칸목록'][0]['시각']={'값':'10:00','종류':'확정'}
        moved=course('가까운관광');moved['칸목록'][0]['장소명']='다른곳'
        moved['칸목록'][0]['시각']={'값':'10:00','종류':'확정'}
        self.assertFalse(보완(c,{},lambda _:moved,측정=측정)[1]['반영'])
        no_dinner=course('가까운관광');no_dinner['칸목록']=[r for r in no_dinner['칸목록'] if r['시간칸']!='저녁']
        self.assertFalse(보완(course(),{},lambda _:no_dinner,측정=측정)[1]['반영'])
        thin=course('가까운관광');thin['칸목록'][0]['머무는시간']=30;thin['칸목록'][2]['머무는시간']=30
        self.assertFalse(보완(course(),{},lambda _:thin,측정=측정)[1]['반영'])
        risky=course('가까운관광');risky['미확인사항']=[{'종류':'운영 충돌','내용':'마감 이후'}]
        self.assertFalse(보완(course(),{},lambda _:risky,측정=측정)[1]['반영'])

    def test_측정실패나_이동미확인은_보완대상으로_보지않는다(self):
        from app.단계3_코스검토.저녁동선 import 점검
        def broken(*_):raise ValueError('식사 일정을 다시 선택하세요.')
        self.assertFalse(점검(course(),{},측정=broken)[0]['보완필요'])
        unknown=lambda *_:{'앞장소':'관광B','뒤장소':None,'앞':{'통닭1':None},'뒤':{},'후보수':1}
        self.assertFalse(점검(course(),{},측정=unknown)[0]['보완필요'])

    def test_보여줄후보가_없으면_보완필요(self):
        from app.단계3_코스검토.저녁동선 import 점검
        empty=lambda *_:{'앞장소':'관광B','뒤장소':'밤 산책','앞':{},'뒤':{},'후보수':0}
        r=점검(course(),{},측정=empty)[0]
        self.assertTrue(r['보완필요']);self.assertIn('후보',r['원인'])


class 초기실행연결시험(unittest.TestCase):
    def test_초기AB실행은_저녁을_AI없이_코드로_한번_다듬고_나아진A와_B를_보존한다(self):
        # 12/01 ②: 저녁 동선 다듬기는 AI 재요청 없이 코드(코드로_다듬기)로 한다
        import json
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        from app.서버.관리자실행 import 코스시험
        from app.서버.관리자조회 import 결과저장소
        from app.단계3_코스검토 import 저녁동선
        far=course();b=course('가까운관광');far['대안제안']={'이유':'별도 대안','코스':b}
        near=course('가까운관광');near['저녁동선코드수정']='저녁-1 앞 관광지 → P9'
        with tempfile.TemporaryDirectory() as tmp:
            service=코스시험(결과저장소(tmp),실행함수=Mock(return_value='{"A":{"칸":[],"식사":[]}}'))
            with patch.object(service,'_시험',return_value=Path(tmp)),patch.object(service,'_결과검사') as check,\
                 patch('app.단계3_코스검토.코스조립.후보표_만들기',return_value={'장소':{},'이동':[],'근거':[],'운영주체':[]}),\
                 patch('app.단계3_코스검토.코스조립.조립',side_effect=[(far,[])]),\
                 patch.object(저녁동선,'코드로_다듬기',side_effect=[near]) as 다듬기,\
                 patch.object(저녁동선,'_실제측정',측정):
                service._실행('test',{'기획모드':'자율이용'},{})
            self.assertEqual(service.실행함수.call_count,1)   # 첫 주문서만 AI
            self.assertEqual(다듬기.call_count,1)              # 먼 A만 다듬는다(B는 이미 가까움)
            self.assertIn('저녁동선원칙',service.실행함수.call_args_list[0].args[1])
            result=json.loads(check.call_args.args[2])
            기록=result['저녁동선보완기록']
            self.assertTrue(기록['반영']);self.assertEqual(기록['방식'],'코드');self.assertIn('P9',기록['고친곳'])
            self.assertEqual(result['칸목록'][2]['장소명'],'가까운관광')
            self.assertEqual(result['대안제안']['코스']['칸목록'],b['칸목록'])
            self.assertTrue((Path(tmp)/'3단계_저녁동선보완.json').is_file())


class 코드다듬기시험(unittest.TestCase):
    def 준비(self):
        표={'장소':{'P1':{'장소명':'관광A','코스칸':'낮','장소유형':'관광지','상태':'확인'},
                   'P2':{'장소명':'점심 권역','코스칸':'점심','장소유형':'시장','상태':'확인'},
                   'P3':{'장소명':'관광B','코스칸':'낮','장소유형':'관광지','상태':'확인'},
                   'P4':{'장소명':'저녁 권역','코스칸':'저녁','장소유형':'식당','상태':'확인'},
                   'P5':{'장소명':'밤 산책','코스칸':'밤','장소유형':'야간산책(거리)','상태':'확인'},
                   'P6':{'장소명':'조금가까운관광','코스칸':'낮','장소유형':'관광지','상태':'확인'},
                   'P7':{'장소명':'가까운관광','코스칸':'낮','장소유형':'관광지','상태':'확인'},
                   'P8':{'장소명':'옆식당','코스칸':'점심·저녁','장소유형':'식당','상태':'확인'},
                   'P9':{'장소명':'다른 밤','코스칸':'밤','장소유형':'야간산책(거리)','상태':'확인'}}}
        order={'칸':[{'칸ID':'낮-1','일차':1,'시간칸':'낮','장소':'P1','머무는분':120},
                     {'칸ID':'점심-1','일차':1,'시간칸':'점심','장소':'P2','머무는분':60},
                     {'칸ID':'낮-2','일차':1,'시간칸':'낮','장소':'P3','머무는분':120},
                     {'칸ID':'저녁-1','일차':1,'시간칸':'저녁','장소':'P4','머무는분':90},
                     {'칸ID':'밤-1','일차':1,'시간칸':'밤','장소':'P5','머무는분':40}],'식사':[]}
        return 표,order

    def test_한곳고치기안들_중_저녁후보와_가장_가까운_안을_고른다(self):
        from unittest.mock import patch
        from app.단계3_코스검토 import 저녁동선
        표,order=self.준비();시도=[]
        def 조립(주문,표_,입력):
            이름들=[표['장소'][x['장소']]['장소명'] for x in 주문['안']['칸']];시도.append(이름들)
            c=course(이름들[2]);c['칸목록'][0]['장소명']=이름들[0]
            return c,[]
        with patch('app.단계3_코스검토.코스조립.조립',side_effect=조립),\
             patch('app.단계3_코스검토.낮구성._주문서로',return_value=order):
            새=저녁동선.코드로_다듬기(course(),표,{},{},측정=측정)
        self.assertEqual(새['칸목록'][2]['장소명'],'가까운관광')   # 29분 → 9분
        self.assertIn('P7',새['저녁동선코드수정'])
        self.assertFalse([x for x in 시도 if '옆식당' in x])          # 식당은 관광 자리에 넣지 않는다
        self.assertTrue([x for x in 시도 if x[4]!='밤 산책'])          # 밤 장소 바꾸기도 시도한다

    def test_고칠_필요가_없으면_조립하지_않는다(self):
        from unittest.mock import patch
        from app.단계3_코스검토 import 저녁동선
        표,_=self.준비()
        with patch('app.단계3_코스검토.코스조립.조립') as 조립:
            self.assertIsNone(저녁동선.코드로_다듬기(course('가까운관광'),표,{},{},측정=측정))
        조립.assert_not_called()


if __name__=='__main__':
    unittest.main()
