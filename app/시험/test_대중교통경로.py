import unittest
from urllib.parse import urlsplit, parse_qs
from app.단계3_코스검토.대중교통경로 import 구간목록, 요청URL, 응답해석, 수집, 가까운구간, 직선거리, 도보추정, 도보권장, 도보채우기


def 응답(분=14, 노선=('401',), 지하철=None):
    sub=[{'trafficType':3,'sectionTime':3}]
    for no in 노선:sub.append({'trafficType':2,'sectionTime':8,'lane':[{'busNo':no}]})
    if 지하철:sub.append({'trafficType':1,'sectionTime':5,'lane':[{'name':지하철}]})
    return {'result':{'path':[{'info':{'totalTime':분+9,'busTransitCount':1,'subwayTransitCount':0,'totalWalk':300},'subPath':sub},
                              {'info':{'totalTime':분,'busTransitCount':len(노선),'subwayTransitCount':1 if 지하철 else 0,'totalWalk':250},'subPath':sub}]}}


class 대중교통경로시험(unittest.TestCase):
    def stops(self):
        return [{'일차':1,'시간칸':'낮오후','장소명':'김광석길','좌표':[35.8614,128.6075],'위치유형':'시설대표점'},
                {'일차':1,'시간칸':'저녁','장소명':'식사 방식 미선택 · 권역 후보: 동성로','좌표':None,'식사권역':True,
                 '권역표시':{'중심':[35.8702,128.5941]},
                 '식당후보':[{'이름':'뉴욕통닭','좌표':[35.866874,128.59238]},{'이름':'좌표없는집','좌표':None}]},
                {'일차':1,'시간칸':'밤','장소명':'서문시장 야시장','좌표':[35.8689,128.5808],'위치유형':'권역대표점'},
                {'일차':2,'시간칸':'2일차오전','장소명':'근대골목','좌표':[35.8686,128.5834]}]

    def test_저녁후보마다_앞뒤구간을_만들고_좌표없는후보와_다른날은_뺀다(self):
        legs=구간목록(self.stops())
        pairs=[(x['출발장소'],x['도착장소']) for x in legs]
        self.assertIn(('김광석길','뉴욕통닭'),pairs)
        self.assertIn(('뉴욕통닭','서문시장 야시장'),pairs)
        self.assertFalse(any('좌표없는집' in p for pair in pairs for p in pair))
        self.assertFalse(any('근대골목' in pair for pair in pairs))
        뒤=[x for x in legs if x['출발장소']=='뉴욕통닭'][0]
        self.assertEqual(뒤['좌표기준'],'시설대표점 → 권역대표점')

    def test_후보좌표가_없으면_권역중심으로_잇고_기준을_남긴다(self):
        stops=self.stops();stops[1]['식당후보']=[]
        legs=구간목록(stops)
        self.assertEqual(legs[0]['도착좌표'],[35.8702,128.5941])
        self.assertEqual(legs[0]['좌표기준'],'시설대표점 → 권역대표점')

    def test_ODsay는_경도를_X로_받는다(self):
        q=parse_qs(urlsplit(요청URL([35.86,128.60],[35.87,128.59],'키값')).query)
        self.assertEqual((q['SX'][0],q['SY'][0],q['EX'][0],q['EY'][0]),('128.6','35.86','128.59','35.87'))
        self.assertEqual(q['apiKey'][0],'키값')

    def test_대구밖_좌표는_묻지않는다(self):
        with self.assertRaises(ValueError):요청URL([128.6,35.86],[35.87,128.59],'키')

    def test_가장빠른경로의_시간과_노선을_고른다(self):
        row=응답해석(응답(14,('401','990'),'대구 1호선'))
        self.assertEqual(row['대중교통분'],14)
        self.assertEqual(row['이용노선'],'401 → 990 → 대구 1호선')
        self.assertEqual(row['환승횟수'],2)

    def test_가까운구간과_오류는_값으로_만들지않는다(self):
        with self.assertRaises(가까운구간):응답해석({'error':[{'code':'-98','message':'출, 도착지가 700m이내입니다.'}]})
        for bad in [{'error':{'code':'500','msg':'서버'}},{'result':{'path':[]}},{'result':{'path':[{'info':{'totalTime':0}}]}}]:
            with self.subTest(bad=bad),self.assertRaises(ValueError):응답해석(bad)

    def test_이미모은구간은_다시묻지않고_키는_실패기록에_남기지않는다(self):
        legs=구간목록(self.stops());calls=[]
        def ask(url):
            calls.append(url)
            if len(calls)==2:raise OSError('연결 실패 '+url)
            return 응답()
        rows,fails=수집(legs,[],ask,'비밀키',쉬기=0)
        self.assertEqual(len(calls),len(legs))
        self.assertEqual(len(rows),len(legs)-1)
        self.assertTrue(all(r['상태']=='API수집' and r['도구']=='ODsay API' for r in rows))
        self.assertFalse(any('비밀키' in v for v in fails.values()))
        again,_=수집(legs,rows,lambda url:calls.append(url) or 응답(),'비밀키',쉬기=0)
        self.assertEqual(len(calls),len(legs)+1)
        self.assertEqual(len(again),len(legs))

    def test_가까운구간은_도보추정으로_기록하고_도보권장한다(self):
        legs=구간목록(self.stops())[:1]
        rows,fails=수집(legs,[],lambda url:{'error':[{'code':'-98','message':'700m'}]},'키',쉬기=0)
        self.assertEqual(len(rows),1)
        r=rows[0]
        self.assertEqual((r['상태'],r['도구'],r['대중교통_분'],r['도보권장']),('도보추정','직선거리 추정','','O'))
        self.assertGreater(r['도보_분'],0)
        self.assertIn('700m 이내',list(fails.values())[0])

    def test_직선거리와_도보시간_추정(self):
        # 위도 0.009도 ≈ 1km
        m=직선거리([35.86,128.60],[35.869,128.60])
        self.assertAlmostEqual(m,1000,delta=10)
        거리,분=도보추정([35.86,128.60],[35.869,128.60])
        self.assertEqual(분,round(거리*1.3/67))

    def test_도보권장_기준(self):
        self.assertTrue(도보권장(800,16,20))    # 1km 미만
        self.assertTrue(도보권장(1200,13,13))   # 걷기가 같거나 빠름
        self.assertFalse(도보권장(2500,49,15))  # 멀고 대중교통이 빠름

    def test_대중교통행에도_도보추정을_붙인다(self):
        legs=구간목록(self.stops())[:1]
        rows,_=수집(legs,[],lambda url:응답(3),'키',쉬기=0)
        self.assertEqual(rows[0]['대중교통_분'],3)
        self.assertGreater(rows[0]['도보_분'],0)
        self.assertIn(rows[0]['도보권장'],('O',''))

    def test_도보채우기는_예전행만_채우고_API를_부르지않는다(self):
        old={'출발장소':'가','도착장소':'나','대중교통_분':'10','비고':'ODsay 길찾기. 사람 확인 전','직선거리_m':'',
             '출발좌표':[35.86,128.60],'도착좌표':[35.87,128.60]}
        r=도보채우기([old])[0]
        self.assertTrue(r['도보_분']>0 and r['직선거리_m']>0)
        self.assertIn('직선거리 추정',r['비고'])


