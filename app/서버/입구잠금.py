"""배포 서버 입구 잠금. 12/03 사용자 결정: 직원 화면은 팀 공용 비밀번호 하나로 잠그고, 관광객 화면은 그대로 연다.

- HARUHARU_ADMIN_PASSWORD가 비어 있으면 잠그지 않는다(내 컴퓨터에서 지금처럼 쓰기).
- 비밀번호가 맞으면 서명한 쿠키(브라우저 기억표)를 준다. 서명 열쇠는 비밀번호와 서버 비밀값에서 만든다.
  비밀번호를 바꾸면 이전에 받은 쿠키는 모두 무효가 된다.
- 관광객이 여는 주소(/tour, /tour/walk, /product)와 그 화면이 부르는 그림·지도 파일·걷는 길만 잠그지 않는다.
- 허용 주소(Host): 127.0.0.1·localhost + HARUHARU_PUBLIC_HOST(쉼표로 여러 개) + Railway가 주는 RAILWAY_PUBLIC_DOMAIN.
"""
import hashlib
import hmac
import html
import os
import time
from urllib.parse import parse_qs, quote, urlsplit

쿠키이름 = 'haruharu_admin'
유효초 = 14 * 24 * 3600

# 관광객 화면과 그 화면이 쓰는 파일(정확한 주소)
공개주소 = {
    '/tour', '/tour/walk', '/product', '/login', '/logout', '/healthz',
    '/plan/plan.css', '/plan/tour-map.css', '/plan/tour-map.js', '/plan/map-model.js',
    '/plan/kakao-map.js', '/plan/three-map.js', '/plan/map-config.json', '/plan/map-data.json',
    '/plan/road-routes.json', '/api/walk-route',
}
# 관광객 화면이 쓰는 그림 묶음(앞부분이 같은 주소)
공개앞 = ('/plan/characters/', '/plan/vendor/three/', '/랜딩_이미지/', '/%EB%9E%9C%EB%94%A9_')


def _설정(이름):
    from app.공통.설정 import 설정_읽기
    return str(설정_읽기().get(이름) or os.environ.get(이름) or '').strip()


def 비밀번호():
    return _설정('HARUHARU_ADMIN_PASSWORD')


def 잠금켜짐():
    return bool(비밀번호())


def 허용호스트(포트):
    목록 = {f'127.0.0.1:{포트}', f'localhost:{포트}'}
    for 값 in (_설정('HARUHARU_PUBLIC_HOST'), _설정('RAILWAY_PUBLIC_DOMAIN')):
        목록.update(x.strip().lower() for x in 값.split(',') if x.strip())
    return 목록


def 공개(path):
    return path in 공개주소 or path.startswith(공개앞)


def _열쇠():
    return hashlib.sha256(('haruharu-admin|' + 비밀번호() + '|' + _설정('HARUHARU_SESSION_SECRET')).encode('utf-8')).digest()


def 쿠키값(지금=None):
    끝 = str(int((지금 or time.time()) + 유효초))
    서명 = hmac.new(_열쇠(), 끝.encode(), hashlib.sha256).hexdigest()
    return 끝 + '.' + 서명


def 로그인됨(쿠키글, 지금=None):
    if not 잠금켜짐():
        return True
    for 조각 in (쿠키글 or '').split(';'):
        이름, _, 값 = 조각.strip().partition('=')
        if 이름 != 쿠키이름:
            continue
        끝, _, 서명 = 값.partition('.')
        if not 끝.isdigit() or int(끝) < (지금 or time.time()):
            return False
        return hmac.compare_digest(서명, hmac.new(_열쇠(), 끝.encode(), hashlib.sha256).hexdigest())
    return False


def 비밀번호맞음(입력):
    정답 = 비밀번호()
    return bool(정답) and hmac.compare_digest(str(입력).encode('utf-8'), 정답.encode('utf-8'))


def 쿠키머리(https, 지우기=False):
    값 = '' if 지우기 else 쿠키값()
    나이 = 0 if 지우기 else 유효초
    return f'{쿠키이름}={값}; Path=/; Max-Age={나이}; HttpOnly; SameSite=Lax' + ('; Secure' if https else '')


def 안전한다음(값):
    """로그인 뒤 돌아갈 곳. 같은 사이트 안 주소만 허용한다(다른 사이트로 튕기는 것 막기)."""
    값 = str(값 or '/plan/')
    p = urlsplit(값)
    if p.scheme or p.netloc or not 값.startswith('/') or 값.startswith('//') or '\\' in 값:
        return '/plan/'
    return 값


def 로그인주소(현재경로):
    return '/login?next=' + quote(현재경로, safe='')


def 폼읽기(본문):
    값 = parse_qs(본문.decode('utf-8', 'replace'))
    return 값.get('password', [''])[0], 안전한다음(값.get('next', ['/plan/'])[0])


def 로그인화면(다음='/plan/', 틀림=False):
    알림 = '<p class="bad">비밀번호가 맞지 않아요. 다시 넣어 주세요.</p>' if 틀림 else ''
    return f'''<!doctype html><html lang="ko"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>하루하루 직원 화면</title>
<style>body{{font-family:system-ui,sans-serif;background:#f6f3ee;display:grid;place-items:center;min-height:100vh;margin:0}}
form{{background:#fff;padding:32px;border-radius:14px;box-shadow:0 4px 20px #0001;width:min(340px,90vw)}}
h1{{font-size:20px;margin:0 0 6px}}p{{color:#555;font-size:14px}}.bad{{color:#b3261e}}
input,button{{width:100%;box-sizing:border-box;font-size:16px;padding:12px;margin-top:10px;border-radius:8px;border:1px solid #ccc}}
button{{background:#2f5d50;color:#fff;border:0;cursor:pointer}}</style></head><body>
<form method="post" action="/login"><h1>하루하루 직원 화면</h1><p>팀 공용 비밀번호를 넣어 주세요.</p>{알림}
<input type="password" name="password" autocomplete="current-password" required autofocus aria-label="비밀번호">
<input type="hidden" name="next" value="{html.escape(안전한다음(다음))}"><button type="submit">들어가기</button></form></body></html>'''.encode('utf-8')
