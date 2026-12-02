"""담당자 화면용 코스 요약. 저장 기록을 읽기만 하고 AI를 호출하지 않는다.
검사 코드·경고ID·원문은 관리자 창 몫이라 여기 넣지 않는다."""
import json
import re
from urllib.parse import quote
from app.단계3_코스검토.장소정보 import 좌표, 진입안내, 권역위치, 대표위치, 장소안내, 이동안내, 장소찾기, _이름
from app.공통.단계연결 import JSON_읽기
from app.단계3_코스검토.운영검토 import 출발가능요일

미정이름={'숙박':'숙박 시간','2일차오전':'2일차 자유시간'}


def _짧게(name):
    return re.sub(r'\s*\([^)]*\)','',str(name or '').replace('대구광역시 ','')).strip()


def 지도링크(이름, point):
    """좌표가 있을 때만 그 위치를 여는 카카오맵 링크. 이름 검색 링크는 엉뚱한 곳을 열 수 있어 만들지 않는다."""
    if not point:return None
    return 'https://map.kakao.com/link/map/'+quote(f'{이름},{point[0]},{point[1]}',safe=',')


def 코스요약(코스, 조건):
    meals={(m.get('안','공통'),m.get('칸ID')):m for m in 코스.get('식사목록',[]) if isinstance(m,dict)}
    일정=[];확인=[]
    for i,row in enumerate(코스.get('칸목록',[]),1):
        meal=meals.get((row.get('안','공통'),row.get('칸ID')),{})
        후보=[]
        제외={_짧게(x.get('대상명','')) for x in (코스.get('운영검토기록') or {}).get('운영확인',[])
              if x.get('처리')=='제외' and (x.get('안','공통'),x.get('칸ID'))==(row.get('안','공통'),row.get('칸ID'))}
        for name in dict.fromkeys(x for x in (meal.get('추천후보') or []) if isinstance(x,str)):
            if _짧게(name) in 제외:continue
            candidate=좌표(name)
            후보명=_짧게(name)
            후보.append({'이름':후보명,'좌표':list(candidate) if candidate else None,'지도링크':지도링크(후보명,candidate)})
        식사칸=row.get('시간칸') in ['점심','저녁']
        if row.get('시간칸')=='저녁' and row.get('칸ID'):
            from app.단계3_코스검토.식사선택 import 후보목록
            등록=후보목록(코스,row,조건)
            등록이름={_이름(x['장소명']) for x in 등록}
            후보=등록+[{**c,'상태':'미등록 후보 · 자료 보완 필요','반영가능':False,'분류':'불가'} for c in 후보 if _이름(c['이름']) not in 등록이름]
            from app.단계3_코스검토.식사선택 import 자동후보, 추첨씨앗
            제안후보=자동후보(등록,시드=추첨씨앗(코스,row))
            for c in 후보:c['지도링크']=지도링크(c['이름'],c['좌표'])
        자유식=meal.get('방식')=='자유식' or str(row.get('장소명','')).startswith('자유식')
        # 4-F5(11/30): 저녁은 치킨 포함 선택형 후보라 점심 자유식과 다르게 '저녁 고르기'로 부른다(관광객 화면과 같은 말).
        식사머리='저녁 고르기 · ' if row.get('시간칸')=='저녁' else '자유식 · '
        위치=대표위치(meal.get('권역',''),시간칸=row.get('시간칸','')) or 대표위치(row.get('장소명',''),시간칸=row.get('시간칸',''))
        권역=(위치 if 위치 and 위치.get('종류')=='권역대표점' else None) or 권역위치(meal.get('권역') or row.get('장소명',''))
        식사권역=자유식 or bool(권역 and (row.get('시간칸') in ['점심','저녁'] or '권역 후보:' in row.get('장소명','')))
        if 자유식:
            표시명=식사머리+_짧게(meal.get('권역') or row.get('장소명','')).replace('자유식 · ','')
            point=None  # 자유식은 권역이라 한 점으로 찍지 않는다.
        else:
            표시명=_짧게(row.get('장소명'));point=좌표(row.get('장소명',''))
            if not point and 위치:point=위치['중심']
        위치설명=위치['설명'] if 위치 else '시설 대표 위치 · 정확한 입구는 별도 확인' if point else ''
        if 위치 and row.get('시간칸')=='숙박':표시명='숙박 · '+위치['이름']+' 권역 (업체 미지정)'
        if not 표시명:표시명=미정이름.get(row.get('시간칸'),'장소 미정')
        경로좌표=좌표(row.get('장소명','')) or ((대표위치(row.get('장소명','')) or {}).get('중심')) if 식사칸 else None
        if 식사칸:
            식사권역=True
            if not 자유식 and meal.get('방식')!='지정식':
                표시명=식사머리+_짧게(meal.get('권역') or row.get('장소명','')).replace('식사 방식 미선택 · 권역 후보: ','').replace('자유식 · ','')
            기준=meal.get('식사기준장소') or row.get('장소명','')
            기본=장소찾기(기준) or {}
            권역이름=_짧게(meal.get('권역') or 기준).replace('식사 방식 미선택 · 권역 후보: ','')
            if meal.get('방식')!='지정식' and 기본.get('장소유형')=='식당' and _이름(권역이름)==_이름(기준):
                표시명=식사머리+기본.get('구','')+' 식사 권역'
        시각=(row.get('시각') or {}).get('값','') if isinstance(row.get('시각'),dict) else ''
        종료=(row.get('종료시각') or {}).get('값','') if isinstance(row.get('종료시각'),dict) else ''
        from app.공통.여행표시 import 시간표시
        일정.append({'시간표시':시간표시(row),'시각고정':(row.get('시각') or {}).get('종류')=='확정',
                    '순번':i,'칸ID':row.get('칸ID'),'일차':row.get('일차','미정'),'시각':시각,'시간칸':row.get('시간칸',''),
                    '경로좌표':list(경로좌표) if 경로좌표 else None,'경로선택후보':meal.get('경로선택후보',''),
                    '저장후보':(meal.get('후보묶음') or {}).get('후보',[]),
                    '식사선택기록':코스.get('식사선택기록') if (코스.get('식사선택기록') or {}).get('칸ID')==row.get('칸ID') else None,
                    '종료시각':종료,'종료일차':row.get('종료일차',row.get('일차')),'머무는시간':row.get('머무는시간'),
                    '장소명':row.get('장소명',''),'표시명':표시명,'좌표':list(point) if point else None,
                    '지도링크':지도링크(표시명,point),'진입안내':진입안내(row.get('장소명','')),'식당후보':후보,
                    '식사권역':식사권역,'식사방식':meal.get('방식','미정'),'권역표시':권역,
                    '위치설명':위치설명,'위치유형':위치.get('종류','') if 위치 else '시설대표점' if point else '',
                    '위치근거URL':위치.get('근거URL','') if 위치 else '',
                    '입구확인':bool(위치.get('입구확인')) if 위치 else False})
        if row.get('시간칸')=='저녁' and row.get('칸ID'):일정[-1]['제안후보']=제안후보
        일정[-1]['장소안내']=장소안내(row.get('장소명',''),시간칸=row.get('시간칸',''))
        if row.get('시간칸')=='저녁' and meal.get('방식')!='지정식':
            일정[-1]['장소안내']={'소개':'저녁 식사는 치킨을 포함한 후보를 참고하거나 다른 곳에서 자유롭게 선택하세요. 개별 결제이며 후보별 영업·이동 조건을 확인하세요.'}
        일정[-1]['식사선택기록']=meal.get('선택검토') or 일정[-1]['식사선택기록']
        if row.get('시간칸')=='점심':
            from app.단계3_코스검토.낮구성 import 점심권역
            zone=점심권역(코스,row)
            # 과거 저장 후보·시장명을 원본에서 지우지 않고 현재 화면에는 시간 블록만 제공한다.
            일정[-1].update({'장소명':'점심 자유시간','표시명':'점심 고르기','좌표':None,'경로좌표':None,
                '권역표시':None,'식당후보':[],'저장후보':[],'제안후보':[],'식사권역':False,
                '식사선택기록':None,'경로선택후보':'','지도링크':None,'진입안내':None,
                '위치설명':'주변 식당 후보 중 고르거나 다른 곳 자유 · 개별 결제','위치근거URL':'','장소안내':{},'자유권역':zone})
            # 12/01 사용자 결정: 점심에도 식당 후보(치킨 제외)를 랜덤으로 뽑아 보여 준다. 관광객이 고르고, 다른 곳도 자유.
            # 공통 일정(점심 자유시간 칸)은 그대로 두고, 후보는 '점심후보'로 따로 넘긴다(저녁 후보 편집 화면과 섞지 않음).
            from app.단계3_코스검토.식사선택 import 후보목록, 기본후보, 추천음식
            try:
                reports=후보목록(코스,row,조건)
                names=기본후보(코스,row,reports)
            except ValueError:
                reports,names=[],[]
            byname={r['장소명']:r for r in reports}
            일정[-1]['점심후보']=[{'장소명':n,'이름':byname[n]['이름'],'좌표':byname[n].get('좌표'),
                '지도링크':지도링크(byname[n]['이름'],byname[n].get('좌표')),
                '걷는분':max([l['분'] for l in byname[n].get('후보이동',[]) if isinstance(l.get('분'),(int,float))],default=None),
                '운영시간':byname[n].get('운영시간',''),'휴무':byname[n].get('휴무',''),'추천음식':추천음식(n)} for n in names if n in byname]
            일정[-1]['점심후보저장']=bool((meal.get('후보묶음') or {}).get('후보'))
        if not 시각:확인.append(f"{미정이름.get(row.get('시간칸'),표시명)} 미정")
        if point is None and not 자유식 and row.get('시간칸') not in ['숙박','2일차오전']:확인.append('좌표 미확인: '+표시명)
    for 앞,뒤 in zip(일정,일정[1:]):
        if 앞['일차']==뒤['일차']:
            앞['다음이동']=이동안내(앞['장소명'],뒤['장소명'])
            # 식당 후보마다 앞 일정에서 오는 시간을 붙인다. 없으면 None(추정하지 않음).
            for 후보 in 뒤['식당후보']:후보['이동']=이동안내(앞['장소명'],후보['이름'])
    for meal in 일정:
        report=meal.get('식사선택기록') or {}
        for leg in report.get('후보이동',[]):
            start=next((s for s,t in zip(일정,일정[1:]) if s['일차']==t['일차']==meal['일차'] and s['장소명']==leg['출발'] and t['장소명']==leg['도착']),None)
            if start is not None:
                start['다음이동']={'도보분':leg['분'],'출처':leg.get('출처'),'확인일':leg.get('확인일')}
                start['후보경로']=leg
    try:
        days=출발가능요일(코스,코스.get('운영검토기록') or {},None,조건)['안별']
        가능=days.get('공통') if '공통' in days else next(iter(days.values()),None)
    except Exception:
        가능=None
    from app.단계3_코스검토.낮구성 import 구성점검
    낮기록=코스.get('낮구성보완기록') or {}
    # ①(12/01): 보완을 시도했지만 못 채운 경우 원인(AI가 밝힌 이유)과 다음 행동을 함께 보여 준다
    보완안내=({'안내':낮기록.get('안내') or '','AI이유':낮기록.get('AI이유') or ''}
             if 낮기록.get('시도') and not 낮기록.get('반영') else None)
    return {'낮구성보완안내':보완안내,'낮구성점검':구성점검(코스),'이동주의':이동주의(코스),'조건':조건,'일정':일정,'출발가능요일':가능,'확인할것':list(dict.fromkeys(확인)),'코스있음':bool(일정)}


