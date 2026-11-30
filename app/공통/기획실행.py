"""담당자 화면의 '새 코스 만들기': 코드 자료 선택 → AI 수요 요약 → 코스 작성을 잇는다.

- CSV 조건 선택·근거표·경고는 근거추출 코드가 만들고 AI는 짧은 수요 요약만 쓴다.
- 2→3 전달 준비·검사(흐름),
  3단계 실행·결과 검사(관리자실행.코스시험), 공유 기획 기록(기록가져오기·기획기록).
- 터미널에서 번호로 받던 중간 선택(1단계 알림, 2단계 경고 E3)은 시작할 때 담당자가 동의한
  '알림·경고를 남기고 초안까지 진행'으로 처리하고, 각 선택 파일에 자동 처리였음을 남긴다.
  사람이 그때그때 고른 것처럼 기록하지 않는다. 기관 데이터는 미리보기 확인 후 선택 적용한다.
- 코스 확정·홍보·문서 단계는 실행하지 않는다. 결과는 초안이다.
- 한 번에 한 기획만 실행한다. 진행 상황은 runs/<실행>/01회차/기획_진행.json에 남겨 새로고침 후에도 다시 본다.
"""
import asyncio
import inspect
import json
import threading
from datetime import datetime
from pathlib import Path

from app.공통.stages import STAGES
from app.공통.흐름 import 계절_선택지, 언어권_선택지, 지역_선택지, 빠진_조건, 전달_검사, 전달_준비

진행파일 = '기획_진행.json'
단계이름 = ['자료 확인', '수요 근거 정리', '코스 작성', '결과 검사', '보완과 대안']
# 화면에 '지금 일하는 에이전트'로 보여 줄 이름과 하는 일. 결과 검사는 AI가 아니라 코드가 한다
단계담당 = [
    {'에이전트': '자료 선택 도구 (코드)', '하는일': '조건에 맞는 CSV 행·근거표·경고를 선택', 'AI': False},
    {'에이전트': '수요 근거 에이전트', '하는일': '조건에 맞는 수치로 근거표를 만들고 약한 근거에 경고', 'AI': True},
    {'에이전트': '코스 검토 에이전트', '하는일': '낮·저녁·숙박을 한 시간표로 잇는 코스 초안 작성', 'AI': True},
    {'에이전트': '검사 도구 (코드)', '하는일': '시간 충돌·운영시간·형식을 검사하고 기획 기록에 저장', 'AI': False},
    {'에이전트': '총괄 에이전트', '하는일': '문제를 나눠 고치기·자료 보완·대안(B안)을 지휘하고 사람이 정할 것을 모음', 'AI': True},
]
화면_체류기간 = ['당일', '1박2일']  # '추천받기'는 중간에 사람이 골라야 해서 화면 자동 진행에서는 받지 않는다
자동처리 = '담당자 화면 자동 진행: 시작할 때 "알림·경고를 남기고 초안까지 진행"에 동의함. 이 단계에서 담당자가 직접 고르지 않음'


def _지금():
    return datetime.now().astimezone().isoformat(timespec='seconds')


def _쓰기(폴더, 이름, 값):
    폴더.mkdir(parents=True, exist_ok=True)
    임시 = 폴더 / (이름 + '.tmp')
    임시.write_text(json.dumps(값, ensure_ascii=False, indent=2) if not isinstance(값, str) else 값, encoding='utf-8')
    from app.공통.파일쓰기 import 바꿔쓰기
    바꿔쓰기(임시, 폴더 / 이름)


def 입력_검사(값):
    """화면에서 받은 조건·목표·희망·동의를 검사해 정리한다."""
    if not isinstance(값, dict):
        raise ValueError('입력 형식을 확인하세요.')
    조건 = {'계절': 값.get('계절') or '', '언어권': 값.get('언어권') or [], '지역': 값.get('지역') or [],
          '체류기간': 값.get('체류기간') or ''}
    빠짐 = 빠진_조건(조건)
    if 빠짐:
        raise ValueError('빠진 조건: ' + ', '.join(빠짐))
    if 조건['계절'] not in 계절_선택지:
        raise ValueError('계절을 목록에서 고르세요.')
    if not isinstance(조건['언어권'], list) or any(x not in 언어권_선택지 for x in 조건['언어권']):
        raise ValueError('언어권을 목록에서 고르세요.')
    if not isinstance(조건['지역'], list) or any(x not in 지역_선택지 for x in 조건['지역']):
        raise ValueError('지역을 목록에서 고르세요.')
    if 조건['체류기간'] not in 화면_체류기간:
        raise ValueError('체류 기간은 당일 또는 1박2일을 고르세요.')
    조건['언어권'] = list(dict.fromkeys(조건['언어권']))
    조건['지역'] = list(dict.fromkeys(조건['지역']))
    목표 = 값.get('목표') or ''
    희망 = 값.get('희망') or []
    if not isinstance(목표, str) or len(목표) > 300:
        raise ValueError('목표는 300자 이내로 적어 주세요.')
    if not isinstance(희망, list) or len(희망) > 10 or any(not isinstance(x, str) or len(x) > 200 for x in 희망):
        raise ValueError('희망 사항은 10개까지, 각 200자 이내로 적어 주세요.')
    if 값.get('자동진행동의') is not True:
        raise ValueError('중간 알림·경고를 남기고 초안까지 진행하는 데 동의해야 시작할 수 있습니다.')
    return 조건, 목표.strip(), [x.strip() for x in 희망 if x.strip()]


