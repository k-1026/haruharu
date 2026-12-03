"""로컬 .env와 프로세스 환경변수에서 실행 설정을 읽는다. 비밀값은 출력하지 않는다."""
import os
from functools import lru_cache
from pathlib import Path
import re


프로젝트 = Path(__file__).resolve().parents[2]
설정이름 = {
    'AI_PROVIDER', 'GEMINI_API_KEY', 'GEMINI_API_KEY_2', 'GEMINI_MODEL', 'GEMINI_MODEL_2', 'GROQ_API_KEY', 'GROQ_MODEL', 'CLAUDE_MODEL', 'AI_TIMEOUT_SECONDS',
    'HARUHARU_DATA_DIR', 'HARUHARU_PLACES_FILE', 'HARUHARU_TRAVEL_FILE', 'HARUHARU_COURSE_CANDIDATES',
    'ODSAY_API_KEY', 'HARUHARU_TRANSIT_API_FILE', 'KAKAO_JS_KEY', 'KAKAO_REST_API_KEY', 'TMAP_APP_KEY',
    'HARUHARU_TRAVEL_AUTOCALC', 'HARUHARU_TRAVEL_STORE', 'SUPABASE_URL', 'SUPABASE_ANON_KEY', 'SUPABASE_SECRET_KEY', 'HARUHARU_STORE',
    'HARUHARU_ADMIN_PASSWORD', 'HARUHARU_SESSION_SECRET', 'HARUHARU_PUBLIC_HOST', 'RAILWAY_PUBLIC_DOMAIN',
    'INSTA_GITHUB_TOKEN', 'INSTA_GITHUB_REPO', 'RESEND_API_KEY', 'RESEND_FROM',
}


_env내용={}


def _env읽기(envfile):
    """.env 글자. 시각·크기가 같으면 전에 읽은 것을 다시 쓴다(화면 한 번에 수백 번 불려서)."""
    try:st=envfile.stat()
    except OSError:return None
    key=(str(envfile),st.st_mtime_ns,st.st_size)
    if key not in _env내용:
        if len(_env내용)>16:_env내용.clear()
        _env내용[key]=envfile.read_text(encoding='utf-8-sig')
    return _env내용[key]


def 설정_읽기(root=None, environ=None):
    root=Path(root) if root is not None else 프로젝트
    values={}
    text=_env읽기(root/'.env')
    if text is not None:
        for line in text.splitlines():
            line=line.strip()
            if not line or line.startswith('#'):continue
            if line.startswith('export '):line=line[7:].lstrip()
            name,separator,value=line.partition('=')
            name=name.strip()
            if not separator or not re.fullmatch(r'[A-Z][A-Z0-9_]*',name) or name not in 설정이름:continue
            value=value.strip()
            if len(value)>=2 and value[0]==value[-1] and value[0] in ('"',"'"):
                value=value[1:-1]
            else:
                value=value.split(' #',1)[0].strip()
            values[name]=value
    source=os.environ if environ is None else environ
    for name in 설정이름:
        if name in source:values[name]=source[name]
    return values


def 자료_경로(settings, root=None):
    root=Path(root) if root is not None else 프로젝트
    location=settings.get('HARUHARU_DATA_DIR') or 'research/data'
    return _경로풀기(str(root),location,os.getcwd())


@lru_cache(maxsize=64)
def _경로풀기(root, location, cwd):
    path=Path(location).expanduser()
    return (path if path.is_absolute() else Path(root)/path).resolve()


def 자료_파일(settings, name, default, root=None):
    filename=settings.get(name) or default
    if Path(filename).name!=filename or filename in ('.','..'):
        raise ValueError(f'{name}은 자료 폴더 안의 파일 이름만 지정하세요.')
    return 자료_경로(settings,root)/filename
