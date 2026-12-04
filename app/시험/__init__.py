"""자동시험 전용 경로. 실행 코드와 시험 간 견본 모듈을 검색할 수 있게 한다.

저장소 루트에서: python -m unittest discover -s app -p 'test_*.py'
"""
from pathlib import Path
import os
import sys

# 코스 저장 때 필요한 걷는 구간을 뒤에서 TMAP에 묻는 기능은 시험 중에는 끈다(.env 키가 있어도 밖에 묻지 않게).
os.environ['HARUHARU_TMAP_COURSE_FILL'] = 'off'
# .env가 Supabase를 켜 두어도 시험 중에는 실제 Supabase에 읽고 쓰지 않는다(원격 시험은 설정을 따로 넣어 흉내 낸다).
os.environ['HARUHARU_STORE'] = '파일'

for 경로 in (Path(__file__).resolve().parents[2], Path(__file__).resolve().parents[1], Path(__file__).resolve().parent):
    if str(경로) not in sys.path:
        sys.path.insert(0, str(경로))
