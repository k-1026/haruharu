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

    def test_실제초기실행은_AB중부족한안만_코드로_한번보완하고_B를_잃지않는다(self):
        # 12/01 ①: 빈 오전·오후 채우기는 AI 재요청 없이 코드(코드로_채우기)로 한다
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
            with patch.object(service,'_시험',return_value=Path(tmp)),patch.object(service,'_결과검사') as check,patch('app.단계3_코스검토.코스조립.후보표_만들기',return_value={'장소':{},'이동':[],'근거':[],'운영주체':[]}),patch('app.단계3_코스검토.코스조립.조립',side_effect=[(sparse,[])]),patch('app.단계3_코스검토.낮구성.코드로_채우기',side_effect=[better]) as 채우기:
                service._실행('test',{'기획모드':'자율이용'}, {})
            self.assertEqual(service.실행함수.call_count,1)   # 첫 주문서만 AI
            self.assertEqual(채우기.call_count,1)              # 부족한 A만 채운다(B는 충분)
            self.assertEqual(check.call_count,1)
            result=json.loads(check.call_args.args[2])
            self.assertTrue(result['낮구성보완기록']['반영']);self.assertEqual(result['낮구성보완기록']['방식'],'코드')
            self.assertEqual(result['대안제안']['코스']['칸목록'],b['칸목록'])
            self.assertIn('낮구성원칙',service.실행함수.call_args_list[0].args[1])
            self.assertIn('1km',service.실행함수.call_args_list[0].args[1])

    def test_코드채우기는_1km안_관광지만_가까운순으로_넣고_식당은_넣지않는다(self):
        from app.단계3_코스검토 import 낮구성
        표={'장소':{'P1':{'장소명':'관광A','코스칸':'낮','장소유형':'관광지','상태':'확인'},
                   'P2':{'장소명':'점심권역','코스칸':'점심','장소유형':'시장','상태':'확인'},
                   'P3':{'장소명':'가까운곳','코스칸':'낮','장소유형':'관광지','상태':'확인'},
                   'P4':{'장소명':'먼곳','코스칸':'낮','장소유형':'관광지','상태':'확인'},
                   'P5':{'장소명':'옆식당','코스칸':'점심·저녁','장소유형':'식당','상태':'확인'},
                   'P6':{'장소명':'운영미입력','코스칸':'낮','장소유형':'근대골목 안 시설','상태':'미입력'}}}
        c={'칸목록':[{'칸ID':'낮-1','일차':1,'시간칸':'낮','장소명':'관광A','머무는시간':60},
                    {'칸ID':'점심-1','일차':1,'시간칸':'점심','장소명':'점심권역','머무는시간':60}],'식사목록':[]}
        거리={('관광A','운영미입력'):50,('운영미입력','점심권역'):50,('관광A','가까운곳'):400,('가까운곳','점심권역'):500,('관광A','먼곳'):3000,('먼곳','점심권역'):3000,
             ('관광A','옆식당'):100,('옆식당','점심권역'):100}
        넣은=[]
        def 조립(주문,표_,입력):
            넣은.append([표['장소'][x['장소']]['장소명'] for x in 주문['안']['칸']])
            return {'칸목록':[{'칸ID':x['칸ID'],'일차':1,'시간칸':x['시간칸'],'장소명':표['장소'][x['장소']]['장소명'],'머무는시간':x['머무는분']} for x in 주문['안']['칸']],'식사목록':[]},[]
        이전={'칸':[{'칸ID':'낮-1','일차':1,'시간칸':'낮','장소':'P1','머무는분':60},{'칸ID':'점심-1','일차':1,'시간칸':'점심','장소':'P2','머무는분':60}],'식사':[]}
        with patch.object(낮구성,'직선',side_effect=lambda a,b:거리.get((a,b))),patch('app.단계3_코스검토.코스조립.조립',side_effect=조립),\
             patch('app.단계3_코스검토.코스조립.이전_주문서',return_value=이전):
            새=낮구성.코드로_채우기(c,표,{})
        self.assertEqual([r['장소명'] for r in 새['칸목록']],['관광A','가까운곳','점심권역'])
        self.assertEqual(넣은[0],['관광A','가까운곳','점심권역'])   # 먼곳·식당·운영 미입력은 시도조차 하지 않는다
        self.assertEqual(새['칸목록'][1]['칸ID'],'낮-2')

    def test_코드채우기는_제외한_장소를_넣지않는다(self):
        # 12/02 실측: B안이 '서상돈고택을 뺀다'고 했는데 채우기가 그 곳을 다시 넣었다(통합시험_022720_515900)
        from app.단계3_코스검토 import 낮구성
        표={'장소':{'P1':{'장소명':'관광A','코스칸':'낮','장소유형':'관광지','상태':'확인'},
                   'P2':{'장소명':'점심권역','코스칸':'점심','장소유형':'시장','상태':'확인'},
                   'P3':{'장소명':'B에서뺀곳','코스칸':'낮','장소유형':'관광지','상태':'확인'},
                   'P4':{'장소명':'조금먼곳','코스칸':'낮','장소유형':'관광지','상태':'확인'}}}
        c={'칸목록':[{'칸ID':'낮-1','일차':1,'시간칸':'낮','장소명':'관광A','머무는시간':60},
                    {'칸ID':'점심-1','일차':1,'시간칸':'점심','장소명':'점심권역','머무는시간':60}],'식사목록':[]}
        거리={('관광A','B에서뺀곳'):100,('B에서뺀곳','점심권역'):100,('관광A','조금먼곳'):400,('조금먼곳','점심권역'):500}
        def 조립(주문,표_,입력):
            return {'칸목록':[{'칸ID':x['칸ID'],'일차':1,'시간칸':x['시간칸'],'장소명':표['장소'][x['장소']]['장소명'],'머무는시간':x['머무는분']} for x in 주문['안']['칸']],'식사목록':[]},[]
        이전={'칸':[{'칸ID':'낮-1','일차':1,'시간칸':'낮','장소':'P1','머무는분':60},{'칸ID':'점심-1','일차':1,'시간칸':'점심','장소':'P2','머무는분':60}],'식사':[]}
        with patch.object(낮구성,'직선',side_effect=lambda a,b:거리.get((a,b))),patch('app.단계3_코스검토.코스조립.조립',side_effect=조립),             patch('app.단계3_코스검토.코스조립.이전_주문서',return_value=이전):
            기본=낮구성.코드로_채우기(copy.deepcopy(c),표,{})
            제외=낮구성.코드로_채우기(copy.deepcopy(c),표,{},제외={'B에서뺀곳'})
        self.assertIn('B에서뺀곳',[r['장소명'] for r in 기본['칸목록']])      # 가장 가까워 원래는 들어간다
        self.assertEqual([r['장소명'] for r in 제외['칸목록']],['관광A','조금먼곳','점심권역'])

    def test_B에서_뺀곳과_A대비차이를_계산한다(self):
        from app.단계3_코스검토 import 대안비교
        a={'칸목록':[{'일차':1,'시간칸':'낮','장소명':'대구광역시 중구 이상화고택','머무는시간':40},
                    {'일차':1,'시간칸':'낮','장소명':'대구광역시 중구 서상돈고택','머무는시간':40},
                    {'일차':1,'시간칸':'점심','장소명':'대구광역시 중구 서문시장','머무는시간':60}]}
        b={'칸목록':[{'일차':1,'시간칸':'낮','장소명':'대구광역시 중구 이상화고택','머무는시간':80},
                    {'일차':1,'시간칸':'점심','장소명':'대구광역시 중구 서문시장','머무는시간':60}]}
        self.assertEqual(대안비교.B에서_뺀곳(a,b),{'서상돈고택'})
        차이=대안비교.A대비차이(a,b)
        self.assertEqual(차이['A안에만'],['1일차 서상돈고택']);self.assertEqual(차이['B안에만'],[])
        self.assertEqual(차이['머무는시간바뀜'],['1일차 이상화고택 40분→80분'])

    def test_코드가_B안에_넣은_장소는_B안_설명에도_적는다(self):
        # 12/02 실측: 빈 오후 채우기로 B안에 들어간 대구근대역사관이 B 설명에 없었다(통합시험_043247_863380)
        from app.단계3_코스검토 import 대안비교
        칸=lambda *ns:[{'일차':1,'시간칸':'낮','장소명':'대구광역시 중구 '+n} for n in ns]
        b처음={'칸목록':칸('근대골목','계산성당')}
        b={'칸목록':칸('근대골목','계산성당','대구근대역사관','향촌문화관'),'대안설명':{'무엇을':'약령시를 뺀다.','왜':'여유'}}
        코스={'칸목록':칸('근대골목','약령시','계산성당','향촌문화관'),'대안제안':{'무엇을':'약령시를 뺀다.','코스':b}}
        out=대안비교.채운곳_설명넣기(코스,b처음)
        무엇=out['대안제안']['무엇을']
        self.assertIn('대구근대역사관을 넣었다',무엇)
        self.assertNotIn('향촌문화관',무엇)                       # A안에도 있으면 차이가 아니다
        self.assertEqual(out['대안제안']['코스']['대안설명']['무엇을'],무엇)
        self.assertEqual(out['대안제안']['코스']['칸목록'],b['칸목록'])   # 코스는 그대로
        self.assertEqual(대안비교.채운곳_설명넣기(out,b처음)['대안제안']['무엇을'],무엇)   # 두 번 붙이지 않는다
        self.assertIs(대안비교.채운곳_설명넣기(코스,b),코스)      # 코드가 넣은 곳이 없으면 그대로
        존댓말={**코스,'대안제안':{**코스['대안제안'],'무엇을':'약령시를 뺍니다.'}}
        self.assertTrue(대안비교.채운곳_설명넣기(존댓말,b처음)['대안제안']['무엇을'].endswith('대구근대역사관을 넣었습니다.'))
        self.assertIn('경상감영공원을 넣었다',대안비교.채운곳_설명넣기(
            {**코스,'대안제안':{**코스['대안제안'],'코스':{**b,'칸목록':칸('근대골목','계산성당','경상감영공원')}}},b처음)['대안제안']['무엇을'])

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
        # 이 시험은 이동 기록이 없는 구간을 본다(실제 TMAP 자료에는 두 구간 기록이 있어 아래 시험에서 따로 본다)
        with patch('app.단계3_코스검토.낮구성.이동기록있음',return_value=False):
            결과=이동주의_이어받기(이전,새)
            주의=[x for x in 결과['미확인사항'] if x['종류']=='이동 주의']
            self.assertEqual([(x['대상칸ID'],x['내용'][:6]) for x in 주의],[('낮-3','약령시 한의')])  # 사라진 구간은 넘기지 않음
            self.assertFalse([x for x in 새['미확인사항'] if x['종류']=='이동 주의'])  # 원본은 그대로
            self.assertEqual(len([x for x in 이동주의_이어받기(이전,결과)['미확인사항'] if x['종류']=='이동 주의']),1)  # 두 번 붙이지 않음
            self.assertIs(이동주의_이어받기({'미확인사항':[]},새),새)
        # 12/01: 그 사이 실제 이동 기록(TMAP 등)이 생긴 구간은 직선 추정 주의를 넘기지 않는다
        with patch('app.단계3_코스검토.낮구성.이동기록있음',return_value=True):
            self.assertIs(이동주의_이어받기(이전,새),새)

    def test_이동기록이_있는_구간에는_직선추정_이동주의를_붙이지_않는다(self):
        # 12/01 실측 검증 반려: TMAP 24분 기록이 있는데 '직선 1.1km 15~20분 예상' 주의가 남아 서로 어긋났다
        from app.단계3_코스검토.낮구성 import 고쳐쓴판_이동주의, 이동기록있음
        def 코스(*names):
            return {'칸목록':[{'칸ID':f'낮-{i}','일차':1,'시간칸':'낮','장소명':n} for i,n in enumerate(names,1)],'미확인사항':[]}
        위치={'가':(35.860,128.596),'나':(35.8699,128.596),'다':(35.8701,128.597),'라':(35.880,128.596),'마':(35.8605,128.5965)}
        새=코스('가','나','다','라')
        기록={('가','나'):{'도보분':24}}  # 가→나만 실제 기록 있음
        with patch('app.단계3_코스검토.장소정보.좌표',side_effect=lambda n:위치.get(n)),              patch('app.단계3_코스검토.장소정보.이동안내',side_effect=lambda a,b:기록.get((a,b))):
            주의=[x for x in 고쳐쓴판_이동주의(코스('가','마'),새)['미확인사항'] if x['종류']=='이동 주의']
            self.assertEqual([x['구간'] for x in 주의],[['다','라']])
        # 실제 자료에서도 기록이 있는 구간을 알아본다(TMAP 보행 자동 수집)
        self.assertTrue(이동기록있음('대구광역시 중구 약령시 한의약박물관','대구광역시 중구 국채보상운동기념관'))
        self.assertFalse(이동기록있음('없는 장소 가','없는 장소 나'))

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


