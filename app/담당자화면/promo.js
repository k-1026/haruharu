// 담당자 화면 ④ 홍보물(4단계) · ⑤ 최종 산출물(5단계).
// 코스 화면 아래에 '다음 단계' 카드를 붙이고, 확인 → 홍보 초안 → 산출물 순서로 보여 준다.
// 원본 코스·검사 기록은 고치지 않는다. 확정한 안·버전과 홍보 디자인 설정만 보낸다.
(function(){
// 지침의 캐릭터 이름(포롱이=너구리, 여울이=족제비)이 바뀌어도 같은 그림을 고른다
const 캐릭터별칭={너구리:'너구리',포롱이:'너구리',raccoon:'너구리',족제비:'족제비',여울이:'족제비',weasel:'족제비'};
const 캐릭터=n=>캐릭터별칭[String(n??'').trim()]||null;
const 그림=n=>캐릭터(n)==='너구리'?'raccoon':'weasel';
function 재생성설정(p,ctx){
  const previous=ctx.이전확인||{};
  return {기본값:{...p.기본값},
    톤앤매너:previous.톤앤매너||'A+B',홍보물:previous.홍보물||p.선택지.홍보물.slice(0,2)};
}
function 확정요약(p){
  const e=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  return '<div class="course-card"><b>'+e(p.코스확정?.코스이름||p.기본값.코스이름)+'</b><p>'+e(p.안id)+'안 · '+e(p.버전)+'버전 · 확정한 코스를 그대로 사용해요.</p><details><summary>사용할 일정 보기 · 변경은 코스 화면에서</summary><ol>'+(p.코스요약||[]).map(r=>'<li>'+e(r.일차)+'일차 · '+e(r.시간칸)+' · '+e(r.장소명)+'</li>').join('')+'</ol></details></div>';
}
function 칸묶음(시간칸){return ['저녁'].includes(시간칸)?'eve':['밤','숙박'].includes(시간칸)?'night':'day';}
function 어두움(톤,시간칸){return 톤==='B'||(톤==='A+B'&&['저녁','밤','숙박'].includes(시간칸));}
if(typeof module!=='undefined')module.exports={캐릭터,그림,재생성설정,확정요약,칸묶음,어두움};
if(typeof document==='undefined')return;
const $=id=>document.getElementById(id);
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
async function get(url){const r=await fetch(url);const d=await r.json();if(!r.ok)throw new Error(d.오류||'불러오기 실패');return d;}
let token=null,poll=null;
async function post(url,body){
  token=token||(await get('/api/session')).token;
  const r=await fetch(url,{method:'POST',headers:{'Content-Type':'application/json','X-Admin-Token':token},body:JSON.stringify(body)});
  const d=await r.json();if(!r.ok)throw new Error(d.오류||'요청 실패');return d;
}
const 톤설명={A:['따뜻한 귀향 탐험','갈색·크림 계열 · 반가움과 호기심 · 낮 장면에 어울려요'],B:['별빛 밤 탐험','어두운 배경과 별빛 포인트 · 저녁·밤 체류를 강조해요'],
  C:['정보 안내형','흰 배경 · 읽기 쉬운 안내 · 지도·코스 카드에 어울려요'],'A+B':['낮은 귀향 · 밤은 별빛','시간 칸에 따라 낮은 A, 저녁·밤·숙박은 B로 나눠요']};
const 오전설명={후보일정추가:'후보 일정 추가',자유시간:'자유시간',종료장소로바로:'종료 장소로 바로 이동'};
const 상태말={진행중:'만드는 중',홍보완료:'홍보 초안 나옴',산출물완료:'최종 산출물 완성',실패:'멈춤',중단됨:'끊김'};
const guide=n=>`<ol class="guide">${['조건 고르기','AI가 코스 만들기','코스 확인','홍보물 · 번역','최종 산출물'].map((t,i)=>`<li class="${i+1===n?'on':''}"><b>${i+1}</b>${t}</li>`).join('')}</ol>`;
const text=v=>Array.isArray(v)?v.map(text).join(' / '):typeof v==='object'&&v?(v.안내?text(v.안내):Object.entries(v).map(([k,x])=>`${k}: ${text(x)}`).join(' / ')):String(v??'');
const factText=f=>{if(!f)return '';if(typeof f==='string')return f;if(Array.isArray(f))return f.map(factText).join(' · ');
  const ids=[].concat(f.출처ID||[]).join(', ');const r=[].concat(f.근거ID목록||f.근거ID||[]).join(', ');return [ids,r].filter(Boolean).join(' · ');};

// ---------- 코스 화면에 붙는 '다음 단계' 카드 ----------
async function 붙이기(main,ctx){
  const sec=document.createElement('section');sec.className='card next-step';sec.id='promoEntry';
  // 12/01 화면 나누기: 코스 화면의 '확정 · 홍보물' 칸에 붙인다(칸이 없는 이전 화면이면 팀 상세 앞).
  const host=main.querySelector('[data-panel="홍보"]');const tech=main.querySelector('.technical');
  host?host.append(sec):tech?main.insertBefore(sec,tech):main.append(sec);
  sec.innerHTML=`<div class="next-head"><div><span class="step-no">확정한 코스</span><h3>${esc(ctx.rec.안id)}안 ${esc(ctx.rec.버전)}번째 초안 → 홍보물 · 랜딩페이지</h3>
    <p class="note">확정한 이 코스로 홍보 검토 에이전트가 장면별 문구·번역 초안·캐릭터 시안을 만들고, 이어서 결재 파일·제안서·홍보물 묶음을 만들어요.</p></div>
    <button class="btn primary" id="promoGo">홍보물 준비하기</button></div><div id="promoList"></div>`;
  // 12/01: 확정 전(잠김)에는 새 홍보 준비 버튼은 숨기고, 이미 만든 홍보물 목록만 보여 준다
  if(ctx.잠김){sec.querySelector('.next-head').remove();}else $('promoGo').onclick=()=>코스확정화면(ctx,()=>확인화면(ctx));
  try{const {목록}=await get('/api/promo/list?id='+encodeURIComponent(ctx.rec.기획id));
    if(!목록.length&&ctx.잠김){sec.remove();return;}
    if(목록.length)$('promoList').innerHTML=`<p class="note">이 기획에서 만든 홍보물</p><div class="promo-runs">${목록.map(x=>`<button class="promo-run" data-id="${esc(x.홍보id)}"><b>${esc(x.코스이름||'코스 이름 미정')}</b> <span class="st st-${esc(x.상태)}">${esc(상태말[x.상태]||x.상태)}</span><br><small>${esc(x.안id)}안 ${esc(x.버전)}버전 · ${esc((x.시작시각||'').replace('T',' ').slice(0,16))}</small></button>`).join('')}</div>`;
    sec.querySelectorAll('.promo-run').forEach(b=>b.onclick=()=>결과화면(b.dataset.id,ctx));
  }catch{}
}

async function 코스확정화면(ctx,다음){
  const main=$('main');let p;
  try{p=await get(`/api/promo/prepare?id=${encodeURIComponent(ctx.id)}&안=${encodeURIComponent(ctx.rec.안id)}&버전=${ctx.rec.버전}`);}
  catch(e){main.innerHTML=`<p class="err">${esc(e.message)}</p>`;return;}
  if(p.코스확정)return 다음();
  main.innerHTML=`<section class="card promo-form">${guide(3)}<button class="btn link" id="backConfirm">← 코스로 돌아가기</button><h2>홍보에 쓸 코스를 확정해 주세요</h2><p>${esc(p.안id)}안 · ${esc(p.버전)}버전의 일정과 확인 사항을 검토해 주세요. 제목은 자동으로 제안하며 원할 때 바꿀 수 있어요.</p><form id="courseConfirmForm" class="order"><div class="q"><label for="confirmName">코스 제목 (선택)</label><input id="confirmName" name="코스이름" maxlength="40" value="${esc(p.기본값.코스이름||'')}" placeholder="이 코스를 소개할 이름을 입력하세요"></div><p class="note">홍보에 사용할 안·버전을 저장합니다. 제목을 비우면 자동 제목을 사용해요. 운영·번역 검토는 계속 필요하며 코스를 수정하면 다시 확정해야 합니다.</p><div class="go"><span class="err" id="confirmErr" role="alert"></span><button class="btn primary big" id="confirmGo" type="submit">이 코스로 확정 · 홍보 준비</button></div></form></section>`;
  $('backConfirm').onclick=()=>ctx.돌아가기();
  $('courseConfirmForm').onsubmit=async e=>{e.preventDefault();$('confirmGo').disabled=true;$('confirmErr').textContent='';
    try{await post('/api/plan/confirm',{시험id:ctx.id,안id:ctx.rec.안id,버전:ctx.rec.버전,코스이름:e.target.코스이름.value.trim(),확인동의:true});await 다음();}
    catch(err){$('confirmErr').textContent=err.message;$('confirmGo').disabled=false;}
  };
}

// ---------- ④-1 담당자 확인 ----------
async function 확인화면(ctx){
  지금ctx=ctx;const main=$('main');main.innerHTML='<p class="empty">불러오는 중…</p>';
  let p;try{p=await get(`/api/promo/prepare?id=${encodeURIComponent(ctx.id)}&안=${encodeURIComponent(ctx.rec.안id)}&버전=${ctx.rec.버전}`);}
  catch(e){main.innerHTML=`<p class="err">${esc(e.message)}</p>`;return;}
  if(!p.코스확정)return 코스확정화면(ctx,()=>확인화면(ctx));
  const setting=재생성설정(p,ctx);
  // 12/01: 코스를 정할 때는 제목을 묻지 않고, 여기서 자동 제안 제목을 보여 준다. 바꾸면 만들기 전에 같은 안·버전으로 이름만 다시 저장한다.
  const 제목=p.코스확정?.코스이름||p.기본값?.코스이름||'';
  const 톤=Object.keys(톤설명).map(k=>`<label class="tone tone-${k.replace('+','')}"><input type="radio" name="톤앤매너" value="${esc(k)}" ${k===setting.톤앤매너?'checked':''}><b>${esc(톤설명[k][0])}</b><small>${esc(톤설명[k][1])}</small></label>`).join('');
  main.innerHTML=`<section class="card promo-form">${guide(4)}
    <button class="btn link" id="backCourse">← 코스로 돌아가기</button>
    <h2>홍보물 디자인을 골라 주세요</h2>
    <p class="lead">확정한 코스로 문구와 번역을 만들어요. 일정은 다시 입력하지 않습니다.</p>
    ${확정요약(p)}
    <form id="promoForm" class="order">
      <div class="q"><span>코스 제목<small>조건으로 자동 제안했어요 · 바꿔도 돼요</small></span><input name="코스이름" maxlength="40" autocomplete="off" value="${esc(제목)}"></div>
      <div class="q"><span>톤앤매너</span><div class="tones">${톤}</div></div>
      <div class="q"><span>만들 홍보물<small>여러 개 고를 수 있어요</small></span><div class="pills" data-name="홍보물" data-multi="1">${p.선택지.홍보물.map(v=>`<button type="button" class="pill" aria-pressed="${setting.홍보물.includes(v)}" data-v="${esc(v)}">${esc(v)}</button>`).join('')}</div></div>
      <div class="q"><span>번역 언어</span><p class="langs">${p.언어.length?p.언어.map(esc).join(' · '):'조건에 언어권이 없어 번역하지 않아요'} <span class="note">(1단계 조건 그대로)</span></p></div>
      <div class="go"><span class="err" id="promoErr"></span><button class="btn primary big" id="promoStart" type="submit">홍보물 · 번역 만들기</button></div>
    </form><p class="note">홍보 검토 에이전트(AI)가 3~6분쯤 걸려요. 창을 닫아도 이어서 볼 수 있어요.</p></section>`;
  $('backCourse').onclick=()=>ctx.돌아가기();
  const f=$('promoForm');
  f.querySelectorAll('.pills').forEach(g=>g.addEventListener('click',e=>{const b=e.target.closest('.pill');if(!b)return;
    if(!g.dataset.multi)g.querySelectorAll('.pill').forEach(x=>x!==b&&x.setAttribute('aria-pressed','false'));
    b.setAttribute('aria-pressed',b.getAttribute('aria-pressed')==='true'?'false':'true');}));
  const pick=n=>[...f.querySelectorAll(`[data-name="${n}"] [aria-pressed=true]`)].map(b=>b.dataset.v);
  f.onsubmit=async e=>{e.preventDefault();$('promoErr').textContent='';$('promoStart').disabled=true;
    try{const 새제목=f.코스이름.value.trim();
      if(새제목&&새제목!==제목)await post('/api/plan/confirm',{시험id:ctx.id,안id:ctx.rec.안id,버전:p.버전,코스이름:새제목,확인동의:true});
      const r=await post('/api/promo/start',{시험id:ctx.id,안id:ctx.rec.안id,버전:p.버전,톤앤매너:f.톤앤매너.value,홍보물:pick('홍보물')});
      await 결과화면(r.홍보id,ctx);window.scrollTo?.({top:0});}
    catch(err){$('promoErr').textContent=err.message;$('promoStart').disabled=false;}};
}

// ---------- ④-2 진행 · 홍보 결과 · ⑤ 산출물 ----------
// 12/01: 홍보물을 만드는 중에 다른 코스·화면으로 옮기면 이 화면의 새로 그리기를 멈춘다.
// (멈추지 않으면 3초마다 '홍보물을 만들고 있어요' 화면이 다른 코스를 덮어썼다.)
let 화면차례=0,지금ctx=null;
function 멈추기(){clearInterval(poll);clearInterval(초시계);화면차례++;}
async function 결과화면(홍보id,ctx,바로=false){
  멈추기();const 차례=화면차례;지금ctx=ctx;
  탑재대기={홍보id,까지:Date.now()+5000};   // 화면이 뜨는 동안 도착한 글자 알림은 잠시 보관했다가 넘긴다
  const main=$('main');
  let r;try{r=await get('/api/promo/result?id='+encodeURIComponent(홍보id));}catch(e){if(차례===화면차례)main.innerHTML=`<p class="err">${esc(e.message)}</p>`;return;}
  if(차례!==화면차례)return;
  const 진행=r.진행;
  // 작성판 글자를 아직 쓰는 중이면 끝까지 보여 준 뒤 결과로 넘어간다(결과 이동 알림이 줄 끝에 온다)
  if(진행.상태==='진행중'||(!바로&&판보드(홍보id)&&(재생줄.length||재생중))){진행화면(r,ctx);
    poll=setInterval(async()=>{try{const n=await get('/api/promo/result?id='+encodeURIComponent(홍보id));
      if(차례!==화면차례)return;
      if(n.진행.상태!=='진행중'&&!재생줄.length&&!재생중){clearInterval(poll);결과화면(홍보id,ctx);}
      else{판머리(n.진행);clearTimeout(맞추기대기);맞추기대기=setTimeout(()=>판맞추기(n.진행),1200);}}catch{clearInterval(poll);}},3000);return;}
  if(!r.홍보){main.innerHTML=`<section class="card">${guide(4)}<button class="btn link" id="backCourse">← 코스로 돌아가기</button><h2>홍보물을 만들지 못했어요</h2><p class="err">${esc(진행.안내)}</p><button class="btn primary" id="retry">다시 만들기</button></section>`;
    $('backCourse').onclick=()=>ctx.돌아가기();$('retry').onclick=()=>확인화면({...ctx,id:진행.시험id,
      rec:{...ctx.rec,안id:진행.안id,버전:r.현재코스버전}});return;}
  홍보화면(홍보id,r,ctx);
}
// ---------- ④-2 실시간 홍보 작성판(12/02) ----------
// 서버가 홍보_진행.json에 값을 먼저 저장한 뒤 /api/events로 ui.patch(대상·단계·값)를 보낸다.
// 여기서는 도착 순서대로 한 글자씩 보여 줄 뿐이라 새로고침해도 같은 값(진행.화면)이 나온다.
const 판={값:{}};   // 홍보id → {대상: 값} (화면이 없을 때 받은 값도 기억)
const 재생줄=[];let 재생중=false,쓰는중=null,탑재대기=null,맞추기대기=null,초시계=null;
const 잠깐=ms=>new Promise(r=>setTimeout(r,ms));
const 덜움직임=()=>matchMedia('(prefers-reduced-motion: reduce)').matches;
const 때이름={낮:'낮',오전:'오전',오후:'오후',점심:'점심',저녁:'저녁',밤:'밤',숙박:'숙박','2일차오전':'둘째 날 오전'};
const 판보드=id=>{const b=$('promoBoard');return b&&b.dataset.id===id?b:null;};
const 언어코드=l=>l==='일본어'?'ja':/영어/.test(l||'')?'en':/중국|중화/.test(l||'')?'zh':'';
function 진행화면(r,ctx){
  const p=r.진행;const 톤=r.확인?.톤앤매너||'A+B';const 언어=(p.언어||[])[0]||'';
  if(판보드(p.홍보id)){판머리(p);판맞추기(p);return;}
  const 칸=(id,cls,대기,안)=>`<div class="pl-f ${cls}" data-target="${id}" data-wait="${esc(대기)}">${안||''}<span class="pl-v"></span></div>`;
  $('main').innerHTML=`<section class="card promo-live" id="promoBoard" data-id="${esc(p.홍보id)}" data-tone="${esc(톤)}" data-lang="${esc(언어)}" aria-label="AI가 쓰는 홍보물 작성판">
    ${guide(4)}<button class="btn link" id="backCourse">← 코스로 돌아가기</button>
    <div class="pl-head"><span class="lb-dot" aria-hidden="true"></span><div class="pl-headtext"><h2 id="plTitle">AI가 홍보물을 쓰고 있어요</h2><p id="plNote" class="note"></p></div><span class="pl-time" id="plTime" aria-live="off"></span></div>
    <ol class="pl-steps" id="plSteps"></ol>
    <div class="pl-cover"><div class="pl-cover-text">
      ${칸('표지.이름','pl-name','코스 이름')}${칸('표지.한줄','pl-line','표지 한 줄을 기다려요')}${칸('표지.대상','pl-who-line','누구를 위한 코스인지 쓰는 중')}${칸('표지.한눈에','pl-flow','하루 흐름을 한눈에 쓰는 중')}${칸('표지.해시태그','pl-tags','해시태그')}
      <span class="pl-by" data-by="표지"></span></div>
      <div class="pl-cover-chars" aria-hidden="true"><img src="/plan/characters/promo/raccoon-front.png" alt=""><img src="/plan/characters/promo/weasel-front.png" alt=""></div></div>
    <ol class="pl-scenes" id="plScenes" aria-label="장면별 문구"></ol>
    <div class="pl-foot"><div class="pl-check" data-target="검사.결과"><span class="pl-v"></span><span class="pl-stamp" aria-hidden="true"><b>검사</b><i>통과</i></span></div>
      <div class="lb-feed-wrap"><b>작업 기록</b><ol class="lb-feed" id="plFeed" aria-live="polite"></ol></div></div>
    <p class="note">이미 저장된 값만 이곳에 써져요. 새로고침해도 같은 값이 나와요. 번역은 모두 AI 초안이고 원어민 검토가 따로 필요해요.</p></section>`;
  $('backCourse').onclick=()=>{멈추기();ctx.돌아가기();};
  판머리(p);판맞추기(p);
  const 기록=$('plFeed');if(기록&&!기록.children.length)for(const s of (p.단계||[]).filter(s=>s.시작))줄쓰기({에이전트:s.에이전트,하는일:s.하는일,AI:s.AI},false);
  clearInterval(초시계);초시계=setInterval(()=>시계(),1000);
}
function 시계(){
  const b=$('promoBoard'),t=$('plTime');if(!b||!t)return;
  const 시작=b.dataset.since;if(!시작||b.classList.contains('done')){t.textContent='';return;}
  const 초=Math.max(0,Math.round((Date.now()-Date.parse(시작))/1000));
  t.textContent=`${b.dataset.who||'AI'} · ${초>=60?Math.floor(초/60)+'분 ':''}${초%60}초째`;
}
function 판머리(p){
  const b=판보드(p?.홍보id);if(!b)return;
  const 진행=p.상태==='진행중';b.classList.toggle('done',!진행);b.classList.toggle('failed',['실패','중단됨'].includes(p.상태));
  $('plTitle').textContent=진행?'AI가 홍보물을 쓰고 있어요':p.상태==='실패'||p.상태==='중단됨'?'홍보물 작업이 멈췄어요':'홍보물 초안이 나왔어요';
  $('plNote').textContent=p.안내||'';
  b.dataset.since=p.일하는중?.시작||'';b.dataset.who=p.일하는중?.에이전트||'';시계();
  $('plSteps').innerHTML=(p.단계||[]).map(s=>`<li class="${({진행중:'now',완료:'done',실패:'fail'})[s.상태]||''}"><span class="lb-who ${s.AI?'ai':'code'}">${s.AI?'AI 에이전트':'코드 도구'}</span><b>${esc(s.이름||s.에이전트)}</b><small>${esc(({진행중:'일하는 중',완료:'완료',실패:'멈춤'})[s.상태]||'차례 기다리는 중')}</small></li>`).join('');
}
function 장면자리(대상,칸){
  const b=$('promoBoard');if(!b)return null;
  const m=대상.match(/^장면\.(.+)\.(장소|제목|본문|포롱이|여울이|번역)$/);
  let el=b.querySelector(`[data-target="${CSS.escape(대상)}"]`);
  if(el||!m)return el;
  const id=m[1];let card=b.querySelector(`[data-scene="${CSS.escape(id)}"]`);
  if(!card){
    card=document.createElement('li');card.dataset.scene=id;card.dataset.order=칸?.순서??99;
    const 톤=b.dataset.tone,때=칸?.시간칸||'',l=b.dataset.lang;
    card.className=`pl-scene slot-${칸묶음(때)}${어두움(톤,때)?' dark':''}`;
    const f=(k,cls,대기,안='')=>`<div class="pl-f ${cls}" data-target="장면.${esc(id)}.${k}" data-wait="${esc(대기)}">${안}<span class="pl-v"></span></div>`;
    card.innerHTML=`<div class="pl-band"><span class="pl-when">${칸?.일차?esc(칸.일차)+'일차 ':''}${esc(때이름[때]||때)}</span><span class="pl-by"></span></div>
      ${f('장소','pl-place','장소')}${f('제목','pl-title','제목을 쓰는 중')}${f('본문','pl-body','본문을 쓰는 중')}
      ${f('포롱이','pl-bub r','포롱이 말풍선','<img src="/plan/characters/promo/raccoon-front.png" alt="포롱이">')}${f('여울이','pl-bub w','여울이 말풍선','<img src="/plan/characters/promo/weasel-front.png" alt="여울이">')}
      ${l?f('번역','pl-tr',l+' 번역 초안',`<small>${esc(l)}</small>`).replace('<span class="pl-v">',`<span class="pl-v" lang="${언어코드(l)}">`):''}`;
    const list=$('plScenes');list.append(card);
    [...list.children].sort((a,c)=>Number(a.dataset.order)-Number(c.dataset.order)).forEach(x=>list.append(x));
  }
  return card.querySelector(`[data-target="${CSS.escape(대상)}"]`);
}
async function 판쓰기(v,애니){
  if(!v?.대상||!v.홍보id)return;
  (판.값[v.홍보id]=판.값[v.홍보id]||{})[v.대상]=v;
  const b=판보드(v.홍보id);if(!b)return;   // 다른 화면을 보는 중이면 값만 기억한다
  const el=v.대상==='검사.결과'?b.querySelector('.pl-check'):v.대상.startsWith('표지.')?b.querySelector(`[data-target="${CSS.escape(v.대상)}"]`):장면자리(v.대상,v.칸);
  if(!el)return;
  const val=el.querySelector('.pl-v');const 누구=(v.AI?'AI 에이전트':'코드 도구')+' · '+(v.단계||'');
  const by=v.대상.startsWith('장면.')?el.closest('.pl-scene')?.querySelector('.pl-by'):v.대상.startsWith('표지.')?b.querySelector('[data-by="표지"]'):null;
  const 표시=()=>{if(by){by.textContent=누구;by.className='pl-by '+(v.AI?'ai':'code');}};
  if(v.대상==='검사.결과'){el.classList.toggle('pass',v.값==='통과');el.classList.toggle('issue',v.값!=='통과');
    if(el.dataset.v!==v.값&&v.값==='통과'&&애니&&!덜움직임()){el.classList.remove('stamped');void el.offsetWidth;el.classList.add('stamped');}}
  if(el.dataset.v===v.값){표시();return;}
  el.dataset.v=v.값;
  if(!애니||덜움직임()||document.hidden){val.textContent=v.값;표시();return;}
  쓰는중=v.대상;el.classList.add('writing');if(by){by.textContent=(v.AI?'AI 에이전트':'코드 도구')+' 쓰는 중';by.className='pl-by '+(v.AI?'ai':'code');}
  el.scrollIntoView?.({block:'nearest',behavior:'smooth'});
  const 빨리=재생줄.length>12;const ms=빨리?8:35;   // 서버 화면알림.py의 글자초(0.035)와 같은 속도
  val.textContent='';
  for(let i=1;i<=v.값.length;i++){val.textContent=v.값.slice(0,i);await 잠깐(ms);}
  쓰는중=null;el.classList.remove('writing');el.classList.add('fresh');setTimeout(()=>el.classList.remove('fresh'),1600);
  표시();await 잠깐(빨리?60:250);
}
async function 줄쓰기(x,애니){
  const feed=$('plFeed');if(!feed)return;
  const li=document.createElement('li');li.innerHTML=`<span class="lb-who ${x.AI?'ai':'code'}">${x.AI?'AI':'코드'}</span><b>${esc(x.에이전트)}</b> <span class="t"></span>`;
  feed.prepend(li);while(feed.children.length>6)feed.lastElementChild.remove();
  const t=li.querySelector('.t'),글=String(x.하는일||'');
  if(!애니||덜움직임()||document.hidden){t.textContent=글;return;}
  li.classList.add('writing');for(let i=1;i<=글.length;i++){t.textContent=글.slice(0,i);await 잠깐(재생줄.length>12?4:18);}
  li.classList.remove('writing');
}
// 저장된 값(진행.화면)으로 빠진 칸만 애니메이션 없이 채운다. 재생을 기다리는 칸은 건드리지 않는다.
function 판맞추기(p){
  const b=판보드(p?.홍보id);if(!b)return;
  const 대기=new Set([...재생줄.filter(e=>e.종류==='ui.patch').map(e=>e.값.대상),쓰는중]);
  const 값들={...(p.화면||{}),...(판.값[p.홍보id]||{})};
  const 차례=Object.entries(값들).sort(([a],[c])=>(a.endsWith('.장소')?0:1)-(c.endsWith('.장소')?0:1));   // 장면 자리부터
  for(const [대상,v] of 차례){if(대기.has(대상))continue;판쓰기({...v,대상,홍보id:p.홍보id},false);}
}
async function 옮기기(v){
  if(v.화면==='홍보작업'){
    // 다른 탭에서 시작했거나, 이 탭이 아직 설정 화면이면 작업 화면으로 옮긴다(다른 코스를 보는 중이면 끌고 가지 않는다)
    if(!판보드(v.홍보id)&&$('promoForm')&&지금ctx){await 결과화면(v.홍보id,지금ctx);window.scrollTo?.({top:0});}
  }else if(v.화면==='홍보결과'){
    const b=판보드(v.홍보id);if(!b)return;
    b.classList.add('done');await 잠깐(덜움직임()?200:1600);   // 도장이 찍히는 것을 보고 넘어간다
    if(판보드(v.홍보id)&&지금ctx){await 결과화면(v.홍보id,지금ctx,true);window.scrollTo?.({top:0,behavior:덜움직임()?'auto':'smooth'});}
  }
}
async function 재생(){
  if(재생중)return;재생중=true;
  try{while(재생줄.length){const e=재생줄[0];
    // 화면이 아직 뜨는 중이면 글자 알림을 잠시 보관했다가 화면이 준비되면 넘긴다
    if(e.종류!=='ui.navigate'&&탑재대기&&탑재대기.홍보id===e.값.홍보id&&!판보드(e.값.홍보id)&&Date.now()<탑재대기.까지){await 잠깐(120);continue;}
    재생줄.shift();
    try{if(e.종류==='ui.navigate')await 옮기기(e.값);else if(e.종류==='ui.patch')await 판쓰기(e.값,true);
      else if(e.종류==='agent.item'&&판보드(e.값.홍보id))await 줄쓰기(e.값,true);}catch{}}}
  finally{재생중=false;}
}
// plan.js가 /api/events 연결 하나로 받은 홍보 알림을 여기로 넘긴다(관리자 화면 전체가 같은 통로를 씀)
function 알림(종류,v){
  if(!v||!v.홍보id)return;
  if(종류==='agent.status'){판머리(v);return;}
  재생줄.push({종류,값:v});재생();
}
function 장면카드(c,시안,칸,번역,lang,톤){
  const 주연=캐릭터(시안&&시안.주연)||'동등';const 밤=['저녁','밤','숙박'].includes(칸?.시간칸);
  const cls=톤==='B'||(톤==='A+B'&&밤)?'night':'';
  const img=(n,k)=>`<img class="${k}" src="/plan/characters/promo/${그림(n)}-front.png" alt="${n}">`;
  const chars=주연==='너구리'?img('너구리','lead')+img('족제비','side'):주연==='족제비'?img('족제비','lead')+img('너구리','side'):img('너구리','both r')+img('족제비','both w');
  const tr=lang!=='한국어'?번역.find(t=>t.언어===lang):null;
  const bubble=c.말풍선&&typeof c.말풍선==='object'?Object.entries(c.말풍선).filter(([,v])=>v).map(([k,v])=>`<div class="bubble b-${캐릭터(k)==='너구리'?'r':'w'}"><b>${esc(k)}</b>${esc(v)}</div>`).join(''):'';
  return `<article class="scene ${cls}"><div class="chars">${chars}</div><div class="scene-body">
    <div class="tags"><span>${esc(c.장면ID)}</span><span>${esc(칸?.시간칸||'')}${칸?.시각?' · 약 '+esc(칸.시각):''}</span><span>${esc((칸?.장소명||'').replace(/\s*\(.*?\)/g,''))}</span></div>
    ${tr?(()=>{const m=String(tr.번역||'').match(/^\s*[【\[][^】\]]+[】\]]\s*([\s\S]*?)\s*[【\[][^】\]]+[】\]]\s*([\s\S]*)$/);const l=lang==='일본어'?'ja':lang==='영어권'||lang==='영어'?'en':'zh';return m?`<h4 lang="${l}">${esc(m[1])}</h4><p lang="${l}">${esc(m[2])}</p>`:`<h4 lang="${l}">${esc(tr.번역)}</h4>`;})()+`<p class="note">역번역(참고): ${esc(tr.역번역||'')} · <b>${esc(tr.상태||'AI 초안')}</b></p>`
      :tr===undefined&&lang!=='한국어'?`<p class="warn">이 장면의 ${esc(lang)} 번역이 없어요.</p>`:`<h4>${esc(c.제목)}</h4><p>${esc(c.본문)}</p>${bubble}`}
    <p class="meta">사실 근거 ${esc(factText(c.사실근거))||'—'} · 경고 <span class="${c.경고&&c.경고!=='없음'?'warn':''}">${esc(text(c.경고)||'없음')}</span> · 주연 ${esc(주연)} · ${esc(시안?.배치세트||'')} · ${esc(시안?.포즈||'')}</p></div></article>`;
}
function 홍보화면(홍보id,r,ctx){
  const h=r.홍보,확인=r.확인||{},card=h.코스카드||{};const 톤=확인.톤앤매너||'A';
  const 칸=Object.fromEntries((r.칸||[]).map(x=>[(x.안||'공통')+'|'+x.칸ID,x]));
  const 시안=Object.fromEntries(((h.시안||{}).장면별||[]).map(x=>[(x.안||'공통')+'|'+x.장면ID,x]));
  const langs=['한국어',...new Set((h.번역목록||[]).map(t=>t.언어))];
  const 검사=(r.검사?.검사결과||[]).filter(x=>x!=='통과');
  const 필터=h.표현필터||[];const 산=r.산출물;
  const render=lang=>(h.문구목록||[]).map(c=>{const k=(c.안||'공통')+'|'+c.장면ID;return 장면카드(c,시안[k],칸[k],(h.번역목록||[]).filter(t=>(t.안||'공통')+'|'+t.장면ID===k),lang,톤);}).join('');
  $('main').innerHTML=`<section class="card promo-result">${guide(산?5:4)}<button class="btn link" id="backCourse">← 코스로 돌아가기</button>
    ${r.다시확인필요?`<p class="warn" role="alert">${esc(r.진행.재확인안내)}</p>`:''}
    <div class="aihead"><span class="aibadge">홍보 초안</span><h2>${esc(card.코스이름&&card.코스이름!=='미정'?card.코스이름:(확인.코스이름||'코스 이름 미정'))}</h2><span class="draft-badge">번역 AI 초안 · 검토 전</span></div>
    <form id="resultNameForm" class="name-confirm"><label>코스 제목 (선택) <input name="코스이름" maxlength="40" value="${esc(확인.코스이름||'')}" placeholder="홍보물과 랜딩에 쓸 이름"></label><button class="btn" type="submit" ${r.다시확인필요?'disabled':''}>이 코스로 확정 · 제목 적용</button><span class="err" id="nameErr" role="alert"></span><p class="note">${r.코스확정?`${esc(r.코스확정.안id)}안 ${esc(r.코스확정.버전)}버전 · 홍보용 코스 확정됨`:'이 코스로 확정하면 홍보물과 랜딩에 반영됩니다. 제목은 선택 입력입니다.'} · 운영·번역 검토와 구분합니다.</p></form>
    <div class="course-card t-${esc(톤.replace('+',''))}"><p class="who">${esc(text(card.대상문장))}</p><p class="flow">${esc(text(card.한눈에))}</p><p><b>식사</b> 식사는 개별 선택·개별 결제입니다.</p>${(()=>{const w=Array.isArray(card.남은경고)?card.남은경고:card.남은경고&&card.남은경고!=='없음'?[card.남은경고]:[];
      return w.length?`<details class="card-warn"><summary><b>남은 경고 ${w.length}건</b> · 담당자 검토용 (펼쳐 보기)</summary><ul>${w.map(x=>`<li>${esc(text(x))}</li>`).join('')}</ul></details>`:'<p><b>남은 경고</b> 없음</p>';})()}</div>
    ${검사.length?`<details class="check-box" open><summary>검사에서 남은 문제 ${검사.length}건 · 담당자 검토용</summary><ul>${검사.map(x=>`<li>${esc(x)}</li>`).join('')}</ul></details>`:'<p class="ok-line">앱 검사 통과 · 장면 ID·후보 식당·용어집 표기·출처 ID 기준 (번역의 자연스러움은 사람이 검토해요)</p>'}
    ${r.디자인?`<section class="design-preview"><h3>이 코스로 만든 홍보물 디자인</h3><p class="note">홍보물에는 구매자용 모바일 웹 QR을 넣지 않습니다. 여행사 판매 시안과 구매 후 여행 안내는 별도 화면입니다.</p><div class="design-actions"><a class="btn" href="${esc(r.디자인.미리보기)}" target="_blank" rel="noopener">디자인 크게 보기 · 인쇄</a><a class="btn primary" href="${esc(r.디자인.다운로드)}" download>홍보물 내려받기 (ZIP)</a>${r.디자인.판매시안?`<a class="btn" href="${esc(r.디자인.판매시안)}" target="_blank" rel="noopener">여행사 판매 페이지 시안</a>`:''}<a class="btn" href="${esc(r.디자인.랜딩)}" target="_blank" rel="noopener">구매자 모바일 웹 미리보기</a></div><iframe title="실제 코스 홍보물 디자인" src="${esc(r.디자인.미리보기)}" loading="lazy"></iframe></section>`:''}
    <details class="check-box" id="reviewNotes"><summary>담당자 검토 사항 · 공개에서 제외되는 안내</summary><p class="note">아래 내용은 공개 화면과 제출 파일에 넣지 않습니다. 제외가 적절한지 확인하고 필요한 내용은 코스 또는 문구를 수정해 주세요. 제외는 확인 완료를 뜻하지 않습니다.</p><ul>${(r.검토사항||[]).map(w=>`<li>${esc(w.경고)} · ${esc(w.대상)}</li>`).join('')}</ul><h4>공개에서 제외한 안내</h4><ul>${(r.공개제외||[]).map(w=>`<li>${esc(w)}</li>`).join('')||'<li>없음</li>'}</ul></details>
    <div class="lang-tabs" role="tablist">${langs.map((l,i)=>`<button role="tab" class="pill" aria-pressed="${i===0}" data-lang="${esc(l)}">${esc(l)}</button>`).join('')}</div>
    <details class="check-box"><summary>담당자용 문구·번역 원문과 근거 검토</summary><div class="scenes" id="scenes">${render('한국어')}</div></details>
    <h3>장면 → 홍보물</h3><table class="tbl"><thead><tr><th>장면</th><th>장소</th><th>홍보물</th><th>상태</th></tr></thead><tbody>${(h.대응표||[]).map(d=>`<tr><td>${esc(d.장면ID)}</td><td>${esc(d.장소)}</td><td>${esc(text(d.홍보물))}</td><td>${esc(d.상태)}</td></tr>`).join('')}</tbody></table>
    </section>
    <section class="card deliver">${guide(5)}<h2>최종 산출물</h2>
    ${산?`<div class="docs">${[['결재','결재 파일','기관 내부 보고 · 코스·추진 내용·결재란'],['제안서','제안서','여행사·운영 주체 후보용 · 코스·협력 제안'],['홍보물','홍보물 묶음','코스 카드·장면 시안·언어별 문구표']].map(([k,t,s])=>`<a class="doc" href="${esc(산.문서[k])}" target="_blank" rel="noopener"><b>${t}</b><small>${s}</small><span>열기 · PDF로 저장 ↗</span></a>`).join('')}</div>
      <h3>세 파일 대조</h3><table class="tbl"><thead><tr><th>항목</th><th>결과</th><th>다른 곳</th></tr></thead><tbody>${산.대조.항목.map(x=>`<tr class="r-${esc(x.결과)}"><td>${esc(x.항목)}</td><td>${esc(x.결과)}</td><td>${esc(x.다른곳)}</td></tr>`).join('')}</tbody></table>
      <p class="note">검토 기록은 담당자 화면에 보관하고 제출 파일에는 넣지 않아요. 만든 시각 ${esc((산.만든시각||'').replace('T',' ').slice(0,16))}. 변경한 내용이 있으면 아래에서 파일을 갱신하세요. AI는 실행하지 않아요.</p>`:'<p class="lead">문구·번역과 수정이 필요한 표현을 검토한 뒤 공개 미리보기를 확인하세요. 최종 파일은 새 AI 실행 없이 검토한 내용을 문서로 묶어요.</p>'}
    <form id="deliverForm" class="order">
      ${필터.length?`<div class="sec">수정이 필요한 홍보 표현</div><table class="tbl"><thead><tr><th>장면</th><th>표현</th><th>종류</th><th>처리</th></tr></thead><tbody>${필터.map((f,i)=>`<tr><td>${esc(f.장면ID)}</td><td>${esc(f.표현)}</td><td>${esc(f.종류)}</td><td><select data-key="${esc(r.필터키[i])}" aria-label="${esc(f.표현)} 처리"><option value="미처리">미처리</option><option value="그대로둠">근거 확인 · 사용</option><option value="고침필요">수정 필요</option></select></td></tr>`).join('')}</tbody></table><p class="note">최상급·운영시간·제공 서비스처럼 근거 확인이 필요한 표현입니다. 미처리 또는 수정 필요가 있으면 파일을 만들 수 없어요. 근거를 확인한 표현만 사용으로 결정하세요.</p>`:'<p class="note">수정이 필요한 홍보 표현이 없어요.</p>'}
      <div class="q"><span>제안서 받는 쪽<small>3단계 운영 주체 후보</small></span><select name="받는쪽"><option value="">[담당자 기입]으로 비워 두기</option>${(r.받는쪽후보||[]).map(x=>`<option>${esc(x)}</option>`).join('')}</select></div>
      <label class="agree check"><input type="checkbox" name="홍보확인"> 문구·번역과 공개에서 제외되는 안내를 검토했어요. 내부 검토 기록은 별도로 보관돼요.</label>
      <div class="go"><span class="err" id="deliverErr"></span><button class="btn link" type="button" id="remake">문구·번역 새로 생성</button><button class="btn primary big" id="deliverGo" type="submit" ${r.다시확인필요||!r.코스확정?'disabled':''}>${r.다시확인필요?'최신 코스로 홍보물 재작성 필요':!r.코스확정?'위에서 사용할 코스 확정 필요':산?'변경사항으로 파일 갱신':'결재 파일 · 제안서 · 홍보물 묶음 만들기'}</button></div>
    </form></section>`;
  $('backCourse').onclick=()=>ctx.돌아가기();$('remake').onclick=()=>확인화면({...ctx,id:r.진행.시험id,
    rec:{...ctx.rec,안id:r.진행.안id,버전:r.현재코스버전},이전확인:r.확인,이전버전:r.진행.버전});
  document.querySelectorAll('.lang-tabs .pill').forEach(b=>b.onclick=()=>{document.querySelectorAll('.lang-tabs .pill').forEach(x=>x.setAttribute('aria-pressed',String(x===b)));$('scenes').innerHTML=render(b.dataset.lang);const frame=document.querySelector('.design-preview iframe');if(frame&&r.디자인)frame.src=r.디자인.미리보기+'&lang='+encodeURIComponent(b.dataset.lang);});
  const f=$('deliverForm');
  for(const sel of f.querySelectorAll('select[data-key]'))sel.value=r.산출물선택?.표현처리?.[sel.dataset.key]||'미처리';
  f.받는쪽.value=r.산출물선택?.받는쪽||'';
  $('resultNameForm').onsubmit=async e=>{e.preventDefault();const button=e.target.querySelector('button');button.disabled=true;$('nameErr').textContent='';
    try{await post('/api/plan/confirm',{시험id:r.진행.시험id,안id:r.진행.안id,버전:r.진행.버전,코스이름:e.target.코스이름.value.trim(),확인동의:true});await 결과화면(홍보id,ctx);}
    catch(err){$('nameErr').textContent=err.message;button.disabled=false;}
  };
  f.onsubmit=async e=>{e.preventDefault();$('deliverErr').textContent='';
    if(!f.홍보확인.checked){$('deliverErr').textContent='문구·번역과 공개 제외 안내를 먼저 검토해 주세요.';return;}
    if([...f.querySelectorAll('select[data-key]')].some(x=>x.value!=='그대로둠')){$('deliverErr').textContent='수정이 필요한 홍보 표현을 먼저 처리해 주세요.';return;}
    if(!window.confirm('최종 파일을 만들까요?\n선택한 코스와 문구를 사용하고 내부 경고·검토 기록은 파일에서 제외합니다.\n공개에서 제외한 안내 '+(r.공개제외||[]).length+'건을 검토했는지 확인해 주세요.\n식사는 개별 선택·개별 결제이며 새 AI 실행은 없습니다.'))return;
    $('deliverGo').disabled=true;
    const 처리={};f.querySelectorAll('select[data-key]').forEach(s=>처리[s.dataset.key]=s.value);
    try{await post('/api/promo/deliver',{홍보id,홍보확인:f.홍보확인.checked,표현처리:처리,받는쪽:f.받는쪽.value});
      await 결과화면(홍보id,ctx);document.querySelector('.deliver')?.scrollIntoView({behavior:'smooth'});}
    catch(err){$('deliverErr').textContent=err.message;$('deliverGo').disabled=false;}};
}
window.홍보화면={붙이기,결과화면,확인화면,멈추기,알림};
})();
