const {test}=require('node:test'),assert=require('node:assert/strict');
const edit=require('../담당자화면/편집.js');
const display=require('../담당자화면/plan.js'),model=require('../담당자화면/map-model.js');

function personalFixture(version=2,ready=true){
 const stops=[{순번:1,칸ID:'a',일차:1,장소명:'앞',시각:'11:00',좌표:[35.87,128.58]},
 {순번:2,칸ID:'m',일차:1,장소명:'기준점',시간칸:'점심',식사권역:true,시각:'12:00',종료시각:'13:00',머무는시간:60},
 {순번:3,칸ID:'b',일차:1,장소명:'뒤',시각:'13:30',좌표:[35.87,128.61]}];
 const candidate={장소명:'식당B',이름:'식당B',좌표:[35.87,128.60],선택가능:ready,반영가능:true,오류:[],확인필요:ready?[]:['방문일 미정'],
 후보이동:[{출발:'앞',도착:'식당B',분:10,경로:[[35.87,128.58],[35.87,128.6]]},{출발:'식당B',도착:'뒤',분:12,경로:[[35.87,128.6],[35.87,128.61]]}]};
 return {형식버전:1,코스키:'r/01/t',안id:'A',버전:version,일정:stops,식사묶음:[{칸ID:'m',공개준비:ready,후보:[candidate]}]};
}
function memoryStorage(){const values=new Map();return {getItem:k=>values.get(k)??null,setItem:(k,v)=>values.set(k,v)};}

