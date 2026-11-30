import copy
import unittest
from unittest.mock import patch


def course():
    return {'칸목록':[
        {'칸ID':'a','일차':1,'시간칸':'낮','장소명':'관광A','머무는시간':60},
        {'칸ID':'l','일차':1,'시간칸':'점심','장소명':'옛 점심 식당'},
        {'칸ID':'b','일차':1,'시간칸':'낮','장소명':'관광B','머무는시간':60},
        {'칸ID':'d','일차':1,'시간칸':'저녁','장소명':'저녁 권역'}]}


class 낮구성시험(unittest.TestCase):
    def test_보완은_한번만_하고_개선된결과만_채택한다(self):
        from app.단계3_코스검토.낮구성 import 구성보완
        c=course();before=copy.deepcopy(c);better=copy.deepcopy(c)
        better['칸목록'].insert(1,{'칸ID':'a2','일차':1,'시간칸':'낮','장소명':'근처 산책','머무는시간':30})
        callback=unittest.mock.Mock(return_value=better)
        result,record=구성보완(c,callback)
        self.assertTrue(record['반영']);self.assertEqual(callback.call_count,1)
        self.assertEqual(result,better);self.assertEqual(c,before)
        result,record=구성보완(c,lambda _: {'칸목록':[]})
        self.assertEqual(result,c);self.assertFalse(record['반영'])

    def test_부분수정_보완비활성화와_확정방문보존(self):
        from app.단계3_코스검토.낮구성 import 구성보완
        c=course();callback=unittest.mock.Mock()
        구성보완(c,callback,enabled=False);callback.assert_not_called()
        c['칸목록'][0]['시각']={'값':'10:00','종류':'확정'}
        changed=copy.deepcopy(c);changed['칸목록'][0]['머무는시간']=150
        changed['칸목록'][0]['장소명']='다른 장소'
        self.assertFalse(구성보완(c,lambda _:changed)[1]['반영'])

    def test_장소가늘어도_운영충돌을_늘린보완은_채택하지않는다(self):
        from app.단계3_코스검토.낮구성 import 구성보완
        c=course();changed=copy.deepcopy(c)
        changed['칸목록'][0]['머무는시간']=150
        changed['미확인사항']=[{'종류':'운영 충돌','내용':'마감 이후 방문'}]
        self.assertFalse(구성보완(c,lambda _:changed)[1]['반영'])
        changed.pop('미확인사항')
        changed['체크리스트']=[{'C번호':'C4','결과':'경고','메모':'30분 초과: 관광A→산책 50분'}]
        self.assertFalse(구성보완(c,lambda _:changed)[1]['반영'])

    def test_4F6_마지막날은_오전관광_점심으로_마무리하고_빈오전만_보완한다(self):
        """11/30 사용자 결정: 하룻밤 숙박이 핵심이라 2일차는 '오전 관광 → 점심'으로 마무리가 기본. 오후는 요구하지 않는다."""
        from app.단계3_코스검토.낮구성 import 구성점검, 구성원칙
        day1=[{'칸ID':'a','일차':1,'시간칸':'낮','장소명':'관광A','머무는시간':120},
              {'칸ID':'l','일차':1,'시간칸':'점심','장소명':'점심'},
              {'칸ID':'b','일차':1,'시간칸':'낮','장소명':'관광B','머무는시간':120},
              {'칸ID':'d','일차':1,'시간칸':'저녁','장소명':'저녁'},
              {'칸ID':'s','일차':1,'시간칸':'숙박','장소명':'숙소'}]
        끝=day1+[{'칸ID':'c','일차':2,'시간칸':'낮','장소명':'관광C','머무는시간':120},{'칸ID':'l2','일차':2,'시간칸':'점심','장소명':'점심2'}]
        # 오전 관광 → 점심으로 끝나면 보완할 구간이 없다(빈 오후를 만들지 않는다)
        self.assertFalse([x for x in 구성점검({'칸목록':끝}) if x['일차']==2 and x['보완필요']])
        self.assertFalse([x for x in 구성점검({'칸목록':끝}) if (x['일차'],x['시간대'])==(2,'오후')])
        # 15:59 실측처럼 2일차가 점심부터 시작하면 빈 오전을 보완필요로 잡는다
        빈오전=day1+[{'칸ID':'l2','일차':2,'시간칸':'점심','장소명':'점심2'},{'칸ID':'c','일차':2,'시간칸':'낮','장소명':'관광C','머무는시간':90}]
        r=[x for x in 구성점검({'칸목록':빈오전}) if (x['일차'],x['시간대'])==(2,'오전')]
        self.assertEqual(len(r),1);self.assertTrue(r[0]['보완필요']);self.assertEqual(r[0]['방문수'],0)
        self.assertIn('오전 일정 없음',r[0]['설명'])
        from pathlib import Path
        지침=Path('.claude/agents/코스주문.md').read_text(encoding='utf-8')
        for 문장 in ['마지막 날도 반드시 오전 관광 1곳 이상 → 점심으로 마무리','점심 한 칸만으로 마지막 날을 짜지 않는다']:
            self.assertIn(문장,지침);self.assertIn(문장,구성원칙)
        self.assertNotIn('오전 관광 → 점심 → 오후 관광',지침)

    def test_빈구간을_관광으로_채우면_여전히_짧아도_개선으로_채택한다(self):
        """16:58 실측: 빈 2일차 오전(0곳)에 90분 관광을 넣은 보완이 '보완필요 수'가 같다는 이유로 버려졌다."""
        from app.단계3_코스검토.낮구성 import 구성보완
        base=[{'칸ID':'a','일차':1,'시간칸':'낮','장소명':'관광A','머무는시간':120},
              {'칸ID':'l','일차':1,'시간칸':'점심','장소명':'점심'},
              {'칸ID':'b','일차':1,'시간칸':'낮','장소명':'관광B','머무는시간':60},
              {'칸ID':'d','일차':1,'시간칸':'저녁','장소명':'저녁'},
              {'칸ID':'s','일차':1,'시간칸':'숙박','장소명':'숙소'}]
        c={'칸목록':base+[{'칸ID':'l2','일차':2,'시간칸':'점심','장소명':'점심2'}]}
        better={'칸목록':base+[{'칸ID':'c','일차':2,'시간칸':'낮','장소명':'관광C','머무는시간':90},{'칸ID':'l2','일차':2,'시간칸':'점심','장소명':'점심2'}]}
        가까움={'관광B':(35.87,128.59),'저녁':(35.871,128.591),'관광C':(35.872,128.592),'점심2':(35.873,128.593),'숙소':(35.87,128.59)}
        with patch('app.단계3_코스검토.장소정보.좌표',side_effect=lambda n:가까움.get(n)):
            self.assertTrue(구성보완(c,lambda _:better)[1]['반영'])
        # 아무것도 채우지 못하고 그대로면 채택하지 않는다
        self.assertFalse(구성보완(c,lambda _:c)[1]['반영'])

    def test_4F4_새로생긴_가까운구간의_이동미확인은_채택을_막지않는다(self):
        from app.단계3_코스검토.낮구성 import 구성보완
        c=course();c['미확인사항']=[{'종류':'이동 시간 미확인','내용':'관광A → 옛 점심 식당 이동 기록 없음'}]
        c['체크리스트']=[{'C번호':'C4','결과':'확인 불가','메모':'이동 시간 미확인: a→l'}]
        better=copy.deepcopy(c)
        better['칸목록'].insert(1,{'칸ID':'a2','일차':1,'시간칸':'낮','장소명':'근처 산책','머무는시간':30})
        better['칸목록'].insert(4,{'칸ID':'b2','일차':1,'시간칸':'낮','장소명':'근처 박물관','머무는시간':40})
        better['미확인사항']=c['미확인사항']+[{'종류':'이동 시간 미확인','내용':'관광A → 근처 산책 이동 기록 없음'},
                                         {'종류':'이동 시간 미확인','내용':'관광B → 근처 박물관 이동 기록 없음'}]
        better['체크리스트']=[{'C번호':'C4','결과':'확인 불가','메모':'이동 시간 미확인: a→a2, a2→l, b→b2'}]
        가까움={'관광A':(35.870,128.590),'근처 산책':(35.872,128.592),'옛 점심 식당':(35.871,128.594),
               '관광B':(35.869,128.596),'근처 박물관':(35.868,128.598),'저녁 권역':(35.866,128.597)}
        with patch('app.단계3_코스검토.장소정보.좌표',side_effect=lambda n:가까움.get(n)):
            self.assertTrue(구성보완(c,lambda _:better)[1]['반영'])
        # 새 구간이 1km를 넘거나 위치를 모르면 예전처럼 채택하지 않는다
        멂={**가까움,'근처 박물관':(35.900,128.650)}
        with patch('app.단계3_코스검토.장소정보.좌표',side_effect=lambda n:멂.get(n)):
            self.assertFalse(구성보완(c,lambda _:better)[1]['반영'])
        모름={k:v for k,v in 가까움.items() if k!='근처 산책'}
        with patch('app.단계3_코스검토.장소정보.좌표',side_effect=lambda n:모름.get(n)):
            self.assertFalse(구성보완(c,lambda _:better)[1]['반영'])
        # 11/30 저녁: 저녁 기준과 같게 1km(15분)~1.3km(20분)는 채택하되 '이동 주의'를 남긴다
        조금멂={**가까움,'근처 박물관':(35.859,128.596)}  # 관광B에서 약 1.1km
        with patch('app.단계3_코스검토.장소정보.좌표',side_effect=lambda n:조금멂.get(n)):
            result,record=구성보완(c,lambda _:better)
        self.assertTrue(record['반영'])
        주의=[x for x in result['미확인사항'] if x['종류']=='이동 주의']
        self.assertEqual(len(주의),1)
        self.assertEqual(주의[0]['대상칸ID'],'b2')
        self.assertIn('관광B → 근처 박물관',주의[0]['내용'])
        self.assertIn('지도 앱',주의[0]['내용'])  # 원인과 다음 행동을 함께
        self.assertIn('이동 주의',record['안내'])
        self.assertFalse([x for x in better['미확인사항'] if x['종류']=='이동 주의'])  # AI 후보 원본은 그대로
        # 1.3km(20분)를 넘으면 채택하지 않는다
        넘음={**가까움,'근처 박물관':(35.8555,128.596)}  # 관광B에서 약 1.5km
        with patch('app.단계3_코스검토.장소정보.좌표',side_effect=lambda n:넘음.get(n)):
            self.assertFalse(구성보완(c,lambda _:better)[1]['반영'])

    def test_4F4_처리기_낮보완_요청에도_1km_규칙이_있다(self):
        import inspect
        from app.단계3_코스검토 import 처리기
        self.assertIn('가까움규칙',inspect.getsource(처리기))
        from pathlib import Path
        self.assertIn('1km',Path('.claude/agents/코스주문.md').read_text(encoding='utf-8'))

    def test_4F4_같은장소로_이어지는_구간은_이동미확인으로_세지않는다(self):
        from app.단계3_코스검토 import 코스조립
        import inspect
        src=inspect.getsource(코스조립)
        self.assertIn("번호들[a['칸ID']] == 번호들[b['칸ID']]",src)

    def test_실제초기실행은_AB중부족한안만_한번보완하고_B를_잃지않는다(self):
        import json
        import tempfile
        from pathlib import Path
        from app.서버.관리자실행 import 코스시험
        from app.서버.관리자조회 import 결과저장소
        sparse=course();b=course()
        for r in b['칸목록']:
            if r.get('시간칸')=='낮':r['머무는시간']=150
        sparse['대안제안']={'이유':'별도 대안','코스':b}
        better=copy.deepcopy(sparse)
        for r in better['칸목록']:
            if r.get('시간칸')=='낮':r['머무는시간']=150
        better.pop('대안제안')
        with tempfile.TemporaryDirectory() as tmp:
            service=코스시험(결과저장소(tmp),실행함수=unittest.mock.Mock(return_value='{"안":{"칸":[],"식사":[]}}'))
            with patch.object(service,'_시험',return_value=Path(tmp)),patch.object(service,'_결과검사') as check,patch('app.단계3_코스검토.코스조립.후보표_만들기',return_value={'장소':{},'이동':[],'근거':[],'운영주체':[]}),patch('app.단계3_코스검토.코스조립.조립',side_effect=[(sparse,[]),(better,[])]):
                service._실행('test',{'기획모드':'자율이용'}, {})
            self.assertEqual(service.실행함수.call_count,2)
            self.assertEqual(check.call_count,1)
            result=json.loads(check.call_args.args[2])
            self.assertTrue(result['낮구성보완기록']['반영'])
            self.assertEqual(result['대안제안']['코스']['칸목록'],b['칸목록'])
            self.assertIn('낮구성원칙',service.실행함수.call_args_list[0].args[1])
            # 4-F4(11/30): 더하는 방문은 앞뒤 장소와 1km 안이라는 규칙을 첫 요청과 보완 요청 모두에 담는다
            self.assertIn('1km',service.실행함수.call_args_list[0].args[1])
            self.assertIn('1km',service.실행함수.call_args_list[1].args[1])

    def test_고쳐쓴판에도_남은구간의_이동주의만_이어받는다(self):
        from app.단계3_코스검토.낮구성 import 이동주의_이어받기
        def 코스(*names):
            return {'칸목록':[{'칸ID':f'낮-{i}','일차':2,'시간칸':'낮','장소명':n} for i,n in enumerate(names,1)],
                    '미확인사항':[{'종류':'이동 시간 미확인','대상 칸ID':'낮-2','내용':'이동 기록 없음'}]}
        이전=코스('대구광역시 중구 약령시 한의약박물관','대구광역시 중구 국채보상운동기념관','대구광역시 중구 향촌문화관')
        이전['미확인사항']+=[
            # 예전 기록: '구간'이 없고 칸ID 키가 다르다 → 문장에서 구간을 읽는다
            {'종류':'이동 주의','대상칸ID':'낮-2','내용':'약령시 한의약박물관 → 국채보상운동기념관 직선 약 1.1km(걸어서 15~20분 예상). 지도 앱으로 확인하세요.'},
            {'종류':'이동 주의','대상칸ID':'낮-3','구간':['국채보상운동기념관','향촌문화관'],'내용':'국채보상운동기념관 → 향촌문화관 직선 약 1.2km(걸어서 15~20분 예상).'}]
        새=코스('대구광역시 중구 근대골목','대구광역시 중구 약령시 한의약박물관','대구광역시 중구 국채보상운동기념관')
        결과=이동주의_이어받기(이전,새)
        주의=[x for x in 결과['미확인사항'] if x['종류']=='이동 주의']
        self.assertEqual([(x['대상칸ID'],x['내용'][:6]) for x in 주의],[('낮-3','약령시 한의')])  # 사라진 구간은 넘기지 않음
        self.assertFalse([x for x in 새['미확인사항'] if x['종류']=='이동 주의'])  # 원본은 그대로
        self.assertEqual(len([x for x in 이동주의_이어받기(이전,결과)['미확인사항'] if x['종류']=='이동 주의']),1)  # 두 번 붙이지 않음
        self.assertIs(이동주의_이어받기({'미확인사항':[]},새),새)

    def test_고쳐쓴판의_새구간도_15에서20분이면_이동주의를_붙인다(self):
        from app.단계3_코스검토.낮구성 import 고쳐쓴판_이동주의
        def 코스(*names):
            return {'칸목록':[{'칸ID':f'낮-{i}','일차':1,'시간칸':'낮','장소명':n} for i,n in enumerate(names,1)],'미확인사항':[]}
        위치={'가':(35.860,128.596),'나':(35.8699,128.596),'다':(35.8701,128.597),'라':(35.880,128.596),'마':(35.8605,128.5965)}
        이전=코스('가','마')
        새=코스('가','나','다','라')  # 가→나 약 1.1km(새·주의), 나→다 약 0.1km(가까움), 다→라 약 1.1km(새·주의)
        with patch('app.단계3_코스검토.장소정보.좌표',side_effect=lambda n:위치.get(n)):
            결과=고쳐쓴판_이동주의(이전,새)
            주의=[x for x in 결과['미확인사항'] if x['종류']=='이동 주의']
            self.assertEqual([(x['대상칸ID'],x['구간']) for x in 주의],[('낮-2',['가','나']),('낮-4',['다','라'])])
            self.assertIn('고쳐 쓰며 새로 생긴 구간',주의[0]['내용'])
            self.assertEqual(새['미확인사항'],[])  # 원본은 그대로
            # 이미 있는 구간(이어받은 것 포함)은 다시 붙이지 않는다
            self.assertEqual(len([x for x in 고쳐쓴판_이동주의(이전,결과)['미확인사항'] if x['종류']=='이동 주의']),2)
            # 이전 판에도 있던 구간은 새 구간이 아니므로 붙이지 않는다
            self.assertIs(고쳐쓴판_이동주의(코스('가','나','다','라'),새),새)

    def test_확정종료시각도_보완으로_밀지않는다(self):
        from app.단계3_코스검토.낮구성 import 구성보완
        c=course();c['칸목록'][0]['종료시각']={'값':'11:00','종류':'확정'}
        changed=copy.deepcopy(c);changed['칸목록'][0].update({'머무는시간':150,'종료시각':{'값':'12:30','종류':'가정'}})
        self.assertFalse(구성보완(c,lambda _:changed)[1]['반영'])

    def test_짧은한곳은_보완하되_충분한체험은_개수로_강제하지않는다(self):
        from app.단계3_코스검토.낮구성 import 구성점검
        c=course();before=copy.deepcopy(c)
        self.assertEqual([r['시간대'] for r in 구성점검(c) if r['보완필요']],['오전','오후'])
        c['칸목록'][0]['머무는시간']=150
        self.assertFalse(구성점검(c)[0]['보완필요'])
        self.assertEqual(before,course())

    def test_이른종료_뒤의_없는오후를_만들지않는다(self):
        from app.단계3_코스검토.낮구성 import 구성점검
        c=course();c['칸목록']=c['칸목록'][:2]
        self.assertEqual([x['시간대'] for x in 구성점검(c)],['오전'])

    def test_점심권역은_인접관광지이고_식당이나_중간가상좌표를_지정하지않는다(self):
        from app.단계3_코스검토.낮구성 import 점심권역
        c=course();before=copy.deepcopy(c)
        with patch('app.단계3_코스검토.장소정보.좌표',return_value=(35.8,128.6)),patch('app.단계3_코스검토.장소정보.대표위치',return_value=None):
            zone=점심권역(c,c['칸목록'][1])
        self.assertNotIn('식당',zone['이름'])
        self.assertIn('관광',zone['이름'])
        self.assertEqual(zone['중심'],[35.8,128.6])
        self.assertEqual(c,before)

    def test_위치없는권역은_좌표를_만들지않는다(self):
        from app.단계3_코스검토.낮구성 import 점심권역
        with patch('app.단계3_코스검토.장소정보.좌표',return_value=None),patch('app.단계3_코스검토.장소정보.대표위치',return_value=None):
            self.assertIsNone(점심권역(course(),course()['칸목록'][1])['중심'])
