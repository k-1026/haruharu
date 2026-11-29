"""같은 코스의 관광객용 걷기 미리보기. 저장·AI 실행 없음."""
import json


def 문서(일정, 저녁=None, 메모키=''):
    # 관광객 화면에는 내부 근거·검토 기록을 전달하지 않는다.
    keys=['순번','일차','장소명','표시명','시간칸','좌표','경로좌표','식사권역','이전연결없음']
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
    payload=json.dumps({'일정':rows,'저녁':저녁 or [],'메모키':메모키},ensure_ascii=False).replace('<','\\u003c')
    return ('''<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>캐릭터와 코스 둘러보기</title><link rel="stylesheet" href="/plan/plan.css"><link rel="stylesheet" href="/plan/tour-map.css"></head>
<body class="tour-page"><header class="tour-header"><a id="tourBack" href="/tour">← 여행 안내</a><span>하루하루 · 대구 여행</span></header>
<main class="tour-main"><div class="tour-heading"><p class="tour-eyebrow">PORONG &amp; YEOUL</p><h1>우리 속도로, 대구 한 바퀴</h1><p>관광 구간을 캐릭터와 미리 둘러보세요. 실제 이동은 지도 앱에서 안내받을 수 있어요.</p></div>
<nav id="tourDays" class="tour-days" aria-label="여행 날짜"></nav><p id="tourMapLabel" class="tour-map-label"></p><div class="tour-actions tour-toolbar"><button id="tourPlay" type="button">이 관광 구간 재생</button><button id="tourPause" type="button" hidden>잠시 멈춤</button><button id="tourNext" type="button">다음 일정 보기</button></div><div class="tour-layout"><section class="tour-map-panel" aria-label="관광 동선 지도"><div id="mapbox" class="tourist-map"></div><p class="tour-map-note">번호는 방문 순서 · 영역은 점심 자유 권역 · 캐릭터는 코스 미리보기예요.</p></section>
<section class="tour-card" aria-labelledby="tourTitle"><p id="tourStep" class="tour-eyebrow"></p><h2 id="tourTitle"></h2><p id="tourDescription"></p>
<div id="tourRest" class="tour-rest" hidden><div class="rest-pair"><figure><img src="/랜딩_이미지/얼굴_포롱이.webp" alt="쉬고 있는 포롱이"><figcaption>포롱이</figcaption></figure><span aria-hidden="true">잠깐 쉬어가요</span><figure><img src="/랜딩_이미지/얼굴_여울이.webp" alt="쉬고 있는 여울이"><figcaption>여울이</figcaption></figure></div><p>우리도 잠깐 쉬어요. 다음 관광은 준비되면 이어서 볼 수 있어요.</p><button id="tourContinue" type="button">다음 관광부터 보기</button></div>
<div id="tourStatus" class="tour-status" role="status" aria-live="polite">지도를 준비하고 있어요.</div><progress id="tourProgress" max="1" value="0" aria-label="관광 구간 미리보기 진행" hidden></progress>
<div id="tourDirections" class="tour-directions" aria-label="실제 지도 길찾기"></div></section></div>
<details class="tour-itinerary"><summary>오늘의 전체 일정 보기</summary><nav id="tourStops" aria-label="방문 일정 선택"></nav></details>
<p class="tour-footnote">식사는 자유 선택·개별 결제예요. 식당 이용과 야간 기록은 별개이며, 이 화면은 현재 위치를 추적하지 않아요.</p></main>
<script id="tourData" type="application/json">''' + payload + '''</script><script src="/plan/map-model.js"></script><script type="module" src="/plan/tour-map.js"></script></body></html>''').encode('utf-8')
