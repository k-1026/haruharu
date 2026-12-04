"""4단계: 저녁 식당 앞뒤 도보 이동시간을 미리 한꺼번에 계산해 저장 창구(이동캐시)에 넣는다.

- 대상: (낮 관광지 → 저녁 식당), (저녁 식당 → 밤 장소·저녁 실내 대안). 공식 이동표(CSV) 값이나 90일 안의 저장 값이 있으면 건너뛴다.
- 계산식은 저장 창구와 같다(OSM 거리÷4km/h×1.2). 결과는 사람 확인 전 임시 값이며 공식 CSV를 바꾸지 않는다.
- 배포판(HARUHARU_TRAVEL_AUTOCALC=off)에서는 실행하지 않는다. 로컬에서 돌려 저장 값을 만든 뒤 배포 저장소로 옮긴다.
- 실행: python -m app.단계3_코스검토.이동일괄계산 [--미리보기]
"""
import math
import sys
import time

from app.단계3_코스검토 import 이동캐시


def _칸(p):return str(p.get('코스칸') or '')


def 빈구간(장소들, 공식있음):
    낮=[p['장소명'] for p in 장소들 if _칸(p)=='낮']
    저녁=[p['장소명'] for p in 장소들 if '저녁' in _칸(p)]
    밤=[p['장소명'] for p in 장소들 if _칸(p)=='밤' or '실내' in _칸(p)]
    pairs=[(a,b) for a in 낮 for b in 저녁]+[(a,b) for a in 저녁 for b in 밤]
    return [(a,b) for a,b in pairs if a!=b and not 공식있음(a,b) and not 이동캐시.읽기(a,b,파일=이동캐시.기본파일)]


def 일괄계산(구간들, 위치, 수집, 설정=None, 쉬기=0.0, 알림=None):
    if not 이동캐시.자동계산(설정 or {}):
        raise ValueError('이 환경은 자동 이동시간 계산이 꺼져 있어요(HARUHARU_TRAVEL_AUTOCALC=off).')
    from app.단계3_코스검토.도로경로 import 키
    요약={'계산':0,'위치없음':0,'실패':0}
    for n,(a,b) in enumerate(구간들,1):
        pa,pb=위치(a),위치(b)
        if not pa or not pb:요약['위치없음']+=1;continue
        try:
            route=수집([{'일차':1,'좌표':list(pa)},{'일차':1,'좌표':list(pb)}],{'routes':{}},쉬기=0,시간보완=True)['routes'].get(키(pa,pb)) or {}
            meters=route.get('distance')
            if isinstance(meters,(int,float)) and meters>0 and 이동캐시.쓰기(a,b,math.ceil(meters/(4000/60)*1.2),meters,파일=이동캐시.기본파일):요약['계산']+=1
            else:요약['실패']+=1
        except Exception:요약['실패']+=1
        if 알림:알림(n,len(구간들),a,b)
        if 쉬기:time.sleep(쉬기)
    return 요약


def main(argv=None):
    from app.단계3_코스검토.장소정보 import 장소목록, 이동안내, 설정_읽기
    from app.단계3_코스검토.식사선택 import 위치
    from app.단계3_코스검토.도로경로 import 경로수집
    argv=sys.argv[1:] if argv is None else argv
    pairs=빈구간(장소목록(),공식있음=lambda a,b:bool((이동안내(a,b) or {}).get('도보분')))
    print(f'비어 있는 구간 {len(pairs)}개')
    if '--미리보기' in argv:
        for a,b in pairs:print(f'  {a} → {b}')
        return 0
    요약=일괄계산(pairs,위치=위치,수집=경로수집,설정=설정_읽기(),쉬기=1.1,
               알림=lambda n,t,a,b:print(f'  [{n}/{t}] {a} → {b}'))
    print(f"계산 {요약['계산']} · 위치 없음 {요약['위치없음']} · 실패 {요약['실패']}")
    return 0


if __name__=='__main__':sys.exit(main())