def 빈_코스조건(체류):
    """담당자가 아직 정하지 않은 코스 조건. 모두 미정으로 두고 초안을 만든다(관리자실행.조건_검사 형식)."""
    칸들 = [(1, '점심'), (1, '저녁')] + ([(2, '점심')] if 체류 == '1박2일' else [])
    return {'시작일차': '미정', '종료일차': '미정', '시작지점': '', '종료지점': '', '시작시각': '', '종료시각': '',
            '운영방식': '', '치킨선택': '선택', '2일차오전구성': '' if 체류 == '1박2일' else '해당없음',
            '식사목록': [{'일차': d, '시간칸': k, '방식': '미선택', '식당': '', '식비포함': '미정'} for d, k in 칸들]}


async def _기본단계함수(에이전트, 입력):
    from app.공통.run_stage import 단계_실행
    return await 단계_실행(에이전트, 입력)


class 기획실행:
    def __init__(self, 코스서비스, 단계함수=None):
        self.코스 = 코스서비스                 # 관리자실행.코스시험 (같은 객체를 써서 실행 중 작업을 함께 본다)
        self.runs = Path(코스서비스.저장소.루트)
        self.단계함수 = 단계함수 or _기본단계함수
        self.잠금 = threading.Lock()
        self.작업 = None
        self.현재id = None
        from app.단계2_수요근거.기관업로드 import 보관함
        self.자료보관함 = 보관함(self.runs/'기관업로드')

    def 자료미리보기(self, 값):
        return self.자료보관함.미리보기(값)

    # ---------- 조회 ----------
    def _폴더(self, 기획id):
        if not isinstance(기획id, str):
            raise ValueError('기획을 선택하세요.')
        self.코스._원본(기획id)  # 형식·경로 검사 (<실행>/<회차>)
        return self.runs / 기획id

    def 상태(self, 기획id):
        폴더 = self._폴더(기획id)
        값 = json.loads((폴더 / 진행파일).read_text(encoding='utf-8'))
        if 값.get('상태') == '진행중' and not (self.현재id == 기획id and self.작업 and self.작업.is_alive()):
            값['상태'] = '중단됨'
            값['일하는중'] = None
            값['안내'] = '서버가 다시 켜져 실행이 끊겼습니다. 같은 조건으로 새 코스 만들기를 다시 눌러 주세요.'
        return 값

    def 최근(self):
        """가장 최근 기획의 진행 상황. 새로고침 뒤 화면이 이어서 보여 줄 때 쓴다."""
        기획들 = []
        for p in self.runs.glob('*/*/' + 진행파일):
            try:
                기획들.append(self.상태(p.parent.relative_to(self.runs).as_posix()))
            except (ValueError, OSError):
                continue
        return max(기획들, key=lambda v: (v.get('시작시각') or '', v.get('기획id') or ''), default=None)

    def 산책자료(self, 시험id, 안id=None, 버전=None):
        """직원의 관광객 화면 미리보기용 (코스, 조건). 저장·AI 실행 없음."""
        from app.공통 import 기획기록 as 기록모듈
        from app.공통 import 총괄
        self.코스._시험(시험id)
        기록 = 기록모듈.읽기(self.runs, 시험id.split('/')[-1])
        정리 = 총괄.정리(기록)
        안id = 안id if any(a['안id'] == 안id for a in 정리['안']) else 정리['안'][0]['안id']
        버전들 = 기록모듈.버전목록(기록, 안id)
        버전 = int(버전) if str(버전 or '').isdigit() and int(버전) in 버전들 else max(버전들)
        코스 = next(x for x in 기록['코스안'] if x.get('안id') == 안id and x.get('버전', 1) == 버전)['코스']
        return 코스, 기록모듈.적용조건(기록, 안id)['조건'], 안id, 버전

    def 기록보기(self, 시험id, 안id=None, 버전=None):
        """화면의 코스 보기용: 안(A·B…)·버전별 요약, 세 가지 분류, 대안 설명, 희망 반영, 사람이 정할 것."""
        from app.공통 import 기획기록 as 기록모듈
        from app.단계3_코스검토 import 처리기
        from app.공통 import 총괄
        from app.서버.담당자요약 import 코스요약
        self.코스._시험(시험id)
        이름 = 시험id.split('/')[-1]
        try:
            기록 = 기록모듈.읽기(self.runs, 이름)
        except OSError:
            return {'있음': False}
        정리 = 총괄.정리(기록)
        if not 정리['안']:
            return {'있음': False}
        안id = 안id if any(a['안id'] == 안id for a in 정리['안']) else 정리['안'][0]['안id']
        버전들 = 기록모듈.버전목록(기록, 안id)
        버전 = int(버전) if str(버전 or '').isdigit() and int(버전) in 버전들 else max(버전들)
        코스 = next(x for x in 기록['코스안'] if x.get('안id') == 안id and x.get('버전', 1) == 버전)['코스']
        from app.공통.검사분류 import 최신분류
        from app.단계1_기획조건.기획기준 import 필수조건반영
        from app.단계3_코스검토.코스편집 import 수정대상
        return {'있음': True, '기록id': 기록['기록id'], '원래요청': 기록['원래요청'], '정리': 정리, '안id': 안id, '버전': 버전,
                '수정대상': 수정대상(코스),
                '장소후보': self._수정후보(기록, 안id, 코스),
                '필수조건반영': 필수조건반영(코스, 기록모듈.적용조건(기록, 안id)['조건']),
                '분류': 최신분류(기록, 안id, 버전),
                '검사함': any(x.get('종류') == '코드점검' and x.get('안id') == 안id and x.get('버전', 1) == 버전 for x in 기록['경고']),
                '요약': 코스요약(코스, {**기록모듈.적용조건(기록,안id)['조건'], **기록['조건'].get('코스작성조건', {})}),
                '부분수정기록': 코스.get('부분수정기록'), '시간칸': list(dict.fromkeys(r.get('시간칸') for r in 코스.get('칸목록', []) if r.get('시간칸'))),
                '식사선택기록': 코스.get('식사선택기록'),
                '식사후보묶음기록': 코스.get('식사후보묶음기록'),
                '기관업로드': 기록.get('기관업로드'),
                '기획id': '/'.join(시험id.split('/')[:2])}

    # ---------- 시작 ----------
    def _수정후보(self, 기록, 안id, 코스):
        from app.단계3_코스검토 import 처리기
        from app.단계3_코스검토.코스조립 import 후보표_만들기
        입력 = 처리기.코스입력(기록, 안id, self.runs, [])
        표 = 후보표_만들기(입력, 코스)
        return [{'장소명': r['장소명'], '시간칸': r.get('코스칸', ''), '운영시간': r.get('운영시간', ''),
                 '상태': r.get('상태', '미확인')} for r in 표['장소'].values()]

    def 시작(self, 값):
        조건, 목표, 희망 = 입력_검사(값)
        with self.잠금:
            if self.작업 and self.작업.is_alive():
                return {**self.상태(self.현재id), '중복': True}   # 버튼을 여러 번 눌러도 같은 기획을 돌려준다
            업로드 = 값.get('기관업로드')
            자료 = None
            if 업로드 is not None:
                if not isinstance(업로드,dict):raise ValueError('기관 자료 선택을 확인하세요.')
                자료=self.자료보관함.선택(업로드.get('업로드id'),업로드.get('시트'),업로드.get('확인'),조건)
            실행 = datetime.now().strftime('%Y%m%d_%H%M%S')
            기획id = f'{실행}/01회차'
            폴더 = self.runs / 실행 / '01회차'
            if 폴더.exists():
                raise ValueError('방금 시작한 기획이 있습니다. 잠시 뒤 다시 누르세요.')
            진행 = {'기획id': 기획id, '상태': '진행중', '시작시각': _지금(), '조건': 조건, '목표': 목표, '희망': 희망,
                  '자동진행동의': {'동의': True, '시각': _지금(), '범위': '1단계 알림·2단계 경고를 남기고 코스 초안까지. 확정·홍보·문서는 하지 않음'},
                  '단계': [{'이름': n, '상태': '대기', **단계담당[i]} for i, n in enumerate(단계이름)], '일하는중': None,
                  '안내': '자료를 확인하고 있습니다.',
                  '시험id': None, '기록id': None}
            if 자료:
                self.자료보관함.실행에보존(자료,폴더)
                진행['기관업로드']={k:자료[k] for k in ['업로드id','파일명','시트','확인']}
            _쓰기(폴더, 진행파일, 진행)
            self.현재id = 기획id
            self.작업 = threading.Thread(target=self._돌리기, args=(폴더, 진행), daemon=True)
            self.작업.start()
            return 진행

    # ---------- 실행 ----------
    def _부르기(self, 에이전트, 입력):
        결과 = self.단계함수(에이전트, 입력)
        return asyncio.run(결과) if inspect.isawaitable(결과) else 결과

    def _단계(self, 폴더, 진행, i, 상태, 안내=None):
        단계 = 진행['단계'][i]
        단계['상태'] = 상태
        단계['시각'] = _지금()
        if 상태 == '진행중':
            단계['시작'] = 단계['시각']
            진행['일하는중'] = {'에이전트': 단계['에이전트'], '하는일': 단계['하는일'], '시작': 단계['시각']}
        else:
            단계['끝'] = 단계['시각']
            진행['일하는중'] = None
        if 안내:
            진행['안내'] = 안내
        _쓰기(폴더, 진행파일, 진행)

    def _멈춤(self, 폴더, 진행, i, 이유):
        진행['단계'][i].update({'상태': '실패', '끝': _지금()})
        진행.update({'일하는중': None, '상태': '멈춤', '안내': 이유, '완료시각': _지금()})
        _쓰기(폴더, 진행파일, 진행)

    def _돌리기(self, 폴더, 진행):
        from app.공통 import 총괄
        작업=self._단계작업(폴더,진행)
        처리={name:(lambda:next(작업,None)) for name in 총괄.전체순서}
        try:
            총괄.전체_돌리기(진행,처리,알림=lambda kind,d:_쓰기(폴더,진행파일,진행))
        finally:
            작업.close()
            _쓰기(폴더,진행파일,진행)
        if 진행.get('기록id'):
            from app.공통 import 기획기록 as 기록모듈
            r=기록모듈.읽기(self.runs,진행['기록id'])
            r['총괄진행']=진행['총괄']
            기록모듈.저장(r,self.runs)

    def _단계작업(self, 폴더, 진행):
        """각 단계의 실행. 진행 순서·중단 여부는 총괄.전체_돌리기가 관리한다."""
        i = 0
        try:
            조건 = 진행['조건']
            # 1단계: 자료 확인
            self._단계(폴더, 진행, 0, '진행중', '자료를 확인하고 있습니다.')
            from app.단계2_수요근거.근거추출 import 추출, 자료확인문서, 결과문서, 요약입력
            from app.공통.에이전트실행 import JSON_꺼내기
            추출결과 = 추출(조건)
            if 진행.get('기관업로드'):
                from app.단계2_수요근거.기관업로드 import 근거합치기
                자료=json.loads((폴더/'기관데이터'/'적용자료.json').read_text(encoding='utf-8'))
                근거합치기(추출결과,자료)
                진행['기관업로드결과']=추출결과['기관업로드']
            _쓰기(폴더, '근거_추출.json', 추출결과)
            결과1 = 자료확인문서(추출결과)
            _쓰기(폴더, '1단계_결과.md', 결과1)
            _쓰기(폴더, '1단계_선택.json', {'조건': 조건, '담당자선택': '알림을남기고진행', '자동처리': 자동처리})
            self._단계(폴더, 진행, 0, '완료')
            yield

            # 2단계: 수요 근거 정리 → 3단계 전달 준비·검사
            i = 1
            self._단계(폴더, 진행, 1, '진행중', '수요 근거를 정리하고 있습니다.')
            기관 = '기관 데이터: 없음'
            if 추출결과.get('기관업로드'):
                info=추출결과['기관업로드']
                기관=f"기관 데이터: 있음 / {info['파일명']} / {info['시트']} / 적용 {info['적용행수']}행. 가상 여부와 한계는 근거표·경고 참조"
            if not 추출결과['근거']:
                return self._멈춤(폴더, 진행, 1, '조건에 맞는 근거를 확보하지 못했습니다. 근거_추출.json의 미확인사항을 확인하세요.')
            응답2 = self._부르기('.claude/agents/수요요약.md', json.dumps(요약입력(추출결과), ensure_ascii=False))
            _쓰기(폴더, '2단계_AI요약_원문.md', 응답2)
            요약값 = JSON_꺼내기(응답2)
            if not 요약값 or not isinstance(요약값.get('요약'), str) or not 요약값['요약'].strip():
                return self._멈춤(폴더, 진행, 1, '수요 요약 응답 형식을 확인하지 못했습니다. 코드로 고른 근거는 근거_추출.json에 보존했습니다.')
            결과2 = 결과문서(추출결과, 요약값['요약'])
            _쓰기(폴더, '2단계_결과.md', 결과2)
            _쓰기(폴더, '2단계_선택.json', {'담당자선택_E3': '경고를남기고진행', '확정체류기간': 조건['체류기간'], '자동처리': 자동처리})
            전달 = 전달_준비(조건, 조건['체류기간'], '경고를남기고진행', 결과2, 기관)
            전달['기획모드']='자율이용'
            전달['식사중복회피']=True
            전달['대안비교요청']=True
            if 추출결과.get('기관업로드'):전달['기관업로드']=추출결과['기관업로드']
            전달['코드근거추출'] = {'전체근거행수': len(추출결과['근거']),
                               'AI전달근거ID': [row[0] for row in 요약입력(추출결과)['근거']]}
            전달['담당자목표희망'] = {'목표': 진행['목표'], '희망': 진행['희망'],
                                '설명': '꼭 지킬 조건이 아니라 조정할 수 있는 바람. 지킬 수 없으면 이유를 남긴다'}
            문제 = 전달_검사(전달)
            전달['검사결과'] = 문제 or ['통과']
            _쓰기(폴더, '3단계_전달_준비.json', 전달)
            if 문제:
                return self._멈춤(폴더, 진행, 1, '수요 근거 결과를 코스 작성으로 넘길 수 없습니다: ' + '; '.join(문제[:3]))
            self._단계(폴더, 진행, 1, '완료')
            yield

            # 3단계: 코스 작성 (관리자 화면과 같은 실행·검사 사용)
            i = 2
            self._단계(폴더, 진행, 2, '진행중', '코스를 작성하고 있습니다. 오전·오후가 비면 한 번 더 보완한 뒤 운영·이동 조건을 검사합니다.')
            시험 = self.코스.저장(진행['기획id'], 빈_코스조건(조건['체류기간']))
            진행['시험id'] = 시험['시험id']
            self.코스.시작(시험['시험id'])
            작업 = self.코스.작업들.get(시험['시험id'])
            if 작업:
                작업.join()
            결과 = self.코스.상태(시험['시험id'])
            if 결과.get('상태') in ['실행실패', '중단됨']:
                return self._멈춤(폴더, 진행, 2, 결과.get('안내') or '코스 작성에 실패했습니다.')
            self._단계(폴더, 진행, 2, '완료')
            yield

            # 결과 검사 요약 + 공유 기획 기록(A안 1버전) 만들기
            i = 3
            self._단계(폴더, 진행, 3, '진행중', '결과를 검사하고 기획 기록에 저장하고 있습니다.')
            from app.공통.기록가져오기 import 가져오기
            from app.공통 import 기획기록 as 기록모듈
            기록 = 가져오기(self.runs, 시험['시험id'], '사람:담당자(화면)', 목표=진행['목표'], 희망=진행['희망'])
            진행['기록id'] = 기록['기록id']
            from app.단계3_코스검토.대안비교 import 보완
            if not 기록모듈.버전목록(기록,'B') and not 기록.get('대안명시불가'):
                self._단계(폴더,진행,3,'진행중','A안은 보존하고 누락된 B안을 한 번 보완 요청하고 있습니다.')
                보완(기록,self.runs,self.코스.실행함수)
                기록모듈.저장(기록,self.runs)
            남은 = (결과.get('문제') or []) + (결과.get('담당자확인대기') or []) + ((결과.get('시간표검사') or {}).get('충돌') or [])
            진행['검사'] = {'결과상태': 결과.get('상태'), '남은문제': 남은[:20]}
            self._단계(폴더, 진행, 3, '완료')
            yield

            # 총괄: 검사 결과를 나눠 고치기·보완·대안을 지휘
            i = 4
            self._총괄(폴더, 진행, 기록, '검사 결과를 나눠 고칠 것은 고치고, 필요하면 대안(B안)을 만들고 있습니다.')
            yield
        except Exception as 오류:
            from app.공통.오류기록 import 저장, 안전문장
            진행['오류상세']=저장(폴더,오류,단계=단계이름[i])
            이유 = str(오류) if isinstance(오류, (TimeoutError, ValueError)) and str(오류) else \
                f'{단계이름[i]} 중 오류가 났습니다 ({type(오류).__name__}). AI 연결·로그인을 확인하고 다시 시작하세요.'
            self._멈춤(폴더, 진행, i, 안전문장(이유))

    # ---------- 총괄 단계 (처음 만들 때와 부분 수정 때 같이 씀) ----------
    def _총괄(self, 폴더, 진행, 기록, 안내):
        from app.공통 import 총괄
        from app.공통 import 기획기록 as 기록모듈
        self._단계(폴더, 진행, 4, '진행중', 안내)
        활동 = 진행.setdefault('활동', [])

        def 알림(종류, d):
            이름, 하는일 = 총괄.담당.get(d['행동'], ('총괄 에이전트', d['행동']))
            if 종류 == '시작':
                활동.append({'에이전트': 이름, '하는일': 하는일, '대상': d.get('대상', ''), '이유': d.get('이유', ''), '시작': _지금(), '상태': '진행중'})
                진행['일하는중'] = {'에이전트': 이름, '하는일': 하는일 + (f" ({d.get('대상')}안)" if d.get('행동') in ['코스', '점검', '검증'] else ''), '시작': 활동[-1]['시작']}
            else:
                활동[-1].update({'상태': '완료', '끝': _지금()})
                if d.get('결과'):
                    결 = d['결과']
                    활동[-1]['결정'] = f"{결['행동']} · {결.get('대상', '')} — {결.get('이유', '')[:120]}" + (' (규칙으로 판단)' if 결.get('판단') == '규칙' else '')
                진행['일하는중'] = {'에이전트': '총괄 에이전트', '하는일': '다음에 할 일을 고르는 중', '시작': _지금()}
            _쓰기(폴더, 진행파일, 진행)
        실행함수 = None if self.단계함수 is _기본단계함수 else self.단계함수
        총괄.돌리기(기록, self.runs, 실행함수, 저장=True, AI판단=True, 알림=알림, 빠른진행=True, 자료수집=False)
        기록모듈.저장(기록, self.runs)
        진행['정리'] = 총괄.정리(기록)
        self._단계(폴더, 진행, 4, '완료')
        안수 = len(진행['정리']['안'])
        사람 = len(진행['정리']['사람이정할것'])
        수정 = sum(len(a['분류']['AI수정']) for a in 진행['정리']['안'])
        보완 = sum(len(a['분류']['자료보완']) for a in 진행['정리']['안'])
        없는안 = [x for x in ('A', 'B') if not any(a['안id'] == x for a in 진행['정리']['안'])]
        본문 = f"조립에 성공한 코스 초안 {안수}개 안을 저장했습니다. AI 수정 {수정}건·자료 보완 {보완}건·담당자 결정 {사람}건이 남았습니다. 확정은 담당자가 합니다."
        if 없는안:   # 실패한 안을 완료처럼 알리지 않는다: 실패를 맨 앞에 그대로 보여 준다
            이유 = (진행['정리'].get('대안상태') or {}).get('이유') or '이유가 기록되지 않았습니다.'
            본문 = f"⚠ {'·'.join(없는안)}안 조립 실패(저장되지 않음): {이유} " + 본문
        진행.update({'상태': '완료', '완료시각': _지금(), '안내': 본문})
        _쓰기(폴더, 진행파일, 진행)

    # ---------- 부분 수정 ----------
    def _식사기록(self, 값):
        from app.공통 import 기획기록 as 기록모듈
        from app.단계3_코스검토.처리기 import 최신안
        if not isinstance(값,dict):raise ValueError('식사 선택 내용을 확인하세요.')
        시험id=값.get('시험id');self.코스._시험(시험id)
        기록=기록모듈.읽기(self.runs,시험id.split('/')[-1])
        안id=값.get('안id','A');안=최신안(기록,안id)
        if type(값.get('기준버전')) is not int or 값['기준버전']!=안.get('버전',1):
            raise ValueError('보고 있는 코스가 최신 버전이 아닙니다. 다시 열어 선택해 주세요.')
        return 기록,안id,안

    def 식사비교(self, 값):
        from app.단계3_코스검토.식사선택 import 비교, 경로보완
        from app.공통.기획기록 import 적용조건
        기록,안id,안=self._식사기록(값)
        if any(r.get('칸ID')==값.get('칸ID') and r.get('시간칸')=='점심' for r in 안['코스'].get('칸목록',[])):
            raise ValueError('점심은 후보 없이 자유시간 블록으로 유지합니다.')
        조건={**적용조건(기록,안id)['조건'],**기록['조건'].get('코스작성조건',{})}
        경로보완(안['코스'],값.get('칸ID'),값.get('장소명'),조건)
        return 비교(안['코스'],값.get('칸ID'),값.get('장소명'),조건)

    def 관광객식사(self, 값):
        from app.단계3_코스검토.식사선택 import 관광객묶음
        from app.공통.기획기록 import 적용조건
        from app.서버.담당자요약 import 코스요약
        기록,안id,안=self._식사기록(값)
        조건={**적용조건(기록,안id)['조건'],**기록['조건'].get('코스작성조건',{})}
        일정=코스요약(안['코스'],조건)['일정']
        packs=관광객묶음(안['코스'],조건)
        # QR에는 저장한 후보만 제공한다. 직원용 후보 확장·수정 요청·내부 근거는 제외한다.
        keys=['순번','칸ID','일차','시간칸','시각','종료시각','머무는시간','장소명','표시명',
              '좌표','경로좌표','식사권역','권역표시','다음이동','후보경로']
        return {'형식버전':1,'코스키':기록['기록id'],'안id':안id,'버전':안.get('버전',1),
                '일정':[{k:r[k] for k in keys if k in r} for r in 일정], '식사묶음':packs,
                '공개준비':bool(packs) and all(p['공개준비'] for p in packs),
                '안내':'관광객 개인 선택용 데이터입니다. 공통 코스는 변경하지 않습니다.'}

    def 식사묶음반영(self, 값):
        return self.식사반영(값,묶음=True)

    def 식사반영(self, 값, 묶음=False):
        from app.단계3_코스검토.식사선택 import 반영, 묶음반영, 경로보완
        from app.공통 import 기획기록 as 기록모듈, 기록도구
        with self.잠금:
            if self.작업 and self.작업.is_alive():raise ValueError('다른 작업이 진행 중입니다. 완료 후 선택하세요.')
            if getattr(self.코스,'작업',None) and self.코스.작업.is_alive():raise ValueError('코스 작업 완료 후 선택하세요.')
            기록,안id,안=self._식사기록(값)
            if any(r.get('칸ID')==값.get('칸ID') and r.get('시간칸')=='점심' for r in 안['코스'].get('칸목록',[])):
                raise ValueError('점심은 후보 없이 자유시간 블록으로 유지합니다.')
            조건={**기록모듈.적용조건(기록,안id)['조건'],**기록['조건'].get('코스작성조건',{})}
            if 묶음:
                names=값.get('후보')
                if not isinstance(names,list) or not 1<=len(names)<=12 or any(not isinstance(n,str) for n in names):
                    raise ValueError('식사 후보를 12개 이하로 선택하세요.')
                for name in names:경로보완(안['코스'],값.get('칸ID'),name,조건)
                새코스=묶음반영(안['코스'],값.get('칸ID'),names,조건,값.get('미확인동의') is True)
            else:
                새코스=반영(안['코스'],값.get('칸ID'),값.get('장소명'),조건,값.get('미확인동의') is True)
            버전=안.get('버전',1)+1
            recordkey='식사후보묶음기록' if 묶음 else '식사선택기록'
            새코스[recordkey]['버전']=버전
            기록모듈.추가(기록,'코스안',{'안id':안id,'버전':버전,'코스':새코스},'사람:담당자','식사 후보 묶음 구성' if 묶음 else '식사 후보 비교 후 경로 기준 선택')
            기록도구.코스_점검(기록,안id)
            기록모듈.실행_기록(기록,'코드:식사선택','식사 후보 반영',f'{안id}안 {버전}버전','식사 시간·권역·다른 일정 보존','성공',AI호출=0)
            기록모듈.저장(기록,self.runs)
            return {'버전':버전,'안id':안id,recordkey:새코스[recordkey],
                    '안내':새코스[recordkey]['안내']}

    def 수정시작(self, 값):
        """'저녁만 다시 만들어 줘' 같은 요청. 새 버전을 만들고 다시 검사·검증한다. 이전 버전은 남는다."""
        if not isinstance(값, dict):
            raise ValueError('입력 형식을 확인하세요.')
        기획id = 값.get('기획id')
        with self.잠금:
            if self.작업 and self.작업.is_alive():
                raise ValueError('다른 작업이 진행 중입니다. 끝난 뒤 다시 요청하세요.')
            진행 = self.상태(기획id)
            if not 진행.get('기록id'):
                raise ValueError('기획 기록이 만들어진 코스만 부분 수정할 수 있습니다.')
            from app.공통 import 기획기록 as 기록모듈
            기록 = 기록모듈.읽기(self.runs, 진행['기록id'])
            안id = 값.get('안id') or 'A'
            if not 기록모듈.버전목록(기록, 안id):
                raise ValueError(f'없는 안: {안id}')
            최신 = max(기록모듈.버전목록(기록, 안id))
            if ('수정' in 값 or 값.get('기준버전') is not None) and (type(값.get('기준버전')) is not int or 값['기준버전'] != 최신):
                raise ValueError('보고 있는 코스가 최신 버전이 아닙니다. 최신 코스를 다시 열어 수정해 주세요.')
            유지, 바꿀, 요청 = 값.get('유지') or [], 값.get('바꿀') or [], 값.get('요청') or ''
            if not all(isinstance(x, list) for x in [유지, 바꿀]):
                raise ValueError('유지·바꿀 시간칸은 목록이어야 합니다.')
            수정옵션 = None
            if '수정' in 값:
                from app.단계3_코스검토.코스편집 import 수정_검사
                from app.단계3_코스검토.처리기 import 최신안
                if not isinstance(값['수정'], dict):
                    raise ValueError('수정 내용을 확인해 주세요.')
                수정옵션 = 수정_검사(최신안(기록, 안id)['코스'], {**값['수정'], '요청': 요청})
                바꿀, 유지 = 수정옵션['바꿀칸ID'], 수정옵션['유지칸ID']
            폴더 = self._폴더(기획id)
            진행.update({'상태': '진행중', '안내': f'{안id}안 부분 수정: {str(요청)[:80]}', '완료시각': None})
            진행.setdefault('활동', []).append({'에이전트': '담당자', '하는일': f"부분 수정 요청 — 유지: {', '.join(유지) or '없음'} / 바꿀: {', '.join(바꿀)} / {str(요청)[:80]}",
                                            '시작': _지금(), '끝': _지금(), '상태': '완료'})
            _쓰기(폴더, 진행파일, 진행)
            self.현재id = 기획id
            self.작업 = threading.Thread(target=self._수정, args=(폴더, 진행, 기록, 안id, 유지, 바꿀, 요청, 수정옵션), daemon=True)
            self.작업.start()
            return 진행

    def _수정(self, 폴더, 진행, 기록, 안id, 유지, 바꿀, 요청, 수정옵션=None):
        from app.단계3_코스검토 import 처리기
        from app.공통 import 기획기록 as 기록모듈
        try:
            진행['활동'].append({'에이전트': '코스 검토 에이전트', '하는일': f'{안id}안에서 고를 칸만 다시 짜는 중', '시작': _지금(), '상태': '진행중'})
            진행['일하는중'] = {'에이전트': '코스 검토 에이전트', '하는일': f'{안id}안 {", ".join(바꿀)} 다시 짜는 중', '시작': _지금()}
            _쓰기(폴더, 진행파일, 진행)
            실행함수 = None if self.단계함수 is _기본단계함수 else self.단계함수
            된 = 처리기.부분수정(기록, 안id, self.runs, 유지, 바꿀, 요청, 실행함수, 수정옵션=수정옵션)
            진행['활동'][-1].update({'상태': '완료' if 된 else '실패', '끝': _지금()})
            기록모듈.저장(기록, self.runs)
            if not 된:
                이유 = next((x['이유'] for x in reversed(기록['실행']) if x['결과'] == '실패'), '코스 에이전트가 수정본을 내지 못했습니다.')
                진행.update({'상태': '멈춤', '일하는중': None, '안내': '부분 수정 실패: ' + 이유[:200], '완료시각': _지금(), '정리': __import__('app.공통.총괄', fromlist=['총괄']).정리(기록)})
                return _쓰기(폴더, 진행파일, 진행)
            if 수정옵션 is None:
                self._총괄(폴더, 진행, 기록, '수정본을 다시 검사하고 검증하고 있습니다.')
            else:
                # 담당자가 잠근 범위를 총괄의 자동 재작성으로 풀지 않는다.
                from app.공통 import 기록도구
                기록도구.코스_점검(기록, 안id, 입력=처리기.코스입력(기록, 안id, self.runs, []))
                처리기.검증하기(기록, 안id, 실행함수)
                기록모듈.저장(기록, self.runs)
                진행.update({'상태': '완료', '일하는중': None, '완료시각': _지금(),
                         '정리': __import__('app.공통.총괄', fromlist=['총괄']).정리(기록),
                         '안내': '수정본과 검사 결과를 저장했습니다. 변경 내역과 남은 확인 사항을 검토해 주세요.'})
                _쓰기(폴더, 진행파일, 진행)
        except Exception as 오류:
            from app.공통.오류기록 import 저장, 안전문장
            진행['오류상세']=저장(폴더,오류,단계='부분 수정')
            이유 = str(오류) if isinstance(오류, (TimeoutError, ValueError)) and str(오류) else f'부분 수정 중 오류 ({type(오류).__name__})'
            진행.update({'상태': '멈춤', '일하는중': None, '안내': 안전문장(이유), '완료시각': _지금()})
            _쓰기(폴더, 진행파일, 진행)
