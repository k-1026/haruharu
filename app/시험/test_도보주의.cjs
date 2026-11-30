const {test}=require('node:test'),assert=require('node:assert/strict');
const model=require('../담당자화면/map-model.js');

// 11/30: 낮 구간도 저녁 동선 기준과 같게 실제 도보 시간으로 판정한다.
test('도보 15분 이하는 표시하지 않고 16~20분은 주의, 20분 초과는 대중교통 확인',()=>{
  const foot=min=>({mode:'foot',durationSeconds:min*60});
  assert.equal(model.walkStage(foot(11)),null);
  assert.equal(model.walkStage(foot(15)),null);
  const c=model.walkStage(foot(16));
  assert.equal(c.단계,'주의');assert.equal(c.분,16);assert.match(c.안내,/지도 앱/);  // 원인과 다음 행동
  assert.equal(model.walkStage(foot(20)).단계,'주의');
  const o=model.walkStage(foot(21));
  assert.equal(o.단계,'대중교통 확인');assert.match(o.안내,/대중교통/);
});

test('대중교통·버스 구간과 시간 모름은 판정하지 않는다',()=>{
  assert.equal(model.walkStage({mode:'transit',durationSeconds:25*60}),null);
  assert.equal(model.walkStage({mode:'ride',durationSeconds:25*60}),null);
  assert.equal(model.walkStage({mode:'foot',durationSeconds:null}),null);
  assert.equal(model.walkStage(null),null);
});
