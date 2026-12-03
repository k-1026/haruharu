// 12/01 카카오 지도 바탕. 직원 지도(planner)와 관광객 하루 미리보기(tourist)가 함께 쓴다.
// three-map.js와 같은 mount(host,stops,options) 약속을 지킨다: select · selectStop · previewCandidate · playLeg · pause · routes · destroy.
// - 카카오 JavaScript 키는 서버(/plan/map-config.json)가 .env의 KAKAO_JS_KEY에서 건넨다. 키가 없거나 카카오를 못 불러오면 기존 입체 지도(three-map.js)로 그린다.
// - 걷는 길 선은 TMAP 보행자 경로(/api/walk-route, 서버가 받아 저장)로 그린다. 못 받으면 기존 OSRM 자료(road-routes.json), 그것도 없으면 점선. 실제 길 안내는 지도 앱 링크로 한다.
// - 걷기 재생(캐릭터가 길을 따라 걷기)은 이 지도에 넣지 않는다. 직원 지도는 원래 재생을 막았고, 관광객 화면은 정류장 점프(tour-map.js)를 쓴다.
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const M=()=>globalThis.코스지도모델;
const ROUTE={ink:'#167F7B',edge:'#FFFCF4',transit:'#80619D',free:'#174A31'};
const SLOT_MINUTES={오전:600,낮:780,점심:750,오후:900,저녁:1110,밤:1230,숙박:1320};
const CREDIT='<p class="note map-credit">지도 © Kakao · 걷는 길 선 TMAP · 일부 © <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap contributors</a> · <a href="https://routing.openstreetmap.de/about.html" target="_blank" rel="noopener">FOSSGIS OSRM</a></p>';
const routeDetails=legs=>legs.map(leg=>({from:leg.from.순번,to:leg.to.순번,mode:leg.mode,canWalk:leg.canWalk,
  durationSeconds:leg.durationSeconds,walkSeconds:leg.walkSeconds,transitSeconds:leg.transitSeconds,transport:leg.transport}));

let sdk=null;
export function loadKakao(){
  if(globalThis.kakao?.maps?.LatLng)return Promise.resolve(globalThis.kakao);
  sdk??=(async()=>{
    const response=await fetch('/plan/map-config.json');if(!response.ok)throw Error('지도 설정을 받지 못했어요.');
    const {kakaoKey}=await response.json();if(!kakaoKey)throw Error('카카오 지도 키(KAKAO_JS_KEY)가 없어요.');
    await new Promise((ok,fail)=>{
      const script=document.createElement('script');const timer=setTimeout(()=>fail(Error('카카오 지도 응답이 늦어요.')),10000);
      script.src='https://dapi.kakao.com/v2/maps/sdk.js?autoload=false&appkey='+encodeURIComponent(kakaoKey);
      script.onload=()=>{clearTimeout(timer);ok();};script.onerror=()=>{clearTimeout(timer);fail(Error('카카오 지도 스크립트를 불러오지 못했어요.'));};
      document.head.append(script);
    });
    if(!globalThis.kakao?.maps?.load)throw Error('카카오 지도 키 또는 등록한 주소를 확인하세요.');
    await new Promise((ok,fail)=>{const timer=setTimeout(()=>fail(Error('카카오 지도 준비가 늦어요.')),10000);globalThis.kakao.maps.load(()=>{clearTimeout(timer);ok();});});
    return globalThis.kakao;
  })().catch(error=>{sdk=null;throw error;});
  return sdk;
}

async function loadRoutes(model){
  try{const response=await fetch('/plan/road-routes.json');if(!response.ok)throw Error();return M().routesFor(model,await response.json());}
  catch{return M().routesFor(model,{});}
}

// 저녁·밤으로 갈수록 지도 바탕 그림만 어둡게(이름표·선은 그대로). 실제 일몰 예측이 아니라 코스 시각의 분위기다.
function tileFilter(minutes){
  const t=M().sceneTime(minutes);
  const warm=t.warm*(1-t.night),night=t.night;
  return {label:t.label,filter:`sepia(${(warm*.35).toFixed(2)}) saturate(${(1+warm*.15-night*.35).toFixed(2)}) brightness(${(1-warm*.05-night*.42).toFixed(2)}) hue-rotate(${Math.round(night*-12)}deg)`};
}

// 경로 일부(0~1)만 잘라 낸다. 길이는 위도·경도를 미터로 바꿔 잰다.
function metres(a,b){const k=Math.cos(a[0]*Math.PI/180);return Math.hypot((b[0]-a[0])*110540,(b[1]-a[1])*111320*k);}
function middle(path,t=.55){
  if(!path?.length)return null;if(path.length<2)return path[0];
  const lengths=[0];for(let i=1;i<path.length;i++)lengths.push(lengths[i-1]+metres(path[i-1],path[i]));
  const want=lengths.at(-1)*t;let i=1;while(i<lengths.length-1&&lengths[i]<want)i++;
  const span=lengths[i]-lengths[i-1]||1,f=(want-lengths[i-1])/span,a=path[i-1],b=path[i];
  return [a[0]+(b[0]-a[0])*f,a[1]+(b[1]-a[1])*f];
}

