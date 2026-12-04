"""배포 서버 입구 잠금(공용 비밀번호) 시험. 실제 HTTP로 직원 화면은 잠기고 관광객 화면은 열리는지 본다."""
import http.client
import json
import os
import threading
import unittest
from http.server import ThreadingHTTPServer
from unittest import mock
from urllib.parse import urlencode

from app.서버 import 입구잠금
from app.서버.관리자조회 import 핸들러
import test_관리자실행 as fixtures


def _설정(**값):
    return mock.patch('app.공통.설정.설정_읽기', return_value=값)


class 입구잠금단위(unittest.TestCase):
    def test_비밀번호가_없으면_잠그지_않는다(self):
        with _설정(), mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop('HARUHARU_ADMIN_PASSWORD', None)
            self.assertFalse(입구잠금.잠금켜짐())
            self.assertTrue(입구잠금.로그인됨(''))

    def test_쿠키는_서명과_기한을_본다(self):
        with _설정(HARUHARU_ADMIN_PASSWORD='대구치킨', HARUHARU_SESSION_SECRET='s'):
            값 = 입구잠금.쿠키값(지금=1000)
            self.assertTrue(입구잠금.로그인됨(f'a=1; haruharu_admin={값}', 지금=1001))
            self.assertFalse(입구잠금.로그인됨(f'haruharu_admin={값}', 지금=1000 + 입구잠금.유효초 + 1))
            끝, 서명 = 값.split('.')
            self.assertFalse(입구잠금.로그인됨(f'haruharu_admin={int(끝) + 999}.{서명}', 지금=1001))
            self.assertFalse(입구잠금.로그인됨('haruharu_admin=', 지금=1001))
        with _설정(HARUHARU_ADMIN_PASSWORD='바뀐비번', HARUHARU_SESSION_SECRET='s'):
            self.assertFalse(입구잠금.로그인됨(f'haruharu_admin={값}', 지금=1001))  # 비밀번호를 바꾸면 옛 쿠키 무효

    def test_로그인_뒤_돌아갈_곳은_같은_사이트만(self):
        self.assertEqual(입구잠금.안전한다음('/plan/?id=1'), '/plan/?id=1')
        for 나쁨 in ('https://evil.example', '//evil.example', '/\\evil', 'plan'):
            self.assertEqual(입구잠금.안전한다음(나쁨), '/plan/')

    def test_허용_주소에_배포_주소가_들어간다(self):
        with _설정(HARUHARU_PUBLIC_HOST='haruharu.example.kr', RAILWAY_PUBLIC_DOMAIN='haruharu.up.railway.app'):
            목록 = 입구잠금.허용호스트(8765)
        self.assertTrue({'127.0.0.1:8765', 'localhost:8765', 'haruharu.example.kr', 'haruharu.up.railway.app'} <= 목록)


class 입구잠금HTTP(unittest.TestCase):
    def setUp(self):
        fixtures.재개시험.setUp(self)
        p = _설정(HARUHARU_ADMIN_PASSWORD='대구치킨', HARUHARU_SESSION_SECRET='s', HARUHARU_PUBLIC_HOST='haru.test')
        p.start(); self.addCleanup(p.stop)
        self.httpd = ThreadingHTTPServer(('127.0.0.1', 0), 핸들러(self.store, self.service))
        threading.Thread(target=self.httpd.serve_forever, kwargs={'poll_interval': .01}, daemon=True).start()
        self.addCleanup(self.httpd.server_close); self.addCleanup(self.httpd.shutdown)
        self.port = self.httpd.server_port

    def 요청(self, method, url, body=None, headers=None, host='haru.test', https=True):
        conn = http.client.HTTPConnection('127.0.0.1', self.port, timeout=10)
        h = {'Host': host, 'X-Forwarded-Proto': 'https' if https else 'http'}
        h.update(headers or {})
        conn.request(method, url, body, h)
        r = conn.getresponse(); data = r.read(); conn.close()
        return r.status, dict(r.getheaders()), data

    def _로그인(self, 비번='대구치킨', 다음='/plan/'):
        body = urlencode({'password': 비번, 'next': 다음}).encode()
        return self.요청('POST', '/login', body, {'Origin': 'https://haru.test', 'Content-Type': 'application/x-www-form-urlencoded'})

    def test_직원_화면은_로그인으로_보내고_API는_401(self):
        상태, 머리, _ = self.요청('GET', '/plan/')
        self.assertEqual((상태, 머리['Location']), (303, '/login?next=%2Fplan%2F'))
        self.assertEqual(self.요청('GET', '/api/session')[0], 401)
        self.assertEqual(self.요청('GET', '/admin/')[0], 303)
        self.assertEqual(self.요청('GET', '/login')[0], 200)

    def test_모르는_주소는_막는다(self):
        self.assertEqual(self.요청('GET', '/tour', host='evil.example')[0], 403)
        self.assertEqual(self.요청('GET', '/healthz', host='healthcheck.railway.app')[0], 200)

    def test_관광객_화면용_파일은_로그인_없이_열린다(self):
        for url in ('/plan/tour-map.js', '/plan/map-config.json', '/plan/characters/raccoon-front.gif'):
            self.assertEqual(self.요청('GET', url)[0], 200, url)
        self.assertNotIn(self.요청('GET', '/tour?c=nope')[0], (303, 401))

    def test_틀린_비밀번호는_거절하고_맞으면_쿠키로_들어간다(self):
        상태, 머리, 본문 = self._로그인('틀림')
        self.assertEqual(상태, 401); self.assertNotIn('Set-Cookie', 머리)
        self.assertIn('맞지 않아요', 본문.decode())
        상태, 머리, _ = self._로그인(다음='/admin/')
        self.assertEqual((상태, 머리['Location']), (303, '/admin/'))
        쿠키 = 머리['Set-Cookie']
        self.assertIn('HttpOnly', 쿠키); self.assertIn('Secure', 쿠키); self.assertIn('SameSite=Lax', 쿠키)
        h = {'Cookie': 쿠키.split(';')[0]}
        상태, _, 본문 = self.요청('GET', '/api/session', headers=h)
        self.assertEqual(상태, 200)
        토큰 = json.loads(본문)['token']
        # 로그인했어도 쓰기는 기존 토큰 검사를 그대로 거친다
        쓰기 = {'Origin': 'https://haru.test', 'Content-Type': 'application/json', **h}
        self.assertEqual(self.요청('POST', '/api/plan/meal/bundle', b'{}', 쓰기)[0], 403)
        self.assertNotIn(self.요청('POST', '/api/plan/meal/bundle', b'{}', {**쓰기, 'X-Admin-Token': 토큰})[0], (401, 403))
        # 로그인 안 한 쓰기는 401
        self.assertEqual(self.요청('POST', '/api/plan/meal/bundle', b'{}', {'Origin': 'https://haru.test', 'Content-Type': 'application/json', 'X-Admin-Token': 토큰})[0], 401)

    def test_로그아웃하면_쿠키를_지운다(self):
        상태, 머리, _ = self.요청('GET', '/logout')
        self.assertEqual(상태, 303); self.assertIn('Max-Age=0', 머리['Set-Cookie'])


if __name__ == '__main__':
    unittest.main()
