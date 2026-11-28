"""같은 코스의 관광객용 걷기 미리보기. 저장·AI 실행 없음."""
import json


def 문서(일정):
    # 관광객 화면에는 내부 근거·검토 기록을 전달하지 않는다.
    keys=['순번','일차','장소명','표시명','시간칸','좌표','경로좌표','식사권역','이전연결없음']
    rows=[{k:r[k] for k in keys if k in r} for r in 일정]
    for row,original in zip(rows,일정):
        row['시각']=original.get('시간표시') or original.get('시간칸') or '자유시간'
        area=original.get('권역표시') or {}
        row['권역표시']={k:area[k] for k in ['이름','중심'] if k in area}
        leg=original.get('다음이동') or {}
        row['다음이동']={k:leg[k] for k in ['도보분','대중교통분','도보기준분','노선'] if k in leg}
    payload=json.dumps(rows,ensure_ascii=False).replace('<','\\u003c')
    return ('''<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>캐릭터와 코스 둘러보기</title><link rel="stylesheet" href="/plan/plan.css">
<style>body{padding:16px;background:#fff9ef;color:#292724;font-family:Malgun Gothic,sans-serif}#mapbox{position:relative;min-height:500px}.map3d-stage{position:relative;height:65vh;min-height:360px;border-radius:16px}.map3d-tools{flex-wrap:wrap;margin:12px 0}.map3d-tools button,body>button{border:1px solid #eadfcd;background:#fff;padding:10px;border-radius:9px}h1{font-size:24px}.map3d-hud{bottom:16px;width:85%;max-width:500px}.map3d-hud strong,.map3d-hud span{display:block}.map3d-label{max-width:190px;background:#fff9ef;border-radius:8px;padding:6px}</style>
<style>.map3d-hud{padding:8px;max-width:420px;font-size:12px}.map3d-hud strong{font-size:14px;line-height:1.5}.map3d-hud strong span{display:inline}.map3d-hud small{display:block}.map3d-hud em{font-size:11px}.map3d-hud progress{display:block;width:100%}</style>
<h1>캐릭터와 코스 둘러보기</h1><p>코스 미리보기 · 실제 위치나 실시간 길안내가 아닙니다. 식사는 권역 기준으로 표시합니다.</p>
<button onclick="history.back()">← 돌아가기</button><div id="mapbox"></div>
<script src="/plan/map-model.js"></script><script type="module">
import {mount} from '/plan/three-map.js';
mount(document.getElementById('mapbox'),''' + payload + ''').catch(()=>{document.getElementById('mapbox').textContent='지도를 불러오지 못했습니다. 다시 열어 주세요.'});
</script></html>''').encode('utf-8')