def 이동주의(코스):
    """'이동 멂'(걸어서 20분 넘게)과 '이동 주의'(걸어서 15~20분 예상) 구간을 직원 화면에 넘긴다. 먼 것부터.
    칸ID 키는 기록마다 '대상칸ID'·'대상 칸ID' 두 가지라 둘 다 읽는다. 같은 문장은 한 번만."""
    rows=[];seen=set()
    for r in 코스.get('미확인사항') or []:
        if not isinstance(r,dict) or r.get('종류') not in ('이동 멂','이동 주의') or not r.get('내용') or r['내용'] in seen:continue
        seen.add(r['내용']);rows.append({'종류':r['종류'],'칸ID':r.get('대상칸ID') or r.get('대상 칸ID'),'내용':r['내용']})
    return sorted(rows,key=lambda x:x['종류']!='이동 멂')


def 요약_불러오기(실행서비스, 시험id):
    try:
        코스=JSON_읽기(실행서비스.저장소.파일(시험id+'/3단계_결과.md')['본문'])  # 실제 AI 답은 앞말·```json 블록이 붙는다
        입력=json.loads(실행서비스.저장소.파일(시험id+'/3단계_입력.json')['본문'])
    except (ValueError,OSError,KeyError):
        return {'조건':{},'일정':[],'출발가능요일':None,'확인할것':['이 기록에는 아직 코스가 없습니다.'],'코스있음':False}
    if not isinstance(코스,dict):코스={}
    return 코스요약(코스,입력.get('코스작성조건',{}) if isinstance(입력,dict) else {})