function dinner(extra={}){
 const leg=(n,to,m,단계)=>({출발:n,도착:to,분:m,판정:{단계}});
 const c=[
  {장소명:'원주통닭 (치킨 옵션)',이름:'원주통닭',치킨:true,운영시간:'11:00-22:00',휴무:'월',오류:[],후보이동:[leg('김광석길','원주통닭 (치킨 옵션)',12,'통과'),leg('원주통닭 (치킨 옵션)','동성로거리',8,'통과')]},
  {장소명:'국일따로국밥',이름:'국일<따로>국밥',오류:[],후보이동:[leg('김광석길','국일따로국밥',18,'주의'),leg('국일따로국밥','동성로거리',3,'통과')]},
  {장소명:'봉산찜갈비',이름:'봉산찜갈비',오류:['식사 시간과 영업시간 충돌'],후보이동:[leg('김광석길','봉산찜갈비',9,'통과'),leg('봉산찜갈비','동성로거리',22,'대중교통 확인 필요')]},
  {장소명:'삼덕통닭 동성로점 (치킨 옵션)',이름:'삼덕통닭 동성로점',치킨:true,오류:[],후보이동:[leg('김광석길','삼덕통닭 동성로점 (치킨 옵션)',10,'통과'),leg('삼덕통닭 동성로점 (치킨 옵션)','동성로거리',15,'통과')]}];
 return {일차:1,시간칸:'저녁',식사권역:true,다음일정:'동성로거리',제안후보:['원주통닭 (치킨 옵션)','국일따로국밥','봉산찜갈비'],식당후보:c,...extra};
}
test('저녁 검토 표의 앞 일정 칸에 대중교통 시간을 보여 주고 사람 확인 전 값은 확인 전으로 표시한다',()=>{
 const s=dinner();
 s.식당후보[0].이동={대중교통분:14,상태:'확인',노선:'410'};
 s.식당후보[1].이동={대중교통분:16,상태:'API수집',출처:'ODsay API'};
 s.식당후보[2].이동={도보분:5,상태:'도보추정'};
 const html=display.장소패널(s);
 const row=i=>html.split('data-meal-row="'+i+'"')[1].split('</li>')[0];
 assert.match(row(0),/대중교통 14분/);assert.doesNotMatch(row(0),/확인 전/);
 assert.match(row(1),/대중교통 16분/);assert.match(row(1),/확인 전/);
 assert.doesNotMatch(row(2),/대중교통 \d+분/);
 // 판정 색은 도보 기준 그대로(대중교통 값이 통과·주의를 바꾸지 않는다)
 assert.match(row(1),/class="mv warn"/);
});
test('저녁 검토 패널은 관광객에게 보일 순서대로 줄을 그리고 뺀 후보를 다시 넣기로 보여 준다',()=>{
 const html=display.장소패널(dinner());
 const rows=[...html.matchAll(/data-meal-row="(\d+)"/g)].map(m=>m[1]);
 assert.deepEqual(rows,['0','1','2']);
 assert.match(html,/대구 치킨<\/span>원주통닭/);
 assert.match(html,/관광객에게 안 보여요/);
 assert.match(html,/data-meal-restore="3"/);
 assert.match(html,/국일&lt;따로&gt;국밥/);assert.doesNotMatch(html,/국일<따로>/);
 assert.match(html,/id="mealBundleSave" hidden/);
 assert.doesNotMatch(html,/data-meal-option|meal-customize|직원용 미리보기/);
});
test('임시 순서는 저장·제안보다 우선하고 변경이 있으면 저장 버튼을 보여 준다',()=>{
 const html=display.장소패널(dinner({임시선택:['국일따로국밥','원주통닭 (치킨 옵션)'],저장후보:['원주통닭 (치킨 옵션)','봉산찜갈비']}));
 assert.deepEqual([...html.matchAll(/data-meal-row="(\d+)"/g)].map(m=>m[1]),['1','0']);
 assert.doesNotMatch(html,/id="mealBundleSave" hidden/);
});
test('묶음 판정은 보여 줄 후보 중 다음 일정까지 가장 먼 후보로 한다',()=>{
 const s=dinner();
 let r=display.묶음판정(s.식당후보,['원주통닭 (치킨 옵션)','국일따로국밥','봉산찜갈비','삼덕통닭 동성로점 (치킨 옵션)'],'동성로거리');
 assert.deepEqual([r.단계,r.최대분,r.가장먼후보],['통과',15,'삼덕통닭 동성로점 (치킨 옵션)']);
 const far={...s.식당후보[1],후보이동:[s.식당후보[1].후보이동[0],{출발:'국일따로국밥',도착:'동성로거리',분:24}]};
 r=display.묶음판정([s.식당후보[0],far],['원주통닭 (치킨 옵션)','국일따로국밥'],'동성로거리');
 assert.equal(r.단계,'대중교통 확인 필요');
 const unknown={...s.식당후보[1],후보이동:[s.식당후보[1].후보이동[0]]};
 r=display.묶음판정([s.식당후보[0],unknown],['원주통닭 (치킨 옵션)','국일따로국밥'],'동성로거리');
 assert.equal(r.단계,'미확인');assert.deepEqual(r.미확인후보,['국일따로국밥']);
 r=display.묶음판정(s.식당후보,['봉산찜갈비'],'동성로거리');
 assert.equal(r.단계,'없음');
 assert.match(display.장소패널(dinner({제안후보:['국일따로국밥']})),/치킨 후보가 없어요/);
});
test('지도 길찾기는 동일 날짜의 실제 좌표를 쓰고 자유식·미정 숙소는 제외한다',()=>{
 const a={일차:1,시간칸:'낮',장소명:'출발/장소',좌표:[35.8,128.6]},b={일차:1,시간칸:'밤',장소명:'도착',좌표:[35.9,128.7]};
 assert.ok(model.directions(a,b).includes('/link/by/traffic/'+encodeURIComponent('출발/장소')));
 assert.equal(model.directions(a,{...b,일차:2}),null);
 assert.equal(model.directions(a,{...b,시간칸:'점심'}),null);
 assert.equal(model.directions(a,{...b,좌표:null}),null);
});

