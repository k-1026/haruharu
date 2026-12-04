"""로컬 실행 기록 조회·코스 조건 입력·3단계 시험 서버."""
import argparse
import json
import os
import re
import secrets
import socket
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from app.공통.실행경로 import 실행이름_형식
from app.서버 import 입구잠금

기준 = Path(__file__).resolve().parents[1]


class 로컬HTTP서버(ThreadingHTTPServer):
    """Windows에서 이전 서버와 같은 포트를 공유해 다른 코드가 응답하는 일을 막는다."""
    allow_reuse_address=False

    def server_bind(self):
        if hasattr(socket,'SO_EXCLUSIVEADDRUSE'):
            self.socket.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
        super().server_bind()

파일이름 = re.compile(r'(?:[1-5]단계_(?:결과(?:_\d+)?\.md|선택(?:_\d+)?\.json|전달_(?:준비|검사)\.json|입력\.json|담당자선택\.json)|3단계_(?:구조화|운영확인)\.json|코스작성조건_선택\.json|통합시험_상태\.json|기획_진행\.json|근거_추출\.json|AI_오류\.json|2단계_AI요약_원문\.md|홍보_진행\.json|4단계_검사\.json|4단계_결과_\d+회(?:_\d+일차)?\.md)\Z')


class 결과저장소:
    def __init__(self, 루트):
        self.루트 = Path(루트).resolve()

    def _경로(self, 키):
        if not isinstance(키, str) or '\\' in 키 or '\x00' in 키:
            raise ValueError('허용하지 않는 경로')
        조각 = 키.split('/')
        if not 키 or any(p in ['', '.', '..'] or ':' in p for p in 조각):
            raise ValueError('허용하지 않는 경로')
        경로 = self.루트.joinpath(*조각).resolve()
        if not 경로.is_relative_to(self.루트):
            raise ValueError('runs 밖의 경로')
        return 경로

    def _JSON(self, 폴더, 이름):
        경로 = 폴더 / 이름
        if not 경로.is_file():
            return {}, False
        try:
            내용 = self.파일(경로.relative_to(self.루트).as_posix())['본문']
            값 = json.loads(내용)
            return (값, False) if isinstance(값, dict) else ({}, True)
        except (ValueError, OSError, UnicodeError):
            return {}, True

    def _파일들(self, 폴더):
        결과 = []
        for 경로 in sorted(폴더.iterdir()):
            if 경로.is_file() and 파일이름.fullmatch(경로.name):
                try:
                    self._경로(경로.relative_to(self.루트).as_posix())
                    match = re.match(r'([1-5])단계_', 경로.name)
                    결과.append({'이름': 경로.name, '경로': 경로.relative_to(self.루트).as_posix(),
                               '단계': int(match[1]) if match else 0, '크기': 경로.stat().st_size})
                except (ValueError, OSError):
                    continue
        return 결과

    def _요약(self, 폴더):
        전달, 오류 = self._JSON(폴더, '3단계_전달_준비.json')
        선택, _ = self._JSON(폴더, '1단계_선택.json')
        검사 = 전달.get('검사결과')
        상태 = '읽기 오류' if 오류 else ('통과' if 검사 == ['통과'] else '실패' if 검사 else '기록 없음')
        return {'id': 폴더.relative_to(self.루트).as_posix(), '실행': 폴더.parent.name if '회차' in 폴더.name else 폴더.name,
                '회차': 폴더.name if '회차' in 폴더.name else '기본', '조건': 선택.get('조건') or 전달.get('조건') or {},
                '검사상태': 상태, '근거수': len(전달.get('근거목록') or []), '경고수': len(전달.get('경고목록') or []),
                '파일수': len(self._파일들(폴더)), '운영진단': self._운영진단(폴더), '홍보': self._홍보진단들(폴더)}

    def _홍보폴더들(self, 폴더):
        return sorted((p for p in 폴더.iterdir() if p.is_dir() and not p.is_symlink()
                       and re.fullmatch(r'홍보_\d{8}_\d{6}', p.name)), key=lambda p: p.name, reverse=True)

    def _홍보진단들(self, 폴더):
        """12/04: 운영 로그에 홍보물 실행도 보인다(성공·실패·실패 이유·걸린 시간). 저장 기록만 읽는다."""
        try:
            return [self._홍보진단(p) for p in self._홍보폴더들(폴더)]
        except OSError:
            return []

    @staticmethod
    def _초(시작, 끝):
        from datetime import datetime
        try:
            초 = (datetime.fromisoformat(끝) - datetime.fromisoformat(시작)).total_seconds()
        except (TypeError, ValueError):
            return None
        return round(초) if 초 >= 0 else None

    def _홍보진단(self, 폴더):
        from app.서버.운영진단 import 오류안내
        진행, 깨짐 = self._JSON(폴더, '홍보_진행.json')
        단계값 = 진행.get('단계', [])
        단계 = [x for x in 단계값 if isinstance(x, dict)] if isinstance(단계값, list) else []
        원상태 = 진행.get('상태') or ('기록 확인 필요' if 깨짐 else '기록 없음')
        상태 = {'홍보완료': '완료', '산출물완료': '완료', '중단됨': '실패'}.get(원상태, 원상태)
        if 깨짐:
            상태 = '기록 확인 필요'
        상세, 로그 = {}, ''
        if 상태 == '실패':
            기록, _ = self._JSON(폴더, 'AI_오류.json')
            오류값 = 기록.get('오류', [])
            오류들 = [x for x in 오류값 if isinstance(x, dict)] if isinstance(오류값, list) else []
            if 오류들:
                상세 = 오류들[-1]
                로그 = (폴더 / 'AI_오류.json').relative_to(self.루트).as_posix()
            elif (폴더 / '4단계_검사.json').is_file():
                로그 = (폴더 / '4단계_검사.json').relative_to(self.루트).as_posix()
            elif (폴더 / '홍보_진행.json').is_file():
                로그 = (폴더 / '홍보_진행.json').relative_to(self.루트).as_posix()
        실패 = next((x for x in 단계 if x.get('상태') == '실패'), {})
        원인, 조치 = 오류안내(상세) if 상세 else ('', '')
        if 상태 == '실패' and (not 상세 or 원인.startswith('상세 오류 기록')):
            원인 = 진행.get('안내') or 원인 or '상세 오류가 저장되지 않았습니다.'
            조치 = 조치 or '홍보물을 다시 만들어 보세요. 계속 멈추면 아래 원문을 확인하세요.'
        if 원상태 == '중단됨' and not 상세:
            원인 = '서버가 다시 켜져 홍보물 작성이 끊겼습니다.'
            조치 = '홍보물을 다시 만들어 주세요.'
        끝 = 진행.get('완료시각') or ''
        return {'id': 폴더.relative_to(self.루트).as_posix(), '상태': 상태, '원상태': 원상태,
                '안id': 진행.get('안id') or '', '버전': 진행.get('버전'), '코스이름': 진행.get('코스이름') or '',
                '시작시각': 진행.get('시작시각') or '', '완료시각': 끝,
                '걸린초': self._초(진행.get('시작시각'), 끝) if 끝 else None,
                '실패단계': 실패.get('이름') or ('미기록' if 상태 == '실패' else ''),
                '원인': 원인, '조치': 조치, '단계': 단계, '로그경로': 로그,
                '오류종류': 상세.get('종류') or '미수집', '제공자': 상세.get('제공자') or '미수집',
                '모델': 상세.get('모델') or '미수집', '경과초': 상세.get('경과초')}

    def _운영진단(self, 폴더):
        from app.서버.운영진단 import 오류안내
        진행, 깨짐 = self._JSON(폴더, '기획_진행.json')
        시험폴더 = None
        시험키 = 진행.get('시험id')
        if 시험키:
            try:
                후보 = self._경로(시험키)
                if 후보.parent == 폴더 and re.fullmatch(r'통합시험_\d{6}_\d+', 후보.name) and 후보.is_dir():
                    시험폴더 = 후보
            except (ValueError, TypeError):
                pass
        elif not 진행:
            후보들 = [p for p in 폴더.iterdir() if p.is_dir() and not p.is_symlink()
                   and re.fullmatch(r'통합시험_\d{6}_\d+', p.name)]
            시험폴더 = max(후보들, key=lambda p:p.name, default=None)
        시험, 시험깨짐 = self._JSON(시험폴더, '통합시험_상태.json') if 시험폴더 else ({}, False)
        단계값 = 진행.get('단계', [])
        if not isinstance(단계값, list):
            단계값, 깨짐 = [], True
        단계 = [x for x in 단계값 if isinstance(x, dict)]
        실패 = next((x for x in 단계 if x.get('상태') == '실패'), {})
        원상태 = 진행.get('상태') or 시험.get('상태') or '기록 없음'
        상태 = '실패' if 원상태 in ('멈춤', '실행실패', '중단됨') or 실패 else 원상태
        if 깨짐 or 시험깨짐:
            상태 = '기록 확인 필요'
        상세 = {}
        로그 = ''
        if 상태 == '실패':
            # 현재 진행이 가리키는 시험만 조회한다. 과거 실패를 새 실행에 섞지 않는다.
            for 위치, 값, 이름 in [(폴더, 진행, '기획_진행.json'),
                                 (시험폴더, 시험, '통합시험_상태.json')]:
                if 위치 is None:
                    continue
                if isinstance(값.get('오류상세'), dict):
                    상세 = 값['오류상세']
                    로그 = (위치/이름).relative_to(self.루트).as_posix()
                기록, _ = self._JSON(위치, 'AI_오류.json')
                오류값 = 기록.get('오류', [])
                오류들 = [x for x in 오류값 if isinstance(x, dict)] if isinstance(오류값, list) else []
                if 오류들:
                    상세 = 오류들[-1]
                    로그 = (위치/'AI_오류.json').relative_to(self.루트).as_posix()
        번호 = {'자료 확인':1, '수요 근거 정리':2, '코스 작성':3, '결과 검사':4, '보완과 대안':5}
        실패이름 = 실패.get('이름') or ('코스 작성' if 시험.get('상태') in ('실행실패','중단됨') else '')
        원인, 조치 = 오류안내(상세) if 상세 else ('', '')
        if 상태 == '실패' and not 상세:
            원인 = 진행.get('안내') or 시험.get('안내') or '상세 오류가 저장되지 않았습니다.'
            조치 = '단계 결과와 검사 기록을 확인하세요. 이전에 수집하지 않은 오류는 복구할 수 없습니다.'
        return {'상태':상태, '실패단계':f'{번호[실패이름]}단계 · {실패이름}' if 실패이름 in 번호 else 실패이름 or '미기록',
                '원인':원인, '조치':조치, '단계':단계, '로그경로':로그,
                '오류종류':상세.get('종류') or '미수집', '제공자':상세.get('제공자') or '미수집',
                '모델':상세.get('모델') or '미수집', '경과초':상세.get('경과초'),
                '시각':상세.get('시각') or 진행.get('완료시각') or 진행.get('시작시각') or 시험.get('기록시각') or ''}

    def 목록(self):
        if not self.루트.is_dir():
            return []
        목록 = []
        for 실행 in sorted(self.루트.iterdir(), reverse=True):
            if not 실행.is_dir() or 실행.is_symlink() or not re.fullmatch(실행이름_형식, 실행.name):
                continue
            회차들 = [p for p in sorted(실행.iterdir()) if p.is_dir() and not p.is_symlink() and re.fullmatch(r'\d+회차', p.name)]
            for 폴더 in 회차들 or [실행]:
                목록.append(self._요약(폴더))
        return 목록

    def 상세(self, 키):
        폴더 = self._경로(키)
        if not 폴더.is_dir() or len(키.split('/')) > 2:
            raise FileNotFoundError('실행 기록 없음')
        결과 = self._요약(폴더)
        결과['파일'] = self._파일들(폴더)
        결과['통합시험'] = []
        for 하위 in sorted(폴더.iterdir()):
            if 하위.is_dir() and not 하위.is_symlink() and re.fullmatch(r'통합시험_\d{6}_\d+', 하위.name):
                결과['통합시험'].append(하위.relative_to(self.루트).as_posix())
                결과['파일'] += self._파일들(하위)
        for 하위 in self._홍보폴더들(폴더):  # 12/04 홍보물 실행 기록도 원문으로 볼 수 있게
            결과['파일'] += self._파일들(하위)
        return 결과

    def 파일(self, 키):
        경로 = self._경로(키)
        if not 파일이름.fullmatch(경로.name) or not 경로.is_file():
            raise FileNotFoundError('결과 파일 없음')
        if 경로.stat().st_size > 12 * 1024 * 1024:
            raise ValueError('조회 최대 크기 초과')
        return {'이름': 경로.name, '본문': 경로.read_text(encoding='utf-8-sig'),
                '형식': 경로.suffix.lstrip('.'), '경로': 키}