# 12/01 A·B 차이 한눈에: 담당자가 두 안을 고를 때 볼 세 가지(관광 장소·확인된 걷기 시간·확인할 점)만 센다.
관광칸={'낮','낮오후','2일차오전','밤'}


def _지점(r):
    """지도에 핀을 꽂을 자리(카카오 지도 map-model.js와 같은 기준). 점심 자유시간·숙소 미정처럼 장소가 없으면 None."""
    if r.get('시간칸')=='점심':return None
    ok=lambda p:isinstance(p,(list,tuple)) and len(p)==2 and all(isinstance(x,(int,float)) for x in p) and 35.5<=p[0]<=36.1 and 128.3<=p[1]<=128.9
    식사=bool(r.get('식사권역')) or (not ok(r.get('좌표')) and r.get('시간칸') in ('점심','저녁'))
    후보=[r.get('경로좌표'),(r.get('권역표시') or {}).get('중심'),r.get('좌표')] if 식사 else [r.get('좌표')]
    return next(([round(float(p[0]),6),round(float(p[1]),6)] for p in 후보 if ok(p)),None)


def _저장된_걷는시간(a,b):
    from app.단계3_코스검토.보행경로 import 저장된길
    길=저장된길(tuple(a),tuple(b))
    return 길.get('durationSeconds') if isinstance(길,dict) else None