def _되살림표():
    return {'장소':{'P1':{'장소명':'관광A'},'P2':{'장소명':'옛 점심 식당','장소유형':'식당'},'P3':{'장소명':'관광B'},
                  'P4':{'장소명':'관광C'},'P5':{'장소명':'저녁 권역'}},'이동':[],'근거':[],'운영주체':[]}


def _되살림판(오후=('b','c')):
    rows=[{'칸ID':'낮-1','일차':1,'시간칸':'낮','장소명':'관광A','머무는시간':60},
          {'칸ID':'점심-1','일차':1,'시간칸':'점심','장소명':'관광A'}]  # 점심 이름은 앞 관광지로 바뀌어 있다(216744d)
    if 'b' in 오후:rows.append({'칸ID':'낮오후-1','일차':1,'시간칸':'낮오후','장소명':'관광B','머무는시간':60})
    if 'c' in 오후:rows.append({'칸ID':'낮오후-2','일차':1,'시간칸':'낮오후','장소명':'관광C','머무는시간':50})
    rows.append({'칸ID':'저녁-1','일차':1,'시간칸':'저녁','장소명':'저녁 권역'})
    return {'칸목록':rows,'점심기준변경':{'점심-1':{'AI선택장소':'옛 점심 식당','AI선택번호':'P2','기준장소':'관광A'}},
            '장소이유':{'낮오후-2':'관광B와 가까운 박물관'},'희망반영':[{'희망id':'H1','반영':'지킴'}]}


