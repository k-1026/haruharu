"""명시적으로 실행할 때만 TMAP 보행자 경로안내로 장소 사이 걷는 시간을 모은다(12/01 사용자 결정: TMAP 자동 + 카카오맵 보충).

- 좌표는 검토를 통과한 값만 쓴다: 장소 CSV의 위도·경도(시설대표점), 없으면 지도_대표위치.json의 권역 중심(권역대표점).
- 직선거리 상한(기본 2km) 안의 장소 쌍만, 방향별로 묻는다. 사람이 확인한 수기 이동표에 같은 방향 구간이 있으면 묻지 않는다.
- 결과는 수기 이동표와 섞지 않고 별도 CSV에 '상태=API수집'으로 쌓는다. 사람이 확인하면 수기 이동표로 옮긴다.
- 길 모양은 보행경로 캐시(app/.cache/tmap-routes.json)에 함께 남아 지도 선에도 다시 쓰인다.
- API 키는 .env의 TMAP_APP_KEY에서 읽고 출력·기록하지 않는다. 보내는 것은 두 좌표뿐이다.

평소(12/02~): 코스를 만들거나 고쳐 저장하면 코스수집_뒤에서()가 그 코스에 필요한 구간만 묻는다.
예전 방식(모든 쌍 미리 모으기):
  python -m app.단계3_코스검토.보행시간수집 --전체 [--거리 2000] [--최대 600]
"""
import argparse
import csv
import math
import threading
import time
from datetime import date

from app.공통.설정 import 설정_읽기, 자료_파일
from app.단계3_코스검토.장소정보 import 장소_기본파일, 이동_기본파일, 대표위치, _이름
from app.단계3_코스검토.대중교통경로 import 직선거리, 대구범위

기본파일 = '이동시간_TMAP보행_중구동구_2026.csv'
열 = ['출발장소', '도착장소', '구간', '도보_분', '대중교통_분', '이용노선', '기준요일', '기준출발시각', '도구', '확인일', '상태', '비고',
     '출발좌표', '도착좌표', '좌표기준', 'API도보_m', '직선거리_m', '도보권장']
출처 = 'TMAP 보행자 경로안내'
분당m = 4000 / 60  # 성인 4km/h — 카카오맵 도보 안내와 같은 기준
비고 = ('TMAP 보행자 경로안내 자동 조회(searchOption 0 추천). 걷는 시간은 TMAP 경로 거리를 성인 4km/h(카카오맵 기준)로 나눠 분으로 올림 '
      '(TMAP 자체 시간은 사람 확인값보다 평균 2.5분 짧아서, 12/01 역방향 60쌍 비교 후 결정). '
      '출발·도착은 지도 대표점이라 실제 입구·횡단보도 대기·무장애는 반영 안 됨. 대중교통 미조회. 사람 확인 전. 역방향 추정 금지.')


def _csv(path):
    try:
        with open(path, encoding='utf-8-sig', newline='') as f:
            return list(csv.DictReader(f))
    except OSError:
        return []


def 파일():
    return 자료_파일(설정_읽기(), 'HARUHARU_TMAP_WALK_FILE', 기본파일)


def 장소점들():
    """[(장소명, [위도, 경도], 좌표기준)] — 검토된 좌표가 있는 장소만."""
    out = []
    for r in _csv(자료_파일(설정_읽기(), 'HARUHARU_PLACES_FILE', 장소_기본파일)):
        try:
            p = [float(r['위도']), float(r['경도'])]
            기준 = '시설대표점'
        except (KeyError, TypeError, ValueError):
            row = 대표위치(r.get('장소명', ''))
            p, 기준 = (row or {}).get('중심'), '권역대표점'
        if 대구범위(p):
            out.append((r['장소명'], list(p), 기준))
    return out


def 묻을쌍(점들, 사람행, 있는행, 거리=2000):
    사람 = {(_이름(r.get('출발장소')), _이름(r.get('도착장소'))) for r in 사람행 if r.get('상태') == '확인'}
    있음 = {(_이름(r.get('출발장소')), _이름(r.get('도착장소'))) for r in 있는행}
    쌍 = []
    for a, pa, ba in 점들:
        for b, pb, bb in 점들:
            키 = (_이름(a), _이름(b))
            if 키[0] == 키[1] or pa == pb or 키 in 사람 or 키 in 있음:
                continue
            m = 직선거리(pa, pb)
            if m <= 거리:
                쌍.append({'출발장소': a, '도착장소': b, '출발좌표': pa, '도착좌표': pb, '좌표기준': f'{ba} → {bb}', '직선거리_m': round(m)})
    return 쌍


