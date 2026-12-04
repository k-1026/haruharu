"""Groq(공개 AI 모델을 빠르게 돌려 주는 서비스. xAI의 Grok과 다름)를 SDK 없이 직접 부른다.

'AI 호출 → 도구 요청 해석·실행 → 결과를 대화에 붙여 다시 호출' 반복을 이 파일의 코드가 직접 한다.
표준 라이브러리(urllib)만 쓰고, 읽기 도구는 Gemini와 같은 제한된 조회 도구(저장소도구)를 쓴다.
"""
import json
import urllib.error
import urllib.request

from app.공통.제미나이자료 import 저장소도구

주소 = 'https://api.groq.com/openai/v1/chat/completions'
최대반복 = 21  # Gemini 자동 도구 호출 상한과 같게 둔다

_도구설명 = {
    'Read': ('read_repository_file', '저장소의 지침·조사자료 텍스트 파일 하나를 읽는다.',
             {'relative_path': {'type': 'string', 'description': '저장소 기준 경로. 예: 지침/README.md'}}, ['relative_path']),
    'Grep': ('search_repository_text', '지침·조사자료 파일에서 글자가 들어간 줄을 찾는다.',
             {'phrase': {'type': 'string', 'description': '찾을 글자(1~120자)'},
              'relative_path': {'type': 'string', 'description': '찾을 폴더나 파일. 기본 지침'}}, ['phrase']),
    'Glob': ('list_repository_files', '경로 패턴에 맞는 지침·조사자료 파일 목록을 준다.',
             {'pattern': {'type': 'string', 'description': '예: 지침/3_코스검토/*.md'}}, ['pattern']),
}


class Groq호출오류(RuntimeError):
    """Groq가 오류로 답했다. code에 HTTP 번호를 남겨 혼잡(429 등) 판정에 쓴다."""
    def __init__(self, code, 글):
        super().__init__(f'Groq 오류 {code}: {글}')
        self.code = code


def 도구목록(도구이름, root):
    """에이전트가 허락받은 도구만 (Groq에 보낼 설명, 이름→실제 함수)로 만든다."""
    함수들 = dict(zip(['Read', 'Grep', 'Glob'], 저장소도구(root)))
    설명, 실행표 = [], {}
    for 이름 in 도구이름:
        if 이름 not in _도구설명:
            continue
        함수명, 뜻, 칸, 필수 = _도구설명[이름]
        설명.append({'type': 'function', 'function': {
            'name': 함수명, 'description': 뜻,
            'parameters': {'type': 'object', 'properties': 칸, 'required': 필수}}})
        실행표[함수명] = 함수들[이름]
    return 설명, 실행표


def _보내기(본문, key, 제한초):
    요청 = urllib.request.Request(
        주소, data=json.dumps(본문, ensure_ascii=False).encode('utf-8'), method='POST',
        headers={'Authorization': f'Bearer {key}', 'Content-Type': 'application/json',
                 'User-Agent': 'haruharu-app'})
    try:
        with urllib.request.urlopen(요청, timeout=max(1, 제한초)) as 응답:
            return json.loads(응답.read().decode('utf-8'))
    except urllib.error.HTTPError as e:
        글 = e.read().decode('utf-8', errors='replace')[:300]
        raise Groq호출오류(e.code, 글) from None


def 도구_실행(실행표, 요청):
    """AI가 요청한 도구 하나를 실행하고 결과 글을 돌려준다. 잘못된 요청도 글로 알려 AI가 고치게 한다."""
    이름 = 요청['function']['name']
    if 이름 not in 실행표:
        return f'허락되지 않은 도구입니다: {이름}'
    try:
        인수 = json.loads(요청['function'].get('arguments') or '{}')
        return str(실행표[이름](**인수))
    except Exception as e:
        return f'도구 오류: {type(e).__name__}: {e}'


def 실행(지침, 입력, model, key, 도구이름, root, 제한초=120, 보내기=_보내기):
    """대화 기록(messages)을 코드가 직접 만들고 늘려 가며 반복한다. 최종 글을 돌려준다."""
    설명, 실행표 = 도구목록(도구이름, root)
    if 설명:
        지침 += '\n\n[도구 사용] 자료를 읽을 때만 주어진 도구를 쓴다. 최종 답은 도구 호출이 아니라 일반 글로 쓴다.'
    대화 = [{'role': 'system', 'content': 지침}, {'role': 'user', 'content': 입력}]
    for _ in range(최대반복):
        본문 = {'model': model, 'messages': 대화}
        if 설명:
            본문['tools'] = 설명
        try:
            답 = 보내기(본문, key, 제한초)['choices'][0]['message']
        except Groq호출오류 as e:
            # 모델이 목록에 없는 도구(예: 'JSON')를 부르면 Groq가 400 tool_use_failed로 막는다.
            # 이유를 대화에 적어 한 번 더 기회를 준다(반복 횟수 안에서).
            if e.code != 400 or 'tool_use_failed' not in str(e):
                raise
            대화.append({'role': 'user', 'content': '도구는 목록에 있는 것만 쓸 수 있다. 최종 답은 도구를 부르지 말고 일반 글(JSON이면 글 안에)로 써라.'})
            continue
        요청들 = 답.get('tool_calls') or []
        if not 요청들:
            글 = (답.get('content') or '').strip()
            if not 글:
                raise ValueError('Groq가 텍스트 결과를 반환하지 않았습니다.')
            return 글
        대화.append({'role': 'assistant', 'content': 답.get('content') or '', 'tool_calls': 요청들})
        for 요청 in 요청들:
            대화.append({'role': 'tool', 'tool_call_id': 요청['id'], 'content': 도구_실행(실행표, 요청)})
    raise ValueError(f'Groq가 도구를 {최대반복}번 넘게 요청해 멈췄습니다. 지침이나 입력을 줄여 보세요.')