export async function mount(host,stops,options={}){
  host.classList.toggle('planner-map',!!options.planner);
  const ticket={};host.routeMount=ticket;
  let kakao;
  try{kakao=await loadKakao();}
  catch(error){
    if(host.routeMount!==ticket)return {select(){},selectStop(){},destroy(){}};
    console.warn('카카오 지도를 쓰지 못해 기본 지도로 그립니다:',error.message);
    const fallback=await import('./three-map.js');const controller=await fallback.mount(host,stops,options);
    host.insertAdjacentHTML('afterbegin',`<p class="note kmap-fallback" role="status">카카오 지도를 불러오지 못해 기본 지도로 보여 드려요. (${esc(error.message)})</p>`);
    return controller;
  }
  const model=M().model(stops,{planner:!!options.planner,tourist:!!options.tourist});
  const routed=await loadRoutes(model);
  if(host.routeMount!==ticket)return {select(){},selectStop(){},destroy(){}};
  const legs=M().playableLegs(routed.legs,{tourist:!!options.tourist});
  // 12/01 사용자 결정: 걷는 길 선은 TMAP 보행자 경로(한국 길 자료)로 그린다. 카카오 지도의 길과 맞추기 위해서다.
  // 관광객 화면도 저녁·밤까지 이어지는 모든 구간에 선을 그린다(점심 자유시간은 장소가 정해지지 않아 제외).
  // TMAP을 못 받은 구간은 기존 OSM 길(road-routes.json)로, 그것도 없으면 두 곳을 점선 직선으로 잇는다.
  const pairs=[];
  for(let i=1;i<model.entries.length;i++){const a=model.entries[i-1],b=model.entries[i];
    if(a.point&&b.point&&a.일차===b.일차&&!b.이전연결없음&&![a,b].some(x=>x.시간칸==='점심'&&x.kind!=='place')&&metres(a.point,b.point)>=5)pairs.push({from:a,to:b,leg:routed.legs.find(l=>l.from.순번===a.순번&&l.to.순번===b.순번)});}
  await Promise.all(pairs.map(async pair=>{
    try{const q=new URLSearchParams({a:pair.from.point.join(','),b:pair.to.point.join(',')});
      const r=await fetch('/api/walk-route?'+q);if(r.ok){const d=await r.json();if(d.points?.length>=2)pair.tmap=d.points;}}catch{}
  }));
  if(host.routeMount!==ticket)return {select(){},selectStop(){},destroy(){}};
  host.__지도점검={model,routed,legs,pairs};  // 화면 점검용(어떤 구간에 어떤 길 선이 있는지)
  host.innerHTML=`<div class="map3d-tools"><button type="button" data-home hidden>전체 동선 다시 보기</button></div>
    <div class="map3d-stage kmap-stage" data-camera="overview"><div class="kmap-canvas" aria-label="장소 순서와 이동 선을 표시한 카카오 지도"></div><div class="map3d-clock" data-course-clock title="코스 일정 시각 기준 분위기 · 실제 일몰 예측 아님"></div></div>
    <p class="note" data-map-status role="status"></p>${options.planner?'<p class="note free-route-legend">황토색 영역: 점심 권역(이 주변 식당 후보를 골라요) · 황토색 점선: 앞뒤 관광 연결 관계(실제 경로·소요시간 아님)</p>':''}<div class="map3d-detail" data-map-detail></div>${CREDIT}`;
  const canvas=host.querySelector('.kmap-canvas'),status=host.querySelector('[data-map-status]'),detail=host.querySelector('[data-map-detail]'),clock=host.querySelector('[data-course-clock]');
  const L=p=>new kakao.maps.LatLng(p[0],p[1]);
  const all=[...model.entries.filter(s=>s.point).map(s=>s.point),...pairs.flatMap(p=>p.tmap||p.leg?.path||p.leg?.roadPath||[])];
  const start=all.length?all[0]:[35.8685,128.5935];
  const map=new kakao.maps.Map(canvas,{center:L(start),level:5});
  map.setMaxLevel?.(9);
  const shapes=[],overlays=[];
  const keep=(x,list=shapes)=>{x.setMap(map);list.push(x);return x;};
  const bounds=points=>{const b=new kakao.maps.LatLngBounds();for(const p of points)b.extend(L(p));return b;};
  // 직원 지도는 왼쪽 '방문 순서'·오른쪽 위 버튼·장소 설명 칸이 지도를 덮으므로 그만큼 비켜서 맞춘다(좁은 화면은 고르게).
  const pads=()=>options.tourist?[50,50,50,50]:canvas.clientWidth>760?[80,350,60,290]:[70,40,180,40];
  // 12/02: '전체 동선 다시 보기'는 장소를 눌러 확대했거나 지도를 끌어 옮겼을 때만 보인다(이미 전체면 필요 없음).
  const homeBtn=()=>host.querySelector('[data-home]');
  const moved=on=>{const b=homeBtn();if(b)b.hidden=!on;};
  function overview(){if(all.length>1)map.setBounds(bounds(all),...pads());else if(all.length)map.setCenter(L(all[0]));moved(false);}
  function fit(points,maxLevel=null){
    if(!points.length)return;if(points.length===1){map.setCenter(L(points[0]));if(maxLevel)map.setLevel(Math.min(map.getLevel(),maxLevel));return;}
    map.setBounds(bounds(points),...pads());if(maxLevel&&map.getLevel()<2)map.setLevel(2);
  }

  // 점심 자유 권역(원)과 앞뒤 관광 연결(점선, 실제 경로 아님)
  for(const item of model.freeAreas||[])keep(new kakao.maps.Circle({center:L(item.point),radius:item.자유권역?.반경m||500,strokeWeight:2,strokeColor:ROUTE.free,strokeOpacity:.8,strokeStyle:'dash',fillColor:'#4E8A68',fillOpacity:.10}));
  for(const link of model.freeLinks||[])keep(new kakao.maps.Polyline({path:[L(link.from.point),L(link.to.point)],strokeWeight:3,strokeColor:ROUTE.free,strokeOpacity:.85,strokeStyle:'shortdash'}));
  // 이동 선: 걷기는 청록, 버스·지하철은 보라(도로 선이 없으면 두 곳을 점선 직선으로)
  const label=(text,point,className,onClick)=>{
    const el=document.createElement('button');el.type='button';el.className='map3d-label '+className;el.textContent=text;
    if(onClick)el.addEventListener('click',onClick);
    const overlay=new kakao.maps.CustomOverlay({position:L(point),content:el,xAnchor:0,yAnchor:0,clickable:true,zIndex:className.includes('stop-marker')?3:2});
    keep(overlay,overlays);return {el,overlay,point};
  };
  // 12/01 사용자 지적 '선이 실제 위치와 안 맞음': 길 자료(OSRM)는 장소에서 가장 가까운 길 지점(최대 수십 m)부터 선을 그려
  // 선 끝이 번호 핀에 닿지 않았다. 핀과 선 끝을 같은 색 점선으로 잇는다(실제 입구 경로가 아니라 '여기서 이어짐' 표시).
  function connect(point,end,color){
    if(!point||!end||metres(point,end)<3)return;
    keep(new kakao.maps.Polyline({path:[L(point),L(end)],strokeWeight:4,strokeColor:color,strokeOpacity:.9,strokeStyle:'shortdot'}));
  }
  for(const pair of pairs){
    const leg=pair.leg,transit=!!leg&&(leg.mode==='transit'||leg.ride||leg.canWalk===false);
    const color=transit?ROUTE.transit:ROUTE.ink,line=pair.tmap||(transit?leg?.roadPath:leg?.path)||null;
    if(line?.length>=2){const path=line.map(L);
      keep(new kakao.maps.Polyline({path,strokeWeight:transit?9:10,strokeColor:ROUTE.edge,strokeOpacity:.95}));
      keep(new kakao.maps.Polyline({path,strokeWeight:transit?5:6,strokeColor:color,strokeOpacity:.95}));
      connect(pair.from.point,line[0],color);connect(pair.to.point,line.at(-1),color);
      pair.drawn=[pair.from.point,...line,pair.to.point];}
    else{keep(new kakao.maps.Polyline({path:[L(pair.from.point),L(pair.to.point)],strokeWeight:4,strokeColor:color,strokeOpacity:.85,strokeStyle:'shortdash'}));
      pair.drawn=[pair.from.point,pair.to.point];}
    const mid=middle(line||[pair.from.point,pair.to.point],line?.length>=2?.55:.5);
    if(mid&&leg&&!options.tourist)label(M().legTimeLabel(leg),mid,'travel-time '+(transit?'transit':'foot'),()=>selectStop(leg.from.순번));
  }

  // 장소 번호 핀. 거의 같은 자리(30m 안)의 핀은 옆으로 펼친다(예: 이웃한 두 고택).
  const pins=[];
  for(const item of model.entries)if(item.point){
    const name=M().label(item);
    const row=label('',item.point,'stop-marker '+item.kind+' slot-'+(item.시간칸==='저녁'?'eve':['밤','숙박'].includes(item.시간칸)?'night':'day'),()=>selectStop(item.순번));
    row.el.dataset.mapStop=String(item.순번);
    row.el.setAttribute('aria-label',`${item.순번}. ${name}${item.kind==='area'?' · 식당 후보 보기':''}`);
    row.el.innerHTML=`<span class="map-stop-badge" aria-hidden="true">${item.순번}</span><span class="map-stop-name">${item.kind==='area'?'<span class="map-meal-tag">'+esc(options.mealTag||'식사')+'</span> ':''}${esc(name)}</span>`;
    const same=pins.filter(p=>metres(p.point,item.point)<30).length;if(same)row.el.style.marginLeft=(same*26)+'px';
    row.number=item.순번;pins.push(row);
  }
  let focused=null,selected=null;
  // 이름표 겹침 정리: 직원 지도는 겹치는 이름만 접고, 관광객 지도는 지금 정류장만 이름을 보인다.
  function tidy(){
    const projection=map.getProjection(),w=canvas.clientWidth,h=canvas.clientHeight;
    const rows=pins.map(row=>{const p=projection.containerPointFromCoords(L(row.point));return {id:row.number,row,x:p.x,y:p.y,w:row.el.offsetWidth||100,h:row.el.offsetHeight||28};});
    for(const layout of M().labelLayout(rows,w,h,focused)){
      const compact=options.tourist?layout.row.number!==focused:!layout.showName&&layout.row.number!==focused;
      layout.row.el.classList.toggle('is-compact',compact);
    }
  }
  kakao.maps.event.addListener(map,'idle',tidy);
  kakao.maps.event.addListener(map,'dragend',()=>moved(true));

  // 식사 권역 후보(미리보기만, 확정 아님)
  let candidateRows=[];
  function clearCandidates(){for(const row of candidateRows){row.overlay.setMap(null);const i=overlays.indexOf(row.overlay);if(i>=0)overlays.splice(i,1);}candidateRows=[];}
  function candidatePreview(area,index){
    const c=M().preview(model,area.순번,index);if(!c)return;
    detail.innerHTML=`<b>${esc(c.이름)} · 후보 미리보기</b><p>아직 고른 식당이 아닙니다. 코스·선택·확정 상태는 바뀌지 않습니다.</p><button type="button" data-back>권역 후보로 돌아가기</button>`;
    detail.querySelector('[data-back]').onclick=()=>select(area.순번);
    if(c.좌표){map.setCenter(L(c.좌표));if(map.getLevel()>3)map.setLevel(3);moved(true);}
    options.onCandidate?.(area.순번,index);
  }
  function select(number){
    clearCandidates();selected=number;const area=model.areas.find(s=>s.순번===number);
    if(!area){detail.innerHTML='';return;}
    detail.innerHTML=`<b>${esc(area.순번+'. '+M().label(area))}</b><p class="note">${esc(area.basis)}. 식당 후보 확인은 방문 확정이 아닙니다.</p>
      ${area.candidates.length?`<ul>${area.candidates.map((c,i)=>`<li><button type="button" data-candidate="${i}">${esc(c.이름)} · 미리보기</button>${c.좌표?'':' <small>좌표 확인 중</small>'}</li>`).join('')}</ul>`:'<p>등록된 식당 후보는 없습니다. 권역만 표시하며 특정 식당을 지정하지 않습니다.</p>'}
      <button type="button" data-close>후보 닫기</button>`;
    detail.querySelector('[data-close]').onclick=()=>select(null);
    detail.querySelectorAll('[data-candidate]').forEach(b=>b.onclick=()=>candidatePreview(area,Number(b.dataset.candidate)));
    for(const [i,c] of area.candidates.entries())if(c.좌표){
      const kind=c.구역형?' zone':c.치킨?' chicken':'';
      candidateRows.push(label((c.치킨&&!c.구역형?'치킨 · ':'')+c.이름+(area.저장후보?.includes(c.장소명)?' · 저장됨':'')+(c.분류==='불가'?' · 검토 필요':''),c.좌표,'candidate'+kind,()=>candidatePreview(area,i)));
    }
    if(area.point){fit([area.point,...area.candidates.filter(c=>c.좌표).map(c=>c.좌표)],3);moved(true);}
  }
  function highlight(number){focused=number;for(const row of pins){row.el.classList.toggle('is-focused',row.number===number);row.overlay.setZIndex(row.number===number?5:3);}tidy();}
  function showTime(minutes){
    const mood=tileFilter(minutes);clock.textContent=mood.label;canvas.style.setProperty('--kmap-tile-filter',mood.filter);
  }
  function selectStop(number,{notify=true,from=null}={}){
    const item=model.entries.find(s=>s.순번===number);if(!item)return;
    if(item.kind==='area')select(number);else{select(null);detail.textContent=M().label(item);}
    if(item.point){moved(true);
      if(!options.tourist){if(item.kind!=='area'){map.setCenter(L(item.point));map.setLevel(3);}}
      else{
        // 11/30 사용자 승인 '가까우면 확대': 이 정류장 가까이(하루 지도 폭의 18% 안)에 다른 정류장이 있으면 그 동네로 확대하고, 없으면 하루 전체를 보여 준다.
        const span=all.length>1?Math.max(...all.map(p=>metres(all[0],p)))*2:0;
        const near=model.entries.filter(s=>s.point&&s.순번!==number&&metres(s.point,item.point)<span*.18).map(s=>s.point);
        // 12/02: 캐릭터가 이전 정류장에서 걸어오는 길이 화면 안에 다 보이게 이전 정류장도 함께 넣는다.
        const prev=from!=null&&model.entries.find(s=>s.순번===from&&s.point&&s.순번!==number);
        if(prev&&near.length&&!near.includes(prev.point))near.push(prev.point);
        if(near.length)fit([item.point,...near]);else overview();
      }
    }
    highlight(number);
    showTime(M().clockMinutes(item.시각)??SLOT_MINUTES[item.시간칸]??null);
    if(notify)options.onSelect?.(number);
  }
  function previewCandidate(number,index){const area=model.areas.find(s=>s.순번===number);if(area){select(number);candidatePreview(area,index);}}
  // 12/02 사용자 요청 '캐릭터가 걷는 길과 지도 선을 맞추기': 두 정류장 사이에 지도에 그린 선 그대로의 점 목록을 준다.
  // 사이에 여러 정류장이 있으면 이어 붙이고, 뒤로 가면 거꾸로 준다. 선이 없는 구간(점심 자유시간 등)은 두 곳을 곧게 잇는다.
  function walkPath(fromNumber,toNumber){
    const stops=model.entries.filter(s=>s.point),ia=stops.findIndex(s=>s.순번===fromNumber),ib=stops.findIndex(s=>s.순번===toNumber);
    if(ia<0||ib<0||ia===ib)return null;
    const path=[];
    for(let i=Math.min(ia,ib);i<Math.max(ia,ib);i++){
      const a=stops[i],b=stops[i+1],seg=pairs.find(p=>p.from===a&&p.to===b)?.drawn||[a.point,b.point];
      path.push(...(path.length?seg.slice(1):seg));
    }
    return ia<ib?path:path.reverse();
  }
  // 위도·경도 → 화면(창) 좌표. 캐릭터 그림은 화면 위에 떠서 걸으므로 매 순간 다시 계산한다.
  function screenPoint(p){const c=map.getProjection().containerPointFromCoords(L(p)),r=canvas.getBoundingClientRect();return {x:r.left+c.x,y:r.top+c.y};}
  host.querySelector('[data-home]').onclick=()=>{select(null);overview();};
  const tmapCount=pairs.filter(p=>p.tmap).length;
  status.textContent=`청록: 걷기 · 보라: 버스·지하철(선은 걷는 길 모양, 실제 노선과 다를 수 있음) · 길 선 ${pairs.length}구간 중 TMAP ${tmapCount}구간${tmapCount<pairs.length?` · 나머지는 OSM 길 또는 점선`:''}`;
  const observer=new ResizeObserver(()=>{map.relayout();});observer.observe(canvas);
  overview();showTime(M().clockMinutes(model.entries[0]?.시각)??SLOT_MINUTES[model.entries[0]?.시간칸]??null);
  return {select,selectStop,previewCandidate,walkPath,screenPoint,playLeg:()=>false,pause(){},routes:routeDetails(legs),map,
    destroy(){observer.disconnect();kakao.maps.event.removeListener(map,'idle',tidy);for(const x of [...shapes,...overlays])x.setMap(null);clearCandidates();}};
}

