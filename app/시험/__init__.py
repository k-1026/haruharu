"""자동시험 전용 경로. 실행 코드와 시험 간 견본 모듈을 검색할 수 있게 한다.

저장소 루트에서: python -m unittest discover -s app -p 'test_*.py'
"""
from pathlib import Path
import os
import sys

# 12/1: 자동 시험은 위키미디어에 사진을 묻지 않는다(사진찾기.py). 저장된 사진만 쓴다.
os.environ.setdefault('HARUHARU_PHOTO_SEARCH', '0')

for 경로 in (Path(__file__).resolve().parents[2], Path(__file__).resolve().parents[1], Path(__file__).resolve().parent):
    if str(경로) not in sys.path:
        sys.path.insert(0, str(경로))
