"""최종 산출물(결재 파일·제안서·홍보물 묶음, 홍보물 ZIP)을 Resend로 메일에 첨부해 보낸다(12/02).

- 열쇠는 .env의 RESEND_API_KEY에서만 읽고 화면·응답·기록에 내보내지 않는다.
- 보내는 주소는 RESEND_FROM. 비우면 Resend 시험 주소(onboarding@resend.dev)를 쓰는데,
  이 주소로는 Resend에 가입한 본인 메일로만 보낼 수 있다(화면에서 미리 알린다).
- 받는 사람 주소는 서버에 저장하지 않는다(최근 받는 사람은 담당자 기기 메모에만).
- 본문에는 내부 경고·검토 메모를 넣지 않는다. 첨부 파일도 제출용 문서 그대로다.
"""
import base64
import html
import json
import re
import urllib.error
import urllib.request

주소 = 'https://api.resend.com/emails'
시험보내는곳 = '하루하루 <onboarding@resend.dev>'
최대받는사람 = 10
# 첨부는 메일 안에서 약 1.33배로 커진다. 받는 쪽(Gmail 등)은 보통 25MB까지라 원본 합계 18MB로 막는다.
# 12/02 실제 기록: 결재·제안서 수십 KB, 홍보물 묶음 약 13MB, 홍보물 ZIP 약 39MB → ZIP은 메일로 못 보내고 내려받기로 전한다.
최대첨부 = 18 * 1024 * 1024
_메일 = re.compile(r'^[^@\s<>,;"]+@[^@\s<>,;"]+\.[^@\s<>,;"]+$')


class 메일오류(ValueError):
    """담당자 화면에 그대로 보여 줄 수 있는 안내(열쇠·응답 원문은 담지 않는다)."""


def 설정():
    from app.공통.설정 import 설정_읽기
    values = 설정_읽기()
    return (values.get('RESEND_API_KEY') or '').strip(), (values.get('RESEND_FROM') or 시험보내는곳).strip()


무료메일 = {'gmail.com', 'naver.com', 'nate.com', 'daum.net', 'hanmail.net', 'kakao.com', 'outlook.com', 'hotmail.com', 'yahoo.com', 'icloud.com'}


def 시험주소인가(보내는곳):
    return 'onboarding@resend.dev' in (보내는곳 or '')


def 무료메일인가(보내는곳):
    """gmail 같은 무료 메일은 Resend에서 도메인 인증을 할 수 없어 보내는 주소로 못 쓴다."""
    return (보내는곳 or '').rsplit('@', 1)[-1].rstrip('>').strip().lower() in 무료메일


def 받는사람(값):
    """'a@x.kr, b@y.kr' 또는 목록 → 중복 없는 주소 목록. 틀리면 어떤 주소가 틀렸는지 알린다."""
    if isinstance(값, str):
        값 = re.split(r'[,;\s]+', 값)
    if not isinstance(값, list):
        raise 메일오류('받는 사람 메일 주소를 적어 주세요.')
    out = list(dict.fromkeys(str(x).strip() for x in 값 if str(x).strip()))
    if not out:
        raise 메일오류('받는 사람 메일 주소를 적어 주세요.')
    틀림 = [x for x in out if len(x) > 254 or not _메일.match(x)]
    if 틀림:
        raise 메일오류(f'메일 주소 모양을 확인해 주세요: {", ".join(틀림[:3])}')
    if len(out) > 최대받는사람:
        raise 메일오류(f'한 번에 {최대받는사람}명까지 보낼 수 있어요.')
    return out


def 본문(코스이름, 첨부이름, 메모=''):
    """받는 사람이 보는 짧은 메일 본문. 내부 경고·검토 메모는 넣지 않는다."""
    e = html.escape
    memo = f'<p style="white-space:pre-wrap;margin:0 0 18px">{e(메모)}</p>' if 메모 else ''
    items = ''.join(f'<li>{e(n)}</li>' for n in 첨부이름)
    return f"""<div style="font-family:'Apple SD Gothic Neo','Malgun Gothic',sans-serif;color:#2b2118;line-height:1.6;max-width:560px">
<p style="margin:0 0 6px;font-size:13px;color:#8a6d3b">대구 체류관광 기획 · 최종 산출물</p>
<h2 style="margin:0 0 16px;font-size:20px">{e(코스이름)}</h2>
{memo}<p style="margin:0 0 6px">첨부한 파일</p><ul style="margin:0 0 18px;padding-left:20px">{items}</ul>
<p style="margin:0;font-size:13px;color:#6b5d4f">Word 파일은 Word나 한글(HWP)에서 열어 고칠 수 있어요. 웹 문서(.html)는 브라우저로 열고 인쇄 메뉴에서 PDF로 저장할 수 있어요.<br>식사는 개별 선택·개별 결제이며, 숙소·가격·판매 조건은 확정 전입니다.</p>
</div>"""


