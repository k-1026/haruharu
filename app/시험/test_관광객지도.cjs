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
  constructor(tag='div'){this.tagName=tag;this.children=[];this.dataset={};this.textContent='';}
  append(...items){this.children.push(...items);}
  replaceChildren(...items){this.children=[...items];}
  querySelectorAll(tag){return this.children.filter(c=>c.tagName===tag);}
  setAttribute(k,v){this[k]=v;}
 }
 const ids=new Map(),doc={getElementById(id){if(!ids.has(id))ids.set(id,new Element());return ids.get(id);},createElement:tag=>new Element(tag)};
 doc.getElementById('tourData').textContent=JSON.stringify(rows());
 let resolve;const ready=new Promise(r=>resolve=r),selected=[];
 const source=fs.readFileSync(path.join(__dirname,'../담당자화면/tour-map.js'),'utf8').replace(/^import .*?;\s*/,'');
 vm.runInNewContext(source,{document:doc,location:{href:'http://localhost/tour/walk?c=test'},URL,코스지도모델:m,mount:()=>ready});
 doc.getElementById('tourStops').children[2].onclick();
 assert.equal(doc.getElementById('tourTitle').textContent,'점심 자유시간');
 resolve({routes:[],pause(){},selectStop(n){selected.push(n);}});
 await new Promise(r=>setImmediate(r));
 assert.equal(doc.getElementById('tourTitle').textContent,'점심 자유시간');
 assert.equal(selected.at(-1),3);
 assert.equal(doc.getElementById('tourRest').hidden,false);
 assert.equal(doc.getElementById('tourPlay').hidden,true);
});