def 핸들러(저장소, 실행서비스=None, 기획서비스=None, 홍보서비스=None, 장소서비스=None):
    from app.서버.관리자실행 import 코스시험
    from app.공통.기획실행 import 기획실행
    from app.단계4_홍보검토.홍보실행 import 홍보실행
    실행서비스 = 실행서비스 or 코스시험(저장소)
    기획서비스 = 기획서비스 or 기획실행(실행서비스)
    홍보서비스 = 홍보서비스 or 홍보실행(기획서비스)
    if 장소서비스 is None:
        from app.단계3_코스검토.장소위치 import 장소서비스 as _장소서비스
        장소서비스 = _장소서비스()
    토큰 = secrets.token_urlsafe(32)

    class Handler(BaseHTTPRequestHandler):
        def 호스트확인(self):
            return str(self.headers.get('Host') or '').lower() in 입구잠금.허용호스트(self.server.server_port)

        def https(self):
            return self.headers.get('X-Forwarded-Proto', '').split(',')[0].strip() == 'https'

        def 이동(self, 주소, 쿠키=None):
            # 12/03 배포: 로그인 화면으로 보내거나 로그인 뒤 원래 화면으로 돌려보낸다.
            self.send_response(303)
            self.send_header('Location', 주소)
            if 쿠키:
                self.send_header('Set-Cookie', 쿠키)
            self.send_header('Cache-Control', 'no-store')
            self.send_header('Content-Length', '0')
            self.end_headers()

        def 입구(self, 경로):
            """잠금이 켜져 있으면 직원 화면은 로그인한 사람만. 처리했으면 True."""
            if 경로.path == '/healthz':
                self.응답(200, {'ok': True}); return True
            if 경로.path == '/logout':
                self.이동('/login', 입구잠금.쿠키머리(self.https(), 지우기=True)); return True
            if 경로.path == '/login':
                if not 입구잠금.잠금켜짐():
                    self.이동('/plan/'); return True
                self.응답(200, 입구잠금.로그인화면(parse_qs(경로.query).get('next', ['/plan/'])[0]), 'text/html; charset=utf-8',
                        "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'"); return True
            if not 입구잠금.잠금켜짐() or 입구잠금.공개(경로.path) or 입구잠금.로그인됨(self.headers.get('Cookie')):
                return False
            if 경로.path.startswith('/api/'):
                self.응답(401, {'오류': '로그인이 필요해요. 화면을 새로고침해 주세요.'})
            else:
                self.이동(입구잠금.로그인주소(self.path))
            return True

        # 12/01 카카오 지도: SDK 스크립트(dapi.kakao.com → t1.kakaocdn.net)와 지도 그림(*.daumcdn.net·*.kakaocdn.net)을 허용한다.
        # 카카오 SDK는 페이지 주소(http)를 따라 http로도 부르므로 주소 앞 방식(https://)을 적지 않는다(같은 방식·https 둘 다 허용).
        카카오허용 = {'script': 'dapi.kakao.com *.kakaocdn.net *.daumcdn.net', 'img': '*.daumcdn.net *.kakaocdn.net *.kakao.com',
                   'connect': 'dapi.kakao.com *.kakao.com *.kakaocdn.net *.daumcdn.net'}

        def 응답(self, 상태, 본문, 타입='application/json; charset=utf-8', 보안=None, 다운로드=None):
            데이터 = 본문 if isinstance(본문, bytes) else json.dumps(본문, ensure_ascii=False).encode('utf-8')
            self.send_response(상태)
            self.send_header('Content-Type', 타입)
            self.send_header('Content-Length', str(len(데이터)))
            if 다운로드:
                # 한글 파일 이름은 filename*(UTF-8)로, 옛 브라우저용 filename은 영문 글자만 남긴다.
                from urllib.parse import quote
                쉬운이름 = re.sub(r'[^A-Za-z0-9._-]', '', 다운로드.replace(' ', '_')) or 'haruharu'
                if 쉬운이름.startswith('.'):
                    쉬운이름 = 'haruharu' + 쉬운이름
                self.send_header('Content-Disposition', f'attachment; filename="{쉬운이름}"'
                                 + ('' if 다운로드.isascii() else f"; filename*=UTF-8''{quote(다운로드)}"))
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('Content-Security-Policy', 보안 or "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; frame-ancestors 'none'")
            self.end_headers()
            self.wfile.write(데이터)

        def do_GET(self):
            if self.path == '/healthz':  # Railway 상태 확인(주소 이름이 healthcheck.railway.app으로 옴). 기록은 보여 주지 않는다.
                return self.응답(200, {'ok': True})
            if not self.호스트확인():
                return self.응답(403, {'오류': '로컬 주소로 접속하세요.'})
            경로 = urlsplit(self.path)
            인자 = parse_qs(경로.query)
            if self.입구(경로):
                return
            try:
                if 경로.path == '/api/session':
                    return self.응답(200, {'token': 토큰})
                if 경로.path == '/api/events':
                    return self.이벤트흐름()
                if 경로.path in ['/plan/examples/demo.csv','/plan/examples/demo.xlsx']:
                    ext=경로.path.rsplit('.',1)[1]
                    name='시연용_가상설문_일본인커플_중구_가을.'+ext
                    mime='text/csv; charset=utf-8' if ext=='csv' else 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
                    return self.응답(200,(기준/'시험자료'/name).read_bytes(),mime)
                if 경로.path == '/api/place-review':
                    return self.응답(200, 장소서비스.목록())
                if 경로.path == '/api/places':
                    from app.단계3_코스검토.장소정보 import 장소목록
                    return self.응답(200, {'장소목록':장소목록()})
                if 경로.path == '/api/course/recent':
                    return self.응답(200, 실행서비스.최근목록())
                if 경로.path == '/api/course':
                    return self.응답(200, 실행서비스.정보(인자.get('id', [''])[0]))
                if 경로.path == '/api/course/status':
                    return self.응답(200, 실행서비스.상태(인자.get('id', [''])[0]))
                if 경로.path == '/api/course/review':
                    return self.응답(200, 실행서비스.검토정보(인자.get('id',[''])[0]))
                if 경로.path == '/api/plan/status':
                    return self.응답(200, 기획서비스.상태(인자.get('id', [''])[0]))
                if 경로.path == '/api/plan/record':
                    return self.응답(200, 기획서비스.기록보기(인자.get('id', [''])[0], 인자.get('안', [None])[0], 인자.get('버전', [None])[0]))
                if 경로.path == '/api/plan/meal/options':
                    version=인자.get('버전',[''])[0]
                    if not version.isdigit():raise ValueError('코스 기준 버전이 필요합니다.')
                    return self.응답(200, 기획서비스.관광객식사({'시험id':인자.get('id',[''])[0],
                        '안id':인자.get('안',['A'])[0],'기준버전':int(version)}))
                if 경로.path == '/api/plan/latest':
                    return self.응답(200, {'기획': 기획서비스.최근()})
                if 경로.path == '/api/promo/prepare':
                    return self.응답(200, 홍보서비스.준비(인자.get('id', [''])[0], 인자.get('안', ['A'])[0], 인자.get('버전', [None])[0]))
                if 경로.path == '/api/promo/list':
                    return self.응답(200, {'목록': 홍보서비스.목록(인자.get('id', [''])[0])})
                if 경로.path == '/api/promo/result':
                    return self.응답(200, 홍보서비스.결과(인자.get('id', [''])[0]))
                if 경로.path == '/plan/design/tpl':
                    # 12/02 예진 시안 틀(PR #41): 같은 홍보 데이터로 고른 틀을 그린 한 파일짜리 문서.
                    return self.응답(200, 홍보서비스.시안틀문서(인자.get('id', [''])[0], 인자.get('t', [''])[0], 인자.get('lang', ['한국어'])[0]), 'text/html; charset=utf-8',
                        "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; img-src data:; frame-ancestors 'self'")
                if 경로.path == '/plan/design/thumb':
                    from app.단계4_홍보검토.시안틀 import 썸네일
                    return self.응답(200, 썸네일(인자.get('t', [''])[0]), 'image/png')
                if 경로.path == '/api/promo/mail/preview':
                    return self.응답(200, 홍보서비스.메일미리보기(인자.get('id', [''])[0], f'http://127.0.0.1:{self.server.server_port}'))
                if 경로.path == '/api/promo/instagram/preview':
                    return self.응답(200, 홍보서비스.인스타미리보기(인자.get('id', [''])[0], f'http://127.0.0.1:{self.server.server_port}', 인자.get('lang', ['한국어'])[0]))
                if 경로.path in ['/plan/design', '/plan/design.zip']:
                    hid = 인자.get('id', [''])[0]
                    origin = f'http://127.0.0.1:{self.server.server_port}'
                    if 경로.path.endswith('.zip'):
                        return self.응답(200, 홍보서비스.디자인묶음(hid, origin), 'application/zip', 다운로드='haruharu-promotion.zip')
                    # 12/03 view=grid(화면 안 한눈에 보기) · view=cover(버전 비교용 첫 장) · 없으면 크게 보기·인쇄용 원래 문서
                    return self.응답(200, 홍보서비스.디자인문서(hid, origin, 인자.get('lang', ['한국어'])[0], 인자.get('kind', [''])[0], 인자.get('view', [''])[0]), 'text/html; charset=utf-8',
                        "default-src 'none'; style-src 'unsafe-inline'; img-src data:; frame-ancestors 'self'")
                if 경로.path in ['/plan/walk','/tour/walk']:
                    from app.서버.코스산책 import 문서
                    from app.단계4_홍보검토.여행자식사 import 저녁목록, 점심목록
                    저녁,메모키,밤,밤메모키,일본어,언어키,점심=[],'',[],'',{},'',[]
                    언어들,번역,글자,제목=['ko'],{},{},{}
                    if 경로.path == '/tour/walk':
                        hid=홍보서비스.랜딩기록(인자.get('c',[''])[0])
                        b,state=홍보서비스._디자인자료(hid)
                        from app.서버.담당자요약 import 코스요약
                        course=홍보서비스._읽기(홍보서비스._홍보폴더(hid),'3단계_확정.json')
                        rec={'요약':코스요약(course,b['조건'])}
                        from app.단계5_산출물.공개자료 import 공개묶음
                        visible={r['칸ID'] for r in 공개묶음(b)['시간표']}
                        rows=rec['요약']['일정']
                        rec['요약']['일정']=[{**r,'이전연결없음':i>0 and rows[i-1].get('칸ID') not in visible} for i,r in enumerate(rows) if r.get('칸ID') in visible]
                        저녁,메모키=홍보서비스.관광객저녁(hid,course,b['조건']),'haruharu:dinner:'+hid
                        점심=홍보서비스.관광객점심(hid,course,b['조건'])
                        from app.단계4_홍보검토.디자인 import 밤목록
                        밤,밤메모키=밤목록(b,저녁),'haruharu:night:'+hid
                        # 12/02: 1단계에서 고른 언어만(영어권이면 English만) 캐릭터 화면 언어 단추로 켠다. 랜딩과 같은 규칙.
                        from app.단계4_홍보검토.디자인 import 미리보기번역, 화면언어들
                        from app.단계4_홍보검토.낱말 import 표 as 낱말표
                        언어들=화면언어들(b)
                        번역={code:미리보기번역(b,code) for code in 언어들 if code!='ko'}
                        글자={code:{k:v[code] for k,v in 낱말표().get('캐릭터지도',{}).items() if v.get(code)} for code in 언어들 if code not in ('ko','ja')}
                        일본어,언어키=번역.get('ja',{}),'haruharu:landing:'+hid+':lang'
                        # 12/03 사용자: 캐릭터 화면 제목은 '하루 미리보기'가 아니라 코스 이름. 외국어는 낱말로만 바꾸고 없으면 국문 그대로(지어내지 않음).
                        from app.단계4_홍보검토.디자인 import _코스명
                        from app.단계4_홍보검토.낱말 import 코스이름 as 낱말코스이름
                        제목={code:낱말코스이름(_코스명(b),code) for code in 언어들} if _코스명(b)!='코스 이름 미정' else {}
                    else:
                        rid,aid,ver=인자.get('id',[''])[0],인자.get('안',['A'])[0],인자.get('버전',[None])[0]
                        rec=기획서비스.기록보기(rid,aid,ver)
                        try:
                            course,cond,aid,ver=기획서비스.산책자료(rid,aid,ver)
                            저녁,메모키=저녁목록(course,cond),f'haruharu:dinner:preview:{rid}:{aid}:{ver}'
                            점심=점심목록(course,cond)
                        except (OSError,ValueError,KeyError,StopIteration,AttributeError):pass
                    return self.응답(200,문서(rec['요약']['일정'],저녁=저녁,메모키=메모키,밤=밤,밤메모키=밤메모키,일본어=일본어,언어키=언어키,점심=점심,언어들=언어들,번역=번역,글자=글자,제목=제목),'text/html; charset=utf-8',
                        f"default-src 'self'; script-src 'self' 'unsafe-inline' {self.카카오허용['script']}; style-src 'self' 'unsafe-inline'; img-src 'self' data: {self.카카오허용['img']}; connect-src 'self' {self.카카오허용['connect']}; frame-ancestors 'self'")
                if 경로.path == '/product':
                    hid=홍보서비스.랜딩기록(인자.get('c',[''])[0])
                    return self.응답(200,홍보서비스.판매시안문서(hid),'text/html; charset=utf-8',
                        "default-src 'none'; style-src 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'self'")
                if 경로.path == '/tour':
                    hid = 홍보서비스.랜딩기록(인자['c'][0]) if 인자.get('c') else 인자.get('id', [''])[0]
                    return self.응답(200, 홍보서비스.랜딩문서(hid), 'text/html; charset=utf-8',
                        "default-src 'self'; script-src 'unsafe-inline'; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; img-src 'self' data:; frame-ancestors 'self'")
                if 경로.path.startswith('/랜딩_이미지/') or 경로.path.startswith('/%EB%9E%9C%EB%94%A9_'):
                    from urllib.parse import unquote
                    name = unquote(경로.path).removeprefix('/랜딩_이미지/')
                    if name not in {p.name for p in (기준.parent / '정리본/랜딩_이미지').glob('*.webp')}:
                        raise ValueError('이미지 이름을 확인하세요.')
                    return self.응답(200, (기준.parent / '정리본/랜딩_이미지' / name).read_bytes(), 'image/webp')
                if 경로.path == '/plan/doc' and 인자.get('format', [''])[0] == 'docx':
                    hid, 종류 = 인자.get('id', [''])[0], 인자.get('kind', [''])[0]
                    return self.응답(200, 홍보서비스.문서워드(hid, 종류),
                                   'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
                                   다운로드=f"{홍보서비스.파일앞이름(hid)}_{ {'결재': '결재파일', '제안서': '제안서'}[종류]}.docx")
                if 경로.path == '/plan/doc':
                    # 산출물 HTML은 내려받아도 혼자 열리도록 스타일·그림을 파일 안에 담는다. 스크립트는 허용하지 않는다.
                    return self.응답(200, 홍보서비스.문서(인자.get('id', [''])[0], 인자.get('kind', [''])[0]), 'text/html; charset=utf-8',
                                   "default-src 'none'; style-src 'unsafe-inline'; img-src data:; frame-ancestors 'self'")
                if 경로.path == '/api/plan/course':
                    from app.서버.담당자요약 import 요약_불러오기
                    키 = 인자.get('id', [''])[0]
                    저장소._경로(키)  # 잘못된 경로는 ValueError → 400
                    return self.응답(200, 요약_불러오기(실행서비스, 키))
                if 경로.path == '/api/walk-route':
                    # 지도 선 그리기용 걷는 길(TMAP). 좌표 두 개만 받고, 저장된 길이 있으면 밖에 묻지 않는다.
                    from app.단계3_코스검토.보행경로 import 보행경로, 저장된길, 좌표읽기
                    a, b = 좌표읽기(인자.get('a', [''])[0]), 좌표읽기(인자.get('b', [''])[0])
                    if 인자.get('saved', [''])[0] == '1':
                        # A·B 비교 지도: 이미 저장된 길만 쓴다(밖에 새로 묻지 않음). 없으면 화면이 점선으로 잇는다.
                        길 = 저장된길(a, b)
                        if not 길:
                            return self.응답(404, {'오류': '저장된 걷는 길이 없어요.'})
                        return self.응답(200, {'points': 길['points'], 'distance': 길.get('distance'),
                                              'durationSeconds': 길.get('durationSeconds'), 'source': 길.get('source')})
                    try:
                        길 = 보행경로(a, b)
                    except (OSError, KeyError, TypeError) as 오류:
                        return self.응답(502, {'오류': 'TMAP 길을 받지 못했어요: ' + type(오류).__name__})
                    return self.응답(200, {'points': 길['points'], 'distance': 길.get('distance'),
                                          'durationSeconds': 길.get('durationSeconds'), 'source': 길.get('source')})
                if 경로.path == '/plan/map-config.json':
                    # 카카오 JavaScript 키는 원래 브라우저에 보이는 키다(카카오에 등록한 주소에서만 동작). REST 키는 내보내지 않는다.
                    from app.공통.설정 import 설정_읽기
                    return self.응답(200, {'kakaoKey': 설정_읽기().get('KAKAO_JS_KEY', '')})
                지도자산={
                    '/plan/kakao-map.js':('kakao-map.js','text/javascript; charset=utf-8'),
                    '/plan/editor.js':('편집.js','text/javascript; charset=utf-8'),
                    '/plan/map-model.js':('map-model.js','text/javascript; charset=utf-8'),
                    '/plan/three-map.js':('three-map.js','text/javascript; charset=utf-8'),
                    '/plan/tour-map.js':('tour-map.js','text/javascript; charset=utf-8'),
                    '/plan/tour-map.css':('tour-map.css','text/css; charset=utf-8'),
                    '/plan/map-data.json':('map-data.json','application/json; charset=utf-8'),
                    '/plan/road-routes.json':('road-routes.json','application/json; charset=utf-8'),
                    '/plan/promo.js':('promo.js','text/javascript; charset=utf-8'),
                    '/plan/promo.css':('promo.css','text/css; charset=utf-8'),
                    '/plan/deliver.css':('deliver.css','text/css; charset=utf-8'),
                    # 12/03 팀원 v2 디자인(첫 화면·공통 머리글): 글꼴·그림은 정해진 파일만 내준다
                    '/plan/v2/v2.css':('v2/v2.css','text/css; charset=utf-8'),
                    '/plan/v2/pages.css':('v2/pages.css','text/css; charset=utf-8'),
                    '/plan/v2/fonts/PretendardVariable.woff2':('v2/fonts/PretendardVariable.woff2','font/woff2'),
                    **{f'/plan/v2/img/{n}':(f'v2/img/{n}',t) for n,t in (('day.jpg','image/jpeg'),('eve.jpg','image/jpeg'),('night.jpg','image/jpeg'),
                        ('hero-map.svg','image/svg+xml'),('hero-pattern.svg','image/svg+xml'),('thumb-day.svg','image/svg+xml'),('thumb-night.svg','image/svg+xml'))},
                    '/plan/characters/promo/raccoon-front.png':('characters/promo/raccoon-front.png','image/png'),
                    '/plan/characters/promo/weasel-front.png':('characters/promo/weasel-front.png','image/png'),
                    '/plan/vendor/three/three.module.js':('vendor/three/three.module.js','text/javascript; charset=utf-8'),
                    '/plan/vendor/three/three.core.js':('vendor/three/three.core.js','text/javascript; charset=utf-8')}
                for character in ('raccoon','weasel'):
                    for view in ('front','side','back'):
                        name=f'characters/{character}-{view}.gif'
                        지도자산['/plan/'+name]=(name,'image/gif')
                        transparent=f'characters/transparent/{character}-{view}.png'
                        지도자산['/plan/'+transparent]=(transparent,'image/png')
                if 경로.path in 지도자산:
                    name,mime=지도자산[경로.path]
                    return self.응답(200,(기준/'담당자화면'/name).read_bytes(),mime)
                if 경로.path in ['/', '/plan', '/plan/', '/plan/plan.js', '/plan/plan.css']:
                    이름, 타입 = {'/plan.js': ('plan.js', 'text/javascript; charset=utf-8'),
                               '/plan.css': ('plan.css', 'text/css; charset=utf-8')}.get(
                        경로.path.removeprefix('/plan'), ('index.html', 'text/html; charset=utf-8'))
                    # 카카오 지도는 원·선 색과 위치를 화면 안 꾸밈(inline style)으로 넣으므로 직원 화면에 'unsafe-inline'을 허용한다.
                    보안 = (f"default-src 'self'; script-src 'self' {self.카카오허용['script']}; style-src 'self' 'unsafe-inline'; img-src 'self' data: {self.카카오허용['img']}; "
                          f"connect-src 'self' {self.카카오허용['connect']}; frame-ancestors 'none'") if 이름 == 'index.html' else None
                    return self.응답(200, (기준 / '담당자화면' / 이름).read_bytes(), 타입, 보안)
                if 경로.path == '/api/runs':
                    return self.응답(200, 저장소.목록())
                if 경로.path == '/api/run':
                    return self.응답(200, 저장소.상세(인자.get('id', [''])[0]))
                if 경로.path == '/api/file':
                    return self.응답(200, 저장소.파일(인자.get('path', [''])[0]))
                자산 = {'/admin': ('로그.html', 'text/html; charset=utf-8'),
                      '/admin/': ('로그.html', 'text/html; charset=utf-8'),
                      '/admin/logs.js': ('로그.js','text/javascript; charset=utf-8'),
                      '/admin/logs.css': ('로그.css','text/css; charset=utf-8'),
                      '/admin/app.js': ('app.js', 'text/javascript; charset=utf-8'),
                      '/admin/course.js': ('코스조건.js', 'text/javascript; charset=utf-8'),
                      '/admin/course.css': ('코스조건.css', 'text/css; charset=utf-8'),
                      '/admin/review.js': ('운영확인.js','text/javascript; charset=utf-8'),
                      '/admin/places.js': ('장소선택.js','text/javascript; charset=utf-8'),
                      '/admin/review.css': ('운영확인.css','text/css; charset=utf-8'),
                      '/admin/style.css': ('style.css', 'text/css; charset=utf-8'),
                      '/admin/places-review': ('장소위치.html', 'text/html; charset=utf-8'),
                      '/admin/place-review.js': ('장소위치.js', 'text/javascript; charset=utf-8')}
                if 경로.path in 자산:
                    이름, 타입 = 자산[경로.path]
                    return self.응답(200, (기준 / '관리자화면' / 이름).read_bytes(), 타입)
                return self.응답(404, {'오류': '없는 페이지'})
            except ValueError as 오류:
                return self.응답(400, {'오류': str(오류) if 경로.path.startswith(('/api/course', '/api/plan/status', '/api/plan/record', '/api/promo', '/plan/doc')) else '기록 형식을 확인하세요.'})
            except (OSError, UnicodeError):
                return self.응답(404, {'오류': '기록을 읽을 수 없습니다. 경로와 저장 완료 여부를 확인하세요.'})

        def do_POST(self):
            # 제한된 본문을 먼저 읽는다. 본문을 남긴 채 403으로 연결을 닫으면
            # Windows에서 거부 응답 대신 연결 중단으로 보일 수 있다.
            try:
                크기=int(self.headers.get('Content-Length','0'))
                한도=1450000 if self.path=='/api/plan/upload' else 65536
                if not 0<크기<=2*1024*1024:return self.응답(413,{'오류':'입력 크기를 확인하세요. 업로드는 1MB까지 가능합니다.'})
                self.connection.settimeout(5)
                본문=self.rfile.read(크기)
                if len(본문)!=크기:return self.응답(400,{'오류':'입력 본문을 끝까지 받지 못했습니다.'})
                if 크기>한도:return self.응답(413,{'오류':'입력 크기를 확인하세요. 업로드는 1MB까지 가능합니다.'})
            except (ValueError,OSError):
                return self.응답(400,{'오류':'입력 본문을 읽지 못했습니다.'})
            if not self.호스트확인() or self.headers.get('Origin') not in ('http://' + self.headers.get('Host', ''), 'https://' + self.headers.get('Host', '')):
                return self.응답(403, {'오류': '이 관리자 화면에서 요청하세요.'})
            if self.path == '/login':  # 12/03 배포: 공용 비밀번호 확인(폼 전송)
                입력, 다음 = 입구잠금.폼읽기(본문)
                if 입구잠금.비밀번호맞음(입력):
                    return self.이동(다음, 입구잠금.쿠키머리(self.https()))
                time.sleep(1)  # 마구 넣어 보기를 늦춘다
                return self.응답(401, 입구잠금.로그인화면(다음, 틀림=True), 'text/html; charset=utf-8',
                               "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'")
            if not 입구잠금.공개(urlsplit(self.path).path) and not 입구잠금.로그인됨(self.headers.get('Cookie')):
                return self.응답(401, {'오류': '로그인이 필요해요. 화면을 새로고침해 주세요.'})
            받은토큰 = self.headers.get('X-Admin-Token', '')
            if not 받은토큰.isascii() or not secrets.compare_digest(받은토큰, 토큰):
                return self.응답(403, {'오류': '화면을 새로고침한 뒤 다시 저장하세요.'})
            if self.headers.get('Content-Type', '').split(';')[0] != 'application/json':
                return self.응답(415, {'오류': 'JSON 요청이 필요합니다.'})
            try:
                값 = json.loads(본문.decode('utf-8'))
                if not isinstance(값, dict):
                    raise ValueError('입력 형식을 확인하세요.')
                if self.path == '/api/plan/upload':
                    return self.응답(201, 기획서비스.자료미리보기(값))
                if self.path == '/api/place-review/confirm':
                    return self.응답(201, 장소서비스.확인(값))
                if self.path == '/api/place-review/report':
                    return self.응답(201, 장소서비스.신고(값))
                if self.path == '/api/plan/revise':
                    return self.응답(202, 기획서비스.수정시작(값))
                if self.path == '/api/plan/meal/preview':
                    return self.응답(200, 기획서비스.식사비교(값))
                if self.path == '/api/plan/meal/apply':
                    return self.응답(201, 기획서비스.식사반영(값))
                if self.path == '/api/plan/meal/bundle':
                    return self.응답(201, 기획서비스.식사묶음반영(값))
                if self.path == '/api/plan/restore':
                    return self.응답(201, 기획서비스.버전되돌리기(값))
                if self.path == '/api/promo/start':
                    return self.응답(202, 홍보서비스.시작(값))
                if self.path == '/api/plan/confirm':
                    return self.응답(201, 홍보서비스.코스확정(값))
                if self.path == '/api/promo/template':
                    return self.응답(201, 홍보서비스.시안선택(값))
                if self.path == '/api/promo/text':
                    return self.응답(201, 홍보서비스.문구고치기(값))
                if self.path == '/api/promo/deliver':
                    return self.응답(201, 홍보서비스.산출물(값, f'http://127.0.0.1:{self.server.server_port}'))
                if self.path == '/api/promo/instagram':
                    return self.응답(201, 홍보서비스.인스타보내기(값, f'http://127.0.0.1:{self.server.server_port}'))
                if self.path == '/api/promo/mail':
                    return self.응답(201, 홍보서비스.메일보내기(값, f'http://127.0.0.1:{self.server.server_port}'))
                if self.path == '/api/plan/start':
                    return self.응답(202, 기획서비스.시작(값))
                if self.path == '/api/course/save':
                    return self.응답(201, 실행서비스.저장(값.get('id'), 값.get('조건')))
                if self.path == '/api/course/start':
                    return self.응답(202, 실행서비스.시작(값.get('시험id')))
                if self.path == '/api/course/apply':
                    return self.응답(201, 실행서비스.수정반영(값.get('시험id'), 값.get('조건')))
                if self.path == '/api/course/archive':
                    return self.응답(201, 실행서비스.보관(값.get('시험id'), 값.get('보관') is True))
                if self.path == '/api/course/delete':
                    return self.응답(201, 실행서비스.완전삭제(값.get('시험id')))
                if self.path == '/api/course/review/save':
                    return self.응답(201, 실행서비스.검토반영(값.get('시험id'),값.get('확인내용')))
                return self.응답(404, {'오류': '없는 요청입니다.'})
            except (ValueError, UnicodeError) as 오류:
                return self.응답(400, {'오류': str(오류) if not isinstance(오류, (json.JSONDecodeError, UnicodeError)) else '입력 JSON을 확인하세요.'})
            except OSError:
                return self.응답(400, {'오류': '시험 기록을 읽거나 저장하지 못했습니다.'})

        def 이벤트흐름(self):
            """화면 알림 통로(SSE). 화면이 한 번 붙으면 저장된 값의 이벤트를 계속 흘려 보낸다."""
            import queue
            from app.공통.화면알림 import 버스, sse글
            try:
                마지막 = int(self.headers.get('Last-Event-ID') or '')
            except ValueError:
                마지막 = None
            q = 버스.구독(마지막)
            self.close_connection = True
            try:
                self.send_response(200)
                self.send_header('Content-Type', 'text/event-stream; charset=utf-8')
                self.send_header('Cache-Control', 'no-store')
                self.send_header('X-Content-Type-Options', 'nosniff')
                self.end_headers()
                self.wfile.write(b'retry: 2000\n\n')
                self.wfile.flush()
                while True:
                    try:
                        self.wfile.write(sse글(q.get(timeout=15)).encode('utf-8'))
                    except queue.Empty:
                        self.wfile.write(b': ping\n\n')   # 연결이 살아 있는지 확인(끊기면 아래에서 멈춤)
                    self.wfile.flush()
            except (BrokenPipeError, ConnectionError, OSError):
                pass
            finally:
                버스.해지(q)

        def do_PUT(self):
            self.응답(405, {'오류': '지원하지 않는 요청입니다.'})

        do_DELETE = do_PUT

        def log_message(self, 형식, *인자):
            pass  # 브라우저 조회 때 원문·개인 입력을 콘솔 로그로 복제하지 않는다.

    return Handler


