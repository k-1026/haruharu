"""기록을 읽고 쓰는 단 하나의 창구.

파일(app/runs 등)에 저장한다. HARUHARU_STORE=supabase로 켜 두면 runs 안 파일은 Supabase에도 복사한다
(원격보관.py · 설계도: inventory/구현계획/Vercel_Supabase_데이터설계_초안_1201.md 6절).
다른 파일은 open()/write_text()/json.dump()로 직접 쓰지 말고 여기 함수를 쓴다.
"""
import json
import os
from pathlib import Path



def _준비(path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def 쓰기_바이트(path, 값, 안전=True):
    """파일 내용을 그대로 저장한다(업로드 원본 등). 나중에 Supabase Storage로 간다."""
    path = _준비(path)
    if not 안전:
        path.write_bytes(값)
    else:
        tmp = path.with_name(path.name + f'.{os.getpid()}.tmp')
        try:
            tmp.write_bytes(값)
            from app.공통.파일쓰기 import 바꿔쓰기
            바꿔쓰기(tmp, path)
        finally:
            if tmp.exists():
                tmp.unlink()
    from app.공통 import 원격보관
    원격보관.알림(path)  # 꺼져 있거나 runs 밖이면 아무것도 안 함
    return path


def 쓰기_글(path, 글, 안전=True):
    """글을 저장한다. 안전=True면 임시 파일에 다 쓴 뒤 바꿔 넣어, 읽는 쪽이 반쯤 쓴 파일을 보지 않게 한다."""
    return 쓰기_바이트(path, 글.encode('utf-8'), 안전)


def 쓰기_json(path, 값, 안전=True):
    return 쓰기_글(path, json.dumps(값, ensure_ascii=False, indent=2), 안전)


def 읽기_바이트(path):
    return Path(path).read_bytes()


def 읽기_글(path, 기본=None):
    path = Path(path)
    if 기본 is not None and not path.exists():
        return 기본
    return path.read_text(encoding='utf-8')


def 읽기_json(path, 기본=None):
    path = Path(path)
    if 기본 is not None and not path.exists():
        return 기본
    return json.loads(path.read_text(encoding='utf-8'))


def 있음(path):
    return Path(path).exists()
