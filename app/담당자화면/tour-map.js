import {mount} from './kakao-map.js';
// 3단계 하루 미리보기(관광객). 정류장 점프: 정류장을 넘길 때마다 포롱이·여울이(낮=크로스백, 저녁·밤·숙소=별랜턴)가
// 지도 위 선택한 정류장 표시로 깡충 이동한다. 실제 길은 지도 앱으로 연결하고, 저녁 선택은 이 기기 메모(랜딩과 같은 키)에만 남긴다.
// 카카오 지도(kakao-map.js)에 그린다. 카카오를 못 불러오면 기존 입체 지도로 그린다. 이전 걷기 재생 기능은 three-map.js(playLeg)에 남아 있다.
const model=globalThis.코스지도모델,$=id=>document.getElementById(id);
const raw=JSON.parse($('tourData').textContent);
const data=Array.isArray(raw)?{일정:raw,저녁:[],메모키:''}:raw;
const steps=model.tourSteps(data.일정||[]);
// 12/01: 점심 후보도 저녁과 같은 기기 메모(칸 id가 달라 섞이지 않음)에 고른 곳을 남긴다.
const MEALS=[...(data.저녁||[]),...(data.점심||[])];
const mealOf=s=>MEALS.find(m=>m.id===s.칸ID)||(s.시간칸==='저녁'?(data.저녁||[]).find(m=>m.day===s.일차):null);
const days=[...new Set(steps.map(s=>s.일차))];
const IMG={day:'/랜딩_이미지/캐릭터_낮_크로스백.webp',night:'/랜딩_이미지/캐릭터_밤_크로스백_별랜턴.webp'};
const COLOR={day:'#D97718',점심:'#c9b99c',저녁:'#C2551F',밤:'#252D4A',숙박:'#8d8aa6'};
let controller=null,current=null,day=null,mountToken=0,choices={},prevStop=null;
try{choices=JSON.parse(localStorage.getItem(data.메모키)||'{}')||{};if(typeof choices!=='object'||Array.isArray(choices))choices={};}catch{choices={};}
const backToken=new URL(location.href).searchParams.get('c');
$('tourBack').href=backToken?'/tour?c='+encodeURIComponent(backToken):'/plan/';
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const dayRows=()=>steps.filter(s=>s.일차===day);
// 11/30 일본어판 → 12/02 다국어: 랜딩에서 고른 언어(같은 기기 메모 'haruharu:landing:<홍보>:lang')나 ?lang=을 따르되,
// 이 코스가 1단계에서 고른 언어(data.언어들)만 쓴다(영어권이면 한국어·English만). 장소 이름·소개는 랜딩과 같은
// 용어집 표기·확정 번역(data.번역)만 쓰고, 없으면 한국어 이름을 그대로 둔다. 일본어 고정 글자는 아래 L()의 둘째 칸,
// 영어·중국어는 서버가 화면낱말표 '캐릭터지도' 묶음에서 넘긴 data.글자(한국어 원문 열쇠).
const LANGS=data.언어들||['ko'];
let lang=new URL(location.href).searchParams.get('lang');
if(!lang){try{lang=JSON.parse(localStorage.getItem(data.언어키)||'null');}catch{lang=null;}}
if(!LANGS.includes(lang))lang='ko';
const J=()=>lang==='ja';
const fill=(t,v)=>v?String(t).replace(/\{(\w+)\}/g,(m,k)=>v[k]??m):t;
const L=(ko,ja,v)=>fill(lang==='ko'?ko:J()?ja:(((data.글자||{})[lang]||{})[ko]||ko),v);
// 12/01 용어집 v0.14: 일본어 화면 식당 이름 = 국문 상호 + （가타카나 읽기）. 서버가 준 nameJa만 쓰고 없으면 한글 상호.
// 12/02: 영어·중국어 화면은 nameI18n(국문 상호 + 로마자 읽기, 서버가 규칙으로 만든 AI 초안).
const CN=c=>(J()&&c.nameJa)||(c.nameI18n||{})[lang]||c.name;
const trOf=s=>((data.번역||{})[lang]||(J()?data.일본어:null)||{})[s.칸ID]||{};
const WHO=w=>L(w,{포롱이:'ポロン',여울이:'ヨウリ'}[w]||w);
const SLOT_JA={오전:'午前',낮:'日中',오후:'午後',점심:'お昼',저녁:'夕方',밤:'夜',숙박:'宿泊'};
const slotName=w=>lang==='ko'?w:J()?(SLOT_JA[w]||w):(((data.글자||{})[lang]||{})['시간칸:'+w]||w);
const name=s=>s.시간칸==='점심'?L('점심 자유시간','お昼の自由時間'):s.시간칸==='저녁'?L('저녁 고르기','夕食えらび'):(s.시간칸==='숙박'&&lang!=='ko')?L('숙박','宿泊'):lang!=='ko'?(trOf(s).이름||model.label(s)):model.label(s);
const colorOf=s=>COLOR[s.시간칸]||COLOR.day;
function save(){if(!data.메모키)return;try{localStorage.setItem(data.메모키,JSON.stringify(choices));}catch{}}
// 11/30: 밤 고르기도 이 화면에서 한다. 랜딩과 같은 기기 메모 'haruharu:night:<홍보>' {밤 칸 id: 후보 id | 'free'}.
let nightChoices={};
try{nightChoices=JSON.parse(localStorage.getItem(data.밤메모키)||'{}')||{};if(typeof nightChoices!=='object'||Array.isArray(nightChoices))nightChoices={};}catch{nightChoices={};}
const nightOf=s=>s.시간칸==='밤'?((data.밤||[]).find(n=>n.id===s.칸ID)||(data.밤||[]).find(n=>n.day===s.일차)):null;
function saveNight(){if(!data.밤메모키)return;try{localStorage.setItem(data.밤메모키,JSON.stringify(nightChoices));}catch{}}
function chosenName(s){
  const scene=model.tourScene(dayRows(),dayRows().indexOf(s),MEALS,choices);
  const n=nightOf(s);if(n){const c=n.candidates.find(x=>x.id===nightChoices[n.id]);return c?c.name:name(s);}
  if(!['저녁','점심'].includes(s.시간칸)||!scene.dinner)return name(s);
  const meal=mealOf(s);
  const c=meal&&meal.candidates.find(x=>x.id===choices[meal.id]);return c?CN(c):name(s);
}
// 12/02: 지도에 넘길 정류장 목록. 식사 칸에서 식당을 골랐으면 그 식당 자리·이름으로 정류장을 옮긴다(동선이 그 식당을 지나게).
function pickedMeal(s){
  if(!['저녁','점심'].includes(s.시간칸))return null;const meal=mealOf(s);
  const c=meal&&meal.candidates.find(x=>x.id===choices[meal.id]);return c&&model.valid(c.point)?c:null;
}
function mapRows(){
  return dayRows().map(r=>{
    const c=pickedMeal(r);if(c)return {...r,고른식당:{point:c.point},표시명:CN(c)};
    return lang==='ko'?r:['점심','저녁','숙박'].includes(r.시간칸)?{...r,표시명:name(r)}:trOf(r).이름?{...r,표시명:trOf(r).이름}:r;
  });
}
function nextLegText(i){
  const rows=dayRows(),a=rows[i],b=rows[i+1];if(!b)return L('오늘 일정 끝','今日の予定はここまで');
  if(b.시간칸==='숙박')return L('다음: 숙소로','次：宿へ');
  if(a.시간칸==='저녁'){
    const meal=(data.저녁||[]).find(m=>m.id===a.칸ID)||(data.저녁||[]).find(m=>m.day===a.일차);
    const c=meal&&meal.candidates.find(x=>x.id===choices[meal.id]);
    return c&&Number.isFinite(c.night)?L('다음까지 걸어서 {n}분','次まで徒歩{n}分',{n:c.night}):L('다음: 저녁 구역에서 출발','次：夕食エリアから出発');
  }
  const m=a.다음이동?.도보분;return Number.isFinite(m)?L('다음까지 걸어서 {n}분','次まで徒歩{n}分',{n:m}):L('다음 정류장으로','次の停留所へ');
}
function drawTrack(){
  const rows=dayRows(),i=rows.indexOf(current);
  $('tourTrack').innerHTML=`<span class="tour-fill" style="width:calc((100% - 28px) * ${rows.length>1?i/(rows.length-1):0})"></span>`+
    rows.map((s,k)=>`<button type="button" role="tab" class="tour-dot${k>i?' todo':''}${k===i?' cur':''}" style="--c:${colorOf(s)}" aria-selected="${k===i}" aria-label="${esc(L('{n}번째 정류장','{n}番目の停留所',{n:k+1}))} ${esc(chosenName(s))}" data-stop="${s.순번}">${k+1}</button>`).join('');
  $('tourTrack').querySelectorAll('[data-stop]').forEach(b=>b.onclick=()=>selectStep(Number(b.dataset.stop)));
  $('tourCaption').innerHTML=`<b><span>${i+1}/${rows.length}</span>${esc(chosenName(current))}</b><small>${esc(nextLegText(i))}</small>`;
}
// 11/30 사용자 승인 '짧게 걸어가는 점프': 정류장을 바꾸면 걷는 그림으로 다음 정류장까지 이동한다.
// 12/02 사용자 요청: 걷는 길을 지도에 그린 선과 맞춘다. 지도가 준 선의 점(controller.walkPath)을 따라 걷고,
// 선을 못 받으면(기본 입체 지도 등) 예전처럼 곧게 걷는다. 미리보기 그림일 뿐 실제 위치·길 안내가 아니다. 움직임 줄이기 설정이면 바로 이동한다.
// 12/03 사용자: 걸을 때 둘이 마주 본다 → 옆모습 원본은 여울이(족제비)가 왼쪽, 포롱이(너구리)가 오른쪽을 본다.
// 여울이만 뒤집어(.y) 둘 다 오른쪽을 보게 하고, 왼쪽으로 걸을 때(.left)는 둘을 함께 뒤집는다(tour-map.css).
const WALK={p:'/plan/characters/transparent/raccoon-side.png',y:'/plan/characters/transparent/weasel-side.png'};
const calm=matchMedia('(prefers-reduced-motion: reduce)');
const metres=(a,b)=>{const k=Math.cos(a[0]*Math.PI/180);return Math.hypot((b[0]-a[0])*110540,(b[1]-a[1])*111320*k);};
function walkBetween(from,to,done,path){
  // from: 이전 정류장 표시, to: 새 캐릭터 그림, path: 지도 선의 위도·경도 점들(없으면 곧게).
  if(!from||!to||calm.matches){done();return;}
  if(path?.length>=2&&controller?.screenPoint){walkAlong(from,to,path,done);return;}
  // to: 도착 캐릭터 그림(숨긴 채 자리만 잡힘). 지도가 확대·이동하는 동안 도착점이 바뀌므로 매 프레임 다시 읽는다.
  const start=()=>{const r=from.getBoundingClientRect();return {x:r.left+r.width/2,y:r.top+8};};let a=start();const at=()=>{const r=to.getBoundingClientRect();return {x:r.left+r.width/2,y:r.bottom};};
  let b=at();const dist=Math.hypot(b.x-a.x,b.y-a.y);if(dist<6){done();return;}
  const w=document.createElement('div');w.className='tour-walker';w.setAttribute('aria-hidden','true');
  w.innerHTML=`<img class="y" src="${WALK.y}" alt=""><img class="p" src="${WALK.p}" alt="">`;document.body.append(w);
  const t0=performance.now(),D=Math.min(1400,Math.max(700,dist*6));   // 가까우면 짧게, 멀면 조금 길게
  (function step(now){
    if(!w.isConnected){done();return;}
    const k=Math.min(1,(now-t0)/D),e=k<.5?2*k*k:1-Math.pow(-2*k+2,2)/2;b=at();a=start();w.classList.toggle('left',b.x<a.x);
    w.style.left=(a.x+(b.x-a.x)*e)+'px';w.style.top=(a.y+(b.y-a.y)*e)+'px';
    if(k<1)requestAnimationFrame(step);else{w.remove();done();}
  })(t0);
}
function walkAlong(from,to,path,done){
  const ctl=controller,P=p=>ctl.screenPoint(p);
  // 캐릭터가 서는 자리는 핀 기준으로 늘 같은 만큼 떨어져 있다. 도착 핀에서 그 차이를 재서 선 전체에 똑같이 더한다
  // (이전 핀은 화면 밖으로 나가면 지도가 지워 버려 기준으로 쓰지 않는다).
  const at=()=>{const r=to.getBoundingClientRect();return {x:r.left+r.width/2,y:r.bottom};};
  const lengths=[0];for(let i=1;i<path.length;i++)lengths.push(lengths[i-1]+metres(path[i-1],path[i]));
  const total=lengths.at(-1);if(!total){done();return;}
  const pointAt=d=>{let i=1;while(i<lengths.length-1&&lengths[i]<d)i++;const f=(d-lengths[i-1])/((lengths[i]-lengths[i-1])||1),a=path[i-1],b=path[i];return [a[0]+(b[0]-a[0])*f,a[1]+(b[1]-a[1])*f];};
  // 화면에서 선 길이(픽셀)로 걷는 시간을 정한다: 가까우면 짧게, 멀면 길게(최대 약 2.6초).
  let px=0;for(let i=1;i<path.length;i++){const a=P(path[i-1]),b=P(path[i]);px+=Math.hypot(b.x-a.x,b.y-a.y);}
  if(px<6){done();return;}
  const w=document.createElement('div');w.className='tour-walker';w.setAttribute('aria-hidden','true');
  w.innerHTML=`<img class="y" src="${WALK.y}" alt=""><img class="p" src="${WALK.p}" alt="">`;document.body.append(w);
  const t0=performance.now(),D=Math.min(2600,Math.max(900,px*4));let lastX=null;
  (function step(now){
    if(!w.isConnected||controller!==ctl){w.remove();done();return;}
    const k=Math.min(1,(now-t0)/D),e=k<.5?2*k*k:1-Math.pow(-2*k+2,2)/2;
    // 처음 15%는 이전 자리에서 선 위로 내려오고, 가운데는 발이 선 위를 밟고, 마지막 15%에 도착 자리로 올라선다.
    const p=P(pointAt(total*e)),s1=at(),p1=P(path.at(-1)),lift=Math.max(0,1-e/.15)+Math.max(0,(e-.85)/.15);
    const x=p.x+(s1.x-p1.x)*lift,y=p.y+(s1.y-p1.y)*lift;
    if(lastX!=null&&Math.abs(x-lastX)>.3)w.classList.toggle('left',x<lastX);lastX=x;
    // 지도 칸 밖(위쪽 글·아래 버튼 위)으로는 보이지 않게 한다.
    const box=document.querySelector('#mapbox .kmap-canvas')?.getBoundingClientRect();
    w.style.opacity=box&&(x<box.left||x>box.right||y<box.top+20||y>box.bottom+10)?'0':'';
    w.style.left=x+'px';w.style.top=y+'px';
    if(k<1)requestAnimationFrame(step);else{w.remove();done();}
  })(t0);
}
function placeCharacter(scene,hop){
  // 출발점: 이전 정류장 표시(지도가 움직여도 함께 움직이는 요소). 지도 밖 카드에 있었으면 걷지 않는다.
  const prev=document.querySelector('.tour-pair.on-map');const from=hop&&prev?prev.parentElement:null;
  document.querySelectorAll('.tour-walker').forEach(x=>x.remove());
  document.querySelectorAll('.tour-pair').forEach(x=>{x.parentElement?.classList.remove('has-pair');x.remove();});
  const img=document.createElement('img');img.className='tour-pair'+(hop?' hop':'');img.alt=L('포롱이와 여울이','ポロンとヨウリ');img.src=IMG[scene.image];
  const marker=document.querySelector('#mapbox .stop-marker.is-focused')||document.querySelector(`#mapbox [data-map-stop="${current.순번}"]`);
  if(marker&&marker.tagName!=='g'){
    img.classList.add('on-map');marker.classList.add('has-pair');marker.append(img);
    if(from){img.classList.remove('hop');img.style.animation='none';img.style.visibility='hidden';
      walkBetween(from,img,()=>{img.style.visibility='';img.style.animation='';},prevStop!=null?controller?.walkPath?.(prevStop,current.순번):null);}
  }
  else{img.classList.add('in-card');$('tourScene').prepend(img);}
}
function drawScene(hop){
  const rows=dayRows(),i=rows.indexOf(current),s=current,scene=model.tourScene(rows,i,MEALS,choices);
  $('tourScene').style.setProperty('--c',colorOf(s));
  const when=s.시각||s.시간칸||'관광';
  $('tourStep').textContent=`DAY ${s.일차} · ${slotName(when)}`;
  $('tourTitle').textContent=name(s);
  const lunchPick=s.시간칸==='점심'&&!!scene.dinner;
  $('tourDescription').textContent=lunchPick?L('점심은 자유시간이에요. 아래 후보를 참고하거나 주변 어디서든 먹어도 돼요. 식사는 각자 결제해요.','お昼は自由時間です。下の候補を参考にしても、近くのどこで食べてもかまいません。お支払いは各自です。'):s.시간칸==='점심'?L('{area}에서 자유롭게 식사해요. 식당이나 다시 모일 곳을 정하지 않아요.','近くで自由に食事をします。お店や集合場所は決めていません。',{area:s.자유권역?.이름||'주변'}):
    s.시간칸==='저녁'?L('저녁은 원하는 곳에서 먹어요. 식사는 각자 결제해요.','夕食はお好きなお店で。お支払いは各自です。'):
    s.시간칸==='숙박'?L('숙소는 여행 상품 안내를 따라 주세요.','宿泊は旅行商品のご案内に従ってください。'):'';
  $('tourDescription').hidden=!$('tourDescription').textContent;
  let b=scene.bubble;
  // 외국어: 점심·저녁 감탄은 고정 글자, 장소 소개(여울이)는 그 언어 확정 번역만. 없으면 말풍선을 숨긴다(한국어를 섞지 않음).
  if(b&&lang!=='ko'){const text=s.시간칸==='점심'?L(b.text,'おなかすいた！何を食べるかゆっくり選ぼう！'):s.시간칸==='저녁'?L(b.text,'今日の夕食はチキンはどう？ほかのものもいいよ！'):trOf(s).소개;b=text?{who:b.who,text}:null;}
  $('tourBubble').hidden=!b;
  if(b){$('tourBubble').className='tour-bubble '+(b.who==='포롱이'?'po':'yo');$('tourBubble').innerHTML=`<b>${esc(WHO(b.who))}</b><span>${esc(b.text)}</span>`;}
  $('tourDinner').hidden=!scene.dinner;
  if(scene.dinner){
    const meal=mealOf(s),pick=choices[meal.id];
    const hasNight=rows.some(r=>r.시간칸==='밤');
    // 12/03 사용자: 치킨 이야기를 고르는 순간에 한 장. 사실은 랜딩 치킨 카드(신민지 원고 · 12/1 검토)에서 그대로 가져온다.
    // 영어·중국어는 원고가 없어 랜딩처럼 보이지 않는다. 치킨 후보가 없는 저녁·점심에는 넣지 않는다.
    const story=!lunchPick&&s.시간칸==='저녁'&&scene.dinner.some(c=>c.chicken)&&['ko','ja'].includes(lang)
      ?`<aside class="tour-story" aria-label="${L('치킨 이야기','チキンのお話')}"><h3><span class="tour-story-ic" aria-hidden="true"><svg viewBox="0 0 24 24"><path fill="currentColor" d="M14.6 3.2c3.4 0 6.2 2.8 6.2 6.2 0 3.9-3.6 6.6-7.4 6.1l-3 3a2.1 2.1 0 1 1-2.9 2.9 2.1 2.1 0 1 1-2.9-2.9 2.1 2.1 0 1 1 2.9-2.9l3-3c-.5-3.8 2.2-7.4 6.1-7.4z"/></svg></span>${L('왜 대구에서 치킨일까?','なぜ大邱でチキン？')}</h3>
        <p>${L("한국관광공사 'K-로컬 미식여행 33선' 지도에 대구 음식으로 치킨이 실려 있어요. 동성로에는 1978년에 문을 연 통닭집 기록도 있어요.",'韓国観光公社「K-ローカル美食旅行33選」の地図に、大邱の料理としてチキンが載っています。東城路には1978年に開業したトンダク店の記録もあります。')}</p>
        <small>${L('출처: 한국관광공사','出典：韓国観光公社')}${backToken?` · <a href="/tour?c=${encodeURIComponent(backToken)}${lang!=='ko'?'&lang='+encodeURIComponent(lang):''}#chickenIntro">${L('이야기 더 읽기','お話をもっと読む')}</a>`:''}</small></aside>`:'';
    $('tourDinner').innerHTML=`${story}<p class="tour-pick-lead">${lunchPick?L('점심 먹을 곳을 골라 두세요. 걸어서 가까운 식당 후보예요.','お昼に食べるお店を選んでおきましょう。歩いて行ける近くのお店です。'):(hasNight?L('저녁 먹을 곳을 하나 골라 주세요. 고른 곳에서 밤 일정으로 이어져요.','夕食のお店をひとつ選んでください。選んだお店から夜の予定につながります。'):L('저녁 먹을 곳을 하나 골라 주세요. 먼 곳은 택시나 버스를 이용해 주세요.','夕食のお店をひとつ選んでください。遠いお店はタクシーやバスをご利用ください。'))}</p><div class="tour-cards">${scene.dinner.map(c=>`<button type="button" class="tour-card-pick" data-pick="${esc(c.id)}" aria-pressed="${pick===c.id}" ${c.available?'':'disabled'}><b>${c.chicken?`<span class="chk">${L('대구 치킨','大邱チキン')}</span>`:''}${esc(CN(c))}</b><span class="min">${c.walk!=null?L('걸어서 {n}분','徒歩{n}分',{n:c.walk}):''}</span><small>${!c.available?L('이 일정에서는 고를 수 없어요','この日程では選べません'):c.far?L('조금 멀어요 · 택시나 버스 추천','少し遠いです・タクシーやバスがおすすめ'):L('방문 전 영업시간을 확인해 주세요','営業時間は訪問前にご確認ください')}</small></button>`).join('')}</div>
      <button type="button" class="tour-free" data-pick="free" aria-pressed="${pick==='free'}">${L('다른 곳에서 먹을게요','ほかのお店で食べます')}</button>
      <p class="tour-memo">${esc(lang!=='ko'?dinnerMemoL(meal,pick):model.dinnerMemo(meal,pick))} ${L('이 휴대폰에만 저장돼요.','この端末にだけ保存されます。')}</p>`;
    $('tourDinner').querySelectorAll('[data-pick]').forEach(btn=>btn.onclick=()=>{const before=pickedMeal(s);choices={...choices,[meal.id]:btn.dataset.pick};save();drawTrack();drawScene(false);if(before!==pickedMeal(s))redrawMap();});
  }
  const nt=lang!=='ko'?nightTextL(rows,i):scene.nightText;
  $('tourNight').hidden=!nt;$('tourNight').textContent=nt||'';
  const night=nightOf(s);$('tourNightPick').hidden=!night;
  if(night){
    const pick=nightChoices[night.id],got=night.candidates.find(c=>c.id===pick);
    $('tourNightPick').innerHTML=`<p class="tour-pick-lead">${L('밤에 갈 곳을 하나 골라 두세요. 고른 곳이 정류장 이름에 표시돼요.','夜に行く場所をひとつ選んでおきましょう。選んだ場所が停留所名に表示されます。')}</p><div class="tour-cards">${night.candidates.map(c=>`<button type="button" class="tour-card-pick" data-night="${esc(c.id)}" aria-pressed="${pick===c.id}"><b>${esc(c.name)}</b><small>${esc(c[lang]||c.ko||'')}</small></button>`).join('')}</div>
      <button type="button" class="tour-free" data-night="free" aria-pressed="${pick==='free'}">${L('다른 곳에서 쉴게요','ほかの場所で休みます')}</button>
      <p class="tour-memo">${got?esc(L('고른 곳: {name}.','選んだ場所：{name}。',{name:CN(got)})):pick==='free'?L('다른 곳에서 쉬기로 했어요.','ほかの場所で休むことにしました。'):L('아직 고르지 않았어요.','まだ選んでいません。')} ${L('이 휴대폰에만 저장돼요.','この端末にだけ保存されます。')}</p>
      ${rainOf(night)?`<p class="tour-memo">${esc(rainOf(night))}</p>`:''}`;
    $('tourNightPick').querySelectorAll('[data-night]').forEach(btn=>btn.onclick=()=>{nightChoices={...nightChoices,[night.id]:btn.dataset.night};saveNight();drawTrack();drawScene(false);});
  }
  $('tourRest').hidden=true;
  $('tourDirections').replaceChildren();
  // 11/30: 네이버지도 앱(일본어 지원)을 먼저 열고, 앱이 없을 때는 카카오 웹 지도로.
  // 12/03 사용자: 정류장마다 버튼 글이 달라('…까지 길찾기' / '이 장소 지도 보기') 헷갈리고 '앱이 없으면 웹 지도' 글이 별로다
  // → 버튼 글은 늘 '지도 앱에서 보기' 하나로 같게, 무엇을 여는지는 버튼 안 작은 글로(걷는 길 / 위치 / 고른 곳).
  //   웹 지도 글은 없애고, 앱이 안 열려 화면이 그대로 남아 있으면 잠시 뒤 웹 지도를 대신 연다.
  const link=(sub,url,web)=>{if(!url||$('tourDirections').childElementCount)return;
    const a=document.createElement('a');a.className='map-go';a.href=url;a.rel='noopener';
    a.innerHTML=`<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 21s-6.5-5.6-6.5-11A6.5 6.5 0 0 1 18.5 10c0 5.4-6.5 11-6.5 11z" fill="none" stroke="currentColor" stroke-width="2"/><circle cx="12" cy="10" r="2.4" fill="currentColor"/></svg><span><b>${esc(L('지도 앱에서 보기','地図アプリで見る'))}</b><small>${esc(sub)}</small></span><svg class="out" viewBox="0 0 24 24" aria-hidden="true"><path d="M8 16 16 8M9 8h7v7" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>`;
    if(web)a.onclick=()=>{let gone=false;const away=()=>{gone=true;};
      addEventListener('pagehide',away,{once:true});document.addEventListener('visibilitychange',()=>{if(document.hidden)away();},{once:true});
      setTimeout(()=>{if(!gone&&!document.hidden)location.href=web;},1600);};
    $('tourDirections').append(a);};
  const to=rows[i+1];
  const point=s.시간칸==='점심'?s.자유권역?.중심:s.좌표;
  const 이름=s.시간칸==='점심'?s.자유권역?.이름:name(s);
  // 1) 점심에 식당을 골랐으면 그 식당. 2) 밤에 코스 장소가 아닌 다른 후보를 골랐으면 그 곳(좌표가 없어 이름 검색).
  // 12/03: 저녁 칸도 고른 식당이 있으면 그 식당을 연다(점심과 같게).
  const lunchChosen=(lunchPick||s.시간칸==='저녁')&&mealOf(s)?.candidates.find(c=>c.id===choices[mealOf(s).id]);
  if(lunchChosen&&model.valid(lunchChosen.point))link(L('고른 식당: {name}','選んだお店：{name}',{name:CN(lunchChosen)}),model.naverPlace(lunchChosen.name,lunchChosen.point),'https://map.kakao.com/link/map/'+encodeURIComponent(lunchChosen.name)+','+lunchChosen.point.join(','));
  const nightPick=night&&night.candidates.find(c=>c.id===nightChoices[night.id]&&c!==night.candidates[0]);
  if(nightPick){const q=nightPick.q||nightPick.name;link(L('고른 곳: {name}','選んだ場所：{name}',{name:CN(nightPick)}),model.naverSearch('대구 '+q),model.kakaoSearch(q));}
  // 3) 다음 관광 정류장이 있으면 그곳까지 걷는 길. 4) 없으면 지금 장소(점심은 자유 권역).
  if(to&&model.tourism(s)&&model.tourism(to)&&!to.이전연결없음)link(L('{to}까지 걷는 길','{to}までの徒歩ルート',{to:name(to)}),model.naverRoute(s,to,'foot'),model.directions(s,to,'foot'));
  if(model.valid(point))link(s.시간칸==='점심'?L('{name} 자유 권역','{name} 自由エリア',{name:이름}):s.시간칸==='저녁'?L('저녁 후보가 모인 곳','夕食候補のエリア'):L('{name} 위치','{name}の場所',{name:name(s)}),model.naverPlace(s.시간칸==='점심'?이름:model.label(s),point),'https://map.kakao.com/link/map/'+encodeURIComponent(이름)+','+point.join(','));
  const prev=rows[i-1],next=rows[i+1];
  $('tourPrev').disabled=!prev;$('tourPrev').textContent=L('‹ 이전','‹ 前へ');$('tourPrev').onclick=()=>prev&&selectStep(prev.순번);
  $('tourNext').disabled=!next;$('tourNext').textContent=next?(next.시간칸==='저녁'?L('저녁 고르기 ›','夕食を選ぶ ›'):L('다음 ›','次へ ›')):L('오늘 끝','今日はここまで');$('tourNext').onclick=()=>next&&selectStep(next.순번);
  placeCharacter(scene,hop);
}
// 12/02: 정류장을 옮길 때 주소 끝에 #s<순번>을 남긴다. 브라우저 뒤로가기가 여행 안내 첫 장으로 바로 가지 않고 바로 전 정류장으로 돌아가게 한다.
let 정류장복원=false;
function 정류장기록(number){
  const hash='#s'+number,h=globalThis.history;if(!h?.pushState||location.hash===hash)return;
  if(정류장복원||!current)h.replaceState(null,'',hash);else h.pushState(null,'',hash);  // 처음 여는 정류장은 기록을 덮어써 첫 장으로 바로 돌아가게 한다
}
// 12/03: 랜딩 후보 칸의 '캐릭터와 고르기'는 #k<칸ID>로 그 식사·밤 칸을 바로 연다.
function 주소정류장(){const h=location.hash||'',k=h.match(/^#k(.+)$/)?.[1];if(k){let id=k;try{id=decodeURIComponent(k);}catch{}const hit=steps.find(s=>s.칸ID===id);if(hit)return hit.순번;}
  const n=Number(h.match(/^#s(\d+)$/)?.[1]);return steps.some(s=>s.순번===n)?n:steps[0]?.순번;}
globalThis.addEventListener?.('popstate',()=>{const n=주소정류장();if(n==null||n===current?.순번)return;정류장복원=true;try{selectStep(n);}finally{정류장복원=false;}});
async function selectStep(number){
  const step=steps.find(s=>s.순번===number);if(!step)return;
  정류장기록(number);
  const moved=current&&current.순번!==number;current=step;
  if(day!==step.일차){
    day=step.일차;controller?.destroy();controller=null;const token=++mountToken;
    for(const b of $('tourDays').querySelectorAll('button'))b.setAttribute('aria-pressed',String(b.dataset.day===String(day)));
    drawTrack();drawScene(false);
    try{
      await mountDay(token);
    }catch{if(token!==mountToken)return;$('mapbox').textContent=L('지도를 불러오지 못했어요. 아래 정류장과 지도 앱 링크로 확인할 수 있어요.','地図を読み込めませんでした。下の停留所と地図アプリのリンクで確認できます。');}
  }
  controller?.selectStop(current.순번,{notify:false,from:moved?prevStop:null});drawTrack();drawScene(moved);prevStop=current.순번;
}
let 칸에서옴=false;
async function mountDay(token){
  const created=await mount($('mapbox'),mapRows(),{tourist:true,mealTag:L('식사','食事'),onSelect(n,event){if(!event?.playback&&n!==current?.순번)selectStep(n);}});
  if(token!==mountToken){created?.destroy();return;}controller=created;
  // 랜딩 '캐릭터와 고르기'로 왔으면 지도가 다 그려져 높이가 정해진 뒤 한 번 더 그 정류장 표로 내린다.
  if(칸에서옴){칸에서옴=false;requestAnimationFrame(()=>$('tourScene')?.scrollIntoView({block:'start'}));}
  // 지도 출처 줄의 '지도 수정 제보' 링크 글자도 화면 언어로(출처·라이선스 이름은 그대로).
  $('mapbox').querySelectorAll('a[href*="fixthemap"]').forEach(a=>{a.textContent=L('지도 수정 제보','地図の修正を報告');});
}
// 12/02: 식당을 고르거나 바꾸면 지도를 다시 그려 정류장·길 선이 고른 식당을 지나게 한다(이 기기 화면에만).
async function redrawMap(){
  controller?.destroy();controller=null;const token=++mountToken;
  try{await mountDay(token);}catch{return;}
  if(token!==mountToken)return;controller?.selectStop(current.순번,{notify:false});drawScene(false);
}
for(const d of days){const b=document.createElement('button');b.type='button';b.textContent='DAY '+d;b.dataset.day=d;b.onclick=()=>selectStep(steps.find(s=>s.일차===d).순번);$('tourDays').append(b);}
$('tourShare').onclick=async()=>{
  const url=backToken?location.origin+'/tour?c='+encodeURIComponent(backToken):'';
  const text=shareTextL(url);
  $('tourShareOut').textContent=text;$('tourShareOut').hidden=false;
  try{if(navigator.share){await navigator.share({text});$('tourShareMsg').textContent=L('공유 창을 열었어요.','共有画面を開きました。');}
    else{await navigator.clipboard.writeText(text);$('tourShareMsg').textContent=L('글을 복사했어요. 카카오톡 등에 붙여 넣어 보내 주세요.','テキストをコピーしました。LINEなどに貼り付けて送ってください。');}}
  catch{$('tourShareMsg').textContent=L('아래 글을 길게 눌러 복사해 주세요.','下のテキストを長押ししてコピーしてください。');}
};
// 외국어판 메모·밤 안내·공유 글(한국어판은 map-model이 만든다). 일본어 글은 11/30 일본어판 그대로.
function dinnerMemoL(meal,pick){
  if(!pick)return L('아직 고르지 않았어요.','まだ選んでいません。');if(pick==='free')return L('다른 곳에서 먹기로 메모했어요.','ほかのお店で食べるとメモしました。');
  const c=((meal&&meal.candidates)||[]).find(x=>x.id===pick);return c?L('{name}을(를) 골랐어요.','{name}を選びました。',{name:CN(c)}):L('골라 둔 식당이 후보에서 빠졌어요. 다시 골라 주세요.','選んだお店が候補から外れました。もう一度選んでください。');
}
function nightTextL(rows,i){
  const s=rows[i];if(s.시간칸!=='밤')return null;
  const eve=rows.slice(0,i).reverse().find(r=>r.일차===s.일차&&r.시간칸==='저녁');
  const meal=eve&&((data.저녁||[]).find(m=>m.id===eve.칸ID)||(data.저녁||[]).find(m=>m.day===eve.일차));
  const c=meal&&choices[meal.id]&&choices[meal.id]!=='free'?meal.candidates.find(x=>x.id===choices[meal.id]):null;
  return c&&Number.isFinite(c.night)?L('{name}에서 걸어서 {n}분이에요.','{name}から徒歩{n}分です。',{name:CN(c),n:c.night})+(c.night>20?' '+L('버스·지하철도 지도 앱에서 확인해 보세요.','バス・地下鉄も地図アプリでご確認ください。'):'')
    :L('저녁 구역에서 출발한다고 보고 보여 드려요.','夕食エリアから出発するとして表示しています。');
}
// 12/03 사용자: 공유 글에 점심도 넣고, 첫날만이 아니라 날마다(DAY 1·DAY 2) 고른 것을 적는다. 모든 언어가 이 글을 쓴다.
function shareTextL(url){
  const none=L('아직 고르지 않음','まだ選んでいません');
  const mealPick=m=>{const p=choices[m.id],c=p&&p!=='free'?m.candidates.find(x=>x.id===p):null;return c?CN(c):p==='free'?L('다른 곳에서 자유롭게','ほかのお店で自由に'):none;};
  const lines=[L('📍 대구 하루 여행 — 내가 고른 것','📍 大邱1日旅行 — わたしが選んだもの')];
  for(const d of days){
    const row=[];
    for(const m of (data.점심||[]).filter(m=>m.day===d&&(m.candidates||[]).length))row.push(L('🍚 점심: {x}','🍚 お昼：{x}',{x:mealPick(m)}));
    for(const m of (data.저녁||[]).filter(m=>m.day===d))row.push(L('🍗 저녁: {x}','🍗 夕食：{x}',{x:mealPick(m)}));
    for(const n of (data.밤||[]).filter(n=>n.day===d)){const np=nightChoices[n.id],nc=n.candidates.find(x=>x.id===np);row.push(L('🌙 밤: {x}','🌙 夜：{x}',{x:nc?CN(nc):np==='free'?L('다른 곳에서','ほかの場所で'):none}));}
    if(!row.length)continue;
    if(days.length>1)lines.push('DAY '+d);
    lines.push(...row);
  }
  if(url)lines.push(L('여행 안내 보기 → {url}','旅行案内を見る → {url}',{url}));return lines.join(String.fromCharCode(10));
}
// 밤 비 올 때 안내: 서버가 언어별로 준 rainText에서 고른다(예전 rain·rainJa도 읽음).
const rainOf=n=>(n.rainText&&n.rainText[lang])||(J()?n.rainJa:lang==='ko'?n.rain:'')||'';
// 화면 고정 글자와 언어 단추(1단계에서 고른 언어가 있는 코스만)
function applyLang(){
  document.documentElement.lang=lang;
  const set=(sel,ko,ja)=>{const el=document.querySelector(sel);if(el)el.innerHTML=L(ko,ja);};
  if(backToken)set('#tourBack','탑승권','搭乗券');else set('#tourBack','돌아가기','戻る');set('#tourKind','하루 미리보기','1日プレビュー');
  // 12/03 사용자: 제목은 코스 이름(서버가 언어별로 줌). 없으면 예전처럼 '하루 미리보기'.
  const 제목=data.제목||{},코스이름=제목[lang]||제목.ko||'';
  const h1=document.querySelector('.tour-heading h1');if(h1)h1.textContent=코스이름||L('하루 미리보기','1日プレビュー');
  // 12/03: 머리줄 가운데는 랜딩 머리줄처럼 코스 이름(작은 '하루하루 · 대구 여행' 글은 뺌).
  if($('tourBrand'))$('tourBrand').textContent=코스이름||L('하루 미리보기','1日プレビュー');
  set('.tour-heading p','정류장을 넘기며 하루를 둘러봐요. 점심·저녁·밤은 여기서 골라 두세요.','停留所をめくって1日を見てみましょう。お昼・夕食・夜はここで選んでおきましょう。');
  set('.tour-map-note','번호는 방문 순서예요. 캐릭터는 미리보기이고 현재 위치가 아니에요.','番号は訪問順です。キャラクターはプレビューで、現在地ではありません。');
  set('#tourShare','내 선택 공유하기','わたしの選択を共有');
  set('.tour-footnote','식사는 자유 선택·개별 결제예요. 선택은 이 휴대폰에만 메모로 남아요. 이 화면은 현재 위치를 추적하지 않아요.','食事は自由に選び、お支払いは各自です。選択はこの端末にだけメモとして残ります。この画面は現在地を追跡しません。');
  document.title=(코스이름?코스이름+' · ':'')+L('하루 미리보기 · 하루하루','1日プレビュー・ハルハル');
  if(backToken)$('tourBack').href='/tour?c='+encodeURIComponent(backToken)+(lang!=='ko'?'&lang='+encodeURIComponent(lang):'');
  const box=$('tourLang');if(box)box.querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.lang===lang)));
}
const LANG_NAME={ko:'한국어',ja:'日本語',en:'English','zh-Hans':'简体中文','zh-Hant':'繁體中文'};
if(LANGS.length>1){
  const box=document.createElement('div');box.id='tourLang';box.className='tour-lang';
  box.innerHTML=LANGS.filter(c=>LANG_NAME[c]).map(c=>`<button type="button" data-lang="${esc(c)}">${LANG_NAME[c]}</button>`).join('');
  box.onclick=e=>{const b=e.target.closest('[data-lang]');if(!b||b.dataset.lang===lang)return;lang=b.dataset.lang;
    try{localStorage.setItem(data.언어키,JSON.stringify(lang));}catch{}applyLang();if(current){day=null;selectStep(current.순번);}};  // 지도 이름표도 바꾸려고 지도를 다시 그린다
  document.querySelector('.tour-header').append(box);
}
applyLang();

globalThis.__하루미리보기={selectStep};
if(steps.length){칸에서옴=/^#k/.test(location.hash||'');selectStep(주소정류장());if(칸에서옴)requestAnimationFrame(()=>$('tourScene')?.scrollIntoView({block:'start'}));}else{$('tourTitle').textContent='여행 일정을 준비하고 있어요.';$('tourNext').disabled=true;$('tourPrev').disabled=true;}
