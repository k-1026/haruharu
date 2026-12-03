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
import re
import threading
import time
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
# 12/01 ①: 수요 요약과 코스 작성을 동시에 돌릴 때 코스 AI가 받는 요약 자리 문구와 그 사실 기록
요약대기문구 = '수요 해석 요약은 코스 작성과 함께 만드는 중입니다. 코스는 아래 근거표(코드가 고른 근거)를 기준으로 짭니다.'
요약동시진행기록 = {'코스작성때_수요요약': '없음(근거표만 사용)',
                 '이유': '기다림을 줄이려고 수요 요약 AI와 코스 작성 AI를 동시에 실행(2026-12-01 사용자 결정)',
                 '요약반영': '요약이 도착하면 2단계 결과·전달 파일·3단계 입력의 요약 칸을 채움(결재 파일 수요 요약용)'}


def _지금():
    return datetime.now().astimezone().isoformat(timespec='seconds')


def _쓰기(폴더, 이름, 값):
    from app.공통 import 저장창구
    저장창구.쓰기_글(폴더 / 이름, 값 if isinstance(값, str) else json.dumps(값, ensure_ascii=False, indent=2))
    if 이름 == 진행파일 and isinstance(값, dict) and 값.get('기획id'):
        # 저장이 끝난 진행 상황을 화면 알림 통로로도 보낸다(화면은 3초마다 묻지 않아도 바로 바뀜)
        from app.공통.화면알림 import 버스
        버스.보내기('agent.status', 값)


# ---------- 실시간 작성판: 저장된 코스 값을 '어느 칸이 이 값이 됐다'로 바꾼다 ----------
def _짧은이름(이름):
    return re.sub(r'^대구광역시\s+(중구|동구)\s+', '', str(이름 or '').strip()) or '장소 미정'


