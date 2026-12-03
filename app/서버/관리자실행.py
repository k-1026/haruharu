"""저장된 2단계에서 코스 조건 저장과 3단계만 실행. 원본 덮어쓰기·자동 확정 없음."""
from app.공통 import 저장창구
import asyncio
import copy
from datetime import datetime
import hashlib
import inspect
import json
from pathlib import Path
import re
import threading

from app.공통.단계연결 import JSON_읽기, 코스_검사
from app.공통.stages import STAGES
from app.공통.흐름 import 전달_검사
from app.공통.실행경로 import 실행이름_형식

저장소 = Path(__file__).resolve().parents[2]


def 조건_검사(값, 체류):
    if not isinstance(값, dict) or 체류 not in ['당일', '1박2일']:
        raise ValueError('코스 조건과 확정 체류 기간을 확인하세요.')
    결과 = {}
    for 이름 in ['시작일차','종료일차']:
        v=값.get(이름)
        if v in [None,'','미정']:
            결과[이름]='미정'
        elif type(v) is int and 1<=v<=(2 if 체류=='1박2일' else 1):
            결과[이름]=v
        else:
            raise ValueError(이름+': 체류 기간에 맞는 일차를 선택하세요.')
    for 이름 in ['시작지점', '종료지점', '시작시각', '종료시각']:
        v = 값.get(이름, '')
        if not isinstance(v, str) or len(v) > 200:
            raise ValueError(이름 + ': 200자 이내로 입력하세요.')
        v = v.strip()
        if '시각' in 이름 and v and not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d', v):
            raise ValueError(이름 + ': HH:MM 형식으로 입력하세요.')
        결과[이름] = v or '미확인'
    if type(결과['시작일차']) is int and type(결과['종료일차']) is int:
        if 결과['시작일차']>결과['종료일차'] or (결과['시작일차']==결과['종료일차'] and 결과['시작시각']!='미확인' and 결과['종료시각']!='미확인' and 결과['시작시각']>결과['종료시각']):
            raise ValueError('종료 일차·시각은 시작보다 빠를 수 없습니다.')
    for 이름, 선택지, 미정 in [
        ('운영방식', ['단체동행형', '개별이동형'], '미정'),
        ('치킨선택', ['선택', '안함'], '미선택'),
        ('2일차오전구성', ['후보일정추가', '자유시간', '종료장소로바로'], '미선택')]:
        v = 값.get(이름, '')
        if 이름 == '2일차오전구성' and 체류 == '당일':
            if v not in ['', None, '해당없음']:
                raise ValueError('당일 코스에는 2일차 오전 구성을 넣지 않습니다.')
            결과[이름] = '해당없음'
        elif v in ['', None, 미정]:
            결과[이름] = 미정
        elif v in 선택지:
            결과[이름] = v
        else:
            raise ValueError(이름 + ': 선택지를 확인하세요.')
    점심 = 값.get('2일차점심포함') or ('미정' if 체류 == '1박2일' else '해당없음')
    if 점심 not in (['포함', '미포함', '미정'] if 체류 == '1박2일' else ['해당없음']):
        raise ValueError('2일차 점심 포함 여부를 확인하세요.')
    결과['2일차점심포함'] = 점심
    칸들 = [(1, '점심'), (1, '저녁')] + ([(2, '점심')] if 체류 == '1박2일' else [])
    식사 = 값.get('식사목록')
    if not isinstance(식사, list) or len(식사) != len(칸들):
        raise ValueError('식사별 조건을 모두 입력하세요. 모르면 미정을 선택하세요.')
    결과['식사목록'] = []
    본것 = set()
    for 행 in 식사:
        if not isinstance(행, dict):
            raise ValueError('식사 조건 형식 오류')
        일차 = 행.get('일차')
        if type(일차) is not int or not isinstance(행.get('시간칸'), str):
            raise ValueError('식사 일차와 시간칸을 확인하세요.')
        칸 = (일차, 행['시간칸'])
        if 칸 not in 칸들 or 칸 in 본것:
            raise ValueError('식사 칸이 중복되거나 체류 기간과 다릅니다.')
        본것.add(칸)
        방식, 비용 = 행.get('방식') or '미선택', 행.get('식비포함') or '미정'
        if 방식 not in ['지정식', '자유식', '미선택'] or 비용 not in ['포함', '불포함', '미정']:
            raise ValueError('식사 방식과 식비 선택지를 확인하세요.')
        식당 = 행.get('식당', '')
        if not isinstance(식당, str) or len(식당) > 200:
            raise ValueError('지정 식당은 200자 이내로 입력하세요.')
        식당 = 식당.strip()
        if 방식 != '지정식' and 식당 not in ['', '미선택']:
            raise ValueError('자유식·미정에는 지정 식당을 넣지 않습니다.')
        결과['식사목록'].append({'일차': 일차, '시간칸': 칸[1], '방식': 방식,
                                '식당': 식당 or '미선택', '식비포함': 비용})
    결과['결정기록'] = {'기록시각': datetime.now().astimezone().isoformat(), '입력경로': '관리자 화면'}
    return 결과


def _저장(폴더, 이름, 값):
    from app.공통 import 저장창구
    저장창구.쓰기_json(폴더 / 이름, 값)


def _해시(경로):
    return hashlib.sha256(경로.read_bytes()).hexdigest()