test('관광객 선택은 기기별로 분리하고 새로 열어도 복원하며 공통 일정은 수정하지 않는다',()=>{
 const pack=personalFixture(),before=structuredClone(pack),store=memoryStorage();
 const a=model.personalMeals(pack,store),b=model.personalMeals(pack,memoryStorage());
 const chosen=a.select('m','식당B');
 assert.equal(chosen.선택.m,'식당B');assert.equal(chosen.일정[1].장소명,'식당B');
 assert.equal(chosen.일정[1].시각,'12:00');assert.equal(chosen.일정[1].종료시각,'13:00');
 assert.equal(model.label(chosen.일정[1]),'내 점심 · 식당B');
 assert.equal(chosen.일정[0].다음이동.도보분,10);assert.equal(chosen.일정[1].다음이동.도보분,12);
 assert.deepEqual(chosen.일정[2],before.일정[2]);assert.deepEqual(pack,before);
 assert.equal(b.snapshot().선택.m,undefined);
 assert.equal(model.personalMeals(pack,store).snapshot().선택.m,'식당B');
 assert.equal(model.personalMeals(personalFixture(3),store).snapshot().선택.m,undefined);
 a.clear('m');assert.deepEqual(a.snapshot().일정,pack.일정);
});

test('관광객 개인 선택은 식당 이름과 변경 전후 이동시간을 바로 설명한다',()=>{
 const c={장소명:'대백<img>',이름:'대백<img>',기존이동:[{분:27}],후보이동:[{출발:'김광석길',도착:'대백<img>',분:10}]};
 const html=display.개인식사안내(c);
 assert.match(html,/내 점심/);assert.match(html,/27분 → 10분/);assert.match(html,/17분 감소/);
 assert.match(html,/나머지 일정/);assert.ok(!html.includes('<img>'));assert.match(html,/&lt;img&gt;/);
});

test('관광객은 미검증·미등록 후보를 선택할 수 없고 직원의 비공개 미리보기만 별도로 허용한다',()=>{
 const pack=personalFixture(2,false),store=memoryStorage();
 assert.throws(()=>model.personalMeals(pack,store).select('m','식당B'),/확인/);
 assert.throws(()=>model.personalMeals(pack,store).select('m','임의식당'),/후보/);
 assert.equal(model.personalMeals(pack,store,{preview:true}).select('m','식당B').선택.m,'식당B');
 assert.equal(model.personalMeals(pack,store).snapshot().선택.m,undefined);
 pack.식사묶음[0].후보[0].오류=['다음 일정 충돌'];
 assert.throws(()=>model.personalMeals(pack,store,{preview:true}).select('m','식당B'),/충돌/);
});