def 행만들기(쌍, 길, 오늘=None):
    m = 길.get('distance')
    if not isinstance(m, (int, float)) or m <= 0:
        raise ValueError('TMAP 응답에 걷는 거리가 없어요.')
    분 = max(1, math.ceil(m / 분당m))
    return {**{k: '' for k in 열}, **쌍, '도보_분': 분, '도구': 출처, '확인일': 오늘 or date.today().isoformat(),
            '상태': 'API수집', '비고': 비고, 'API도보_m': m if m is not None else '',
            '출발좌표': str(쌍['출발좌표']), '도착좌표': str(쌍['도착좌표']), '도보권장': 'O' if 분 <= 20 else ''}


def 쓰기(path, rows):
    with open(path, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=열, lineterminator='\r\n')
        w.writeheader()
        w.writerows({k: r.get(k, '') for k in 열} for r in rows)


def 수집(거리=2000, 최대=600, 묻기=None, 쉬기=0.25, path=None):
    path = path or 파일()
    있는 = _csv(path)
    쌍 = 묻을쌍(장소점들(), _csv(자료_파일(설정_읽기(), 'HARUHARU_TRAVEL_FILE', 이동_기본파일)), 있는, 거리)[:최대]
    return _묻고쓰기(쌍, 있는, path, 묻기, 쉬기)


def _묻고쓰기(쌍, 있는, path, 묻기=None, 쉬기=0.25, 길파일=None):
    from app.단계3_코스검토.보행경로 import 보행경로
    새, 실패 = [], []
    for i, s in enumerate(쌍, 1):
        try:
            길 = 보행경로(tuple(s['출발좌표']), tuple(s['도착좌표']), 묻기=묻기, 저장파일=길파일)
            새.append(행만들기(s, 길))
        except Exception as e:  # 한 구간 실패로 전체를 멈추지 않는다. 키·주소는 출력하지 않는다.
            실패.append((s['출발장소'], s['도착장소'], type(e).__name__))
            if getattr(e, 'code', None) == 429:  # 하루 한도 초과: 남은 구간도 모두 거절되므로 바로 멈춘다
                실패 += [(x['출발장소'], x['도착장소'], '한도초과') for x in 쌍[i:]]
                break
        if i % 25 == 0 and 새:
            쓰기(path, 있는 + 새)  # 중간 저장
            print(f'{i}/{len(쌍)} 구간 조회', flush=True)
        if 쉬기:
            time.sleep(쉬기)
    if 새:  # 새로 받은 것이 없으면 파일을 다시 쓰지 않는다
        쓰기(path, 있는 + 새)
    return 새, 실패


_코스잠금 = threading.Lock()


