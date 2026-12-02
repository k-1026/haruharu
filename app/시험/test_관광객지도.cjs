const {test}=require('node:test'),assert=require('node:assert/strict');
const m=require('../담당자화면/map-model.js');
test('외부 카카오 도보 링크는 내부 foot을 웹 walk로 변환한다',()=>{
 const a={일차:1,시간칸:'낮',장소명:'출발',좌표:[35.8,128.6]},b={...a,장소명:'도착',좌표:[35.81,128.61]};
 assert.match(m.directions(a,b,'foot'),/\/link\/by\/walk\//);
 assert.match(m.directions(a,b),/\/link\/by\/traffic\//);
});
function rows(){return [
 {순번:1,일차:1,시간칸:'낮',장소명:'관광A',좌표:[35.8,128.6]},
 {순번:2,일차:1,시간칸:'낮',장소명:'관광B',좌표:[35.801,128.601]},
 {순번:3,일차:1,시간칸:'점심',장소명:'옛 식당',자유권역:{이름:'관광B 주변',중심:[35.801,128.601]}},
 {순번:4,일차:1,시간칸:'낮',장소명:'관광C',좌표:[35.802,128.602]},
 {순번:5,일차:1,시간칸:'저녁',장소명:'저녁 식당',좌표:[35.803,128.603]},
 {순번:6,일차:1,시간칸:'밤',장소명:'야경',좌표:[35.804,128.604]},
 {순번:7,일차:2,시간칸:'낮',장소명:'다음 날',좌표:[35.805,128.605]}];}
test('관광객 재생 모델은 관광 사이만 연결하고 점심·저녁·숙박을 경유하지 않는다',()=>{
 const input=rows(),before=structuredClone(input),d=m.model(input,{tourist:true});
 assert.deepEqual(d.legs.map(l=>[l.from.순번,l.to.순번]),[[1,2]]);
 assert.equal(d.freeAreas.length,1);assert.equal(d.freeLinks.length,0);
 assert.deepEqual(input,before);
});
test('점심 휴식의 다음 관광은 같은 날 다음 장소이며 식당을 선택하게 하지 않는다',()=>{
 const steps=m.tourSteps(rows());
 assert.equal(steps[2].rest,true);assert.equal(steps[2].nextTour,4);
 assert.equal(steps[4].rest,true);assert.equal(steps[4].nextTour,6);
 assert.equal(steps[6].nextTour,null);
});
test('지도 라벨은 좌표를 밀어 떠다니지 않고 겹치면 이름을 숨긴다',()=>{
 const labels=[{id:1,x:100,y:60,w:120,h:30},{id:2,x:105,y:65,w:120,h:30},{id:3,x:240,y:160,w:60,h:30}];
 const out=m.labelLayout(labels,320,240,2);
 assert.equal(out.find(x=>x.id===2).showName,true);
 assert.equal(out.find(x=>x.id===1).showName,false);
 assert.equal(out.find(x=>x.id===2).y,65);
 assert.ok(out.every(x=>x.y===labels.find(l=>l.id===x.id).y));
});
test('공개에서 빠진 일정 경계와 미확인 좌표는 관광 경로를 연결하지 않는다',()=>{
 const a=rows().slice(0,2);a[1].이전연결없음=true;
 assert.equal(m.model(a,{tourist:true}).legs.length,0);
 a[1].이전연결없음=false;a[1].좌표=null;
 assert.equal(m.model(a,{tourist:true}).legs.length,0);
});
test('관광객은 대중교통을 도보 경로로 재생하지 않는다',()=>{
 const legs=[{mode:'foot',canWalk:true},{mode:'transit',canWalk:false,roadPath:[[0,0],[1,1]]},{mode:'ride',canWalk:true}];
 assert.deepEqual(m.playableLegs(legs,{tourist:true}),[legs[0]]);
});
test('지도 로딩 중 고른 최신 일정을 이전 선택으로 되돌리지 않는다',async()=>{
 const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
 class Element{
  constructor(tag='div'){this.tagName=tag;this.children=[];this.dataset={};this.textContent='';this.innerHTML='';this.style={setProperty(){}};this.classList={add(){},remove(){},toggle(){}};}
  append(...items){this.children.push(...items);}prepend(){}remove(){}
  replaceChildren(...items){this.children=[...items];}
  querySelectorAll(){return [];}querySelector(){return null;}
  setAttribute(k,v){this[k]=v;}
 }
 const ids=new Map(),doc={getElementById(id){if(!ids.has(id))ids.set(id,new Element());return ids.get(id);},createElement:tag=>new Element(tag),querySelectorAll:()=>[],querySelector:()=>null,documentElement:new Element('html')};
 doc.getElementById('tourData').textContent=JSON.stringify(rows());
 let resolve;const ready=new Promise(r=>resolve=r),selected=[];
 const source=fs.readFileSync(path.join(__dirname,'../담당자화면/tour-map.js'),'utf8').replace(/^import .*?;\s*/,'');
 const ctx={document:doc,location:{href:'http://localhost/tour/walk?c=test',origin:'http://localhost'},URL,코스지도모델:m,mount:()=>ready,localStorage:{getItem:()=>null,setItem(){}},navigator:{},matchMedia:()=>({matches:true})};ctx.globalThis=ctx;
 vm.runInNewContext(source,ctx);
 ctx.__하루미리보기.selectStep(3);
 assert.equal(doc.getElementById('tourTitle').textContent,'점심 자유시간');
 resolve({routes:[],pause(){},selectStop(n){selected.push(n);}});
 await new Promise(r=>setImmediate(r));
 assert.equal(doc.getElementById('tourTitle').textContent,'점심 자유시간');
 assert.equal(selected.at(-1),3);
 assert.equal(doc.getElementById('tourDinner').hidden,true);
 assert.equal(doc.getElementById('tourBubble').hidden,false);
});
const dinnerData=[{id:'d',day:1,candidates:[{id:'원주통닭 (치킨 옵션)',name:'원주통닭',chicken:true,available:true,walk:12,night:8},{id:'국일',name:'국일<따로>국밥',chicken:false,available:true,walk:18,night:3},{id:'봉산',name:'봉산찜갈비',chicken:false,available:false,walk:9,night:22}]}];
const dayRows=[{순번:1,일차:1,시간칸:'오전',장소명:'근대골목',소개:'근대 골목이에요.'},{순번:2,일차:1,시간칸:'점심',장소명:'점심'},
 {순번:3,일차:1,시간칸:'저녁',칸ID:'d',장소명:'저녁 권역'},{순번:4,일차:1,시간칸:'밤',장소명:'동성로거리'},{순번:5,일차:1,시간칸:'숙박',장소명:'숙소'}];
test('하루 미리보기 장면은 낮은 크로스백·저녁밤숙소는 별랜턴이고 말풍선 역할을 나눈다',()=>{
 const s=n=>m.tourScene(dayRows,n,dinnerData,{});
 assert.equal(s(0).image,'day');assert.equal(s(2).image,'night');assert.equal(s(3).image,'night');assert.equal(s(4).image,'night');
 assert.deepEqual(s(0).bubble,{who:'여울이',text:'근대 골목이에요.'});
 assert.equal(s(1).bubble.who,'포롱이');assert.equal(s(2).bubble.who,'포롱이');
 assert.equal(s(3).bubble,null);
});
test('저녁 장면은 직원 순서 후보와 고를 수 없는 후보를 구분하고 밤은 고른 식당에서 출발한다',()=>{
 const e=m.tourScene(dayRows,2,dinnerData,{});
 assert.deepEqual(e.dinner.map(c=>[c.name,c.available]),[['원주통닭',true],['국일<따로>국밥',true],['봉산찜갈비',false]]);
 assert.equal(m.tourScene(dayRows,3,dinnerData,{d:'원주통닭 (치킨 옵션)'}).nightText,'원주통닭에서 걸어서 8분이에요.');
 assert.equal(m.tourScene(dayRows,3,dinnerData,{d:'free'}).nightText,'저녁 구역에서 출발한다고 보고 보여 드려요.');
 assert.equal(m.tourScene(dayRows,3,dinnerData,{}).nightText,'저녁 구역에서 출발한다고 보고 보여 드려요.');
});
test('점심 후보가 있으면 점심도 고르기 카드가 나오고 치킨 표시는 없으며, 후보가 없으면 자유시간 안내만',()=>{
 const rows=[{순번:1,일차:1,시간칸:'오전',장소명:'근대골목'},{순번:2,일차:1,시간칸:'점심',칸ID:'l',장소명:'점심'},{순번:3,일차:1,시간칸:'저녁',칸ID:'d',장소명:'저녁 권역'}];
 const lunch={id:'l',day:1,candidates:[{id:'서영',name:'서영',chicken:true,available:true,walk:5},{id:'원조국수',name:'원조국수',available:false,walk:4}]};
 const sc=m.tourScene(rows,1,[...dinnerData,lunch],{});
 assert.deepEqual(sc.dinner.map(c=>[c.name,c.chicken,c.available,c.walk]),[['서영',false,true,5],['원조국수',false,false,4]]);
 assert.equal(sc.image,'day');
 assert.equal(m.tourScene(rows,1,[...dinnerData,{...lunch,candidates:[]}],{}).dinner,null);
 assert.equal(m.tourScene(rows,1,dinnerData,{}).dinner,null);
 assert.equal(m.tourScene(rows,2,[...dinnerData,lunch],{}).dinner[0].name,'원주통닭');
});
test('일본어 식당 이름(nameJa, 용어집 v0.14)은 카드까지 그대로 넘기고 없으면 빈 값',()=>{
 const rows=[{순번:1,일차:1,시간칸:'오전',장소명:'근대골목'},{순번:2,일차:1,시간칸:'점심',칸ID:'l',장소명:'점심'},{순번:3,일차:1,시간칸:'저녁',칸ID:'d',장소명:'저녁 권역'}];
 const data=[{id:'d',day:1,candidates:[{...dinnerData[0].candidates[0],nameJa:'원주통닭（ウォンジュトンダク）'},dinnerData[0].candidates[1]]}];
 assert.deepEqual(m.tourScene(rows,2,data,{}).dinner.map(c=>c.nameJa),['원주통닭（ウォンジュトンダク）','']);
});
test('공유 글은 고른 저녁과 밤 이동만 담는다',()=>{
 const t=m.shareText(dayRows,dinnerData,{d:'원주통닭 (치킨 옵션)'},'https://x/tour?c=1');
 assert.match(t,/저녁: 원주통닭 \(걸어서 12분\)/);assert.match(t,/밤: 동성로거리 \(식당에서 걸어서 8분\)/);assert.match(t,/https:\/\/x\/tour\?c=1/);
 assert.match(m.shareText(dayRows,dinnerData,{},''),/저녁: 아직 고르지 않음/);
});
test('밤까지 20분이 넘으면 대중교통 확인을 함께 안내한다',()=>{
 const far=[{...dinnerData[0],candidates:[{...dinnerData[0].candidates[0],night:34}]}];
 assert.equal(m.tourScene(dayRows,3,far,{d:'원주통닭 (치킨 옵션)'}).nightText,'원주통닭에서 걸어서 34분이에요. 버스·지하철도 지도 앱에서 확인해 보세요.');
});
test('4-F1: 골라 둔 식당이 후보에서 빠지면 이름 없는 문장 대신 다시 고르라고 안내한다',()=>{
 const meal=dinnerData[0];
 assert.equal(m.dinnerMemo(meal,'원주통닭 (치킨 옵션)'),'원주통닭을(를) 골랐어요.');
 assert.equal(m.dinnerMemo(meal,'free'),'다른 곳에서 먹기로 메모했어요.');
 assert.equal(m.dinnerMemo(meal,undefined),'아직 고르지 않았어요.');
 assert.equal(m.dinnerMemo(meal,'빠진식당'),'골라 둔 식당이 후보에서 빠졌어요. 다시 골라 주세요.');
});
test('네이버지도 통일(11/30): 관광객 길찾기·장소·검색은 네이버 앱 링크, 앱이 없을 때는 카카오 웹 링크를 함께 만든다',()=>{
 const a={일차:1,시간칸:'낮',장소명:'근대골목',좌표:[35.8685,128.5834]},b={일차:1,시간칸:'낮',장소명:'국채보상운동기념관',좌표:[35.8683,128.5937]};
 const walk=m.naverRoute(a,b,'foot');
 assert.match(walk,/^nmap:\/\/route\/walk\?/);
 assert.match(walk,/slat=35\.8685&slng=128\.5834&sname=%EA%B7%BC/);assert.match(walk,/dlat=35\.8683&dlng=128\.5937/);assert.match(walk,/appname=haruharu/);
 assert.match(m.naverRoute(a,b),/^nmap:\/\/route\/public\?/);
 assert.equal(m.naverRoute(a,{...b,시간칸:'점심'}),null);assert.equal(m.naverRoute(a,{...b,일차:2}),null);
 assert.match(m.naverPlace('근대골목',[35.8685,128.5834]),/^nmap:\/\/place\?lat=35\.8685&lng=128\.5834&name=%EA/);
 assert.equal(m.naverPlace('x',null),null);
 assert.match(m.naverSearch('근대골목 음식점'),/^nmap:\/\/search\?query=%EA%B7%BC.*&appname=haruharu$/);
 assert.match(m.kakaoSearch('근대골목 음식점'),/^https:\/\/map\.kakao\.com\/link\/search\/%EA/);
 assert.match(m.directions(a,b,'foot'),/^https:\/\/map\.kakao\.com\/link\/by\/walk\//);  // 직원 화면·웹 대체는 카카오 그대로
});