test('직원 점심 패널은 과거 저장 식당이 있어도 그것을 쓰지 않고 점심 고르기로 표시한다',()=>{
 const html=display.장소패널({일차:1,시간칸:'점심',식사권역:true,저장후보:['식당B'],식당후보:[{장소명:'식당B',이름:'식당B'}]});
 assert.match(html,/점심 고르기/);assert.doesNotMatch(html,/data-meal-option|후보 묶음 저장|식당B/);
 const preview=display.식사비교({시간칸:'점심',반영가능:true,확인필요:['방문일 미정']});
 assert.doesNotMatch(preview,/이 후보로 반영|mealAcknowledge/);
});
test('식사 비교는 앞뒤 시간·차이·불가 사유를 표시하고 단일 식당 반영 버튼을 만들지 않는다',()=>{
 const value={장소명:'식당<img>',시간칸:'저녁',반영가능:true,확인필요:['방문일 미정'],오류:[],기존이동:[{출발:'앞',도착:'옛 식당',분:8},{출발:'옛 식당',도착:'뒤',분:12}],후보이동:[{출발:'앞',도착:'새 식당',분:10},{출발:'새 식당',도착:'뒤',분:9}]};
 const html=display.식사비교(value);for(const t of ['기존','후보','8분','10분','12분','9분','방문일 미정'])assert.ok(html.includes(t),t);
 assert.doesNotMatch(html,/이 후보로 반영|mealApply|mealAcknowledge/);
 assert.ok(!html.includes('<img>'));assert.ok(html.includes('&lt;img&gt;'));
 assert.match(display.식사비교({...value,반영가능:false,오류:['다음 일정 이동시간 부족']}),/다음 일정 이동시간 부족/);
});
test('점심 패널은 선택 사항이며 치킨 필수·최소 2개 규칙을 안내하지 않는다',()=>{
 const html=display.장소패널({일차:1,시간칸:'점심',식사권역:true,식당후보:[{장소명:'식당A',이름:'식당A',분류:'바로'}]});
 assert.match(html,/자유롭게 식사/);assert.doesNotMatch(html,/필수 · 1곳 이상|mealBundleSave/);
});
test('점심은 시간 블록이며 후보는 접힌 선택 영역에 두고 시장 자신은 후보에서 뺀다',()=>{
 const html=display.장소패널({일차:1,시간칸:'점심',장소명:'대구광역시 중구 서문시장',식사권역:true,식당후보:[{장소명:'서문시장',이름:'서문시장',구역형:true,분류:'확인후'},{장소명:'식당A',이름:'식당A',분류:'바로'}],제안후보:['식당A']});
 assert.match(html,/점심 고르기/);assert.doesNotMatch(html,/서문시장|식당A|data-meal-option|meal-optional/);
});
test('식사 후보 경로 미리보기는 원본과 다른 일정·시각을 보존한다',()=>{
 const stops=[{순번:1,일차:1,장소명:'앞',좌표:[35.87,128.58]},{순번:2,일차:1,칸ID:'m',장소명:'원래 식당',식사권역:true,권역표시:{중심:[35.87,128.59]},시각:'12:00'},{순번:3,일차:1,장소명:'뒤',좌표:[35.87,128.61]}];
 const before=structuredClone(stops);const result=model.candidateStops(stops,2,{장소명:'새 후보',좌표:[35.87,128.60],후보이동:[{분:10},{분:12}]});
 assert.deepEqual(stops,before);for(const k of Object.keys(before[0]))assert.deepEqual(result[0][k],before[0][k]);assert.deepEqual(result[2],before[2]);assert.equal(result[1].시각,'12:00');
 assert.deepEqual(model.model(result).entries[1].point,[35.87,128.60]);
});
test('식사 경로 기준 위치가 있으면 위치 미정이라고 표시하지 않는다',()=>{
 const html=display.장소패널({일차:1,시간칸:'점심',식사권역:true,경로좌표:[35.87,128.6],식당후보:[]});
 assert.ok(!html.includes('아직 지도 위치가 정해지지 않았습니다'));
});
const rec={기획id:'r/01회차',안id:'B',버전:3,수정대상:[
 {칸ID:'l1',일차:1,시간칸:'점심',장소명:'가게A',수정가능:true},
 {칸ID:'l2',일차:2,시간칸:'점심',장소명:'가게A',수정가능:true},
 {칸ID:'s',일차:1,시간칸:'숙박',장소명:'숙소',수정가능:false}],장소후보:[{장소명:'가게B',시간칸:'점심·저녁',상태:'확인'}]};
