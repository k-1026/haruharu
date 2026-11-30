import {mount} from './three-map.js';
// 3단계 하루 미리보기(관광객). 정류장 점프: 정류장을 넘길 때마다 포롱이·여울이(낮=크로스백, 저녁·밤·숙소=별랜턴)가
// 지도 위 선택한 정류장 표시로 깡충 이동한다. 실제 길은 지도 앱으로 연결하고, 저녁 선택은 이 기기 메모(랜딩과 같은 키)에만 남긴다.
// 이전 걷기 재생 기능은 three-map.js(playLeg)에 그대로 남아 있다.
const model=globalThis.코스지도모델,$=id=>document.getElementById(id);
const raw=JSON.parse($('tourData').textContent);
const data=Array.isArray(raw)?{일정:raw,저녁:[],메모키:''}:raw;
const steps=model.tourSteps(data.일정||[]);
const days=[...new Set(steps.map(s=>s.일차))];
const IMG={day:'/랜딩_이미지/캐릭터_낮_크로스백.webp',night:'/랜딩_이미지/캐릭터_밤_크로스백_별랜턴.webp'};
const COLOR={day:'#D97718',점심:'#c9b99c',저녁:'#C2551F',밤:'#252D4A',숙박:'#8d8aa6'};
let controller=null,current=null,day=null,mountToken=0,choices={};
try{choices=JSON.parse(localStorage.getItem(data.메모키)||'{}')||{};if(typeof choices!=='object'||Array.isArray(choices))choices={};}catch{choices={};}
const backToken=new URL(location.href).searchParams.get('c');
$('tourBack').href=backToken?'/tour?c='+encodeURIComponent(backToken):'/plan/';
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const dayRows=()=>steps.filter(s=>s.일차===day);
const name=s=>s.시간칸==='점심'?'점심 자유시간':s.시간칸==='저녁'?'저녁 고르기':model.label(s);
const colorOf=s=>COLOR[s.시간칸]||COLOR.day;
function save(){if(!data.메모키)return;try{localStorage.setItem(data.메모키,JSON.stringify(choices));}catch{}}
// 11/30: 밤 고르기도 이 화면에서 한다. 랜딩과 같은 기기 메모 'haruharu:night:<홍보>' {밤 칸 id: 후보 id | 'free'}.
let nightChoices={};
try{nightChoices=JSON.parse(localStorage.getItem(data.밤메모키)||'{}')||{};if(typeof nightChoices!=='object'||Array.isArray(nightChoices))nightChoices={};}catch{nightChoices={};}
const nightOf=s=>s.시간칸==='밤'?((data.밤||[]).find(n=>n.id===s.칸ID)||(data.밤||[]).find(n=>n.day===s.일차)):null;
function saveNight(){if(!data.밤메모키)return;try{localStorage.setItem(data.밤메모키,JSON.stringify(nightChoices));}catch{}}
function chosenName(s){
  const scene=model.tourScene(dayRows(),dayRows().indexOf(s),data.저녁,choices);
  const n=nightOf(s);if(n){const c=n.candidates.find(x=>x.id===nightChoices[n.id]);return c?c.name:name(s);}
  if(s.시간칸!=='저녁'||!scene.dinner)return name(s);
  const meal=(data.저녁||[]).find(m=>m.id===s.칸ID)||(data.저녁||[]).find(m=>m.day===s.일차);
  const c=meal&&meal.candidates.find(x=>x.id===choices[meal.id]);return c?c.name:name(s);
}
function nextLegText(i){
  const rows=dayRows(),a=rows[i],b=rows[i+1];if(!b)return '오늘 일정 끝';
  if(b.시간칸==='숙박')return '다음: 숙소로';
  if(a.시간칸==='저녁'){
    const meal=(data.저녁||[]).find(m=>m.id===a.칸ID)||(data.저녁||[]).find(m=>m.day===a.일차);
    const c=meal&&meal.candidates.find(x=>x.id===choices[meal.id]);
    return c&&Number.isFinite(c.night)?`다음까지 걸어서 ${c.night}분`:'다음: 저녁 구역에서 출발';
  }
  const m=a.다음이동?.도보분;return Number.isFinite(m)?`다음까지 걸어서 ${m}분`:'다음 정류장으로';
}
function drawTrack(){
  const rows=dayRows(),i=rows.indexOf(current);
  $('tourTrack').innerHTML=`<span class="tour-fill" style="width:calc((100% - 28px) * ${rows.length>1?i/(rows.length-1):0})"></span>`+
    rows.map((s,k)=>`<button type="button" role="tab" class="tour-dot${k>i?' todo':''}${k===i?' cur':''}" style="--c:${colorOf(s)}" aria-selected="${k===i}" aria-label="${k+1}번째 정류장 ${esc(chosenName(s))}" data-stop="${s.순번}">${k+1}</button>`).join('');
  $('tourTrack').querySelectorAll('[data-stop]').forEach(b=>b.onclick=()=>selectStep(Number(b.dataset.stop)));
  $('tourCaption').innerHTML=`<b><span>${i+1}/${rows.length}</span>${esc(chosenName(current))}</b><small>${esc(nextLegText(i))}</small>`;
}
// 11/30 사용자 승인 '짧게 걸어가는 점프': 정류장을 바꾸면 약 1초 동안 걷는 그림으로 다음 정류장까지 곧게 이동한다.
// 실제 길을 따라가지 않는다(길 안내로 오해하지 않게). 움직임 줄이기 설정이면 바로 이동한다.
const WALK={p:'/plan/characters/transparent/raccoon-side.png',y:'/plan/characters/transparent/weasel-side.png'};
const calm=matchMedia('(prefers-reduced-motion: reduce)');
function walkBetween(from,to,done){
  // from: 이전 정류장 표시, to: 새 캐릭터 그림. 두 점 사이를 곧게 걷는다(실제 길 아님).
  if(!from||!to||calm.matches){done();return;}
  // to: 도착 캐릭터 그림(숨긴 채 자리만 잡힘). 지도가 확대·이동하는 동안 도착점이 바뀌므로 매 프레임 다시 읽는다.
  const start=()=>{const r=from.getBoundingClientRect();return {x:r.left+r.width/2,y:r.top+8};};let a=start();const at=()=>{const r=to.getBoundingClientRect();return {x:r.left+r.width/2,y:r.bottom};};
  let b=at();const dist=Math.hypot(b.x-a.x,b.y-a.y);if(dist<6){done();return;}
  const w=document.createElement('div');w.className='tour-walker';w.setAttribute('aria-hidden','true');
  w.innerHTML=`<img src="${WALK.y}" alt=""><img src="${WALK.p}" alt="">`;document.body.append(w);
  const t0=performance.now(),D=Math.min(1400,Math.max(700,dist*6));   // 가까우면 짧게, 멀면 조금 길게
  (function step(now){
    if(!w.isConnected){done();return;}
    const k=Math.min(1,(now-t0)/D),e=k<.5?2*k*k:1-Math.pow(-2*k+2,2)/2;b=at();a=start();w.classList.toggle('left',b.x<a.x);
    w.style.left=(a.x+(b.x-a.x)*e)+'px';w.style.top=(a.y+(b.y-a.y)*e)+'px';
    if(k<1)requestAnimationFrame(step);else{w.remove();done();}
  })(t0);
}
function placeCharacter(scene,hop){
  // 출발점: 이전 정류장 표시(지도가 움직여도 함께 움직이는 요소). 지도 밖 카드에 있었으면 걷지 않는다.
  const prev=document.querySelector('.tour-pair.on-map');const from=hop&&prev?prev.parentElement:null;
  document.querySelectorAll('.tour-walker').forEach(x=>x.remove());
  document.querySelectorAll('.tour-pair').forEach(x=>{x.parentElement?.classList.remove('has-pair');x.remove();});
  const img=document.createElement('img');img.className='tour-pair'+(hop?' hop':'');img.alt='포롱이와 여울이';img.src=IMG[scene.image];
  const marker=document.querySelector('#mapbox .stop-marker.is-focused')||document.querySelector(`#mapbox [data-map-stop="${current.순번}"]`);
  if(marker&&marker.tagName!=='g'){
    img.classList.add('on-map');marker.classList.add('has-pair');marker.append(img);
    if(from){img.classList.remove('hop');img.style.animation='none';img.style.visibility='hidden';
      walkBetween(from,img,()=>{img.style.visibility='';img.style.animation='';});}
  }
  else{img.classList.add('in-card');$('tourScene').prepend(img);}
}
function drawScene(hop){
  const rows=dayRows(),i=rows.indexOf(current),s=current,scene=model.tourScene(rows,i,data.저녁,choices);
  $('tourScene').style.setProperty('--c',colorOf(s));
  $('tourStep').textContent=`DAY ${s.일차} · ${s.시각||s.시간칸||'관광'}`;
  $('tourTitle').textContent=name(s);
  $('tourDescription').textContent=s.시간칸==='점심'?`${s.자유권역?.이름||'주변'}에서 자유롭게 식사해요. 식당이나 다시 모일 곳을 정하지 않아요.`:
    s.시간칸==='저녁'?'저녁은 원하는 곳에서 먹어요. 식사는 각자 결제해요.':
    s.시간칸==='숙박'?'숙소는 여행 상품 안내를 따라 주세요.':'';
  $('tourDescription').hidden=!$('tourDescription').textContent;
  const b=scene.bubble;$('tourBubble').hidden=!b;
  if(b){$('tourBubble').className='tour-bubble '+(b.who==='포롱이'?'po':'yo');$('tourBubble').innerHTML=`<b>${esc(b.who)}</b><span>${esc(b.text)}</span>`;}
  $('tourDinner').hidden=!scene.dinner;
  if(scene.dinner){
    const meal=(data.저녁||[]).find(m=>m.id===s.칸ID)||(data.저녁||[]).find(m=>m.day===s.일차),pick=choices[meal.id];
    $('tourDinner').innerHTML=`<p class="tour-pick-lead">저녁 먹을 곳을 하나 골라 주세요. 고른 곳에서 밤 일정으로 이어져요.</p><div class="tour-cards">${scene.dinner.map(c=>`<button type="button" class="tour-card-pick" data-pick="${esc(c.id)}" aria-pressed="${pick===c.id}" ${c.available?'':'disabled'}><b>${c.chicken?'<span class="chk">대구 치킨</span>':''}${esc(c.name)}</b><span class="min">${c.walk!=null?`걸어서 ${c.walk}분`:''}</span><small>${!c.available?'이 일정에서는 고를 수 없어요':c.far?'조금 멀어요 · 택시나 버스 추천':'방문 전 영업시간을 확인해 주세요'}</small></button>`).join('')}</div>
      <button type="button" class="tour-free" data-pick="free" aria-pressed="${pick==='free'}">다른 곳에서 먹을게요</button>
      <p class="tour-memo">${esc(model.dinnerMemo(meal,pick))} 이 휴대폰에만 저장돼요.</p>`;
    $('tourDinner').querySelectorAll('[data-pick]').forEach(btn=>btn.onclick=()=>{choices={...choices,[meal.id]:btn.dataset.pick};save();drawTrack();drawScene(false);});
  }
  $('tourNight').hidden=!scene.nightText;$('tourNight').textContent=scene.nightText||'';
  const night=nightOf(s);$('tourNightPick').hidden=!night;
  if(night){
    const pick=nightChoices[night.id],got=night.candidates.find(c=>c.id===pick);
    $('tourNightPick').innerHTML=`<p class="tour-pick-lead">밤에 갈 곳을 하나 골라 두세요. 고른 곳이 정류장 이름에 표시돼요.</p><div class="tour-cards">${night.candidates.map(c=>`<button type="button" class="tour-card-pick" data-night="${esc(c.id)}" aria-pressed="${pick===c.id}"><b>${esc(c.name)}</b><small>${esc(c.ko||'')}</small></button>`).join('')}</div>
      <button type="button" class="tour-free" data-night="free" aria-pressed="${pick==='free'}">다른 곳에서 쉴게요</button>
      <p class="tour-memo">${got?`고른 곳: ${esc(got.name)}.`:pick==='free'?'다른 곳에서 쉬기로 했어요.':'아직 고르지 않았어요.'} 이 휴대폰에만 저장돼요.</p>
      ${night.rain?`<p class="tour-memo">${esc(night.rain)}</p>`:''}`;
    $('tourNightPick').querySelectorAll('[data-night]').forEach(btn=>btn.onclick=()=>{nightChoices={...nightChoices,[night.id]:btn.dataset.night};saveNight();drawTrack();drawScene(false);});
  }
  $('tourRest').hidden=true;
  $('tourDirections').replaceChildren();
  // 11/30: 네이버지도 앱(일본어 지원)을 먼저 열고, 앱이 없을 때를 위해 카카오 웹 지도를 작게 함께 둔다.
  const link=(text,url,web)=>{if(!url)return;const a=document.createElement('a');a.textContent=text;a.href=url;a.rel='noopener';$('tourDirections').append(a);
    if(web){const w=document.createElement('a');w.className='web-alt';w.textContent='앱이 없으면 웹 지도 ↗';w.href=web;w.target='_blank';w.rel='noopener';$('tourDirections').append(w);}};
  const to=rows[i+1];
  if(to&&model.tourism(s)&&model.tourism(to)&&!to.이전연결없음)link('네이버지도 길찾기 ↗',model.naverRoute(s,to,'foot'),model.directions(s,to,'foot'));
  const point=s.시간칸==='점심'?s.자유권역?.중심:s.좌표;
  const 이름=s.시간칸==='점심'?s.자유권역?.이름:name(s);
  // 11/30: 밤에 코스 장소가 아닌 다른 후보를 골랐으면 그 곳을 지도에서 찾게 한다(좌표가 없어 이름 검색).
  const nightPick=night&&night.candidates.find(c=>c.id===nightChoices[night.id]&&c!==night.candidates[0]);
  if(nightPick){const q=nightPick.q||nightPick.name;link('고른 곳 지도에서 보기 ↗',model.naverSearch('대구 '+q),model.kakaoSearch(q));}
  else if(model.valid(point))link(s.시간칸==='점심'?'자유 권역 지도 보기 ↗':'이 장소 지도 보기 ↗',model.naverPlace(이름,point),'https://map.kakao.com/link/map/'+encodeURIComponent(이름)+','+point.join(','));
  // 점심은 식당을 정하지 않는다. 관광객이 지도 앱에서 직접 근처 음식점을 찾게 한다.
  if(s.시간칸==='점심'&&s.자유권역?.이름){const q=s.자유권역.이름.replace(/\s*주변$/,'')+' 음식점';link('근처 음식점 찾기 ↗',model.naverSearch(q),model.kakaoSearch(q));}
  const prev=rows[i-1],next=rows[i+1];
  $('tourPrev').disabled=!prev;$('tourPrev').textContent='‹ 이전';$('tourPrev').onclick=()=>prev&&selectStep(prev.순번);
  $('tourNext').disabled=!next;$('tourNext').textContent=next?(next.시간칸==='저녁'?'저녁 고르기 ›':'다음 ›'):'오늘 끝';$('tourNext').onclick=()=>next&&selectStep(next.순번);
  placeCharacter(scene,hop);
}
async function selectStep(number){
  const step=steps.find(s=>s.순번===number);if(!step)return;
  const moved=current&&current.순번!==number;current=step;
  if(day!==step.일차){
    day=step.일차;controller?.destroy();controller=null;const token=++mountToken;
    for(const b of $('tourDays').querySelectorAll('button'))b.setAttribute('aria-pressed',String(b.dataset.day===String(day)));
    drawTrack();drawScene(false);
    try{
      const created=await mount($('mapbox'),dayRows(),{tourist:true,onSelect(n,event){if(!event?.playback&&n!==current?.순번)selectStep(n);}});
      if(token!==mountToken){created?.destroy();return;}controller=created;
    }catch{if(token!==mountToken)return;$('mapbox').textContent='지도를 불러오지 못했어요. 아래 정류장과 지도 앱 링크로 확인할 수 있어요.';}
  }
  controller?.selectStop(current.순번,{notify:false});drawTrack();drawScene(moved);
}
for(const d of days){const b=document.createElement('button');b.type='button';b.textContent='DAY '+d;b.dataset.day=d;b.onclick=()=>selectStep(steps.find(s=>s.일차===d).순번);$('tourDays').append(b);}
$('tourShare').onclick=async()=>{
  const url=backToken?location.origin+'/tour?c='+encodeURIComponent(backToken):'';
  const text=model.shareText(steps.filter(s=>s.일차===(days[0]??1)),data.저녁,choices,url);
  $('tourShareOut').textContent=text;$('tourShareOut').hidden=false;
  try{if(navigator.share){await navigator.share({text});$('tourShareMsg').textContent='공유 창을 열었어요.';}
    else{await navigator.clipboard.writeText(text);$('tourShareMsg').textContent='글을 복사했어요. 카카오톡 등에 붙여 넣어 보내 주세요.';}}
  catch{$('tourShareMsg').textContent='아래 글을 길게 눌러 복사해 주세요.';}
};
globalThis.__하루미리보기={selectStep};
if(steps.length)selectStep(steps[0].순번);else{$('tourTitle').textContent='여행 일정을 준비하고 있어요.';$('tourNext').disabled=true;$('tourPrev').disabled=true;}
