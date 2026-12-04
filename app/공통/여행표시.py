"""저장된 계획은 보존하고 여행 화면에 쓸 시간대·외부 길찾기를 만든다."""
import html
import re
from urllib.parse import quote


def 시간표시(row):
    raw=row.get('시각') or {}
    value=str(raw.get('값') or '') if isinstance(raw,dict) else str(raw)
    kind=raw.get('종류') if isinstance(raw,dict) else row.get('시각종류')
    if kind=='확정':value=re.sub(r' · 고정$','',value)
    if kind=='확정' and re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',value):
        return value+' · 고정'
    slot=row.get('시간칸','')
    if slot=='낮':
        hour=re.match(r'(\d{1,2}):',value)
        return '오후' if hour and int(hour[1])>=12 else '낮'
    return {'낮오후':'오후','2일차오전':'오전'}.get(slot,slot) or '자유시간'


def 시각보강(bundle,course):
    """구형 공개 묶음도 원본 확정 코스의 시각 종류로만 보강한다."""
    rows={(r.get('안','공통'),r.get('칸ID')):r for r in course.get('칸목록',[])}
    for row in bundle.get('시간표',[]):
        source=rows.get((row.get('안','공통'),row.get('칸ID')),{}).get('시각') or {}
        if isinstance(source,dict):
            row['시각종류']=source.get('종류')
            if source.get('값'):row['시각']=source['값']


def 길찾기(a,pa,b,pb,mode='traffic'):
    def valid(p):
        return (isinstance(p,(list,tuple)) and len(p)==2
                and all(type(n) in (int,float) for n in p)
                and -90<=p[0]<=90 and -180<=p[1]<=180)
    if not valid(pa) or not valid(pb):return None
    def point(name,p):return quote(str(name),safe='')+f',{p[0]},{p[1]}'
    web_mode='walk' if mode=='foot' else mode
    return f'https://map.kakao.com/link/by/{web_mode}/'+point(a,pa)+'/'+point(b,pb)


네이버앱이름='haruharu'


def 네이버길찾기(a,pa,b,pb,mode='traffic'):
    """11/30: 관광객 화면은 네이버지도 앱(nmap:// 공식 연결, appname 필수)으로 연다. 앱이 없을 때는 카카오 웹(길찾기)을 함께 둔다."""
    if not 길찾기(a,pa,b,pb,mode):return None
    from urllib.parse import urlencode
    q={'slat':pa[0],'slng':pa[1],'sname':str(a),'dlat':pb[0],'dlng':pb[1],'dname':str(b),'appname':네이버앱이름}
    return 'nmap://route/'+('walk' if mode=='foot' else 'public')+'?'+urlencode(q,quote_via=quote)


def 이동목록(course):
    from app.단계3_코스검토.장소정보 import 좌표, 대표위치, 이동안내
    rows=course.get('칸목록',[]);result=[]
    for a,b in zip(rows,rows[1:]):
        if a.get('일차')!=b.get('일차'):continue
        if any(r.get('시간칸') in ['점심','저녁','숙박','2일차오전'] for r in [a,b]):continue
        start,end=a.get('장소명',''),b.get('장소명','')
        pa,pb=좌표(start),좌표(end)
        ra,rb=대표위치(start),대표위치(end)
        pa=pa or (ra or {}).get('중심');pb=pb or (rb or {}).get('중심')
        url=길찾기(start,pa,end,pb)
        if not url:continue
        leg=이동안내(start,end) or {}
        # 사람 확인 전 ODsay 수집·직선거리 추정값은 담당자 화면 참고용이라 구매자 안내에 내보내지 않는다.
        if leg.get('상태') in ('API수집','도보추정'):leg={}
        result.append({'출발':start,'도착':end,'일차':a.get('일차',1),
                       '대표위치':bool(ra or rb),
                       '노선':leg.get('노선',''),'출처':leg.get('출처',''),'확인일':leg.get('확인일',''),
                       '대중교통분':leg.get('대중교통분'),'도보분':leg.get('도보분'),
                       '대중교통길찾기':url,'도보길찾기':길찾기(start,pa,end,pb,'foot'),
                       '네이버대중교통':네이버길찾기(start,pa,end,pb),'네이버도보':네이버길찾기(start,pa,end,pb,'foot')})
    return result


def 이동영역(course):
    """관광객 안내의 구간별 이동 카드. 12/02: 고정 글자에 data-tr(한국어 원문 열쇠), 장소 이름에 data-pl을 달아
    랜딩 화면이 언어를 바꿀 때 함께 바꾼다(번역은 화면낱말표 '랜딩' 묶음). 노선·출처·날짜 같은 자료 값은 그대로 둔다."""
    esc=lambda s:html.escape(str(s or ''),quote=True)
    tr=lambda key,text=None:'<span data-tr="'+esc(key)+'">'+esc(text if text is not None else key)+'</span>'
    pl=lambda name:'<span data-pl="'+esc(name)+'">'+esc(name)+'</span>'
    cards=[]
    for leg in 이동목록(course):
        route=esc(leg['노선']) if leg['노선'] and leg['출처'] and leg['확인일'] else tr('노선 상세는 지도에서 확인하세요.')
        date=('<small>'+tr('보유 이동표')+' · '+esc(leg['출처'])+' · '+tr('확인#이동표','확인')+' '+esc(leg['확인일'])+'</small>') if leg['확인일'] else ''
        area='<small>'+tr('권역 대표 위치 기준 · 실제 입구와 다를 수 있습니다.')+'</small>' if leg['대표위치'] else ''
        cards.append('<article><h3>'+pl(leg['출발'])+' → '+pl(leg['도착'])+'</h3><p>'+route+'</p>'+date+area+
                     '<p>'+tr('네이버지도:')+' <a rel="noopener" href="'+esc(leg['네이버대중교통'])+'">'+tr('대중교통 길찾기 ↗')+'</a> · '+
                     '<a rel="noopener" href="'+esc(leg['네이버도보'])+'">'+tr('도보 길찾기 ↗')+'</a></p>'+
                     '<p><small>'+tr('앱이 없으면 웹 지도:')+' <a target="_blank" rel="noopener" href="'+esc(leg['대중교통길찾기'])+'">'+tr('대중교통')+'</a> · '+
                     '<a target="_blank" rel="noopener" href="'+esc(leg['도보길찾기'])+'">'+tr('도보')+'</a></small></p></article>')
    return ('<section id="transport"><h2>'+tr('구간별 이동 안내')+'</h2><p>'+tr('보유 자료의 노선 참고 정보입니다. 탑승 정류장·방향·버스 번호·배차는 출발할 때 지도에서 다시 확인하세요. 자유 식사와 숙소 이동은 실제 목적지를 정한 뒤 확인하세요.')+'</p>'+
            # 11/30 랜딩 길이 줄이기: 구간 카드는 접어 두고 누르면 펼친다.
            ('<details><summary><span data-tr="구간 {n}개 펼쳐 보기" data-n="'+str(len(cards))+'">구간 '+str(len(cards))+'개 펼쳐 보기</span></summary>'+''.join(cards)+'</details>' if cards
             else '<p>'+tr('연결 가능한 장소 구간이 없습니다. 장소 카드의 지도에서 목적지를 확인하세요.')+'</p>')+
            '<style>#transport{scroll-margin-top:70px;overflow-wrap:anywhere}#transport article{border:1px solid #e8dfd0;padding:14px;border-radius:12px;margin:12px 0}#transport h3{font-size:16px}#transport a{display:inline-block;padding:10px 0}#transport small{display:block}#transport summary{cursor:pointer;font-weight:700;padding:10px 0}</style></section>')