test('날짜·방문 식별자로 수정하고 보고 있는 안·버전을 전달',()=>{
 const p=edit.요청값(rec,{범위:'일정',칸ID:['l2'],작업:'요청',요청:'다른 점심으로'});
 assert.deepEqual(p.수정.칸ID,['l2']);assert.equal(p.기준버전,3);assert.equal(p.안id,'B');
});
test('일정 선택 누락·빈 요청·시간 입력 오류는 전송 전에 안내',()=>{
 assert.throws(()=>edit.요청값(rec,{범위:'일정',칸ID:[],요청:'교체'}),/일정/);
 assert.throws(()=>edit.요청값(rec,{범위:'전체',요청:''}),/요청/);
 assert.throws(()=>edit.요청값(rec,{범위:'전체',작업:'체류시간',머무는분:0,요청:'짧게'}),/5~480/);
});
test('빈 구간 보완은 개별 일정 범위로 보내지 않고 하루 범위나 일정 추가를 안내',()=>{
 const 요청='오전·오후의 빈 구간에 가까운 관광·산책을 보완하고 점심은 관광 동선 가까운 권역으로 잡아 주세요.';
 assert.throws(()=>edit.요청값(rec,{범위:'일정',칸ID:['l2'],작업:'요청',요청}),/하루/);
 assert.throws(()=>edit.요청값(rec,{범위:'일정',칸ID:['l2'],작업:'교체',요청:'빈 시간을 채워 주세요'}),/일정 추가/);
 assert.equal(edit.요청값(rec,{범위:'하루',일차:1,작업:'요청',요청}).수정.범위,'하루');
 assert.equal(edit.요청값(rec,{범위:'일정',칸ID:['l2'],작업:'추가',요청}).수정.작업,'추가');
 assert.equal(edit.요청값(rec,{범위:'일정',칸ID:['l2'],작업:'요청',요청:'다른 점심으로'}).요청,'다른 점심으로');
 assert.match(edit.화면(rec),/id="editHint"/);
 // 12/01 실제 직원 요청: 점심 한 칸에 '실내 관광을 늘려' → 막고 안내
 assert.throws(()=>edit.요청값(rec,{범위:'일정',칸ID:['l2'],작업:'요청',요청:'2일차는 실내 관광을 늘려 주세요.'}),/하루/);
 assert.throws(()=>edit.요청값(rec,{범위:'일정',칸ID:['l2'],작업:'요청',요청:'볼거리를 더 늘리고 싶어요'}),/하루/);
 // 머무는 시간 늘리기·식사 구성은 그 칸 안에서 끝나므로 보낸다
 assert.equal(edit.요청값(rec,{범위:'일정',칸ID:['l2'],작업:'요청',요청:'머무는 시간을 늘려 주세요'}).요청,'머무는 시간을 늘려 주세요');
 assert.equal(edit.요청값(rec,{범위:'일정',칸ID:['l2'],작업:'체류시간',머무는분:90,요청:'관광 시간을 보완해 주세요'}).수정.작업,'체류시간');
 assert.equal(edit.요청값(rec,{범위:'일정',칸ID:['l2'],작업:'식사',요청:'식사 후보를 보완해 주세요'}).수정.작업,'식사');
});
test('한 화면 두 단계: ①어디를(작은 버튼) ②어떻게(글 칸)만 두고 방식·범위·장소·분 칸은 없앤다, HTML 이스케이프',()=>{
 const html=edit.화면({...rec,수정대상:[...rec.수정대상,{일차:2,시간칸:'오후',장소명:'<img src=x>',칸ID:'x1',수정가능:true}]});
 for(const text of ['어디를 고칠까요?','어떻게 바꿀까요?','1일차','2일차','수정하기'])assert.ok(html.includes(text),text);
 for(const id of ['editAction','editScope','editDay','editMinutes','editRepeat'])assert.ok(!html.includes(`id="${id}"`),id);  // 12/03 겹치거나 많은 칸 없앰
 assert.ok(!html.includes('name="editPlace"'));
 assert.match(html,/value="l2"/);assert.ok(!html.includes('<img src=x>'));assert.match(html,/&lt;img/);
 assert.match(edit.화면(rec,true),/<fieldset disabled/);
});
test('지도 안내 상자는 기본으로 다음 일정까지 가장 먼 후보의 길을 보여 준다',()=>{
 const s=dinner();
 assert.equal(display.선택후보(s),'원주통닭 (치킨 옵션)');
 const html=display.저녁길안내(s);
 assert.match(html,/가장 먼 후보예요/);assert.match(html,/원주통닭 경유 길/);assert.match(html,/12분/);assert.match(html,/8분/);
 assert.match(display.저녁길안내({...s,선택후보:'국일따로국밥'}),/선택한 후보/);
 assert.match(display.장소패널(s),/data-meal-collapse/);assert.doesNotMatch(display.장소패널(s),/placeTitle/);
});
test('판정이 없는 옛 저장 구간도 분으로 15/20분 규칙을 적용한다',()=>{
 const c=[{장소명:'원주통닭 (치킨 옵션)',이름:'원주통닭',치킨:true,오류:[],후보이동:[{출발:'앞',도착:'원주통닭 (치킨 옵션)',분:22},{출발:'원주통닭 (치킨 옵션)',도착:'밤',분:26}]},
  {장소명:'식당A',이름:'식당A',오류:[],후보이동:[{출발:'앞',도착:'식당A',분:10},{출발:'식당A',도착:'밤',분:16}]}];
 const html=display.장소패널({일차:1,시간칸:'저녁',식사권역:true,다음일정:'밤',제안후보:['원주통닭 (치킨 옵션)','식당A'],식당후보:c});
 assert.match(html,/<b>26분<\/b><em>교통 확인<\/em>/);assert.match(html,/<b>22분<\/b><em>교통 확인<\/em>/);
 assert.match(html,/<b>16분<\/b><em>조금 멂<\/em>/);assert.doesNotMatch(html,/<b>26분<\/b><em>통과/);
});
function tightDinner(제안){
 const basis={시각:{값:'19:00'},종료시각:{값:'20:30'},인접일정:[{장소명:'김광석길',시각:{값:'17:00'},종료시각:{값:'18:30'}},{장소명:'대구광역시 중구 서문시장 야시장',시각:{값:'20:45'}}]};
 const mk=(n,o,ok)=>({장소명:n,이름:n,치킨:n.includes('통닭'),비교기준:basis,오류:ok?[]:['다음 일정 시작까지 이동시간 부족'],후보이동:[{출발:'김광석길',도착:n,분:10},{출발:n,도착:'대구광역시 중구 서문시장 야시장',분:o}]});
 const c=[mk('원주통닭',26),mk('봉산찜갈비',37),mk('국일따로국밥',8,true),mk('삼덕통닭',12,true)];
 return {일차:1,시간칸:'저녁',식사권역:true,다음일정:'대구광역시 중구 서문시장 야시장',다음일정표시:'서문시장 야시장',저장후보:['원주통닭','봉산찜갈비'],제안후보:제안,식당후보:c};
}
test('저장 후보가 모두 일정 문제면 원인을 시각으로 설명하고 두 가지 해결 버튼을 준다',()=>{
 const html=display.장소패널(tightDinner(['삼덕통닭','국일따로국밥']));
 assert.match(html,/저녁이 20:30에 끝나고 서문시장 야시장은 20:45에 시작해서 이동할 시간이 15분이에요/);
 assert.match(html,/26~37분/);
 assert.match(html,/data-meal-suggest/);assert.match(html,/data-meal-retime/);
});
test('자동 추천도 같은 문제면 식당 대신 일정 조정만 권한다',()=>{
 const html=display.장소패널(tightDinner(['원주통닭','봉산찜갈비']));
 assert.doesNotMatch(html,/data-meal-suggest/);assert.match(html,/식당을 바꿔도 해결되지 않아요/);assert.match(html,/data-meal-retime/);
});
test('문제가 없으면 해결 상자를 그리지 않는다',()=>{
 assert.doesNotMatch(display.장소패널(dinner()),/meal-fix/);
});
test('자동 계산한 이동시간은 자동 표시를 붙이고 경계값은 확인 권장을 붙인다',()=>{
 const c=[{장소명:'삼덕통닭',이름:'삼덕통닭',치킨:true,오류:[],후보이동:[{출발:'앞',도착:'삼덕통닭',분:18,시간근거:'자동 계산(OSM 거리×1.2)',사람확인:true},{출발:'삼덕통닭',도착:'밤',분:9,시간근거:'자동 계산(OSM 거리×1.2)',사람확인:false}]},
  {장소명:'식당A',이름:'식당A',오류:[],후보이동:[{출발:'앞',도착:'식당A',분:10,시간근거:'보유 이동표·도보'},{출발:'식당A',도착:'밤',분:8}]}];
 const html=display.장소패널({일차:1,시간칸:'저녁',식사권역:true,다음일정:'밤',제안후보:['삼덕통닭','식당A'],식당후보:c});
 assert.match(html,/18분<\/b><em>조금 멂<\/em><small class="auto">자동 · 확인 권장<\/small>/);
 assert.match(html,/9분<\/b><em>통과<\/em><small class="auto">자동<\/small>/);
 assert.doesNotMatch(html,/10분<\/b><em>통과<\/em><small class="auto">/);
});
test('저장한 묶음이 있으면 자동 추천 버튼을 항상 보이고 이미 같으면 상태만 알린다',()=>{
 const saved=display.장소패널(dinner({저장후보:['국일따로국밥','원주통닭 (치킨 옵션)']}));
 assert.match(saved,/class="meal-savebar"[\s\S]*data-meal-suggest/);
 const same=display.장소패널(dinner({저장후보:['원주통닭 (치킨 옵션)','국일따로국밥','봉산찜갈비']}));
 assert.doesNotMatch(same,/data-meal-suggest/);assert.match(same,/자동 추천과 같은 목록이에요/);
 assert.doesNotMatch(display.장소패널(dinner()),/data-meal-suggest|자동 추천과 같은 목록/);
});
test('후보 대부분이 앞뒤 일정과 20분 넘게 떨어져 있으면 동선 원인과 일정 조정 버튼을 보여 준다',()=>{
 const mk=(n,a,b)=>({장소명:n,이름:n,치킨:n.includes('통닭'),오류:[],후보이동:[{출발:'대구광역시 중구 김광석길',도착:n,분:a},{출발:n,도착:'밤',분:b}]});
 const s={일차:1,시간칸:'저녁',식사권역:true,다음일정:'밤',다음일정표시:'서문시장 야시장',제안후보:['원주통닭','국일','삼덕통닭'],
  식당후보:[mk('원주통닭',22,26),mk('국일',27,21),mk('삼덕통닭',23,9)]};
 const html=display.장소패널(s);
 assert.match(html,/저녁 후보 대부분이 앞 일정\(김광석길\)이나 다음 일정\(서문시장 야시장\)에서 20분 넘게 떨어져 있어요/);
 assert.match(html,/data-meal-retime/);
 assert.doesNotMatch(display.장소패널(dinner()),/20분 넘게 떨어져/);
});
test('4-F2: 일부 후보만 멀면 어떤 후보를 빼면 통과하는지 알려 주고 한 번에 빼는 버튼을 준다',()=>{
 const mk=(n,a,b)=>({장소명:n,이름:n,치킨:n.includes('통닭'),오류:[],후보이동:[{출발:'국채보상운동기념관',도착:n,분:a},{출발:n,도착:'밤',분:b}]});
 const all=[mk('원주통닭',8,8),mk('삼덕통닭',8,15),mk('국일따로국밥',13,3),mk('산호찜갈비',9,21),mk('봉산찜갈비',10,22)];
 const html=display.장소패널({일차:1,시간칸:'저녁',식사권역:true,다음일정:'밤',다음일정표시:'동성로',제안후보:all.map(c=>c.장소명),식당후보:all});
 assert.match(html,/산호찜갈비·봉산찜갈비를 빼면 가장 먼 후보가 15분으로 줄어요/);
 assert.match(html,/data-meal-trim="3,4"/);assert.match(html,/data-meal-retime/);
 assert.doesNotMatch(html,/식당을 바꿔도 해결되지 않아요/);
});
test('4-F2: 먼 후보가 마지막 치킨이면 빼라고 하지 않고 일정 조정을 권한다',()=>{
 const mk=(n,a,b)=>({장소명:n,이름:n,치킨:n.includes('통닭'),오류:[],후보이동:[{출발:'앞',도착:n,분:a},{출발:n,도착:'밤',분:b}]});
 const all=[mk('원주통닭',8,25),mk('국일따로국밥',13,3)];
 const html=display.장소패널({일차:1,시간칸:'저녁',식사권역:true,다음일정:'밤',다음일정표시:'동성로',제안후보:['원주통닭','국일따로국밥'],식당후보:all});
 assert.match(html,/원주통닭은 마지막 치킨 후보라 뺄 수 없어요/);
 assert.doesNotMatch(html,/data-meal-trim/);assert.match(html,/data-meal-retime/);
});
test('4-F2: 빼라는 안내의 조사는 이름 끝 글자에 맞춘다',()=>{
 const mk=(n,b)=>({장소명:n,이름:n,치킨:n.includes('통닭'),오류:[],후보이동:[{출발:'앞',도착:n,분:5},{출발:n,도착:'밤',분:b}]});
 const all=[mk('원주통닭',8),mk('국밥',25)];
 assert.match(display.장소패널({일차:1,시간칸:'저녁',식사권역:true,다음일정:'밤',제안후보:['원주통닭','국밥'],식당후보:all}),/국밥을 빼면 가장 먼 후보가 8분으로 줄어요/);
});
