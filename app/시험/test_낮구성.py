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