def 안비교요약(일정, 분류, 걷는시간=None):
    """일정은 코스요약()의 일정, 분류는 최신분류() 결과. 새 사실을 만들지 않고 저장된 값만 센다.

    12/01: 확인된 이동 시간(출처·확인일 있는 값)이 없는 구간은 이미 저장된 TMAP 보행 길의 걸린 시간을
    '지도 추정'으로 따로 붙인다(일정·검사·걷기 합계에는 섞지 않음). 밖에 새로 묻지 않는다.
    """
    걷는시간=걷는시간 or _저장된_걷는시간
    장소=[]
    for r in 일정 or []:
        if r.get('시간칸') in 관광칸:
            이름=str(r.get('표시명') or r.get('장소명') or '').strip()
            if 이름 and 이름 not in 장소:장소.append(이름)
    이동=[r.get('다음이동') for r in 일정 or [] if isinstance(r.get('다음이동'),dict)]
    도보=[m.get('도보분') for m in 이동 if isinstance(m.get('도보분'),(int,float))]
    # A·B 나란히 비교표·비교 지도용: 순서대로 칸 이름·머무는 시간·지도 자리·다음 장소까지 이동
    줄=[];추정없음=0;rows=list(일정 or [])
    for i,r in enumerate(rows):
        m=r.get('다음이동') if isinstance(r.get('다음이동'),dict) else {}
        도=m.get('도보분') if isinstance(m.get('도보분'),(int,float)) else None
        차=m.get('대중교통분') if isinstance(m.get('대중교통분'),(int,float)) else None
        나=_지점(r);다음=rows[i+1] if i+1<len(rows) else None
        추정=None;미정=False;위치없음=False
        if 다음 is not None and 다음.get('일차')==r.get('일차') and 도 is None and 차 is None:
            뒤=_지점(다음)
            # 점심 자유시간·업체 미정 숙소처럼 장소 자체가 정해지지 않은 칸과, 장소는 정해졌지만 지도 위치 자료가 없는 칸을 나눈다
            안정해짐=lambda x,p:x.get('시간칸')=='점심' or (x.get('시간칸')=='숙박' and p is None)
            if 안정해짐(r,나) or 안정해짐(다음,뒤):미정=True
            elif 나 is None or 뒤 is None:위치없음=True
            elif 나!=뒤:
                초=걷는시간(나,뒤)
                if isinstance(초,(int,float)) and 초>0:추정=max(1,round(초/60))
                else:추정없음+=1
        줄.append({'일차':r.get('일차'),'시간칸':r.get('시간칸'),'이름':str(r.get('표시명') or r.get('장소명') or '').strip(),
                  '머무는시간':r.get('머무는시간'),'도보분':도,'대중교통분':차,'좌표':나,
                  '추정도보분':추정,'장소미정':미정,'위치없음':위치없음,
                  # 12/03 비교표 저녁 줄 '후보 N곳 · 수정': 저장된(없으면 자동 구성) 후보 수만 센다. 새 후보를 만들지 않는다.
                  '칸ID':r.get('칸ID'),
                  '저녁후보수':len(r.get('저장후보') or r.get('제안후보') or []) if r.get('시간칸')=='저녁' and r.get('식사권역') and r.get('식당후보') else 0})
    return {'장소':장소,'관광수':len(장소),'도보분':int(sum(도보)),'도보구간':len(도보),'일정':줄,
            '확인수':sum(len(v) for v in (분류 or {}).values() if isinstance(v,list)),'추정없는구간':추정없음}