def main():
    parser = argparse.ArgumentParser(description='실행 기록 조회·코스 조건 입력·3단계 시험')
    parser.add_argument('--port', type=int, default=int(os.environ.get('PORT') or 8765))
    parser.add_argument('--host', default='0.0.0.0' if os.environ.get('PORT') else '127.0.0.1', help='배포 서버(PORT가 있음)는 0.0.0.0')
    parser.add_argument('--runs', type=Path, default=기준 / 'runs')
    parser.add_argument('--자동수집끄기', action='store_true', help='서버 시작 때 좌표 후보 찾기·지도 길 모으기를 하지 않음(개발·점검용)')
    args = parser.parse_args()
    from app.공통 import 원격보관
    if 원격보관.연결(args.runs, 뒤에서=True):  # Supabase 복사 켜짐: 없는 기록은 뒤에서 되살리고, 저장할 때마다 복사
        print("기록 복사: Supabase 켜짐 (없는 기록은 뒤에서 내려받는 중)", flush=True)
    elif 원격보관.꺼진이유():
        print('기록 복사: 꺼짐 - ' + ' / '.join(원격보관.꺼진이유()), flush=True)
    from app.단계3_코스검토.장소위치 import 장소서비스
    장소 = 장소서비스()
    server = 로컬HTTP서버((args.host, args.port), 핸들러(결과저장소(args.runs), 장소서비스=장소))
    if not args.자동수집끄기:
        장소.작업.감시()  # 켤 때 한 번, 그 뒤 장소 파일이 바뀔 때마다 좌표 후보 찾기·지도 길 모으기를 뒤에서 돌린다
    print(f'관리자 결과 조회: http://127.0.0.1:{args.port}/admin/', flush=True)
    print('관리자: 읽기 전용 운영 로그 · 기획 시작 시에만 AI 실행 · 종료: Ctrl+C', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == '__main__':
    main()