def _가짜조립(표):
    def 조립함수(o):
        안=o['안'];rows=[{'칸ID':c['칸ID'],'일차':c['일차'],'시간칸':c['시간칸'],'장소명':표['장소'][c['장소']]['장소명'],
                        '머무는시간':c.get('머무는분')} for c in 안['칸']]
        return {'칸목록':rows,'장소이유':{c['칸ID']:c['이유'] for c in 안['칸'] if c.get('이유')},'_주문':안},[]
    return 조립함수


class 고쳐쓴판_구성유지시험(unittest.TestCase):
    def test_5_구성유지안내는_시간대별_관광수를_숫자로_알린다(self):
        from app.단계3_코스검토.낮구성 import 구성유지안내, 구성유지규칙
        self.assertEqual(구성유지안내(_되살림판()),['1일차 오전 관광 1곳','1일차 오후 관광 2곳'])
        self.assertIn('줄이지 않는다',구성유지규칙)
        self.assertEqual(구성유지안내(None),[])

    def test_5_4_처리기는_고쳐쓸때만_구성유지를_알리고_빠진관광을_되살린다(self):
        import inspect
        from app.단계3_코스검토 import 처리기
        src=inspect.getsource(처리기.코스짜기)
        self.assertIn("req['구성유지']=유지",src)
        self.assertIn('빠진관광_되살리기(이전,값,표',src)
        self.assertIn("if 이전 and 보완요청 and not 입력.get('부분수정'):",src)

    def test_4_고쳐쓴판에서_빠진_오후관광을_이전판에서_되살린다(self):
        from app.단계3_코스검토.낮구성 import 빠진관광_되살리기, 구성점검
        표=_되살림표();이전=_되살림판();새=_되살림판(('b',));새['희망반영']=[{'희망id':'H1','반영':'일부'}]
        결과,기록=빠진관광_되살리기(이전,새,표,_가짜조립(표),'저녁 동선을 고쳐 주세요')
        self.assertEqual(기록['되살림'],['관광C']);self.assertFalse(기록['못함'])
        ids=[r['칸ID'] for r in 결과['칸목록']]
        self.assertEqual(ids,['낮-1','점심-1','낮오후-1','낮오후-2','저녁-1'])  # 이전 판 자리(관광B 뒤)로
        self.assertFalse(any(r['보완필요'] for r in 구성점검(결과) if r['시간대']=='오후'))
        점심=next(c for c in 결과['_주문']['칸'] if c['칸ID']=='점심-1')
        self.assertEqual(점심['장소'],'P2')  # 점심은 관광지 번호가 아니라 AI가 고른 원래 번호로 다시 조립
        self.assertEqual(결과['장소이유']['낮오후-2'],'관광B와 가까운 박물관')
        self.assertEqual(결과['희망반영'],[{'희망id':'H1','반영':'일부'}])  # 고쳐 쓴 판의 AI 기록은 그대로
        self.assertIn('관광C',기록['안내'])
        self.assertEqual(len(새['칸목록']),4)  # 입력 코스는 바꾸지 않는다

    def test_4_검증지적_대상이면_되살리지않는다(self):
        from app.단계3_코스검토.낮구성 import 빠진관광_되살리기
        표=_되살림표();이전=_되살림판();새=_되살림판(('b',))
        for 지적 in ['낮오후-2 운영시간이 맞지 않음','관광C는 휴관일입니다',['[운영] 낮오후-2: 휴관일'],
                   ['[수치] 낮오후-2: 근거 없는 수치','[출처] 낮오후-2: 기간이 다름']]:
            결과,기록=빠진관광_되살리기(이전,새,표,_가짜조립(표),지적)
            self.assertIs(결과,새);self.assertEqual(기록['되살림'],[])
            self.assertIn('검증 지적',기록['못함'][0])

    def test_4_숫자표현_지적만_받은칸은_되살리되_설명글은_기본문구로(self):
        # 12/01 사용자 결정: 설명 글 속 숫자·표현만 겨눈 지적은 장소를 빼라는 뜻이 아니다(23:28 '[수치] 낮-4')
        from app.단계3_코스검토.낮구성 import 빠진관광_되살리기
        표=_되살림표();이전=_되살림판();새=_되살림판(('b',))
        지적=["[수치] 낮오후-2: '저녁 식당과 도보 11분'은 근거 없는 수치입니다.","[표현] 낮오후-2: 과장된 표현"]
        결과,기록=빠진관광_되살리기(이전,새,표,_가짜조립(표),지적,이전['장소이유'])
        self.assertEqual(기록['되살림'],['관광C']);self.assertEqual(기록['글지적_되살림'],['관광C'])
        self.assertNotIn('관광B와 가까운 박물관',str(결과['장소이유']))
        self.assertIn('되살림',결과['장소이유']['낮오후-2'])

    def test_4_줄지않았으면_그대로이고_채택검사를_못넘으면_안넣는다(self):
        from app.단계3_코스검토.낮구성 import 빠진관광_되살리기
        표=_되살림표();이전=_되살림판()
        같음=_되살림판();결과,기록=빠진관광_되살리기(이전,같음,표,_가짜조립(표))
        self.assertIs(결과,같음);self.assertIsNone(기록)
        새=_되살림판(('b',))
        결과,기록=빠진관광_되살리기(이전,새,표,lambda o:(None,['P4 운영시간 밖']))
        self.assertIs(결과,새);self.assertIn('코스 검사',기록['못함'][0])
        def 위험(o):
            c,_=_가짜조립(표)(o);c['미확인사항']=[{'종류':'운영 충돌','내용':'마감 이후'}];return c,[]
        결과,기록=빠진관광_되살리기(이전,새,표,위험)
        self.assertIs(결과,새);self.assertIn('운영·이동',기록['못함'][0])

    def test_4_지적은_대상머리만_보고_본문에_이름만_나온것은_대상이_아니다(self):
        from app.단계3_코스검토.낮구성 import _지적대상
        # 23:28 실측: 저녁-1 지적 본문에 '직전 칸은 약령시 한의약박물관'이 언급만 됨
        self.assertIsNone(_지적대상('낮-4','약령시 한의약박물관',["[수치] 저녁-1: 직전 칸은 약령시 한의약박물관이어서 'P12'도 맞지 않습니다."]))
        self.assertEqual(_지적대상('낮-4','약령시 한의약박물관',["[수치] 낮-4: 근거 없는 수치입니다."]),'글')
        self.assertEqual(_지적대상('낮-4','약령시 한의약박물관',["[운영] 낮-4: 휴관일"]),'장소')
        self.assertIsNone(_지적대상('낮-4','x',["[수치] 1일차-낮-4: 다른 칸"]))  # 칸ID 일부만 같은 것은 아님
        self.assertEqual(_지적대상('낮-4','약령시 한의약박물관','약령시 한의약박물관은 휴관일이라 빼 주세요'),'장소')  # 모양 없는 글은 전체


