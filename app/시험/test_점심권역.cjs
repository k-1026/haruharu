const {test}=require('node:test'),assert=require('node:assert/strict');
const model=require('../담당자화면/map-model.js');
const stops=()=>[
 {순번:1,일차:1,시간칸:'낮',장소명:'앞 관광',좌표:[35.8,128.6]},
 {순번:2,일차:1,시간칸:'점심',장소명:'점심 자유시간',자유권역:{이름:'앞 관광 주변',중심:[35.801,128.601],반경m:500}},
 {순번:3,일차:1,시간칸:'낮',장소명:'뒤 관광',좌표:[35.81,128.61]}];
test('기획자 점심은 자유 권역이고 연결점선을 실제 이동 구간에 넣지 않는다',()=>{
 const rows=stops(),before=structuredClone(rows),data=model.model(rows,{planner:true});
 assert.equal(data.freeAreas.length,1);assert.equal(data.freeLinks.length,2);
 assert.equal(data.legs.length,0);assert.equal(data.areas.length,0);
 assert.equal(data.freeLinks[0].label,'자유식 연결 · 실제 경로 아님');
 assert.deepEqual(rows,before);
});
test('관광객 기본 모델과 재생 경로에는 새 자유 권역이나 연결을 추가하지 않는다',()=>{
 const data=model.model(stops());
 assert.equal(data.entries[1].point,null);assert.equal(data.legs.length,0);
 assert.equal((data.freeLinks||[]).length,0);assert.equal((data.freeAreas||[]).length,0);
});
test('날짜를 넘거나 숙소 위치가 없으면 자유 연결을 만들지 않는다',()=>{
 const rows=stops();rows[2].일차=2;
 assert.equal(model.model(rows,{planner:true}).freeLinks.length,0);
});