def _기본요청(키, body):
    req = urllib.request.Request(주소, data=json.dumps(body).encode(), method='POST', headers={
        'Authorization': f'Bearer {키}', 'Content-Type': 'application/json', 'User-Agent': 'haruharu-app'})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, json.loads(r.read() or b'null')
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b'null')
        except ValueError:
            return e.code, None
    except (urllib.error.URLError, TimeoutError, OSError):
        return 0, None


def 보내기(키, 보내는곳, 받는, 제목, html본문, 첨부, 요청=None):
    """첨부: [(파일이름, bytes)]. 성공하면 Resend 메일 id."""
    if not 키:
        raise 메일오류('메일 보내기가 아직 준비되지 않았어요. 서비스 관리자에게 알려 주세요. (관리자 확인: .env의 RESEND_API_KEY를 채운 뒤 서버 다시 켜기)')
    크기 = sum(len(b) for _, b in 첨부)
    if 크기 > 최대첨부:
        raise 메일오류(f'첨부 파일이 너무 커요({크기 / 1048576:.1f}MB, 최대 {최대첨부 // 1048576}MB). 큰 파일은 빼고 보내 주세요.')
    body = {'from': 보내는곳, 'to': 받는, 'subject': 제목, 'html': html본문,
            'attachments': [{'filename': n, 'content': base64.b64encode(b).decode()} for n, b in 첨부]}
    status, data = (요청 or _기본요청)(키, body)
    if status in (200, 201) and isinstance(data, dict) and data.get('id'):
        return data['id']
    msg = str((data or {}).get('message') or '') if isinstance(data, dict) else ''
    if status == 403 and 'domain is not verified' in msg:
        dom = 보내는곳.rsplit('@', 1)[-1].rstrip('>').strip()
        raise 메일오류(f'보내는 메일 주소 설정 때문에 보낼 수 없어요. 서비스 관리자에게 알려 주세요. (관리자 확인: 도메인 {dom}이 Resend에서 인증되지 않음. '
                    + ('gmail·naver 같은 무료 메일 주소는 보내는 주소로 쓸 수 없어요. RESEND_FROM을 비우면 시험 주소로 본인 메일에 보낼 수 있어요.)'
                       if dom in 무료메일 else 'Resend → Domains에서 도메인을 인증해 주세요.)'))
    if status == 403 and ('testing emails' in msg or 'verify a domain' in msg):
        raise 메일오류('지금은 시험 설정이라 관리자 본인 메일로만 보낼 수 있어요. 다른 사람에게 보내려면 서비스 관리자에게 알려 주세요. '
                    '(관리자 확인: Resend에서 도메인을 인증하고 RESEND_FROM 바꾸기)')
    안내 = {0: '메일 보내는 서비스에 연결하지 못했어요. 인터넷 연결을 확인하고 다시 보내 주세요.',
           401: '메일 보내기 설정이 맞지 않아요. 서비스 관리자에게 알려 주세요. (관리자 확인: RESEND_API_KEY)',
           403: '보내는 메일 주소 설정 때문에 보낼 수 없어요. 서비스 관리자에게 알려 주세요. (관리자 확인: Resend 도메인 인증·RESEND_FROM)',
           422: '메일을 보내지 못했어요. 받는 주소가 맞는지 확인해 주세요. 맞다면 서비스 관리자에게 알려 주세요. (관리자 확인: RESEND_FROM 모양)',
           429: '잠깐 사이 너무 많이 보냈어요. 1분쯤 뒤 다시 보내 주세요.'}.get(status)
    raise 메일오류(안내 or f'메일을 보내지 못했어요(응답 {status}). 잠시 뒤 다시 보내 주세요.')