class B안보완시험(unittest.TestCase):
    def test_1_예전_AI가_B를_비운_기록도_이유가_직원요약에_보인다(self):
        # 12/01 ①부터 낮 채우기는 코드가 하지만, 예전에 저장된 AI 보완 기록(AI이유)은 그대로 보여 준다
        from app.서버.담당자요약 import 코스요약
        b=course();b['낮구성보완기록']={'시도':True,'반영':False,'점검':[],'AI이유':'이동 자료가 부족해 다른 안을 만들 수 없음'}
        self.assertEqual(코스요약(b,{})['낮구성보완안내']['AI이유'],'이동 자료가 부족해 다른 안을 만들 수 없음')
        self.assertIsNone(코스요약(course(),{})['낮구성보완안내'])  # 보완을 시도하지 않았으면 안내 없음

    def test_1_직원화면은_보완실패_안내와_다음행동을_함께_보여준다(self):
        from pathlib import Path
        src=Path('app/담당자화면/plan.js').read_text(encoding='utf-8')
        self.assertIn('s.낮구성보완안내.AI이유',src)
        self.assertIn('AI 자동 보완을 한 번 시도했지만 채우지 못했어요.',src)
        self.assertIn('아래 코스 수정에서 짧은 구간을 고쳐 주세요',src)