// 12/01 ①안: A·B 비교 칸 오른쪽의 작은 동선 지도(하루치). A는 주황 선, B는 파랑 선.
// 한 안에만 있는 장소는 그 안 색의 큰 번호 핀, 두 안에 다 있는 장소는 작은 회색 핀.
// 걷는 길 선은 이미 저장된 TMAP 길만 쓴다(/api/walk-route?saved=1, 밖에 새로 묻지 않음). 없으면 두 곳을 점선 직선으로 잇는다.
// 점심 자유시간·숙소 미정처럼 장소가 정해지지 않은 칸은 핀·선을 그리지 않는다.
const PLAN_COLORS=['#16884C','#2F6FD0'];  // 12/03 A안 선: 지도 위에서 잘 보이는 밝은 초록(표의 A안 색과 같음)
export async function mountCompare(host,plans,{show='all'}={}){
  const ticket={};host.routeMount=ticket;
  const 짧은=n=>String(n||'').replace(/^(대구광역시\s*)?(중구|동구)\s+/,'');
  const 핀이름=n=>n.replace(/^저녁 고르기\s*·\s*(중구|동구)?\s*/,'저녁 · ');
  const rows=plans.map(p=>({...p,color:PLAN_COLORS[p.index]||'#555',stops:(p.stops||[]).map(s=>({...s,key:짧은(s.이름)}))}));
  const 누가=new Map();
  for(const p of rows)for(const s of p.stops)if(s.좌표){if(!누가.has(s.key))누가.set(s.key,new Set());누가.get(s.key).add(p.id);}
  // 선: 같은 안 안에서 앞뒤 두 곳이 모두 정해진 구간만(장소 미정 구간 제외)
  const legs=[];
  for(const p of rows)for(let i=1;i<p.stops.length;i++){const a=p.stops[i-1],b=p.stops[i];
    if(a.좌표&&b.좌표&&!a.장소미정&&metres(a.좌표,b.좌표)>=5)legs.push({plan:p,a,b});}
  await Promise.all(legs.map(async leg=>{
    try{const q=new URLSearchParams({a:leg.a.좌표.join(','),b:leg.b.좌표.join(','),saved:'1'});
      const r=await fetch('/api/walk-route?'+q);if(r.ok){const d=await r.json();if(d.points?.length>=2)leg.path=d.points;}}catch{}
  }));
  if(host.routeMount!==ticket)return {show(){},destroy(){}};
  let kakao;
  try{kakao=await loadKakao();}
  catch(error){if(host.routeMount!==ticket)return {show(){},destroy(){}};return drawPlain(host,rows,legs,누가,핀이름,show,error);}
  if(host.routeMount!==ticket)return {show(){},destroy(){}};
  host.innerHTML='<div class="cmp-canvas"></div>';
  const canvas=host.firstElementChild,L=p=>new kakao.maps.LatLng(p[0],p[1]);
  const all=[...rows.flatMap(p=>p.stops.filter(s=>s.좌표).map(s=>s.좌표)),...legs.flatMap(l=>l.path||[])];
  const map=new kakao.maps.Map(canvas,{center:L(all[0]||[35.8685,128.5935]),level:5});map.setMaxLevel?.(8);
  const items=[];// {obj, plans:Set}
  const add=(obj,plans)=>{obj.setMap(map);items.push({obj,plans});return obj;};
  // 겹치는 선이 구분되게 B안 선을 아주 조금 옆으로(약 6m) 민다
  const shift=(path,i)=>i?path.map(p=>[p[0]+.00004,p[1]+.00004]):path;
  for(const leg of legs){const own=new Set([leg.plan.id]),path=shift(leg.path||[leg.a.좌표,leg.b.좌표],leg.plan.index).map(L);
    if(leg.path){add(new kakao.maps.Polyline({path,strokeWeight:8,strokeColor:'#FFFCF4',strokeOpacity:.9}),own);
      add(new kakao.maps.Polyline({path,strokeWeight:4.5,strokeColor:leg.plan.color,strokeOpacity:.95}),own);}
    else add(new kakao.maps.Polyline({path,strokeWeight:3.5,strokeColor:leg.plan.color,strokeOpacity:.85,strokeStyle:'shortdash'}),own);
  }
  // 12/04 번호 핀 다시 짜기: ①아주 가까운 곳(40m 안, 예: 이상화고택·서상돈고택)은 한 핀에 번호를 나란히(B1 B2) 달아 1번이 2번 밑에 숨지 않게,
  // ②장소 이름은 번호와 다른 층(아래 층)에 따로 올려 이름이 다른 번호를 가리지 않게, ③이름끼리·번호와 겹치면 그 이름은 숨기고 번호에 마우스를 올리면 보인다.
  const 묶음=[];
  for(const p of rows){let n=0;for(const s of p.stops){if(!s.좌표)continue;n++;
    let g=묶음.find(g=>metres(g.좌표,s.좌표)<40);
    if(!g){g={좌표:s.좌표,번호:[],이름:new Map(),plans:new Set()};묶음.push(g);}
    g.번호.push({id:p.id,n,color:p.color,key:s.key});g.plans.add(p.id);
    if(!g.이름.has(s.key))g.이름.set(s.key,new Set());g.이름.get(s.key).add(p.id);}}
  const 이름층=[];
  for(const g of 묶음){
    const el=document.createElement('div');el.className='cmp-pin';
    el.title=g.번호.map(x=>`${x.id}${x.n} ${x.key}`).join(' / ');
    el.innerHTML=`<span class="nos">${g.번호.map(x=>`<span class="no" data-plan="${esc(x.id)}" style="--c:${x.color}">${esc(x.id)}${x.n}</span>`).join('')}</span>`;
    const nm=document.createElement('div');nm.className='cmp-name';
    nm.innerHTML=[...g.이름].map(([k,who])=>`<span data-plans="${esc([...who].join(' '))}">${esc(핀이름(k))}</span>`).join('<i>·</i>');
    el.onmouseenter=()=>nm.classList.add('hover');el.onmouseleave=()=>nm.classList.remove('hover');
    add(new kakao.maps.CustomOverlay({position:L(g.좌표),content:el,xAnchor:.5,yAnchor:.5,zIndex:4}),g.plans);
    add(new kakao.maps.CustomOverlay({position:L(g.좌표),content:nm,xAnchor:0,yAnchor:.5,zIndex:1}),g.plans);
    이름층.push({g,el,nm});}
  let 보는안='all';
  // 보이는 번호(핀)를 먼저 모두 자리로 잡고, 이름은 순서대로 놓되 이미 놓인 이름·다른 번호와 겹치면 숨긴다
  const 이름정리=()=>{
    const vis=이름층.filter(x=>보는안==='all'||x.g.plans.has(보는안));
    for(const x of vis){x.nm.classList.remove('hide');
      x.el.querySelectorAll('[data-plan]').forEach(b=>b.hidden=보는안!=='all'&&b.dataset.plan!==보는안);
      x.nm.querySelectorAll('[data-plans]').forEach(b=>b.hidden=보는안!=='all'&&!b.dataset.plans.split(' ').includes(보는안));}
    const 겹침=(a,b)=>a.left<b.right+2&&b.left<a.right+2&&a.top<b.bottom+1&&b.top<a.bottom+1;
    // 번호 핀끼리 겹치면(예: 계산성당 A2 B3와 이상화·서상돈고택 B1 B2) 뒤 핀을 위아래로 조금(한 칸씩) 비켜 놓는다. 확대하면 제자리로 돌아온다.
    const pins=[],옮김=(r,dy)=>({left:r.left,right:r.right,top:r.top+dy,bottom:r.bottom+dy});
    for(const x of vis){x.el.style.transform='';x.nm.style.transform='';x.nm.style.marginLeft=(x.el.offsetWidth/2+4)+'px';}
    for(const x of vis){const r=x.el.getBoundingClientRect();let dy=0;
      for(const step of [0,1,-1,2,-2,3,-3]){dy=step*(r.height+2);if(!pins.some(p=>겹침(옮김(r,dy),p)))break;}
      if(dy){x.el.style.transform=`translateY(${dy}px)`;x.nm.style.transform=`translateY(${dy}px)`;}
      pins.push(옮김(r,dy));}
    const kept=[];
    vis.forEach((x,i)=>{const r=x.nm.getBoundingClientRect();
      const hit=kept.some(k=>겹침(r,k))||pins.some((pr,j)=>j!==i&&겹침(r,pr));
      if(hit)x.nm.classList.add('hide');else kept.push(r);});};
  kakao.maps.event.addListener(map,'idle',()=>requestAnimationFrame(이름정리));
  const b=new kakao.maps.LatLngBounds();for(const p of all)b.extend(L(p));
  // 지도 칸 크기가 정해진 뒤(처음 그릴 때·칸 크기가 바뀔 때) 모든 핀·선이 보이게 다시 맞춘다
  const fitAll=()=>{map.relayout();if(all.length>1)map.setBounds(b,40,40,40,40);else if(all.length)map.setCenter(L(all[0]));};
  fitAll();requestAnimationFrame(fitAll);
  let mealPins=[];
  const api={
    show(which){보는안=which;for(const it of items)it.obj.setMap(which==='all'||it.plans.has(which)?map:null);requestAnimationFrame(이름정리);},
    // 12/03 비교표에서 저녁을 고치는 동안: 그 안의 저녁 후보를 번호 핀으로 찍는다(null이면 지움)
    setMeals(list,index=0){for(const o of mealPins)o.setMap(null);mealPins=[];
      for(const [k,m] of (list||[]).entries()){if(!m.좌표)continue;const el=mealPin(m,k,PLAN_COLORS[index]||'#555');
        const o=new kakao.maps.CustomOverlay({position:L(m.좌표),content:el,xAnchor:.5,yAnchor:.5,zIndex:5});o.setMap(map);mealPins.push(o);}},
    focusMeal(name){for(const el of host.querySelectorAll('[data-meal]'))el.classList.toggle('on',el.dataset.meal===name);},
    destroy(){host.routeMount=null;for(const it of items)it.obj.setMap(null);items.length=0;for(const o of mealPins)o.setMap(null);mealPins=[];},
    __점검:{legs:legs.map(l=>({안:l.plan.id,from:l.a.key,to:l.b.key,저장된길:!!l.path}))}
  };
  host.__비교지도=api.__점검;
  let lastSize='';new ResizeObserver(()=>{const size=canvas.clientWidth+'x'+canvas.clientHeight;if(size!==lastSize){lastSize=size;fitAll();}}).observe(canvas);
  api.show(show);return api;
}

