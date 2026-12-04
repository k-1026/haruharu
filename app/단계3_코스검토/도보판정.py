"""저녁→밤 도보 이동 3단계 판정. 결정사항 2차 결정 1항(2026-11-29): 15분 이하 통과,
20분까지 주의(가족은 경고), 초과는 대중교통 확인. 묶음은 가장 먼 후보 기준이며 미확인이 섞이면 통과로 보지 않는다."""
import math

통과분=15
주의분=20
_기호={'통과':'✅','주의':'△','경고':'⚠️','대중교통 확인 필요':'⚠️','미확인':'?'}


def _분(value):
    if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value) or value<0:return None
    return value


def 도보판정(분,가족=False):
    m=_분(분)
    if m is None:단계,문구='미확인','이동시간 미확인'
    elif m<=통과분:단계,문구='통과',f'걸어서 {m}분'
    elif m<=주의분:
        단계,문구=('경고',f'걸어서 {m}분 · 가족에게는 먼 거리') if 가족 else ('주의',f'걸어서 {m}분 · 조금 걸어요')
    else:단계,문구='대중교통 확인 필요',f'걸어서 {m}분 · 대중교통 확인 필요'
    return {'분':m,'단계':단계,'기호':_기호[단계],'문구':문구}


def 묶음판정(후보분,가족=False):
    후보={name:도보판정(m,가족) for name,m in 후보분.items()}
    known={name:r['분'] for name,r in 후보.items() if r['분'] is not None}
    미확인=[name for name,r in 후보.items() if r['분'] is None]
    if known:
        far=max(known,key=known.get)
        단계=후보[far]['단계']
        if 미확인 and 단계=='통과':단계='미확인'
        최대=known[far]
    else:far,최대,단계=None,None,'미확인'
    return {'단계':단계,'기호':_기호[단계],'최대분':최대,'가장먼후보':far,'미확인후보':미확인,'후보':후보}