class B안차이시험(unittest.TestCase):
    def _돌리기(self,b_better_places):
        import json
        import tempfile
        from pathlib import Path
        from app.서버.관리자실행 import 코스시험
        from app.서버.관리자조회 import 결과저장소
        sparse=course();b=course();b['칸목록'][2]['장소명']='관광C'  # B는 오후 장소가 A와 다르다
        sparse['대안제안']={'이유':'옛 이유','무엇을':'오후를 관광C로','코스':b}
        better=copy.deepcopy(sparse);better.pop('대안제안')
        for r in better['칸목록']:
            if r.get('시간칸')=='낮':r['머무는시간']=150
        b_better=copy.deepcopy(b)
        for r in b_better['칸목록']:
            if r.get('시간칸')=='낮':r['머무는시간']=150
        b_better['칸목록'][2]['장소명']=b_better_places
        with tempfile.TemporaryDirectory() as tmp:
            service=코스시험(결과저장소(tmp),실행함수=unittest.mock.Mock(return_value='{"안":{"칸":[],"식사":[]}}'))
            with patch.object(service,'_시험',return_value=Path(tmp)),patch.object(service,'_결과검사') as check,patch('app.단계3_코스검토.코스조립.후보표_만들기',return_value={'장소':{},'이동':[],'근거':[],'운영주체':[]}),patch('app.단계3_코스검토.코스조립.조립',side_effect=[(sparse,[])]),patch('app.단계3_코스검토.낮구성.코드로_채우기',side_effect=[better,b_better]):
                service._실행('test',{'기획모드':'자율이용'}, {})
            return service,json.loads(check.call_args.args[2])

    def test_장소차이는_B에만_있는_장소수(self):
        from app.단계3_코스검토.대안비교 import 장소차이
        a=course();b=course();self.assertEqual(장소차이(a,b),0)
        b['칸목록'][2]['장소명']='관광C';self.assertEqual(장소차이(a,b),1)

    def test_1_B를_코드로_채우면_반영하고_설명은_그대로_둔다(self):
        service,result=self._돌리기('관광C')
        제안=result['대안제안']
        self.assertTrue(제안['코스']['낮구성보완기록']['반영'])
        self.assertEqual(제안['무엇을'],'오후를 관광C로');self.assertEqual(제안['이유'],'옛 이유')  # 방문만 더했으니 차이 설명 유지
        self.assertEqual(service.실행함수.call_count,1)

    def test_2_보완뒤_A와_장소가_같아지면_B보완을_받지않고_설명도_그대로(self):
        _,result=self._돌리기('관광B')  # A와 같은 장소로 돌아감
        제안=result['대안제안'];기록=제안['코스']['낮구성보완기록']
        self.assertFalse(기록['반영']);self.assertTrue(기록['차이사라짐'])
        self.assertIn('장소가 모두 같아져',기록['안내'])
        self.assertEqual(제안['무엇을'],'오후를 관광C로')
        self.assertEqual(제안['코스']['칸목록'][2]['장소명'],'관광C')  # 이전 B안 유지

    def test_저녁동선보완도_같은_도우미를_쓴다(self):
        import inspect
        from app.서버.관리자실행 import 코스시험
        src=inspect.getsource(코스시험._저녁동선보완)
        for k in ['B보완_차이확인(','B제안_합치기(']:self.assertIn(k,src)