function mealPin(m,k,color){
  const el=document.createElement('div');el.className='cmp-meal'+(m.치킨?' chk':'');el.dataset.meal=m.장소명;el.style.setProperty('--c',color);
  el.title=`저녁 후보 ${k+1} · ${m.이름}`;el.innerHTML=`<span class="no">${k+1}</span><span class="nm">${esc(m.이름)}</span>`;return el;
}
// 카카오 지도를 못 불러올 때(키 없음·등록하지 않은 주소 등): 바탕 지도 없이 같은 핀·선을 그림으로 그린다. 위치 관계만 보는 용도.
function drawPlain(host,rows,legs,누가,핀이름,show,error){
  const pts=[...rows.flatMap(p=>p.stops.filter(s=>s.좌표).map(s=>s.좌표)),...legs.flatMap(l=>l.path||[])];
  const W=Math.max(host.clientWidth,280),H=Math.max(host.clientHeight,260),pad=36;
  const la=pts.map(p=>p[0]),lo=pts.map(p=>p[1]);
  const [y0,y1,x0,x1]=pts.length?[Math.min(...la),Math.max(...la),Math.min(...lo),Math.max(...lo)]:[35.86,35.87,128.59,128.6];
  const k=Math.cos(((y0+y1)/2)*Math.PI/180),sx=(x1-x0)*k||.001,sy=(y1-y0)||.001,sc=Math.min((W-pad*2)/sx,(H-pad*2-30)/sy);
  const ox=(W-sx*sc)/2,oy=(H-30-sy*sc)/2;
  const X=p=>(ox+(p[1]-x0)*k*sc).toFixed(1),Y=p=>(oy+(y1-p[0])*sc).toFixed(1);
  let g='';
  for(const l of legs){const path=(l.path||[l.a.좌표,l.b.좌표]).map(p=>X(p)+','+Y(p)).join(' ');
    g+=`<polyline data-plans="${esc(l.plan.id)}" points="${path}" fill="none" stroke="${l.plan.color}" stroke-width="${l.path?4:3}" stroke-linecap="round" stroke-linejoin="round"${l.path?'':' stroke-dasharray="6 5"'} opacity=".9"/>`;}
  const placed=new Set();
  for(const p of rows){let n=0;for(const s of p.stops){if(!s.좌표)continue;n++;const who=누가.get(s.key)||new Set([p.id]),same=who.size>1;
    if(same){if(placed.has(s.key))continue;placed.add(s.key);}
    const x=X(s.좌표),y=Y(s.좌표),name=esc(핀이름(s.key)),left=+x>W*.62;  // 오른쪽 끝 이름은 핀 왼쪽에 적어 잘리지 않게
    const tx=(d)=>left?`x="${+x-d}" text-anchor="end"`:`x="${+x+d}"`;
    g+=same?`<g data-plans="${[...who].join(' ')}"><circle cx="${x}" cy="${y}" r="5" fill="#9a9a9a" stroke="#fff" stroke-width="2"/><text ${tx(8)} y="${+y+4}" fill="#666">${name}</text></g>`
      :`<g data-plans="${esc(p.id)}"><circle cx="${x}" cy="${y}" r="12" fill="${p.color}" stroke="#fff" stroke-width="2.5"/><text x="${x}" y="${+y+4}" fill="#fff" text-anchor="middle" style="stroke:none">${esc(p.id)}${n}</text><text ${tx(15)} y="${+y+4}" fill="#2b2b2b">${name}</text></g>`;}}
  host.innerHTML=`<svg class="cmp-svg" viewBox="0 0 ${W} ${H}" role="img" aria-label="A·B안 동선 그림(바탕 지도 없음)">${g}</svg><p class="cmp-warn">카카오 지도를 불러오지 못해 바탕 지도 없이 그렸어요. 이 주소(${esc(location.host)})가 카카오 개발자 사이트의 JavaScript SDK 도메인에 등록돼 있는지 확인해 주세요.</p>`;
  host.__비교지도={legs:legs.map(l=>({안:l.plan.id,from:l.a.key,to:l.b.key,저장된길:!!l.path})),대체:true,이유:error?.message};
  const svg=host.querySelector('svg');
  const api={show(which){for(const el of host.querySelectorAll('[data-plans]'))el.style.display=which==='all'||el.dataset.plans.split(' ').includes(which)?'':'none';},
    setMeals(list,index=0){svg.querySelectorAll('.cmp-meal-g').forEach(g=>g.remove());const color=PLAN_COLORS[index]||'#555';
      svg.insertAdjacentHTML('beforeend',(list||[]).filter(m=>m.좌표).map((m,k)=>{const x=X(m.좌표),y=Y(m.좌표);
        return `<g class="cmp-meal-g${m.치킨?' chk':''}" style="color:${color}" data-meal="${esc(m.장소명)}"><title>저녁 후보 ${k+1} · ${esc(m.이름)}</title><rect x="${x-10}" y="${y-10}" width="20" height="20" rx="6" fill="#fff" stroke="${color}" stroke-width="2.5"/><text x="${x}" y="${+y+4}" text-anchor="middle" fill="${color}" style="font-weight:800;stroke:none">${k+1}</text></g>`;}).join(''));},
    focusMeal(name){for(const el of host.querySelectorAll('[data-meal]'))el.classList.toggle('on',el.dataset.meal===name);},
    destroy(){host.routeMount=null;},__점검:host.__비교지도};
  api.show(show);return api;
}