def 코스칸값(코스, 안id):
    """코스 한 안의 칸목록 → [(대상, 보여 줄 값, 칸 정보)]. 점심은 식당 후보를 고르는 칸이라 '식당 후보 · 권역'으로 보여 준다(후보는 코드가 따로 뽑음)."""
    식사 = {m.get('칸ID'): m for m in (코스 or {}).get('식사목록') or [] if isinstance(m, dict)}
    결과 = []
    for 순서, 칸 in enumerate((코스 or {}).get('칸목록') or []):
        if not isinstance(칸, dict) or not 칸.get('칸ID'):
            continue
        이름, 시간칸 = _짧은이름(칸.get('장소명')), 칸.get('시간칸') or ''
        if 시간칸 == '점심':
            권역 = (식사.get(칸['칸ID']) or {}).get('권역') or f'{이름} 주변'
            값 = f'식당 후보 · {_짧은이름(권역)}'
        elif 시간칸 == '저녁':
            값 = f'선택형 후보 · {이름}'
        else:
            값 = 이름
        결과.append((f"{안id}.{칸['칸ID']}", 값, {'일차': 칸.get('일차'), '시간칸': 시간칸, '순서': 순서}))
    return 결과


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
        # Windows는 진행 파일을 바꿔 넣는 순간 읽기도 잠깐 막는다. 화면 확인이 한 번 실패하면 진행 표시가 멈추므로 잠깐 기다렸다 다시 읽는다.
        for 초 in [0.05, 0.1, 0.2, 0.4, 0.8, None]:
            try:
                값 = json.loads((폴더 / 진행파일).read_text(encoding='utf-8'))
                break
            except PermissionError:
                if 초 is None:
                    raise
                time.sleep(초)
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
        from app.단계3_코스검토.장소정보 import 한번계산
        with 한번계산():
            return self._기록보기(시험id, 안id, 버전)

    def _기록보기(self, 시험id, 안id=None, 버전=None):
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
        # 12/01 화면: A·B 카드의 차이 3줄과 '이 안으로 확정' 상태. 각 안의 최신 버전 기준.
        from app.서버.담당자요약 import 안비교요약
        안비교 = {}
        for a in 정리['안']:
            aid = a['안id'];av = max(기록모듈.버전목록(기록, aid))
            ac = next(x for x in 기록['코스안'] if x.get('안id') == aid and x.get('버전', 1) == av)['코스']
            ai = 코스요약(ac, {**기록모듈.적용조건(기록, aid)['조건'], **기록['조건'].get('코스작성조건', {})})['일정']
            안비교[aid] = {'버전': av, **안비교요약(ai, 최신분류(기록, aid, av))}
        확정값 = 기록.get('홍보코스확정') or {}
        코스확정 = None
        if 확정값.get('안id'):
            최신 = max(기록모듈.버전목록(기록, 확정값['안id']) or [0])
            선택 = 기록.get('선택') or {}
            코스확정 = {k: 확정값.get(k) for k in ['안id', '버전', '코스이름', '확인시각']}
            # 확정 뒤 그 안을 고쳤으면(새 버전) 확정이 풀린 것으로 본다(홍보 쪽 _확정정보와 같은 기준)
            코스확정['유효'] = 확정값.get('버전') == 최신 and 선택.get('안id') == 확정값['안id'] and 선택.get('버전') == 확정값.get('버전')
        return {'있음': True, '기록id': 기록['기록id'], '원래요청': 기록['원래요청'], '정리': 정리, '안id': 안id, '버전': 버전,
                '안비교': 안비교, '코스확정': 코스확정,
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
            from app.공통.화면알림 import 버스
            버스.보내기('ui.navigate', {'화면': '작업실', '기획id': 기획id})   # 열려 있는 화면을 AI 작업판으로 옮긴다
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
            if 단계.get('시작') is None:
                from app.공통.화면알림 import 버스
                버스.보내기('agent.item', {'기획id': 진행['기획id'], '에이전트': 단계['에이전트'], '하는일': 단계['하는일'], 'AI': 단계.get('AI', True)})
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

    def _화면(self, 폴더, 진행, 바뀜, 단계, AI, 최대=6.0):
        """실시간 작성판 칸 값을 먼저 기획_진행.json에 저장하고, 그다음 ui.patch 이벤트를 보낸다.
        바뀜: [(대상, 값, 칸정보|None)]. 값·칸정보가 그대로인 칸은 보내지 않는다."""
        from app.공통.화면알림 import 버스, 맞춰기다리기
        화면 = 진행.setdefault('화면', {})
        새 = []
        for 대상, 값, 칸 in 바뀜:
            이전 = 화면.get(대상) or {}
            if 이전.get('값') == 값 and 이전.get('칸') == 칸:
                continue
            바뀐값 = 이전.get('값') != 값
            화면[대상] = {'값': 값, '단계': 단계 if 바뀐값 else 이전.get('단계', 단계), 'AI': AI if 바뀐값 else 이전.get('AI', AI),
                        '칸': 칸, '시각': _지금() if 바뀐값 else 이전.get('시각', _지금())}
            새.append((대상, 바뀐값))
        if not 새:
            return
        _쓰기(폴더, 진행파일, 진행)   # 1) 저장 먼저
        for 대상, _ in 새:            # 2) 그다음 화면에 알림
            v = 화면[대상]
            버스.보내기('ui.patch', {'기획id': 진행['기획id'], '대상': 대상, '단계': v['단계'], '값': v['값'], 'AI': v['AI'], '칸': v['칸']})
        맞춰기다리기([화면[k]['값'] for k, 바뀐값 in 새 if 바뀐값], 최대)   # 3) 화면이 다 채울 만큼 잠깐 기다림

    def _코스화면(self, 폴더, 진행, 기록, 단계, AI, 최대=6.0):
        """기획 기록의 A·B 최신안 칸을 작성판에 채운다. 빠진 칸은 빈 값으로 알린다."""
        try:
            from app.단계3_코스검토.처리기 import 최신안
            바뀜 = []
            for 안id in ('A', 'B'):
                try:
                    안 = 최신안(기록, 안id)
                except ValueError:
                    continue
                칸들 = 코스칸값(안.get('코스'), 안id)
                있는 = {k for k, _, _ in 칸들}
                바뀜 += 칸들
                바뀜 += [(k, '', v.get('칸')) for k, v in (진행.get('화면') or {}).items()
                       if k.startswith(안id + '.') and k not in 있는 and v.get('값')]
            self._화면(폴더, 진행, 바뀜, 단계, AI, 최대)
        except Exception:
            pass   # 작성판은 보여 주기용이다. 실패해도 코스 만들기는 멈추지 않는다
        self._걷는시간채우기(기록)

    def _걷는시간채우기(self, 기록):
        """저장된 A·B 최신안에 필요한데 아직 모르는 걷는 구간만 뒤쪽에서 TMAP에 묻는다(12/02). 화면을 기다리게 하지 않는다."""
        try:
            from app.단계3_코스검토.처리기 import 최신안
            from app.단계3_코스검토.보행시간수집 import 코스수집_뒤에서
            코스들 = []
            for 안id in ('A', 'B'):
                try:
                    코스들.append(최신안(기록, 안id).get('코스'))
                except ValueError:
                    continue
            if 코스들:
                코스수집_뒤에서(코스들)
        except Exception:
            pass

    def _요약반영(self, 폴더, 진행, 시험id, 추출결과, 기관, 요약결과):
        """동시에 돌린 수요 요약을 받아 파일에 채운다. 성공이면 '', 실패면 멈춤 이유 문장."""
        from app.단계2_수요근거.근거추출 import 결과문서
        from app.공통.에이전트실행 import JSON_꺼내기
        if '오류' in 요약결과:
            from app.공통.오류기록 import 저장, 안전문장
            오류 = 요약결과['오류']
            진행['오류상세'] = 저장(폴더, 오류, 단계=단계이름[1])
            return 안전문장(str(오류) if isinstance(오류, (TimeoutError, ValueError)) and str(오류) else
                         f'{단계이름[1]} 중 오류가 났습니다 ({type(오류).__name__}). AI 연결·로그인을 확인하고 다시 시작하세요.')
        응답2 = 요약결과.get('응답')
        _쓰기(폴더, '2단계_AI요약_원문.md', 응답2 if isinstance(응답2, str) else '')
        요약값 = JSON_꺼내기(응답2) if isinstance(응답2, str) else None
        if not 요약값 or not isinstance(요약값.get('요약'), str) or not 요약값['요약'].strip():
            return '수요 요약 응답 형식을 확인하지 못했습니다. 코드로 고른 근거는 근거_추출.json에 보존했습니다.'
        결과2 = 결과문서(추출결과, 요약값['요약'])
        _쓰기(폴더, '2단계_결과.md', 결과2)
        # 12/03 화면은 '해석' 한 줄을 요약으로, '전체 보기'에 항목별 전체 글을 보여 준다 → 줄(항목) 구분을 살려 전체를 보낸다(예전엔 150자로 잘라 전체 보기가 안 됐음)
        요약줄 = '\n'.join(' '.join(줄.split()) for 줄 in 요약값['요약'].splitlines() if 줄.strip())
        self._화면(폴더, 진행, [('자료.요약', 요약줄, None)], '수요 요약', True, 최대=5.0)
        새 = 전달_준비(진행['조건'], 진행['조건']['체류기간'], '경고를남기고진행', 결과2, 기관)
        for 경로 in [폴더 / '3단계_전달_준비.json', self.runs / 시험id / '3단계_입력.json']:
            try:
                값 = json.loads(경로.read_text(encoding='utf-8'))
            except (OSError, ValueError):
                continue
            값.update({'요약': 새['요약'], '2단계결과_원문': 결과2})
            _쓰기(경로.parent, 경로.name, 값)
        진행['단계'][1].update({'상태': '완료', '끝': 요약결과.get('끝') or _지금()})
        진행['단계'][1].pop('안내', None)
        _쓰기(폴더, 진행파일, 진행)
        return ''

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
            항목 = list(dict.fromkeys(str(r.get('항목') or '') for r in 추출결과.get('근거') or [] if r.get('항목')))
            경고수 = len(추출결과.get('경고') or [])
            self._화면(폴더, 진행, [('자료.근거', f"근거 {len(추출결과.get('근거') or [])}건" + (f" · {'·'.join(항목[:5])}" if 항목 else '')
                                   + (f' · 경고 {경고수}건' if 경고수 else ''), None)], '자료 확인', False, 최대=3.0)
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
            # 12/01 ①: 수요 요약 AI는 코스 작성과 동시에 돌린다(기다림 약 20초 단축).
            # 코스 AI는 코드가 고른 근거표로 짜고, 요약이 도착하면 2단계 결과·전달 파일을 채운다.
            요약결과 = {}
            def 요약하기():
                try:
                    요약결과['응답'] = self._부르기('.claude/agents/수요요약.md', json.dumps(요약입력(추출결과), ensure_ascii=False))
                except Exception as 오류:
                    요약결과['오류'] = 오류
                요약결과['끝'] = _지금()
            요약작업 = threading.Thread(target=요약하기, daemon=True)
            요약작업.start()
            결과2 = 결과문서(추출결과, 요약대기문구)
            _쓰기(폴더, '2단계_선택.json', {'담당자선택_E3': '경고를남기고진행', '확정체류기간': 조건['체류기간'], '자동처리': 자동처리})
            전달 = 전달_준비(조건, 조건['체류기간'], '경고를남기고진행', 결과2, 기관)
            전달['수요요약동시진행'] = 요약동시진행기록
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
                요약작업.join()
                return self._멈춤(폴더, 진행, 1, '수요 근거 결과를 코스 작성으로 넘길 수 없습니다: ' + '; '.join(문제[:3]))
            진행['단계'][1].update({'안내': '수요 요약은 코스 작성과 함께 진행 중'})
            yield

            # 3단계: 코스 작성 (관리자 화면과 같은 실행·검사 사용)
            i = 2
            self._단계(폴더, 진행, 2, '진행중', '코스를 작성하고 있습니다. 첫 코스가 나오면 먼저 보여 드리고, 오전·오후와 저녁 동선을 다듬은 뒤 운영·이동 조건을 검사합니다.')
            시험 = self.코스.저장(진행['기획id'], 빈_코스조건(조건['체류기간']))
            진행['시험id'] = 시험['시험id']
            self.코스.시작(시험['시험id'])
            from app.공통.기록가져오기 import 가져오기
            from app.공통 import 기획기록 as 기록모듈
            작업 = self.코스.작업들.get(시험['시험id'])
            요약처리 = None   # None: 아직 · '' : 반영함 · 문장: 실패 이유
            후보알림 = False
            while True:
                if 요약처리 is None and not 요약작업.is_alive():
                    요약처리 = self._요약반영(폴더, 진행, 시험['시험id'], 추출결과, 기관, 요약결과)
                후보파일 = self.runs / 시험['시험id'] / '3단계_후보표.json'
                if not 후보알림 and 후보파일.exists():
                    try:
                        장소 = [v.get('장소명') for v in (json.loads(후보파일.read_text(encoding='utf-8')).get('장소') or {}).values() if isinstance(v, dict)]
                        후보알림 = True
                        self._화면(폴더, 진행, [('자료.후보', f'{len(장소)}곳 · ' + ', '.join(_짧은이름(x) for x in 장소[:8]) + (' …' if len(장소) > 8 else ''), None)],
                                 '후보 고르기', False, 최대=4.0)
                    except (OSError, ValueError, AttributeError):
                        pass   # 아직 쓰는 중이면 다음 바퀴에 다시 읽는다
                if not (작업 and 작업.is_alive()):
                    break
                # 12/01 ②: 첫 코스(다듬기 전)가 나오면 바로 기획 기록으로 만들어 화면에 먼저 보여 준다
                if not 진행.get('초안보기') and (self.runs / 시험['시험id'] / '3단계_결과_초안.md').exists():   # 파일을 열지 않고 확인(Windows 잠금 피함)
                    기록 = 가져오기(self.runs, 시험['시험id'], '사람:담당자(화면)', 목표=진행['목표'], 희망=진행['희망'],
                                결과파일='3단계_결과_초안.md')
                    if 진행.get('일하는중'):
                        진행['일하는중'] = {**진행['일하는중'], '하는일': '첫 코스의 오전·오후와 저녁 동선을 다듬는 중'}
                    진행.update({'기록id': 기록['기록id'], '초안보기': True,
                               '안내': '첫 코스가 나왔어요. AI가 오전·오후와 저녁 동선을 다듬고 검사하는 동안 먼저 살펴보세요.'})
                    _쓰기(폴더, 진행파일, 진행)
                    self._코스화면(폴더, 진행, 기록, '첫 코스', True, 최대=8.0)   # 저장된 첫 코스를 작성판에 한 칸씩
                    from app.공통.화면알림 import 버스
                    버스.보내기('ui.navigate', {'화면': '코스', '기획id': 진행['기획id'], '시험id': 시험['시험id']})
                작업.join(timeout=0.5)
            if 요약처리 is None:
                요약작업.join()
                요약처리 = self._요약반영(폴더, 진행, 시험['시험id'], 추출결과, 기관, 요약결과)
            결과 = self.코스.상태(시험['시험id'])
            if 요약처리:
                if 결과.get('상태') not in ['실행실패', '중단됨']:
                    self._단계(폴더, 진행, 2, '완료')
                return self._멈춤(폴더, 진행, 1, 요약처리)
            if 결과.get('상태') in ['실행실패', '중단됨']:
                return self._멈춤(폴더, 진행, 2, 결과.get('안내') or '코스 작성에 실패했습니다.')
            self._단계(폴더, 진행, 2, '완료')
            yield

            # 결과 검사 요약 + 공유 기획 기록(A안 1버전) 만들기 — 먼저 보여 준 초안 기록은 다듬은 코스로 바꿔 쓴다
            i = 3
            self._단계(폴더, 진행, 3, '진행중', '결과를 검사하고 기획 기록에 저장하고 있습니다.')
            기록 = 가져오기(self.runs, 시험['시험id'], '사람:담당자(화면)', 목표=진행['목표'], 희망=진행['희망'],
                         덮어쓰기=bool(진행.get('기록id')))
            진행['기록id'] = 기록['기록id']
            self._코스화면(폴더, 진행, 기록, '다듬기', False, 최대=4.0)
            # 12/01 먼저 보여 주기: 첫 코스가 저장되면 화면이 바로 열 수 있게 알린다.
            # 검증·총괄은 뒤에서 계속하며, 그동안 수정·식사 반영·확정은 기존 '작업 중' 검사로 막힌다.
            진행['초안보기'] = True
            _쓰기(폴더, 진행파일, 진행)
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
                from app.공통.화면알림 import 버스
                버스.보내기('agent.item', {'기획id': 진행['기획id'], '에이전트': 이름, '하는일': 하는일 + (f" ({d.get('대상')}안)" if d.get('대상') else ''), 'AI': True})
                진행['일하는중'] = {'에이전트': 이름, '하는일': 하는일 + (f" ({d.get('대상')}안)" if d.get('행동') in ['코스', '점검', '검증'] else ''), '시작': 활동[-1]['시작']}
            else:
                활동[-1].update({'상태': '완료', '끝': _지금()})
                if d.get('결과'):
                    결 = d['결과']
                    활동[-1]['결정'] = f"{결['행동']} · {결.get('대상', '')} — {결.get('이유', '')[:120]}" + (' (규칙으로 판단)' if 결.get('판단') == '규칙' else '')
                진행['일하는중'] = {'에이전트': '총괄 에이전트', '하는일': '다음에 할 일을 고르는 중', '시작': _지금()}
            _쓰기(폴더, 진행파일, 진행)
        실행함수 = None if self.단계함수 is _기본단계함수 else self.단계함수
        # 12/01 ④: 다음 할 일은 규칙 총괄(다음_할일)이 정한다. AI 총괄 판단(한 번 약 6~9초)을 부르지 않는다.
        # 규칙: 모든 안 점검·검증 → AI가 고칠 것이 있고 버전이 남았으면 그 안을 고쳐 쓰기 → 아니면 담당자에게.
        총괄.돌리기(기록, self.runs, 실행함수, 저장=True, AI판단=False, 알림=알림, 빠른진행=True, 자료수집=False,
                     대안고쳐쓰기=False)
        기록모듈.저장(기록, self.runs)
        self._코스화면(폴더, 진행, 기록, '보완과 대안', True, 최대=4.0)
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
            raise ValueError("점심 후보는 지도 점심 칸의 '다시 뽑기'로 바꿔 주세요.")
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
        from app.단계3_코스검토.식사선택 import 반영, 묶음반영, 경로보완, 다시뽑기
        from app.공통 import 기획기록 as 기록모듈, 기록도구
        with self.잠금:
            if self.작업 and self.작업.is_alive():raise ValueError('다른 작업이 진행 중입니다. 완료 후 선택하세요.')
            if getattr(self.코스,'작업',None) and self.코스.작업.is_alive():raise ValueError('코스 작업 완료 후 선택하세요.')
            기록,안id,안=self._식사기록(값)
            # 12/01: 점심도 후보 묶음(관광객이 고름)·다시 뽑기는 된다. 식당 한 곳 지정(반영)만 막는다.
            if not 묶음 and any(r.get('칸ID')==값.get('칸ID') and r.get('시간칸')=='점심' for r in 안['코스'].get('칸목록',[])):
                raise ValueError('점심은 식당 하나를 지정하지 않습니다. 후보를 다시 뽑거나 후보 묶음으로 저장하세요.')
            조건={**기록모듈.적용조건(기록,안id)['조건'],**기록['조건'].get('코스작성조건',{})}
            if 묶음 and 값.get('다시뽑기') is True:
                새코스=다시뽑기(안['코스'],값.get('칸ID'))
            elif 묶음:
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

    def 버전되돌리기(self, 값):
        """12/03 사용자 요청: 예전 초안을 새 최신 버전으로 다시 저장한다. 예전 기록은 하나도 지우지 않는다.
        AI를 부르지 않고 코드 점검(요일·시간표·형식)만 다시 한다. 확정은 새 버전이 생기므로 자연히 풀린다."""
        import copy
        from app.공통 import 기획기록 as 기록모듈, 기록도구
        if not isinstance(값, dict):
            raise ValueError('되돌리기 내용을 확인하세요.')
        with self.잠금:
            if self.작업 and self.작업.is_alive():raise ValueError('다른 작업이 진행 중입니다. 끝난 뒤 다시 눌러 주세요.')
            if getattr(self.코스,'작업',None) and self.코스.작업.is_alive():raise ValueError('코스 작업이 끝난 뒤 다시 눌러 주세요.')
            시험id=값.get('시험id');self.코스._시험(시험id)
            기록=기록모듈.읽기(self.runs,시험id.split('/')[-1])
            안id=값.get('안id','A');목록=기록모듈.버전목록(기록,안id)
            if not 목록:raise ValueError(f'없는 안: {안id}')
            최신=max(목록);대상=값.get('되돌릴버전')
            if type(값.get('기준버전')) is not int or 값['기준버전']!=최신:
                raise ValueError('그사이 코스가 바뀌었어요. 화면을 다시 열고 눌러 주세요.')
            if type(대상) is not int or 대상 not in 목록 or 대상==최신:
                raise ValueError('되돌릴 수 있는 예전 초안이 아닙니다.')
            예전=next(x for x in 기록['코스안'] if x.get('안id')==안id and x.get('버전',1)==대상)
            새코스=copy.deepcopy(예전['코스']);버전=최신+1
            새코스['부분수정기록']={'요청':f'{대상}번째 초안으로 되돌리기','이전버전':최신,'되돌린버전':대상,
                                '변경목록':[f'{대상}번째 초안의 코스를 {버전}번째 초안으로 다시 저장했어요.',
                                         f'{최신}번째 초안까지의 기록은 수정 이력에 그대로 남아 있어요.'],
                                '안내':'되돌린 코스의 운영·이동 점검을 다시 했어요. 남은 확인 사항을 검토해 주세요.'}
            기록모듈.추가(기록,'코스안',{'안id':안id,'버전':버전,'코스':새코스},'사람:담당자',f'{대상}번째 초안으로 되돌리기')
            기록도구.코스_점검(기록,안id)
            기록모듈.실행_기록(기록,'코드:되돌리기','예전 초안 되돌리기',f'{안id}안 {버전}버전',f'{대상}번째 초안 복사 · 예전 버전 보존','성공',AI호출=0)
            기록모듈.저장(기록,self.runs)
            return {'안id':안id,'버전':버전,'되돌린버전':대상,'안내':f'{대상}번째 초안을 {버전}번째 초안(최신)으로 저장했어요.'}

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
            진행.update({'상태': '진행중', '안내': f'{안id}안 부분 수정: {str(요청)[:80]}', '완료시각': None, '초안보기': False})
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
            이번시작 = len(기록['실행'])
            된 = 처리기.부분수정(기록, 안id, self.runs, 유지, 바꿀, 요청, 실행함수, 수정옵션=수정옵션)
            진행['활동'][-1].update({'상태': '완료' if 된 else '실패', '끝': _지금()})
            기록모듈.저장(기록, self.runs)
            if 된:
                self._걷는시간채우기(기록)
            if not 된:
                # 이번 요청에서 생긴 실패·보류 이유만 보여 준다(예전 요청의 실패 문구를 다시 띄우지 않음)
                이유 = next((x['이유'] for x in reversed(기록['실행'][이번시작:]) if x['결과'] in ('실패', '보류')), '코스 에이전트가 수정본을 내지 못했습니다.')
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
