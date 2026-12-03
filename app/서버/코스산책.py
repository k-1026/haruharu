"""같은 코스의 관광객용 걷기 미리보기. 저장·AI 실행 없음."""
import json


def 문서(일정, 저녁=None, 메모키='', 밤=None, 밤메모키='', 일본어=None, 언어키='', 점심=None, 언어들=None, 번역=None, 글자=None, 제목=None):
    # 12/02: 언어들 = 이 코스가 고른 화면 언어(한국어 + 1단계 언어), 번역 = {언어: {칸ID: 이름·소개}}, 글자 = {언어: 화면 고정 글자}.
    # 예전 '일본어' 인자도 받는다(번역에 ja가 없으면 일본어 인자를 쓴다).
    # 관광객 화면에는 내부 근거·검토 기록을 전달하지 않는다.
    keys=['순번','일차','장소명','표시명','시간칸','좌표','경로좌표','식사권역','이전연결없음','칸ID']
    rows=[{k:r[k] for k in keys if k in r} for r in 일정]
    for row,original in zip(rows,일정):
        row['시각']=original.get('시간표시') or original.get('시간칸') or '자유시간'
        area=original.get('권역표시') or {}
        row['권역표시']={k:area[k] for k in ['이름','중심'] if k in area}
        zone=original.get('자유권역') or {}
        row['자유권역']={k:zone[k] for k in ['이름','중심','반경m'] if k in zone}
        leg=original.get('다음이동') or {}
        row['다음이동']={k:leg[k] for k in ['도보분','대중교통분','도보기준분','노선'] if k in leg}
        intro=(original.get('장소안내') or {}).get('소개')
        if isinstance(intro,str) and intro.strip() and original.get('시간칸') not in ('점심','저녁'):row['소개']=intro.strip()
    # 3단계 하루 미리보기: 저녁 후보(직원 저장 순서)와 랜딩과 같은 기기 메모 키. 내부 근거는 넣지 않는다.
    payload=json.dumps({'일정':rows,'저녁':저녁 or [],'점심':점심 or [],'메모키':메모키,'밤':밤 or [],'밤메모키':밤메모키,'일본어':(번역 or {}).get('ja') or 일본어 or {},'언어키':언어키,
                      '언어들':언어들 or (['ko','ja'] if 일본어 else ['ko']),'번역':{**({'ja':일본어} if 일본어 else {}),**(번역 or {})},'글자':글자 or {},'제목':제목 or {}},ensure_ascii=False).replace('<','\\u003c')
    return ('''<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>하루 미리보기 · 하루하루</title><link rel="stylesheet" href="/plan/plan.css"><link rel="stylesheet" href="/plan/tour-map.css"></head>
<body class="tour-page day-preview"><header class="tour-header"><a id="tourBack" href="/tour">탑승권</a><b id="tourBrand"></b></header>
<main class="tour-main"><div class="tour-heading tk"><div class="tk-band"><b id="tourKind">하루 미리보기</b></div><div class="tk-body"><h1>하루 미리보기</h1><p>정류장을 넘기며 하루를 둘러봐요. 점심·저녁·밤은 여기서 골라 두세요.</p></div>
<div class="perf" aria-hidden="true"></div><nav id="tourDays" class="tour-days" aria-label="여행 날짜"></nav></div>
<section class="tour-map-panel" aria-label="하루 동선 지도"><div id="mapbox" class="tourist-map"></div><p class="tour-map-note">번호는 방문 순서예요. 캐릭터는 미리보기이고 현재 위치가 아니에요.</p></section>
<div class="tour-steps"><div id="tourTrack" class="tour-track" role="tablist" aria-label="오늘의 정류장"></div><div id="tourCaption" class="tour-caption" aria-live="polite"></div></div>
<section id="tourScene" class="tour-scene tk" aria-labelledby="tourTitle"><div class="tk-band"><b id="tourStep" class="tour-when"></b></div><div class="tk-body"><h2 id="tourTitle"></h2><p id="tourDescription"></p>
<div id="tourBubble" class="tour-bubble" hidden></div><div id="tourDinner" class="tour-dinner" hidden></div><p id="tourNight" class="tour-night" hidden></p><div id="tourNightPick" class="tour-dinner" hidden></div>
<div id="tourRest" class="tour-rest" hidden></div></div><div class="perf" aria-hidden="true"></div><div class="tk-stub"><div id="tourDirections" class="tour-directions" aria-label="실제 지도 길찾기"></div>
<div class="tour-nav"><button id="tourPrev" type="button">‹ 이전</button><button id="tourNext" type="button">다음 ›</button></div></div></section>
<section class="tour-share"><button id="tourShare" type="button">내 선택 공유하기</button><pre id="tourShareOut" hidden></pre><p id="tourShareMsg" role="status"></p></section>
<p class="tour-footnote">식사는 자유 선택·개별 결제예요. 선택은 이 휴대폰에만 메모로 남아요. 이 화면은 현재 위치를 추적하지 않아요.</p></main>
<script id="tourData" type="application/json">''' + payload + '''</script><script src="/plan/map-model.js"></script><script type="module" src="/plan/tour-map.js"></script></body></html>''').encode('utf-8')