async def _실제실행(에이전트, 요청):
    # 조회·조건 저장에는 SDK나 인증이 필요하지 않다. 실행 버튼을 눌렀을 때만 불러온다.
    from app.공통.run_stage import 단계_실행
    return await 단계_실행(에이전트, 요청)


class 코스시험:
    def __init__(self, 저장, 실행함수=None):
        self.저장소 = 저장
        self.실행함수 = 실행함수 or _실제실행
        self.작업들 = {}
        self.잠금 = threading.Lock()

    def _원본(self, 키):
        if not isinstance(키, str) or not re.fullmatch(rf'{실행이름_형식}/\d+회차', 키):
            raise ValueError('저장된 실행과 회차를 선택하세요.')
        폴더 = self.저장소._경로(키)
        if not 폴더.is_dir():  # 있는지만 본다. 폴더 전체 요약(상세)을 만들면 목록이 느려진다.
            raise FileNotFoundError('실행 기록 없음')
        return 폴더

    def _시험(self, 키):
        if not isinstance(키, str) or not re.fullmatch(rf'{실행이름_형식}/\d+회차/통합시험_\d{{6}}_\d+', 키):
            raise ValueError('저장한 3단계 시험을 선택하세요.')
        폴더 = self.저장소._경로(키)
        if not 폴더.is_dir():
            raise ValueError('저장된 시험이 없습니다.')
        return 폴더

    def _읽기(self, 키, 이름):
        data = self.저장소.파일(키 + '/' + 이름)
        값 = json.loads(data['본문'])
        if not isinstance(값, dict):
            raise ValueError('저장된 JSON 객체 형식을 확인하세요.')
        return 값

    def _전달(self, 키):
        self._원본(키)
        값 = self._읽기(키, '3단계_전달_준비.json')
        try:
            문제 = 전달_검사(값)
        except (TypeError, KeyError, AttributeError):
            raise ValueError('2→3 전달 검사: 저장된 데이터 형식이 올바르지 않습니다.') from None
        if 값.get('검사결과') != ['통과'] or 문제:
            raise ValueError('2→3 전달 검사 실패: ' + '; '.join(문제[:3] or ['검사 통과 기록 없음']))
        return 값

    def 정보(self, 키):
        폴더 = self._원본(키)
        값 = self._전달(키)
        시험들 = []
        for p in sorted(폴더.glob('통합시험_*'), reverse=True):
            k = p.relative_to(self.저장소.루트).as_posix()
            try:
                상태 = self.상태(k)
                if 상태.get('종류') == '관리자3단계':
                    시험들.append(상태)
            except (ValueError, OSError):
                continue
        시험들.sort(key=lambda r: r.get('기록시각', ''), reverse=True)
        return {'확정체류기간': 값['확정체류기간'], '시험목록': 시험들}

    def 최근목록(self):
        """첫 화면 '지난 코스' 목록을 한 번에 만든다. 읽지 못하는 실행은 건너뛴다(예전 화면이 실패한 요청을 빼던 것과 같다)."""
        결과 = []
        for 실행 in self.저장소.목록():
            try:
                시험들 = self.정보(실행['id'])['시험목록']
            except (ValueError, OSError, KeyError, TypeError):
                continue
            홍보 = self._홍보요약(실행['id'])
            결과.append({'id': 실행['id'], '조건': 실행.get('조건') or {},
                       '시험목록': [{'시험id': t.get('시험id'), '기록시각': t.get('기록시각', ''),
                                  **self._목록요약(t.get('시험id'), 홍보)} for t in 시험들 if t.get('시험id')]})
        return 결과

    def _홍보요약(self, 실행id):
        """이 실행의 홍보 기록을 시험id별로 한 번에 모은다(시험마다 폴더를 다시 훑지 않게)."""
        모음 = {}
        for p in (self.저장소.루트 / 실행id).glob('홍보_*/홍보_진행.json'):
            try:
                값 = json.loads(p.read_text(encoding='utf-8'))
            except (OSError, ValueError):
                continue
            k = 값.get('시험id') if isinstance(값, dict) else None
            if not k:
                continue
            r = 모음.setdefault(k, {'홍보물': False, '제출파일': False})
            r['홍보물'] = r['홍보물'] or 값.get('상태') in ['홍보완료', '산출물완료']
            r['제출파일'] = r['제출파일'] or 값.get('상태') == '산출물완료'
        return 모음

    def _목록요약(self, 시험id, 홍보):
        """지난 코스 목록 한 줄에 보일 이름·진행 상태·주요 장소. 못 읽으면 빈 값으로 둔다(목록은 늘 뜨게)."""
        from app.공통 import 기획기록 as 기록모듈
        out = {'코스이름': '', '확정': '', '장소': [], '보관': False, **홍보.get(시험id, {'홍보물': False, '제출파일': False})}
        기록id = str(시험id).split('/')[-1]
        try:
            out['보관'] = bool((self.저장소.루트 / '기획' / 기록id / '보관.json').is_file())
            기록 = 기록모듈.읽기(self.저장소.루트, 기록id)
        except (ValueError, OSError, TypeError, KeyError):
            return out
        확정 = 기록.get('홍보코스확정') or {}
        if 확정.get('안id'):
            out['코스이름'] = str(확정.get('코스이름') or '')
            out['확정'] = f"{확정['안id']}안"
        안 = [x for x in 기록.get('코스안') or [] if isinstance(x, dict) and x.get('안id') == (확정.get('안id') or 'A')]
        if 안:
            코스 = max(안, key=lambda x: x.get('버전', 1)).get('코스') or {}
            이름들 = [re.sub(r'^대구(광역시)?\s*\S+구\s+', '', re.sub(r'\s*[\(—–].*$', '', str(r.get('표시명') or r.get('장소명') or ''))).strip() for r in 코스.get('칸목록') or []
                   if isinstance(r, dict) and r.get('시간칸') not in ['숙박', '점심', '저녁']]
            out['장소'] = [x for x in dict.fromkeys(이름들) if x][:3]
        return out

    def 보관(self, 시험id, 보관함으로):
        """지우지 않고 보관함으로만 옮긴다. 관광객 화면 주소·홍보물이 이 기록을 계속 쓰기 때문이다."""
        from app.공통 import 저장창구
        self._시험(시험id)
        기록id = str(시험id).split('/')[-1]
        if not re.fullmatch(r'[0-9A-Za-z가-힣_\-]+', 기록id):
            raise ValueError('코스를 선택하세요.')
        표시 = self.저장소.루트 / '기획' / 기록id / '보관.json'
        if 보관함으로:
            저장창구.쓰기_json(표시, {'보관시각': datetime.now().isoformat(timespec='seconds')})
        elif 표시.is_file():
            표시.unlink()
        return {'시험id': 시험id, '보관': bool(보관함으로)}

    def 완전삭제(self, 시험id):
        """12/02 보관함에 있는 코스만 완전히 지운다(되돌릴 수 없음). 목록에서 바로 지우지 못하게 두 단계로 둔다.
        지우는 것: 3단계 시험 폴더, 그 코스의 기획 기록 폴더, 그 시험으로 만든 홍보 폴더(홍보물·제출 파일).
        2단계 자료(회차 폴더)와 다른 코스는 그대로 둔다."""
        import shutil
        폴더 = self._시험(시험id)
        기록id = str(시험id).split('/')[-1]
        if not re.fullmatch(r'[0-9A-Za-z가-힣_\-]+', 기록id):
            raise ValueError('코스를 선택하세요.')
        기획폴더 = self.저장소.루트 / '기획' / 기록id
        if not (기획폴더 / '보관.json').is_file():
            raise ValueError('보관함에 있는 코스만 완전히 지울 수 있어요. 먼저 보관함으로 옮기세요.')
        if self.상태(시험id).get('상태') == '실행중':
            raise ValueError('AI가 아직 이 코스를 만들고 있어요. 끝난 뒤에 지우세요.')
        홍보폴더 = []
        for p in 폴더.parent.glob('홍보_*/홍보_진행.json'):
            try:
                값 = json.loads(p.read_text(encoding='utf-8'))
            except (OSError, ValueError):
                continue
            if isinstance(값, dict) and 값.get('시험id') == 시험id:
                홍보폴더.append(p.parent)
        루트 = self.저장소.루트.resolve()
        for 대상 in [*홍보폴더, 기획폴더, 폴더]:
            진짜 = 대상.resolve()
            if 진짜 == 루트 or 루트 not in 진짜.parents or 대상.is_symlink():  # 저장 폴더 밖은 절대 지우지 않는다
                raise ValueError('지울 수 없는 위치입니다.')
        for 대상 in [*홍보폴더, 기획폴더, 폴더]:
            if 대상.is_dir():
                shutil.rmtree(대상)
        return {'시험id': 시험id, '삭제': True, '홍보폴더': len(홍보폴더)}

    def 저장(self, 키, 조건):
        입력 = copy.deepcopy(self._전달(키))
        입력['코스작성조건'] = 조건_검사(조건, 입력['확정체류기간'])
        폴더 = self._원본(키) / ('통합시험_' + datetime.now().strftime('%H%M%S_%f'))
        폴더.mkdir(exist_ok=False)
        시험id = 폴더.relative_to(self.저장소.루트).as_posix()
        _저장(폴더, '코스작성조건_선택.json', 입력['코스작성조건'])
        _저장(폴더, '3단계_입력.json', 입력)
        상태 = {'시험id': 시험id, '종류': '관리자3단계', '상태': '준비', '담당자확정': False,
              '원본id': 키, '원본해시': _해시(self._원본(키) / '3단계_전달_준비.json'),
              '입력해시': _해시(폴더 / '3단계_입력.json'), '기록시각': datetime.now().astimezone().isoformat(),
              '안내': '조건 저장 완료. AI 시험 시작을 누르면 3단계만 실행합니다.'}
        _저장(폴더, '통합시험_상태.json', 상태)
        return 상태

    def 상태(self, 키):
        self._시험(키)
        상태 = self._읽기(키, '통합시험_상태.json')
        작업 = self.작업들.get(키)
        if 상태.get('상태') == '실행중' and (작업 is None or (작업.ident is not None and not 작업.is_alive())):
            상태.update({'상태': '중단됨', '안내': '서버가 재시작되어 실행 연결이 끊겼습니다. 조건을 다시 저장해 새 시험을 시작하세요.'})
        상태['수정가능'] = (self._시험(키) / '3단계_결과.md').is_file() and 상태.get('상태') != '실행중'
        return 상태

    def 수정반영(self, 키, 값):
        from app.단계3_코스검토.코스수정 import 수정본_만들기
        with self.잠금:
            이전상태 = self.상태(키)
            if 이전상태.get('상태') == '실행중':
                raise ValueError('실행이 끝난 코스 초안을 선택하세요.')
            원문 = self.저장소.파일(키 + '/3단계_결과.md')['본문']
            기존 = JSON_읽기(원문)
            if not isinstance(기존.get('칸목록'), list) or not isinstance(기존.get('식사목록'), list):
                raise ValueError('읽을 수 있는 코스 초안이 필요합니다.')
            입력 = self._읽기(키, '3단계_입력.json')
            비교 = {k: v for k, v in 입력.items() if k != '코스작성조건'}
            최신 = {k: v for k, v in self._전달(이전상태['원본id']).items() if k != '코스작성조건'}
            if 비교 != 최신:
                raise ValueError('기준 2단계 결과가 바뀌었습니다. 이전 코스를 그대로 수정할 수 없습니다.')
            이전조건 = 입력['코스작성조건']
            조건 = 조건_검사(값, 입력['확정체류기간'])
            for 이름 in ['운영방식', '치킨선택', '2일차오전구성']:
                if 조건[이름] != 이전조건[이름]:
                    raise ValueError(이름 + ': 이번 수동 반영에서는 시작·종료와 2일차 점심만 바꿀 수 있습니다.')
            if [r for r in 조건['식사목록'] if r['일차'] == 1] != [r for r in 이전조건['식사목록'] if r['일차'] == 1]:
                raise ValueError('이번 수동 반영에서는 1일차 식사 조건을 유지하세요.')
            결과 = 수정본_만들기(기존, 이전조건, 조건)
            # 시작 API와 같은 잠금 아래 생성·검사를 끝내 준비 상태의 반제품 실행을 막는다.
            상태 = self.저장(이전상태['원본id'], 값)
            새키 = 상태['시험id']
            폴더 = self._시험(새키)
            새입력 = self._읽기(새키, '3단계_입력.json')
            새원문 = json.dumps(결과, ensure_ascii=False, indent=2)
            저장창구.쓰기_글(폴더 / '3단계_결과.md', 새원문, 안전=False)
            상태.update({'수동수정본': True, '기준시험id': 키, '기준결과해시': _해시(self._시험(키) / '3단계_결과.md')})
            self._결과검사(새키, 새입력, 새원문, 상태)
            상태['안내'] = 'AI 재실행 없이 수정본을 저장했습니다. 시작 시각에 맞춰 시작일의 가정 시각을 조정했으며 이동·영업시간 검증은 별도입니다.'
            _저장(폴더, '통합시험_상태.json', 상태)
            return 상태

    def 검토정보(self, 키):
        from app.단계3_코스검토.운영검토 import 화면정보
        self._시험(키)
        course=JSON_읽기(self.저장소.파일(키+'/3단계_결과.md')['본문'])
        return 화면정보(course,self._읽기(키,'3단계_입력.json'))

    def _이전칸(self, 키, 최대=50):
        """기준시험id를 따라 이전 저장본을 거슬러 올라가며 칸별 장소·근거 이력을 모은다(최근 순). 읽기 전용."""
        이력={};본=set();현재=키
        while 현재 and 현재 not in 본 and len(본)<최대:
            본.add(현재)
            try:
                course=JSON_읽기(self.저장소.파일(현재+'/3단계_결과.md')['본문'])
                for r in course.get('칸목록',[]):
                    이력.setdefault((r.get('안','공통'),r.get('칸ID')),[]).append(
                        {'장소명':r.get('장소명',''),'근거ID':r.get('근거ID') or [],'운영주체후보':r.get('운영주체후보') or [],'시험id':현재})
                현재=self.상태(현재).get('기준시험id')
            except Exception:
                break
        return lambda k:이력.get(k,[])

    def 검토반영(self, 키, 값):
        from app.단계3_코스검토.운영검토 import 검토입력_검사,검토_반영,노선겹침없음
        with self.잠금:
            old=self.상태(키)
            if old.get('상태')=='실행중':raise ValueError('실행이 끝난 저장본을 선택하세요.')
            course=JSON_읽기(self.저장소.파일(키+'/3단계_결과.md')['본문'])
            source=self._읽기(키,'3단계_입력.json')
            if {k:v for k,v in source.items() if k!='코스작성조건'}!={k:v for k,v in self._전달(old['원본id']).items() if k!='코스작성조건'}:
                raise ValueError('2단계 결과가 바뀌어 이 초안을 그대로 확인할 수 없습니다.')
            checked=검토입력_검사(값,course,source)
            revised=검토_반영(course,checked,self._이전칸(키))
            revised.setdefault('확정조건',{})['겹침처리']=bool(checked['겹침처리'] not in ['', '미확인'] and checked['겹침메모']) or (checked['겹침처리'] in ['', '미확인'] and 노선겹침없음(course))
            conditions={k:('' if v=='미확인' else v) for k,v in source['코스작성조건'].items()}
            status=self.저장(old['원본id'],conditions)
            newkey=status['시험id'];folder=self._시험(newkey)
            newinput=self._읽기(newkey,'3단계_입력.json')
            status.update({'수동수정본':True,'운영검토수정본':True,'기준시험id':키,'기준결과해시':_해시(self._시험(키)/'3단계_결과.md')})
            _저장(folder,'3단계_운영확인.json',checked)
            raw=json.dumps(revised,ensure_ascii=False,indent=2)
            저장창구.쓰기_글(folder/'3단계_결과.md',raw,안전=False)
            self._결과검사(newkey,newinput,raw,status)
            if status['4단계준비검사']['진행가능']:
                revised['확정조건'].update({'시작종료확정':True,'겹침처리':True,'2일차오전선택':True,
                                          '메모':'담당자 입력·최종 확인과 앱 준비 검사 통과. 4단계 AI는 실행하지 않음.'})
                저장창구.쓰기_json(folder/'3단계_결과.md',revised,안전=False)
                _저장(folder,'3단계_구조화.json',revised)
            status['안내']='운영·일정 확인을 새 수정본에 저장했습니다. 4단계 준비 검사 결과를 확인하세요. AI는 실행하지 않았습니다.'
            _저장(folder,'통합시험_상태.json',status)
            return status

    def 시작(self, 키):
        with self.잠금:
            폴더 = self._시험(키)
            상태 = self.상태(키)
            if 상태.get('종류') != '관리자3단계':
                raise ValueError('관리자 화면에서 저장한 시험만 실행할 수 있습니다.')
            if 상태['상태'] != '준비':
                return 상태  # 실행 중·종료된 시험을 다시 호출하지 않는다.
            if any(t.is_alive() for t in self.작업들.values()):
                raise ValueError('다른 3단계 시험이 실행 중입니다. 완료 후 시작하세요.')
            원본 = self._원본(상태['원본id']) / '3단계_전달_준비.json'
            if _해시(원본) != 상태['원본해시'] or _해시(폴더 / '3단계_입력.json') != 상태['입력해시']:
                raise ValueError('원본 또는 저장한 조건이 변경됐습니다. 조건을 다시 저장하세요.')
            최신 = copy.deepcopy(self._전달(상태['원본id']))
            입력 = self._읽기(키, '3단계_입력.json')
            비교 = copy.deepcopy(입력)
            최신.pop('코스작성조건', None)
            비교.pop('코스작성조건', None)
            if 최신 != 비교:
                raise ValueError('원본과 저장한 입력이 다릅니다. 조건을 다시 저장하세요.')
            # 화면 저장 이후 디스크의 변조·형식 오류도 호출 전에 검사한다.
            조건_검사({k: ('' if v == '미확인' else v) for k, v in 입력['코스작성조건'].items()}, 입력['확정체류기간'])
            필요 = [STAGES[3]['에이전트'], '지침/공통/단계_넘김.md']
            필요 += ['지침/3_코스검토/' + 이름 for 이름 in [
                '1_역할.md', '2_입력.md', '3_코스_짜기.md', '4_충돌_대체.md', '5_장소_근거.md', '6_출력.md',
                '7_예시.md', '8_기존_상품_겹침.md', '9_기존_상품_목록.md', '10_대체_규칙.md',
                '11_운영주체_후보.md', '12_코스_체크리스트.md']]
            if any(not (저장소 / p).is_file() for p in 필요) or not (저장소 / '지침/3_코스검토/2_입력.md').is_file():
                raise ValueError('통합 브랜치의 3단계 에이전트·지침이 필요합니다.')
            상태.update({'상태': '실행중', '안내': '3단계 코스 초안을 생성하고 있습니다. 다른 단계는 실행하지 않습니다.'})
            _저장(폴더, '통합시험_상태.json', 상태)
            작업 = threading.Thread(target=self._실행, args=(키, 입력, 상태), daemon=True)
            self.작업들[키] = 작업
            작업.start()
            return 상태.copy()

    def _실행(self, 키, 입력, 상태):
        폴더 = self._시험(키)
        try:
            import time
            from app.단계3_코스검토.코스조립 import 후보표_만들기, 주문요청, 주문서_읽기, 조립, 주문지침
            from app.공통.run_stage import 에이전트_읽기, 제한초_읽기
            from app.공통.설정 import 설정_읽기
            # AI는 주문서(장소 번호·머무는 시간·근거)만 쓰고, 사실 값과 경고·체크리스트는 코드가 조립한다
            표 = 후보표_만들기(입력)
            _저장(폴더, '3단계_후보표.json', 표)
            한안 = 입력.get('기획모드') != '자율이용'
            글 = 주문요청(표, 입력, 한안=한안)
            시작 = time.monotonic()
            응답 = self.실행함수(주문지침, 글)
            if inspect.isawaitable(응답):
                async def 한번():
                    return await asyncio.wait_for(응답, timeout=제한초_읽기(설정_읽기(), 주문지침))
                원문 = asyncio.run(한번())
            else:
                원문 = 응답
            if not isinstance(원문, str):
                raise TypeError('AI 응답 텍스트 필요')
            주문 = 주문서_읽기(원문)
            _저장(폴더, '3단계_주문서.json', 주문 if 주문 is not None else {'읽기오류': 'JSON 객체를 찾지 못함', '원문': 원문[:2000]})
            _저장(폴더, '3단계_크기.json', {'받은글자': len(에이전트_읽기(주문지침)[0]) + len(글), '쓴글자': len(원문),
                                         '경과초': round(time.monotonic() - 시작, 1)})
            코스, 문제 = 조립(주문, 표, 입력) if 주문 is not None else (None, ['주문서 JSON을 읽지 못함'])
            if 문제:
                저장창구.쓰기_글(폴더 / '3단계_결과.md', 원문, 안전=False)
                _저장(폴더, '3단계_구조화.json', {'읽기오류': '주문서 검사 통과 못 함', '주문서문제': 문제})
                상태.update({'상태': '검사확인필요', '문제': 문제, '담당자확인대기': [], '담당자확정': False,
                           '안내': 'AI 주문서에 고칠 점이 있어 코스를 조립하지 않았습니다. 문제 목록을 확인하세요.'})
            else:
                # 12/01 ② 먼저 보여 주기: 다듬기(낮 구성·저녁 동선 보완) 전 첫 코스를 따로 저장해 화면이 먼저 열 수 있게 한다.
                # 최종 결과(3단계_결과.md)·검사·상태는 아래 다듬기가 끝난 뒤 그대로 만든다.
                # 다 쓴 뒤 한 번에 바꿔 넣어 반쯤 쓴 파일을 읽지 않게 한다(저장창구 안전 쓰기)
                저장창구.쓰기_글(폴더 / '3단계_결과_초안.md', json.dumps(코스, ensure_ascii=False))
                상태['초안준비'] = True
                _저장(폴더, '통합시험_상태.json', 상태)
                from app.단계3_코스검토.낮구성 import 구성점검, 구성보완
                from app.단계3_코스검토.대안비교 import B보완_차이확인, B제안_합치기
                a_needs=[r for r in 구성점검(코스) if r['보완필요']]
                b_original=(코스.get('대안제안') or {}).get('코스')
                b_needs=[r for r in 구성점검(b_original or {}) if r['보완필요']]
                if a_needs or b_needs:
                    # 12/01 ①(사용자 결정): 빈 오전·오후 채우기를 AI 재요청(약 40초) 대신 코드로 한다.
                    # 후보표의 가까운 관광지를 넣어 보고, 기존 채택 판정(구성보완)을 통과한 것만 받는다.
                    from app.단계3_코스검토.낮구성 import 코드로_채우기
                    상태['안내']='오전·오후의 빈 구간을 가까운 후보로 채우고 있습니다.'
                    _저장(폴더,'통합시험_상태.json',상태)
                    이전코스=코스
                    try:
                        a_cand=코드로_채우기(이전코스,표,입력) if a_needs else None
                    except Exception as 보완오류:
                        from app.공통.오류기록 import 오류문장
                        a_cand,보완문제=None,[오류문장(보완오류)]
                    else:
                        보완문제=[]
                    if isinstance(a_cand,dict):
                        a_cand={**{k:v for k,v in 이전코스.items() if k in ['대안불가이유','B안문제']},**a_cand}
                    코스,a_record=구성보완(이전코스,lambda _:a_cand)
                    코스=dict(코스)
                    코스['낮구성보완기록']={**a_record,'방식':'코드'}
                    if b_original:
                        try:
                            from app.단계3_코스검토.대안비교 import B에서_뺀곳
                            b_new=코드로_채우기(b_original,표,입력,제외=B에서_뺀곳(이전코스,b_original)) if b_needs else None
                        except Exception as 보완오류:
                            from app.공통.오류기록 import 오류문장
                            b_new=None;보완문제.append(오류문장(보완오류))
                        b_cand,차이안내=B보완_차이확인(이전코스,b_original,코스,b_new)
                        b_course,b_record=구성보완(b_original,lambda _:b_cand)
                        제안,b_record=B제안_합치기(이전코스['대안제안'],{},b_course,{**b_record,'방식':'코드'},차이안내)
                        코스['대안제안']={**제안,'코스':{**b_course,'낮구성보완기록':b_record}}
                    else:코스['대안제안']=이전코스.get('대안제안')
                    _저장(폴더,'3단계_낮구성보완.json',{'방식':'코드','문제':보완문제,'A':코스['낮구성보완기록'],
                            'B':(코스.get('대안제안') or {}).get('코스',{}).get('낮구성보완기록')})
                코스=self._저녁동선보완(코스, 표, 입력, 한안, 주문지침, 폴더, 상태)
                if b_original:
                    from app.단계3_코스검토.대안비교 import 채운곳_설명넣기
                    코스=채운곳_설명넣기(코스, b_original)
                저장창구.쓰기_글(폴더 / '3단계_결과.md', json.dumps(코스, ensure_ascii=False), 안전=False)
                self._결과검사(키, 입력, json.dumps(코스, ensure_ascii=False), 상태)
        except Exception as 오류:
            from app.공통.오류기록 import 저장, 안전문장
            상태['오류상세']=저장(폴더,오류,단계='코스 작성')
            if isinstance(오류, (TimeoutError, asyncio.TimeoutError)):
                # 응답 시간 초과는 키·설치 문제가 아니므로 원인을 그대로 보여 준다 (메시지에 비밀값 없음)
                이유 = str(오류) or 'AI가 제한 시간 안에 응답하지 않아 중단했습니다.'
                안내 = f'3단계 실행을 중단했습니다. {이유} 다시 시험하려면 조건을 새로 저장하세요.'
            else:
                안내 = '3단계 실행에 실패했습니다. 선택한 AI의 키·모델 접근·SDK 설치·네트워크를 확인하세요. 다시 시험하려면 조건을 새로 저장하세요.'
            상태.update({'상태': '실행실패', '오류종류': type(오류).__name__, '안내': 안전문장(안내)})
        finally:
            상태['완료시각'] = datetime.now().astimezone().isoformat()
            _저장(폴더, '통합시험_상태.json', 상태)

    def _저녁동선보완(self, 코스, 표, 입력, 한안, 주문지침, 폴더, 상태):
        """저녁 앞뒤가 가장 먼 후보 기준 20분을 넘으면 한 번만 다듬는다(11/30 승인 B안).
        12/01 ②(사용자 결정): AI 재요청(약 40초) 대신 코드가 '한 곳 고치기' 안들(오후 순서·저녁 앞 관광지·밤 장소)을
        조립·점검해 가장 나은 안을 고른다. 나아진 안만 채택하고, 남은 경고는 직원 저녁 패널의 원인 설명·일정 시간 조정 요청으로 이어진다."""
        from app.단계3_코스검토.저녁동선 import 점검, 보완, 코드로_다듬기
        from app.단계3_코스검토.낮구성 import 이동주의_이어받기
        조건 = 입력.get('조건') or {}
        b_original = (코스.get('대안제안') or {}).get('코스')
        a_needs = [r for r in 점검(코스, 조건) if r['보완필요']]
        b_needs = [r for r in 점검(b_original, 조건) if r['보완필요']] if b_original else []
        if not a_needs and not b_needs:
            코스 = dict(코스); 코스['저녁동선보완기록'] = {'시도': False, '반영': False, '점검': 점검(코스, 조건)}
            return 코스
        상태['안내'] = '저녁 앞뒤 이동이 길어 저녁 식당 근처로 순서를 다듬고 있습니다.'
        _저장(폴더, '통합시험_상태.json', 상태)
        보완문제 = []

        def 다듬기(c, 필요, 제외=()):
            if not 필요:
                return None
            try:
                새 = 코드로_다듬기(c, 표, 입력, 조건, 제외=제외)
            except Exception as 오류:
                from app.공통.오류기록 import 오류문장
                보완문제.append(오류문장(오류))
                return None
            if not isinstance(새, dict):
                return None
            # 다시 조립하면 빠지는 앞 단계 기록(낮 구성 보완·이동 주의)을 이어 준다
            새 = {**{k: v for k, v in c.items() if k in ['낮구성보완기록', '대안불가이유', 'B안문제']}, **새}
            return 이동주의_이어받기(c, 새)
        이전코스 = 코스
        a_cand = 다듬기({k: v for k, v in 이전코스.items() if k != '대안제안'}, a_needs)
        코스, a_record = 보완(이전코스, 조건, lambda _: a_cand)
        코스 = dict(코스)
        코스['저녁동선보완기록'] = {**a_record, '방식': '코드', **({'고친곳': a_cand.get('저녁동선코드수정')} if a_record.get('반영') else {})}
        if b_original:
            from app.단계3_코스검토.대안비교 import B보완_차이확인, B제안_합치기
            from app.단계3_코스검토.대안비교 import B에서_뺀곳
            b_new = 다듬기(b_original, b_needs, B에서_뺀곳(이전코스, b_original))
            b_cand, 차이안내 = B보완_차이확인(이전코스, b_original, 코스, b_new)
            b_course, b_record = 보완(b_original, 조건, lambda _: b_cand)
            제안, b_record = B제안_합치기(이전코스['대안제안'], {}, b_course, {**b_record, '방식': '코드'}, 차이안내)
            코스['대안제안'] = {**제안, '코스': {**b_course, '저녁동선보완기록': b_record}}
        else:
            코스['대안제안'] = 이전코스.get('대안제안')
        _저장(폴더, '3단계_저녁동선보완.json', {'방식': '코드', '문제': 보완문제, 'A': 코스['저녁동선보완기록'],
                'B': ((코스.get('대안제안') or {}).get('코스') or {}).get('저녁동선보완기록')})
        return 코스

    def _결과검사(self, 키, 입력, 원문, 상태):
        폴더 = self._시험(키)
        확인대기 = []
        시간검사 = {'충돌':[],'확인대기':[],'일차미정참고':[]}
        try:
            결과 = JSON_읽기(원문)
        except ValueError:
            결과 = None
        _저장(폴더, '3단계_구조화.json', 결과 if 결과 is not None else {'읽기오류': 'JSON 객체 하나를 확인하지 못함'})
        if 결과 is None:
            문제 = ['3단계 JSON을 읽지 못했습니다. 원문에 JSON 객체 또는 코드 블록 하나가 있는지 확인하세요.']
        else:
            try:
                문제 = 코스_검사(결과, 입력)
                조건 = 입력['코스작성조건']
                for 이름 in ['시작지점', '종료지점', '시작시각', '종료시각']:
                    if 조건[이름] != '미확인' and 결과.get('코스시작종료', {}).get(이름) != 조건[이름]:
                        문제.append('담당자 시작·종료 선택 변경: ' + 이름)
                if 조건['운영방식'] != '미정' and 결과.get('운영방식') != 조건['운영방식']:
                    문제.append('담당자 운영 방식 선택 변경')
                for 원식사 in 조건['식사목록']:
                    식사칸들 = {(r.get('안', '공통'), r.get('칸ID')) for r in 결과.get('칸목록', [])
                              if r.get('일차') == 원식사['일차'] and r.get('시간칸') == 원식사['시간칸']}
                    식사키들 = {(r.get('안', '공통'), r.get('칸ID')) for r in 결과.get('식사목록', [])}
                    점심포함 = 조건.get('2일차점심포함', '미정')
                    if 원식사['일차'] == 2 and 원식사['시간칸'] == '점심' and 점심포함 == '미포함':
                        if 식사칸들:
                            문제.append('2일차 점심 미포함 선택과 코스가 다름')
                        continue
                    if not 식사칸들 or not 식사칸들.issubset(식사키들):
                        if 원식사['일차'] == 2 and 점심포함 == '미정':
                            확인대기.append(f"2일차 {원식사['시간칸']}: 종료 시각을 정한 뒤 포함 여부 확인. 선택한 {원식사['방식']}·식비 {원식사['식비포함']}은 입력에 보존됨")
                        else:
                            문제.append(f"입력한 식사 칸 확인 필요: {원식사['일차']}일차 {원식사['시간칸']}")
                # 엄격한 확정 검사는 유지하되 미입력과 잘못된 형식을 화면에서 구분한다.
                대기문구 = set()
                시작종료 = 결과.get('코스시작종료', {})
                for 접두 in ['시작', '종료']:
                    for 종류, 문구 in [('지점', 접두 + '지점 미확정'), ('시각', 접두 + '시각 형식 오류')]:
                        이름 = 접두 + 종류
                        if 조건.get(이름) == '미확인' and 시작종료.get(이름) in [None, '', '미정', '미확인']:
                            대기문구.add(문구)
                            확인대기.append(접두 + (' 장소' if 종류 == '지점' else ' 시각') + ' 담당자 입력·확인 대기')
                if 대기문구:
                    대기문구.add('확정조건 미충족: 시작종료확정')
                수정기록 = 결과.get('코스수정기록', {})
                if 수정기록 and 상태.get('수동수정본'):
                    대기문구.add('확정조건 미충족: 시작종료확정')
                    확인대기.extend(수정기록.get('재검토항목', []))
                문제 = [p for p in 문제 if p not in 대기문구]
            except (TypeError, ValueError, KeyError, AttributeError):
                문제 = ['JSON은 읽었지만 코스 필수 필드의 형식이 올바르지 않습니다. 원문을 확인하세요.']
            try:
                from app.단계3_코스검토.시간표검사 import 시간표_검사
                시간검사=시간표_검사(결과,입력['코스작성조건'],입력['확정체류기간'])
            except (TypeError,ValueError,KeyError,AttributeError):
                시간검사['확인대기']=['시간표 형식을 확인해야 시간 범위를 검사할 수 있습니다.']
        확인대기 = list(dict.fromkeys(확인대기))
        운영참고=[]
        if 입력.get('기획모드')=='자율이용':
            from app.공통.검사분류 import 운영참고인가
            운영참고=[x for x in 확인대기+시간검사['확인대기'] if 운영참고인가(x)]
            확인대기=[x for x in 확인대기 if not 운영참고인가(x)]
            시간검사['확인대기']=[x for x in 시간검사['확인대기'] if not 운영참고인가(x)]
        _저장(폴더, '3단계_전달_검사.json', {'검사결과': 문제 + 확인대기 + 시간검사['충돌'] + 시간검사['확인대기'] or ['통과'],
              '형식검사': 문제 or ['통과'], '담당자확인대기': 확인대기,
              '시간표검사':시간검사,'운영참고':운영참고,
              '검사범위': '형식·참조·확정 준비 조건. 원표 대조·담당자 코스 확정 아님.'})
        확인필요 = bool(확인대기 or 시간검사['확인대기'])
        상태.update({'상태': '검사확인필요' if 문제 else '시간충돌확인필요' if 시간검사['충돌'] else '담당자확인대기' if 확인필요 else '초안생성',
                   '문제': 문제, '담당자확인대기': 확인대기, '담당자확정': False,
                   '시간표검사':시간검사,
                   '안내': '저장된 코스 초안의 시간표와 경고를 검토하세요. 담당자 확정·4단계 실행은 하지 않았습니다.'})
        if 결과 is not None and isinstance(결과.get('운영검토기록'),dict):
            from app.단계3_코스검토.운영검토 import 준비_검사
            ready=준비_검사(결과,입력,결과['운영검토기록'],문제)
            상태['4단계준비검사']=ready
            상태['담당자확정']=ready['진행가능']
            if ready['진행가능']:
                상태['상태']='4단계준비완료';상태['담당자확인대기']=[]
            else:
                상태['담당자확인대기']=ready['확인필요']
                if 상태['상태']=='초안생성':상태['상태']='담당자확인대기'
            report=self._읽기(키,'3단계_전달_검사.json')
            report.update({'4단계준비검사':ready,'담당자확인대기':상태['담당자확인대기'],
                           '검사결과':ready['확인필요'] or ['통과']})
            _저장(폴더,'3단계_전달_검사.json',report)
        return 상태

    def 재검사(self, 키):
        """AI 재호출 없이 저장된 결과·입력만 재검사한다. 원문과 최초 검사 백업 보존."""
        with self.잠금:
            상태 = self.상태(키)
            if 상태.get('상태') == '실행중':
                raise ValueError('AI 실행이 끝난 뒤 재검사하세요.')
            폴더 = self._시험(키)
            for 이름 in ['통합시험_상태.json', '3단계_전달_검사.json']:
                이전 = 폴더 / 이름
                사본 = 폴더 / 이름.replace('.json', '_재검사전.json')
                if 이전.exists() and not 사본.exists():
                    저장창구.쓰기_바이트(사본, 저장창구.읽기_바이트(이전), 안전=False)
            원문 = self.저장소.파일(키 + '/3단계_결과.md')['본문']
            입력 = self._읽기(키, '3단계_입력.json')
            self._결과검사(키, 입력, 원문, 상태)
            상태['재검사시각'] = datetime.now().astimezone().isoformat()
            상태['재검사범위'] = '저장된 원문만 사용. AI 추가 호출 없음.'
            _저장(폴더, '통합시험_상태.json', 상태)
            return 상태