class 이동안내연결시험(unittest.TestCase):
    def test_수기표가_우선이고_없을때만_API수집값을_쓴다(self):
        import os,tempfile
        from pathlib import Path
        from unittest import mock
        from app.단계3_코스검토.대중교통경로 import 쓰기
        from app.단계3_코스검토.장소정보 import 이동안내
        with tempfile.TemporaryDirectory() as folder:
            Path(folder,'수기.csv').write_text('﻿출발장소,도착장소,도보_분,대중교통_분,이용노선,도구,확인일,상태\n'
                                              '김광석길,뉴욕통닭,30,12,410,네이버 지도,2026-11-19,확인\n',encoding='utf-8')
            legs=구간목록(대중교통경로시험().stops())
            rows,_=수집(legs,[],lambda url:응답(17),'키',쉬기=0)
            쓰기(Path(folder,'api.csv'),rows)
            env={'HARUHARU_DATA_DIR':folder,'HARUHARU_TRAVEL_FILE':'수기.csv','HARUHARU_TRANSIT_API_FILE':'api.csv'}
            with mock.patch.dict(os.environ,env):
                manual=이동안내('김광석길 (대구광역시 중구)','뉴욕통닭 (치킨 옵션)')
                self.assertEqual((manual['대중교통분'],manual['상태']),(12,'확인'))
                api=이동안내('뉴욕통닭','서문시장 야시장')
                self.assertEqual((api['대중교통분'],api['상태'],api['출처']),(17,'API수집','ODsay API'))
                self.assertEqual(api['좌표기준'],'시설대표점 → 권역대표점')
                self.assertIsNone(이동안내('서문시장 야시장','뉴욕통닭'))
                self.assertGreater(api['도보분'],0)


if __name__=='__main__':unittest.main()