def 코스쌍(courses, 반경=1500):
    """코스에 실제로 필요한 걷는 구간만 고른다(12/02 사용자 결정: 모든 쌍을 미리 모으지 않고 필요한 구간만 묻기).

    - 같은 날 이어지는 두 일정 사이
    - 점심·저녁 칸: 식사 기준 장소에서 반경 안 등록 식당 후보마다 '앞 일정 → 후보', '후보 → 다음 일정'
    이미 다른 자료(사람 확인 이동표·지도 길·저장 창구·TMAP 수집)로 시간을 알 수 있는 구간은 빼서 한도를 아낀다.
    """
    from app.단계3_코스검토 import 식사선택 as 식사
    from app.단계3_코스검토.장소정보 import 좌표, 장소찾기
    from app.단계3_코스검토.도로경로 import 거리 as 직선
    필요 = []
    for course in courses or []:
        rows = [r for r in (course or {}).get('칸목록') or [] if isinstance(r, dict) and r.get('장소명')]
        for i, row in enumerate(rows):
            prev = rows[i - 1] if i and rows[i - 1].get('일차') == row.get('일차') else None
            nxt = rows[i + 1] if i + 1 < len(rows) and rows[i + 1].get('일차') == row.get('일차') else None
            if prev:
                필요.append((prev['장소명'], row['장소명']))
            if row.get('시간칸') not in ('점심', '저녁') or not row.get('칸ID'):
                continue
            try:
                _, meal, _, _ = 식사._행(course, row['칸ID'])
                후보들 = 식사._등록후보(course, row, {})
            except (ValueError, KeyError):
                continue
            기준 = 식사.위치(meal.get('식사기준장소') or row['장소명'])
            for p in 후보들:
                pp = 식사.위치(p.get('장소명', ''))
                if not 기준 or not pp or 직선(기준, pp) > 반경:
                    continue
                if prev:
                    필요.append((prev['장소명'], p['장소명']))
                if nxt:
                    필요.append((p['장소명'], nxt['장소명']))
    쌍, 본 = [], set()
    for a, b in 필요:
        키 = (_이름(a), _이름(b))
        if 키 in 본 or 키[0] == 키[1]:
            continue
        본.add(키)
        pa, pb = 식사.위치(a), 식사.위치(b)
        if not 대구범위(pa) or not 대구범위(pb) or list(pa) == list(pb):
            continue
        if (식사.구간(a, b) or {}).get('분') is not None:
            continue
        기준 = lambda n: '시설대표점' if 좌표(n) else '권역대표점'
        정식 = lambda n: (장소찾기(n) or {}).get('장소명') or n  # '대구광역시 중구 ○○' 같은 긴 이름은 장소 목록 이름으로 저장
        쌍.append({'출발장소': 정식(a), '도착장소': 정식(b), '출발좌표': list(pa), '도착좌표': list(pb),
                  '좌표기준': f'{기준(a)} → {기준(b)}', '직선거리_m': round(직선거리(pa, pb))})
    return 쌍


def 코스수집(courses, 최대=80, 묻기=None, 쉬기=0.25, path=None, 길파일=None):
    """코스에 필요한데 아직 모르는 구간만 TMAP에 묻고 저장한다. 배포판·키 없음이면 묻지 않는다."""
    from app.단계3_코스검토 import 이동캐시
    설정 = 설정_읽기()
    if 묻기 is None and (not 이동캐시.자동계산(설정) or not 설정.get('TMAP_APP_KEY')):
        return [], []
    with _코스잠금:  # 같은 파일을 두 곳에서 동시에 다시 쓰지 않게 한 번에 하나만
        path = path or 파일()
        return _묻고쓰기(코스쌍(courses)[:최대], _csv(path), path, 묻기, 쉬기, 길파일)


def 코스수집_뒤에서(courses):
    """코스 저장 뒤 화면을 기다리게 하지 않도록 뒤쪽에서 돈다. 실패해도 코스 만들기는 멈추지 않는다."""
    import os
    if str(os.environ.get('HARUHARU_TMAP_COURSE_FILL', 'on')).strip().lower() in ('off', '0', 'false', 'no'):
        return  # 자동시험은 밖에 묻지 않는다(app/시험/__init__.py가 끈다)

    def 돌기():
        try:
            코스수집(courses)
        except Exception:
            pass
    threading.Thread(target=돌기, daemon=True).start()


def main():
    p = argparse.ArgumentParser(description='장소 사이 걷는 시간을 TMAP으로 수집. AI 호출 없음')
    p.add_argument('--거리', type=int, default=2000, help='직선거리 상한(m)')
    p.add_argument('--최대', type=int, default=600, help='이번에 물을 최대 구간 수')
    p.add_argument('--전체', action='store_true', help='(예전 방식) 2km 안 모든 장소 쌍을 미리 모으기. 평소에는 코스 저장 때 필요한 구간만 자동으로 묻는다')
    a = p.parse_args()
    if not a.전체:
        print('평소에는 코스를 만들거나 고칠 때 그 코스에 필요한 구간만 자동으로 묻습니다. 모든 쌍을 모으려면 --전체를 붙이세요.')
        return
    새, 실패 = 수집(a.거리, a.최대)
    print(f'새 구간 {len(새)}개 저장 · 실패 {len(실패)}개 → {파일()}')
    for x in 실패:
        print('  실패:', *x)


if __name__ == '__main__':
    main()
