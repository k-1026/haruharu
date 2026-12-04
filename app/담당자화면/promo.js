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
    // 12/03 사용자: 테마는 SNS·리플릿·포스터 한 벌. 새로 만들 때 기본으로 세 가지를 체크한다(예전엔 앞의 둘뿐이라 포스터가 빠졌음)
    톤앤매너:previous.톤앤매너||'A+B',홍보물:previous.홍보물||p.선택지.홍보물.filter(x=>['SNS 카드뉴스','리플릿','포스터'].includes(x))};
}
function 확정요약(p){
  const e=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  return '<div class="course-card"><b>'+e(p.코스확정?.코스이름||p.기본값.코스이름)+'</b><p>'+e(p.안id)+'안 · '+e(p.버전)+'버전 · 확정한 코스를 그대로 사용해요.</p><details><summary>사용할 일정 보기 · 변경은 코스 화면에서</summary><ol>'+(p.코스요약||[]).map(r=>'<li>'+e(r.일차)+'일차 · '+e(r.시간칸)+' · '+e(r.장소명)+'</li>').join('')+'</ol></details></div>';
}
function 칸묶음(시간칸){return ['저녁'].includes(시간칸)?'eve':['밤','숙박'].includes(시간칸)?'night':'day';}
function 어두움(톤,시간칸){return 톤==='B'||(톤==='A+B'&&['저녁','밤','숙박'].includes(시간칸));}
// 12/02: 시안틀영역을 Node 시험에서도 그리도록 esc·톤설명을 내보내기 앞에 둔다.
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const 톤설명={A:['따뜻한 귀향 탐험','갈색·크림 계열 · 반가움과 호기심 · 낮 장면에 어울려요'],B:['별빛 밤 탐험','어두운 배경과 별빛 포인트 · 저녁·밤 체류를 강조해요'],
  C:['정보 안내형','초록 틀 · 노란 면(SNS), 흰 바탕(인쇄물) · 지도·코스 카드에 어울려요'],'A+B':['낮은 귀향 · 밤은 별빛','시간 칸에 따라 낮은 A, 저녁·밤은 B로 나눠요'],// 12/04 사용자: 테마 3개 설명도 A·B·C처럼 '색 · 분위기 · 어울리는 쓰임' 한 틀로(모양 나열 · 'SNS 카드뉴스' 꼬리 뺌, 리플릿·포스터도 만듦).
  탑승권:['여행 탑승권','남색·노랑 계열 · 출발 전 설렘 · 하루 일정을 한 장의 여행표처럼 보여 줘요'],에디토리얼:['에디토리얼','크림·남색 계열 · 잡지처럼 차분하고 단정하게 · 장소 이야기를 읽히게 해요'],여행계정:['여행 계정','어두운 바탕·파랑 계열 · 여행 SNS처럼 생생하게 · 실제 사진이 많은 코스에 어울려요']};
if(typeof module!=='undefined')module.exports={캐릭터,그림,재생성설정,확정요약,칸묶음,어두움,시안틀영역};
if(typeof document==='undefined')return;
const $=id=>document.getElementById(id);
async function get(url){const r=await fetch(url);const d=await r.json();if(!r.ok)throw new Error(d.오류||'불러오기 실패');return d;}
let token=null,poll=null;
async function post(url,body){
  token=token||(await get('/api/session')).token;
  const r=await fetch(url,{method:'POST',headers:{'Content-Type':'application/json','X-Admin-Token':token},body:JSON.stringify(body)});
  const d=await r.json();if(!r.ok)throw new Error(d.오류||'요청 실패');return d;
}
const 오전설명={후보일정추가:'후보 일정 추가',자유시간:'자유시간',종료장소로바로:'종료 장소로 바로 이동'};
const 상태말={진행중:'만드는 중',홍보완료:'홍보 초안 나옴',산출물완료:'최종 산출물 완성',실패:'멈춤',중단됨:'끊김'};
// 12/02: 작업 순서 띠는 plan.js의 작업단계 하나로 모든 화면에 같은 자리(카드 위)·같은 4단계로 그린다.
const guide=(n,o)=>globalThis.작업단계?globalThis.작업단계(n,o):'';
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
    if(목록.length)$('promoList').innerHTML=`<p class="note">이 기획에서 만든 홍보물</p><div class="promo-runs">${목록.map(x=>`<button class="promo-run" data-id="${esc(x.홍보id)}"><b>${esc(x.코스이름||'코스 이름 미정')}</b> <span class="st st-${esc(x.상태)}">${esc(상태말[x.상태]||x.상태)}</span><br><small>${x.톤앤매너?esc((톤설명[x.톤앤매너]||[x.톤앤매너])[0])+' · ':''}${esc(x.안id)}안 ${esc(x.버전)}버전 · ${esc((x.시작시각||'').replace('T',' ').slice(0,16))}</small></button>`).join('')}</div>`;
    sec.querySelectorAll('.promo-run').forEach(b=>b.onclick=()=>결과화면(b.dataset.id,ctx));
  }catch{}
}

async function 코스확정화면(ctx,다음){
  const main=$('main');let p;
  try{p=await get(`/api/promo/prepare?id=${encodeURIComponent(ctx.id)}&안=${encodeURIComponent(ctx.rec.안id)}&버전=${ctx.rec.버전}`);}
  catch(e){main.innerHTML=`<p class="err">${esc(e.message)}</p>`;return;}
  if(p.코스확정)return 다음();
  main.innerHTML=`${guide(3)}<section class="card promo-form"><button class="btn link" id="backConfirm">← 코스로 돌아가기</button><h2>홍보에 쓸 코스를 확정해 주세요</h2><p>${esc(p.안id)}안 · ${esc(p.버전)}버전의 일정과 확인 사항을 검토해 주세요. 제목은 자동으로 제안하며 원할 때 바꿀 수 있어요.</p><form id="courseConfirmForm" class="order"><div class="q"><label for="confirmName">코스 제목 (선택)</label><input id="confirmName" name="코스이름" maxlength="40" value="${esc(p.기본값.코스이름||'')}" placeholder="이 코스를 소개할 이름을 입력하세요"></div><p class="note">홍보에 사용할 안·버전을 저장합니다. 제목을 비우면 자동 제목을 사용해요. 운영·번역 검토는 계속 필요하며 코스를 수정하면 다시 확정해야 합니다.</p><div class="go"><span class="err" id="confirmErr" role="alert"></span><button class="btn primary big" id="confirmGo" type="submit">이 코스로 확정 · 홍보 준비</button></div></form></section>`;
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
  main.innerHTML=`${guide(4)}<section class="card promo-form">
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
  window.scrollTo?.({top:0});  // 12/03: 코스 화면 아래쪽 버튼에서 와도 제목부터 보이게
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
// 12/01 SNS 카드뉴스를 인스타 저장소로 보낸다. 12/02부터 보내면 3~5분 뒤 바로 공개 게시되므로
// 장수·캡션을 먼저 보여 주고 '지금 인스타에 올리기'를 한 번 더 눌러야 보낸다.
// 12/04 예전엔 한국어판만 보내 일본어를 보고 있어도 한국어로 올라갔다 → 언어를 고르고(처음엔 홍보물 확인에서 보던 언어), 카드·캡션 모두 그 언어로 보낸다.
async function 인스타확인(홍보id,langs=['한국어'],언어=틀언어){
  if(!langs.includes(언어))언어='한국어';
  const box=$('instaBox');box.hidden=false;box.innerHTML='<p class="note">보낼 카드뉴스를 준비하는 중…</p>';
  const 고르기=langs.length>1?`<div class="lang-tabs" role="group" aria-label="인스타에 올릴 언어">${langs.map(l=>`<button type="button" class="pill insta-lang" aria-pressed="${l===언어}" data-lang="${esc(l)}">${esc(l)}</button>`).join('')}</div>`:'';
  const 언어달기=()=>box.querySelectorAll('.insta-lang').forEach(b=>b.onclick=()=>인스타확인(홍보id,langs,b.dataset.lang));
  let p;try{p=await get('/api/promo/instagram/preview?id='+encodeURIComponent(홍보id)+'&lang='+encodeURIComponent(언어));}
  catch(e){box.innerHTML=`${고르기}<p class="err" role="alert">${esc(e.message)}</p>`;언어달기();return;}
  box.innerHTML=`<h4>인스타에 바로 올릴까요?</h4>${고르기}<p>SNS 카드뉴스 <b>${esc(p.장수)}장</b> · <b>${esc(p.언어||언어)}판</b>을 보내요(카드·캡션 모두).${p.전체장수>p.장수?` 인스타는 한 번에 10장까지라 ${esc(p.전체장수)}장 중 표지·소개·하루 흐름·저녁·마지막 장은 모두 넣고 장소 카드 일부만 골랐어요. 내려받기(ZIP)에는 ${esc(p.전체장수)}장이 모두 들어 있어요.`:''} 폴더 이름: <b>올릴것/${esc(p.폴더)}</b></p>
    <p class="note">캡션 (인스타 본문)</p><pre class="insta-caption">${esc(p.캡션||'(캡션 없음)')}</pre>
    ${p.연결됨?'':'<p class="err" role="alert">인스타 연결 설정이 없어요. 저장소 주인이 연결(토큰)을 넣은 뒤 보낼 수 있어요.</p>'}
    <p class="warn-line">보내면 3~5분 뒤 인스타에 <b>공개로</b> 올라가요. 같은 폴더는 다시 보내지 않아요.</p>
    <div class="design-actions"><button class="btn" type="button" id="instaCancel">그만두기</button><button class="btn primary" type="button" id="instaSend" ${p.연결됨?'':'disabled'}>지금 인스타에 올리기</button></div><p class="err" id="instaErr" role="alert"></p>`;
  언어달기();
  $('instaCancel').onclick=()=>{box.hidden=true;box.innerHTML='';};
  $('instaSend').onclick=async()=>{$('instaSend').disabled=true;$('instaCancel').disabled=true;$('instaErr').textContent='보내는 중…';
    try{const d=await post('/api/promo/instagram',{홍보id,언어:p.언어||언어});
      box.innerHTML=`<p class="${d.바로올리기?'insta-done':'insta-late'}" role="status"><b>${esc(d.안내)}</b><br>올릴것/${esc(d.폴더)} · 카드뉴스 ${esc(d.장수)}장 · <a href="${esc(d.진행링크)}" target="_blank" rel="noopener">진행 상황 보기</a></p>`;}
    catch(e){$('instaErr').textContent=e.message;$('instaSend').disabled=false;$('instaCancel').disabled=false;}};
}

// ---------- 12/02 최종 산출물 → 메일(Resend). 12/04: 직원 화면 글에는 'Resend'를 쓰지 않고 관리자 확인 줄에만 설정 이름을 둔다 ----------
// 받는 사람은 서버에 저장하지 않고, 최근 보낸 주소만 이 기기 메모에 5개까지 둔다(다시 칠 필요 없게).
const 최근메일키='haruharu:mail:recent';
const 최근메일=()=>{try{const a=JSON.parse(localStorage.getItem(최근메일키));return Array.isArray(a)?a:[];}catch{return [];}};
const 메일주소=s=>s.split(/[,;\s]+/).map(x=>x.trim()).filter(Boolean);
const 메일모양=/^[^@\s<>,;"]+@[^@\s<>,;"]+\.[^@\s<>,;"]+$/;
const 크기글=n=>n<1048576?Math.max(1,Math.round(n/1024))+'KB':(n/1048576).toFixed(1)+'MB';
function 메일닫기(){const box=$('mailBox');if(!box)return;box.hidden=true;box.innerHTML='';$('mailGo')?.setAttribute('aria-expanded','false');$('mailGo')?.focus();}
async function 메일창(홍보id){
  const box=$('mailBox');box.hidden=false;$('mailGo').setAttribute('aria-expanded','true');
  box.innerHTML='<p class="note">보낼 파일을 준비하는 중…</p>';
  let p;try{p=await get('/api/promo/mail/preview?id='+encodeURIComponent(홍보id));}
  catch(e){box.innerHTML=`<p class="err" role="alert">${esc(e.message)}</p>`;return;}
  const recent=최근메일();
  // 앞에서부터 한도 안에 드는 파일만 처음에 체크한다. 혼자서도 한도를 넘는 파일(보통 홍보물 ZIP)은 고를 수 없게 하고 이유를 적는다.
  let 누적=0;const 첨부=p.첨부.map(f=>{const 큼=f.크기>p.최대크기,켬=!큼&&누적+f.크기<=p.최대크기;if(켬)누적+=f.크기;return {...f,큼,켬};});
  box.innerHTML=`<form class="mail-form" id="mailForm" novalidate>
    <h3>메일로 보내기</h3>
    ${p.연결됨?'':'<p class="mail-off" role="alert">메일 보내기가 아직 준비되지 않았어요. 서비스 관리자에게 메일 연결을 부탁해 주세요.<small>관리자 확인: .env의 RESEND_API_KEY를 넣고 서버 다시 켜기</small></p>'}
    ${p.연결됨&&p.무료메일?'<p class="mail-off" role="alert">보내는 메일 주소 설정 때문에 지금은 보낼 수 없어요. 서비스 관리자에게 알려 주세요.<small>관리자 확인: 보내는 주소(RESEND_FROM)가 gmail 같은 무료 메일이에요. 비우거나 인증한 도메인 주소로 바꾸기</small></p>':''}
    <div class="mail-field"><label for="mailTo">받는 사람</label>
      <input id="mailTo" type="text" inputmode="email" autocomplete="email" spellcheck="false" placeholder="name@korea.kr" aria-describedby="mailToHint">
      <small id="mailToHint">여러 명은 쉼표(,)로 나눠 적어요. 한 번에 10명까지.${p.시험주소?' 지금은 시험 설정이라 관리자 본인 메일로만 보내져요.':''}</small>
      ${recent.length?`<div class="mail-recent"><span>최근 보낸 곳</span>${recent.map(a=>`<button type="button" class="mail-chip" data-addr="${esc(a)}">${esc(a)}</button>`).join('')}</div>`:''}</div>
    <div class="mail-field"><label for="mailSubject">제목</label><input id="mailSubject" maxlength="120" value="${esc(p.제목)}"></div>
    <fieldset class="mail-files"><legend>첨부할 파일</legend>
      ${첨부.map(f=>`<label class="mail-file${f.큼?' too-big':''}"><input type="checkbox" value="${esc(f.키)}" data-size="${f.크기}" ${f.켬?'checked':''} ${f.큼?'disabled':''}><span><b>${esc(f.이름)} <i class="mail-fmt">${/\.docx$/.test(f.파일)?'Word':/\.zip$/.test(f.파일)?'ZIP':'웹 문서'}</i></b><small>${f.큼?`메일 한도(${크기글(p.최대크기)})보다 커서 보낼 수 없어요. 위 홍보물 내려받기로 전해 주세요.`:esc(f.파일)}</small></span><em>${크기글(f.크기)}</em></label>`).join('')}
      <small class="mail-limit">첨부는 모두 합쳐 ${크기글(p.최대크기)}까지 보낼 수 있어요. 받는 메일함 대부분이 25MB까지만 받아서예요.</small></fieldset>
    <div class="mail-field"><label for="mailMemo">짧은 메모 <small>(선택)</small></label><textarea id="mailMemo" maxlength="1000" rows="3" placeholder="예: 다음 주 회의 전에 검토 부탁드립니다."></textarea></div>
    <p class="note">메일 본문에는 코스 이름·첨부 목록·메모만 들어가요. 내부 경고와 검토 기록은 보내지 않아요.</p>
    <div class="mail-foot"><span class="mail-total" id="mailTotal" aria-live="polite"></span><button class="btn" type="button" id="mailCancel">그만두기</button><button class="btn primary" type="submit" id="mailSend">보내기</button></div>
    <p class="err" id="mailErr" role="alert"></p></form>`;
  const form=$('mailForm'),to=$('mailTo'),send=$('mailSend'),err=$('mailErr');
  const 고른=()=>[...form.querySelectorAll('.mail-files input:checked')];
  const 합계=()=>{const sel=고른(),size=sel.reduce((n,x)=>n+Number(x.dataset.size||0),0),over=size>p.최대크기;
    $('mailTotal').textContent=sel.length?`파일 ${sel.length}개 · ${크기글(size)}${over?` · ${크기글(p.최대크기)}를 넘어요. 하나를 빼 주세요`:''}`:'보낼 파일을 골라 주세요';
    $('mailTotal').classList.toggle('over',over||!sel.length);
    send.disabled=!p.연결됨||!sel.length||over;send.textContent=sel.length?`파일 ${sel.length}개 보내기`:'보내기';};
  form.querySelectorAll('.mail-files input').forEach(x=>x.onchange=합계);합계();
  form.querySelectorAll('.mail-chip').forEach(c=>c.onclick=()=>{const list=메일주소(to.value);if(!list.includes(c.dataset.addr))list.push(c.dataset.addr);to.value=list.join(', ');to.focus();err.textContent='';});
  to.oninput=()=>{err.textContent='';to.removeAttribute('aria-invalid');};
  $('mailCancel').onclick=메일닫기;
  form.onsubmit=async e=>{e.preventDefault();err.textContent='';
    const list=메일주소(to.value),bad=list.filter(a=>!메일모양.test(a));
    if(!list.length||bad.length||list.length>10){to.setAttribute('aria-invalid','true');to.focus();
      err.textContent=!list.length?'받는 사람 메일 주소를 적어 주세요.':bad.length?`메일 주소 모양을 확인해 주세요: ${bad.slice(0,3).join(', ')}`:'한 번에 10명까지 보낼 수 있어요.';return;}
    const files=고른().map(x=>x.value);
    form.querySelectorAll('input,textarea,button').forEach(x=>x.disabled=true);send.textContent='보내는 중…';form.setAttribute('aria-busy','true');
    try{const d=await post('/api/promo/mail',{홍보id,받는사람:list,제목:$('mailSubject').value,메모:$('mailMemo').value,첨부:files});
      localStorage.setItem(최근메일키,JSON.stringify([...d.받는사람,...최근메일()].filter((a,i,all)=>all.indexOf(a)===i).slice(0,5)));
      box.innerHTML=`<div class="mail-done" role="status" tabindex="-1"><b>메일을 보냈어요</b><p>${esc(d.받는사람.join(', '))}</p><small>${esc(d.첨부.join(' · '))} · ${esc((d.보낸시각||'').replace('T',' ').slice(11,16))}</small><div class="design-actions"><button class="btn" type="button" id="mailAgain">다른 사람에게도 보내기</button><button class="btn link" type="button" id="mailClose">닫기</button></div></div>`;
      box.querySelector('.mail-done').focus();$('mailAgain').onclick=()=>메일창(홍보id);$('mailClose').onclick=메일닫기;}
    catch(x){form.removeAttribute('aria-busy');form.querySelectorAll('input,textarea,button').forEach(el=>el.disabled=el.closest('.too-big')!==null);합계();err.textContent=x.message;}};
  to.focus();
}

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
  if(!r.홍보){main.innerHTML=`${guide(4)}<section class="card"><button class="btn link" id="backCourse">← 코스로 돌아가기</button><h2>홍보물을 만들지 못했어요</h2><p class="err">${esc(진행.안내)}</p><button class="btn primary" id="retry">다시 만들기</button></section>`;
    $('backCourse').onclick=()=>ctx.돌아가기();$('retry').onclick=()=>확인화면({...ctx,id:진행.시험id,
      rec:{...ctx.rec,안id:진행.안id,버전:r.현재코스버전}});return;}
  // 12/03 주소(#)로 다시 열 때는 코스 정보가 비어 있으니 저장된 진행 기록으로 채운다
  ctx={...ctx,id:ctx.id||진행.시험id,rec:{안id:진행.안id,버전:진행.버전,...(ctx.rec||{})}};
  // 12/03 주소 끝에 이 홍보물을 남긴다: 새 창·판매 페이지에 갔다가 뒤로 와도 코스가 아니라 이 화면으로 돌아온다
  globalThis.하루주소?.홍보(진행.시험id||ctx.id,홍보id);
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
const 언어코드=l=>l==='일본어'?'ja':/영어/.test(l||'')?'en':/번체/.test(l||'')?'zh-Hant':/중국|중화|간체/.test(l||'')?'zh-Hans':'';
function 진행화면(r,ctx){
  const p=r.진행;
  if(판보드(p.홍보id)){판머리(p);판맞추기(p);return;}
  // 12/02 3차 정리: 가운데 '무대'에는 지금 AI가 쓰는 장면 하나만 크게(캐릭터·말풍선·제목·본문),
  // 아래 '장면 타일 줄'에는 코스 순서대로 작은 타일만. 한 화면에서 전체 진행과 지금 장면이 함께 보인다.
  const 톤=r.확인?.톤앤매너||'A+B';
  $('main').innerHTML=`${guide(4)}<section class="card promo-live" id="promoBoard" data-id="${esc(p.홍보id)}" data-tone="${esc(톤)}" data-plan="${esc(p.안id||ctx?.rec?.안id||'A')}" aria-label="AI가 쓰는 홍보물 작성판">
    <button class="btn link" id="backCourse">← 코스로 돌아가기</button>
    <div class="pl-head"><span class="lb-dot" aria-hidden="true"></span><div class="pl-headtext"><h2 id="plTitle">AI가 홍보물을 쓰고 있어요</h2><p id="plNote" class="note"></p></div><span class="pl-time" id="plTime" aria-live="off"></span></div>
    <ol class="pl-steps" id="plSteps" aria-label="진행 단계"></ol>
    <p class="pl-check" data-target="검사.결과" role="status"><span class="pl-v"></span></p>
    <div class="pl-cover"><div class="pl-cover-text">
      <div class="pl-f pl-name" data-target="표지.이름"><span class="pl-v"></span></div>
      <div class="pl-f pl-line" data-target="표지.한줄"><span class="pl-v"></span></div>
      <div class="pl-f pl-tags" data-target="표지.해시태그"><span class="pl-v"></span></div></div>
      <span class="pl-tag"></span><span class="pl-stamp" aria-hidden="true"><b>검사</b><i>통과</i></span></div>
    <div class="pl-stage" id="plStage" aria-live="polite">
      <div class="st-chars" aria-hidden="true"><img class="st-pair" src="/랜딩_이미지/캐릭터_낮_크로스백.webp" alt=""></div>
      <div class="st-body">
        <p class="st-meta"><span class="st-when"></span><span class="st-place"></span><span class="pl-tag"></span></p>
        <h3 class="pl-f st-title" data-k="제목"><span class="pl-v"></span></h3>
        <p class="pl-f st-text" data-k="본문"><span class="pl-v"></span></p>
        <div class="st-bubbles"><p class="pl-f st-bub w" data-k="여울이"><b>여울이</b><span class="pl-v"></span></p><p class="pl-f st-bub r" data-k="포롱이"><b>포롱이</b><span class="pl-v"></span></p></div>
      </div></div>
    <div class="pl-strip" id="plStrip" aria-label="장면 순서"></div></section>`;
  $('backCourse').onclick=()=>{멈추기();ctx.돌아가기();};
  판머리(p);판맞추기(p);둘러보기(p.홍보id);
  clearInterval(초시계);초시계=setInterval(()=>시계(),1000);
}
// 12/03: AI가 첫 장면을 다 쓰기까지(약 1분) 무대가 비어 지루했다. 장소·시간칸은 코드가 바로 알므로
// 포롱이가 1일차 첫 정류장부터 차례로 '미리 둘러보기'를 한다. 첫 장면이 무대에 오르면(무대()) 멈춘다.
let 둘러보기틀=null;
function 둘러보기(홍보id){
  clearInterval(둘러보기틀);둘러보기틀=null;
  const st=$('plStage');if(!st||st.dataset.scene||덜움직임())return;
  st.classList.add('look-ahead','typing');let i=0;
  const 한걸음=()=>{
    const b=판보드(홍보id),s=$('plStage');
    if(!b||!s||s.dataset.scene||b.classList.contains('done')){둘러보기끝();return;}
    const 칸들=[...b.querySelectorAll('.pl-stop')];if(!칸들.length)return;
    const t=칸들[i++%칸들.length];
    b.querySelectorAll('.pl-stop.look-ahead').forEach(x=>x.classList.remove('look-ahead'));t.classList.add('look-ahead');
    s.classList.toggle('dark',t.classList.contains('dark'));
    s.classList.toggle('eve',t.dataset.when==='저녁');
    s.querySelector('.st-pair').src=['저녁','밤','숙박'].includes(t.dataset.when)?'/랜딩_이미지/캐릭터_밤_크로스백_별랜턴.webp':'/랜딩_이미지/캐릭터_낮_크로스백.webp';
    const 일차=t.closest('.pl-day')?.dataset.day;
    const 때=t.querySelector('.tl-when').textContent;s.querySelector('.st-when').textContent=[일차&&!/날/.test(때)&&`${일차}일차`,때].filter(Boolean).join(' ');
    s.querySelector('.st-place').textContent=t.querySelector('.tl-place').textContent;
    let w=b.querySelector('.sp-walker');
    if(!w){w=document.createElement('img');w.className='sp-walker';w.src='/plan/characters/transparent/raccoon-side.png';w.alt='';w.setAttribute('aria-hidden','true');}
    t.append(w);w.classList.remove('hop');void w.offsetWidth;w.classList.add('hop');
  };
  한걸음();둘러보기틀=setInterval(한걸음,1600);
}
function 둘러보기끝(){
  clearInterval(둘러보기틀);둘러보기틀=null;
  document.querySelectorAll('#promoBoard .pl-stop.look-ahead').forEach(x=>x.classList.remove('look-ahead'));
  $('plStage')?.classList.remove('look-ahead');
}
function 시계(){
  const b=$('promoBoard'),t=$('plTime');if(!b||!t)return;
  const 시작=b.dataset.since;if(!시작||b.classList.contains('done')){t.textContent='';return;}
  const 초=Math.max(0,Math.round((Date.now()-Date.parse(시작))/1000));
  t.textContent=`${초>=60?Math.floor(초/60)+'분 ':''}${초%60}초째`;
}
function 판머리(p){
  const b=판보드(p?.홍보id);if(!b)return;
  // 서버가 끝났어도 화면이 아직 글자를 재생 중이면 '끝' 표시(걷는 포롱이 숨김 등)는 재생이 끝난 뒤(홍보결과 알림)로 미룬다
  const 진행=p.상태==='진행중';b.dataset.state=p.상태||'';b.classList.toggle('done',!진행&&!재생줄.length&&!재생중);b.classList.toggle('failed',['실패','중단됨'].includes(p.상태));
  $('plTitle').textContent=진행?'AI가 홍보물을 쓰고 있어요':p.상태==='실패'||p.상태==='중단됨'?'홍보물 작업이 멈췄어요':'홍보물 초안이 나왔어요';
  $('plNote').textContent=p.안내||'';
  b.dataset.since=p.일하는중?.시작||'';시계();
  $('plSteps').innerHTML=(p.단계||[]).map(s=>`<li class="${({진행중:'now',완료:'done',실패:'fail'})[s.상태]||''}" title="${esc(s.에이전트)} · ${esc(s.하는일)}"><span class="pl-step-mark" aria-hidden="true"></span>${esc(s.이름||s.에이전트)}<span class="sr"> ${esc(({진행중:'일하는 중',완료:'완료',실패:'멈춤'})[s.상태]||'대기')}</span></li>`).join('');
}
// 장면 타일(작은 칸) — 장소·시간칸은 코드가 깔고, 제목은 무대에서 다 쓴 뒤 옮겨 적는다
function 타일(id,칸){
  const b=$('promoBoard');if(!b)return null;
  let t=b.querySelector(`.pl-tile[data-scene="${CSS.escape(id)}"]`);
  if(t){if(칸?.시간칸&&!t.dataset.when)타일모양(t,칸);return t;}
  const 일차=칸?.일차||1;
  let day=b.querySelector(`.pl-day[data-day="${CSS.escape(String(일차))}"]`);
  if(!day){day=document.createElement('section');day.className='pl-day';day.dataset.day=일차;
    day.innerHTML=`<h3>${esc(일차)}일차</h3><ol class="pl-tiles pl-route"></ol>`;
    const strip=$('plStrip');strip.append(day);[...strip.children].sort((x,y)=>Number(x.dataset.day)-Number(y.dataset.day)).forEach(x=>strip.append(x));}
  t=document.createElement('li');t.className='pl-tile pl-stop';t.dataset.scene=id;t.dataset.order=칸?.순서??99;
  t.innerHTML='<span class="sp-dot" aria-hidden="true"></span><b class="tl-place"></b><span class="tl-when"></span><span class="tl-title" hidden></span>';
  if(칸)타일모양(t,칸);
  const list=day.querySelector('.pl-tiles');list.append(t);
  const 최다=Math.max(...[...b.querySelectorAll('.pl-route')].map(x=>x.children.length));$('plStrip').style.setProperty('--n',최다);   // 일차마다 같은 간격
  [...list.children].sort((x,y)=>Number(x.dataset.order)-Number(y.dataset.order)).forEach(x=>list.append(x));
  return t;
}
function 타일모양(t,칸){
  const 때=칸.시간칸||'',톤=$('promoBoard')?.dataset.tone;
  t.dataset.when=때;t.dataset.order=칸.순서??t.dataset.order;t.classList.add('slot-'+칸묶음(때));t.classList.toggle('dark',어두움(톤,때));
  t.querySelector('.tl-when').textContent=때이름[때]||때;
}
// 무대를 장면 하나로 바꾼다(다른 장면이면 비우고 그 장면의 이미 받은 값으로 채움)
function 무대(id,홍보id){
  const st=$('plStage'),t=타일(id);if(!st||!t)return null;
  if(st.dataset.scene!==id){
    if(!st.dataset.scene){둘러보기끝();st.classList.remove('typing');}
    st.dataset.scene=id;st.classList.add('on');
    st.classList.toggle('dark',t.classList.contains('dark'));
    st.classList.toggle('eve',t.dataset.when==='저녁');
    const 밤=['저녁','밤','숙박'].includes(t.dataset.when);
    st.querySelector('.st-pair').src=밤?'/랜딩_이미지/캐릭터_밤_크로스백_별랜턴.webp':'/랜딩_이미지/캐릭터_낮_크로스백.webp';
    st.querySelector('.st-when').textContent=t.querySelector('.tl-when').textContent;
    st.querySelector('.st-place').textContent=t.querySelector('.tl-place').textContent;
    const 값=판.값[홍보id]||{};
    st.querySelectorAll('.pl-f').forEach(f=>{const v=값[`장면.${id}.${f.dataset.k}`];const 대기=재생줄.some(e=>e.값?.대상===`장면.${id}.${f.dataset.k}`);
      const 글=v&&!대기?v.값:'';f.querySelector('.pl-v').textContent=글;f.dataset.v=글;});
    document.querySelectorAll('#promoBoard .pl-tile.now').forEach(x=>x.classList.remove('now'));t.classList.add('now');
    let w=document.querySelector('#promoBoard .sp-walker');
    if(!w){w=document.createElement('img');w.className='sp-walker';w.src='/plan/characters/transparent/raccoon-side.png';w.alt='';w.setAttribute('aria-hidden','true');}
    t.append(w);w.classList.remove('hop');void w.offsetWidth;w.classList.add('hop');
  }
  return st;
}
async function 판쓰기(v,애니){
  if(!v?.대상||!v.홍보id)return;
  (판.값[v.홍보id]=판.값[v.홍보id]||{})[v.대상]=v;
  const b=판보드(v.홍보id);if(!b)return;   // 다른 화면을 보는 중이면 값만 기억한다
  if(v.대상==='검사.결과'){   // 앱이 AI 문구를 검사한 결과: 상자 대신 무슨 뜻인지 문장으로
    const el=b.querySelector('.pl-check'),통과=v.값==='통과',n=(v.값.match(/^(\d+)건/)||[])[1];
    const 글=통과?'검사 통과 · 장면·식당·표기·출처 검사에서 걸린 것이 없어요.':/고쳐 쓰기/.test(v.값)?`검사에서 ${n}건이 걸려 AI가 한 번 더 고쳐 쓰고 있어요.`:`다시 쓴 뒤에도 ${n}건이 남았어요. 결과 화면에서 확인해 주세요.`;
    el.classList.toggle('pass',통과);el.classList.toggle('issue',!통과);
    const cover=b.querySelector('.pl-cover');cover.classList.toggle('passed',통과);
    if(통과&&el.dataset.v!==v.값&&애니&&!덜움직임()){cover.classList.remove('stamped');void cover.offsetWidth;cover.classList.add('stamped');}
    el.dataset.v=v.값;el.querySelector('.pl-v').textContent=글;return;}
  const m=v.대상.match(/^장면\.(.+)\.(장소|제목|본문|포롱이|여울이)$/);
  if(m){
    const [,id,k]=m;const t=타일(id,v.칸);if(!t)return;
    if(k==='장소'){t.querySelector('.tl-place').textContent=v.값;return;}
    if(k==='제목'){t.querySelector('.tl-title').textContent=v.값;t.classList.add('has');}
    t.title=[t.querySelector('.tl-when').textContent,t.querySelector('.tl-place').textContent,t.querySelector('.tl-title').textContent].filter(Boolean).join(' · ');
    if(!애니||덜움직임()||document.hidden){   // 새로고침·화면 숨김: 무대는 마지막으로 받은 장면만 조용히 보여 준다
      if(!$('plStage').dataset.scene||$('plStage').dataset.scene===id||k==='제목')무대(id,v.홍보id);
      const f=$('plStage').dataset.scene===id?$('plStage').querySelector(`[data-k="${k}"]`):null;
      if(f){f.querySelector('.pl-v').textContent=v.값;f.dataset.v=v.값;}return;}
    const st=무대(id,v.홍보id);const f=st?.querySelector(`[data-k="${k}"]`);if(!f||f.dataset.v===v.값)return;
    f.dataset.v=v.값;return 타자(f,v,st.querySelector('.pl-tag'),st);
  }
  if(!v.대상.startsWith('표지.'))return;   // 번역 등은 결과 화면에서 본다
  const el=b.querySelector(`[data-target="${CSS.escape(v.대상)}"]`);if(!el||el.dataset.v===v.값)return;
  el.dataset.v=v.값;
  if(!애니||덜움직임()||document.hidden){el.querySelector('.pl-v').textContent=v.값;return;}
  return 타자(el,v,b.querySelector('.pl-cover>.pl-tag'),b.querySelector('.pl-cover'));
}
async function 타자(el,v,tag,줄){
  const val=el.querySelector('.pl-v');
  쓰는중=v.대상;el.classList.add('writing');줄?.classList.add('typing');
  if(tag){tag.textContent=(v.AI?'AI 에이전트':'코드 도구')+' 쓰는 중';tag.className='pl-tag '+(v.AI?'ai':'code');}
  const 빨리=재생줄.length>8;const ms=빨리?10:30;
  val.textContent='';
  for(let i=1;i<=v.값.length;i++){val.textContent=v.값.slice(0,i);await 잠깐(ms);}
  쓰는중=null;el.classList.remove('writing');
  const 앞=v.대상.replace(/[^.]+$/,'');
  if(!재생줄.some(e=>e.종류==='ui.patch'&&String(e.값.대상||'').startsWith(앞))){줄?.classList.remove('typing');if(tag){tag.textContent='';tag.className='pl-tag';}}
  await 잠깐(빨리?60:220);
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
// 12/03: 1박2일은 AI 두 개가 일차별로 동시에 써서, 짧은 2일차가 먼저 도착해 무대에 먼저 올랐다.
// 장면 글(제목·본문·말풍선)은 앞 일차 장면이 다 도착할 때까지 줄에서 기다리게 하고, 일차가 작은 것부터 꺼낸다.
// AI가 끝났거나(상태≠진행중) 너무 오래(45초) 기다리면 그냥 내보낸다.
const 보류최대=45000;let 보류시작=null;
function 장면일차(e){
  if(e.종류!=='ui.patch')return null;
  const m=String(e.값?.대상||'').match(/^장면\.(.+)\.(제목|본문|포롱이|여울이)$/);if(!m)return null;
  const t=판보드(e.값.홍보id)?.querySelector(`.pl-tile[data-scene="${CSS.escape(m[1])}"]`);
  return Number(t?.closest('.pl-day')?.dataset.day||e.값.칸?.일차||1);
}
function 앞날덜옴(홍보id,일차){
  const b=판보드(홍보id);if(!b||b.dataset.state&&b.dataset.state!=='진행중')return false;
  const 값=판.값[홍보id]||{},줄=new Set(재생줄.map(e=>e.값?.대상));
  return [...b.querySelectorAll('.pl-day')].filter(d=>Number(d.dataset.day)<일차)
    .some(d=>[...d.querySelectorAll('.pl-tile')].some(t=>{const k=`장면.${t.dataset.scene}.제목`;return !값[k]&&!줄.has(k);}));
}
function 차례(){
  const 일=재생줄.map(장면일차),남은=일.filter(x=>x!=null);
  const 최소=남은.length?Math.min(...남은):null;
  let 막힘=false;
  for(let i=0;i<재생줄.length;i++){
    const d=일[i],e=재생줄[i];
    if(d==null){if(e.종류==='ui.navigate'&&최소!=null)continue;return i;}   // 결과 화면 이동은 장면을 다 보여 준 뒤
    if(d!==최소)continue;
    if(d>1&&앞날덜옴(e.값.홍보id,d)){보류시작??=Date.now();if(Date.now()-보류시작<보류최대){막힘=true;continue;}}
    return i;
  }
  if(!막힘)보류시작=null;
  return -1;
}
async function 재생(){
  if(재생중)return;재생중=true;
  try{while(재생줄.length){const e=재생줄[0];
    // 화면이 아직 뜨는 중이면 글자 알림을 잠시 보관했다가 화면이 준비되면 넘긴다
    if(e.종류!=='ui.navigate'&&탑재대기&&탑재대기.홍보id===e.값.홍보id&&!판보드(e.값.홍보id)&&Date.now()<탑재대기.까지){await 잠깐(120);continue;}
    const i=차례();if(i<0){await 잠깐(200);continue;}
    const [e2]=재생줄.splice(i,1);
    try{if(e2.종류==='ui.navigate')await 옮기기(e2.값);else if(e2.종류==='ui.patch')await 판쓰기(e2.값,true);
      else if(e2.종류==='agent.item'&&판보드(e2.값.홍보id))await 줄쓰기(e2.값,true);}catch{}}}
  finally{재생중=false;}
}
// plan.js가 /api/events 연결 하나로 받은 홍보 알림을 여기로 넘긴다(관리자 화면 전체가 같은 통로를 씀)
function 알림(종류,v){
  if(!v||!v.홍보id)return;
  if(종류==='agent.status'){판머리(v);return;}
  재생줄.push({종류,값:v});재생();
}
// 12/02 번역 글 한 덩이를 [제목, 본문]으로. 서버 디자인._원문 · 문구수정.나누기와 같은 세 모양. 못 나누면 ['', 전체].
function 번역나누기(raw){raw=String(raw||'');const m=raw.match(/^\s*[【\[][^】\]]+[】\]]\s*([\s\S]*?)\s*[【\[][^】\]]+[】\]]\s*([\s\S]*)$/)||raw.match(/^\s*(?:タイトル|見出し|제목|Title|标题|標題)\s*[：:]\s*([\s\S]*?)\s*\/?\s*(?:本文|본문|Body|正文|內文|内文)\s*[：:]\s*([\s\S]*)$/i)||raw.match(/^\s*([^\n]{1,80}?)\s*\n\s*(\S[\s\S]*)$/);return m?[m[1],m[2]]:['',raw.trim()];}
// 12/02 홍보물 짧은 글(표지 한 줄 등) 보기 · 고치기 버튼
function 짧은글목록(h,lang){const rows=(h.홍보물문구||[]);if(!rows.length)return '';
  return `<div class="short-texts"><h4 class="sc-group">홍보물에 들어가는 짧은 글</h4><ul>${rows.map((row,i)=>{const v=lang==='한국어'?row.문구:(row.번역||{})[lang];if(v==null)return '';
    const 글=Array.isArray(v)?v.join(' '):v;const 고친=(row.담당자수정||[]).includes(lang);
    return `<li data-i="${i}"><span class="short-name">${esc(row.홍보물)}<small>${esc(row.칸)}</small>${고친?'<span class="edited-badge">직접 고침</span>':''}</span><span class="short-text"${lang==='한국어'?'':` lang="${언어코드(lang)||'zh'}"`}>${esc(글)}</span><span class="text-edit"><button type="button" class="btn edit-open" data-kind="짧은글" data-i="${i}" data-lang="${esc(lang)}">고치기</button></span></li>`;}).join('')}</ul></div>`;}
// 12/02 문구 직접 고치기: 장면·짧은 글 아래에 입력칸을 열고 저장하면 서버가 앱 검사를 다시 돌린다(AI 실행 없음).
function 문구고치기연결(box,h,홍보id,ctx){
  box.onclick=e=>{const open=e.target.closest('.edit-open');if(!open)return;
    box.querySelectorAll('.text-form').forEach(f=>f.remove());
    const lang=open.dataset.lang,kind=open.dataset.kind;let body,base,고친;
    if(kind==='장면'){const art=open.closest('.scene');const [안,장면ID]=art.dataset.k.split('|');
      const c=(h.문구목록||[]).find(x=>(x.안||'공통')+'|'+x.장면ID===art.dataset.k)||{};
      const tr=lang==='한국어'?null:(h.번역목록||[]).find(t=>(t.안||'공통')+'|'+t.장면ID===art.dataset.k&&t.언어===lang);
      const [제목,본문]=tr?번역나누기(tr.번역):[c.제목,c.본문];const 풍=(tr?tr.말풍선:c.말풍선)||{};고친=tr?tr.담당자수정:c.담당자수정;
      base={종류:'장면',안,장면ID,언어:lang};
      body=`<label>제목 <input name="제목" maxlength="60" required value="${esc(제목)}"></label><label>본문 <textarea name="본문" maxlength="400" rows="4" required>${esc(본문)}</textarea></label>
        <label>포롱이 말풍선 (비우면 빠져요) <input name="포롱이" maxlength="80" value="${esc(풍.포롱이||'')}"></label><label>여울이 말풍선 (비우면 빠져요) <input name="여울이" maxlength="80" value="${esc(풍.여울이||'')}"></label>`;}
    else{const row=(h.홍보물문구||[])[Number(open.dataset.i)];const v=lang==='한국어'?row.문구:(row.번역||{})[lang];
      고친=(row.담당자수정||[]).includes(lang);base={종류:'짧은글',홍보물:row.홍보물,칸:row.칸,언어:lang};
      body=`<label>${esc(row.홍보물)} · ${esc(row.칸)}${row.칸==='해시태그'?' (띄어쓰기로 나눠요)':''} <input name="글" maxlength="120" required value="${esc(Array.isArray(v)?v.join(' '):v)}"></label>`;}
    const 줄=open.closest('.scene,li')||open.parentElement;줄.insertAdjacentHTML('beforeend',`<form class="text-form">${body}
      <p class="note">${lang==='한국어'?'한국어를 고쳐도 번역본은 저절로 바뀌지 않아요. 번역본도 언어 버튼을 눌러 따로 고쳐 주세요.':esc(lang)+' 번역본만 바뀌어요.'} 글자만 바꿀 수 있고, 배치·사진·색은 그대로예요. 저장하면 앱 검사를 다시 하고, 홍보물·관광객 화면·내려받기에 바로 반영돼요.</p>
      <div class="go"><button class="btn primary" type="submit">저장</button><button class="btn link edit-cancel" type="button">취소</button>${고친?'<button class="btn link edit-reset" type="button">AI가 쓴 원래 문구로 되돌리기</button>':''}<span class="err" role="alert"></span></div></form>`);
    const f=줄.lastElementChild;f.scrollIntoView?.({block:'nearest'});f.querySelector('input,textarea')?.focus();
    f.querySelector('.edit-cancel').onclick=()=>f.remove();
    const 보내기=async 값=>{f.querySelectorAll('button').forEach(x=>x.disabled=true);f.querySelector('.err').textContent='';
      try{const res=await post('/api/promo/text',{홍보id,...base,...값});
        await 결과화면(홍보id,ctx,true);
        const d=document.getElementById('scenes')?.closest('details');if(d)d.open=true;
        document.querySelector(`.lang-tabs .pill[data-lang="${CSS.escape(lang)}"]`)?.click();
        const 자리=base.종류==='장면'?document.querySelector(`#scenes .scene[data-k="${CSS.escape((base.안||'공통')+'|'+base.장면ID)}"]`):document.querySelector('#scenes .short-texts');
        자리?.scrollIntoView({block:'center'});
        (자리?.querySelector('.scene-body')||자리)?.insertAdjacentHTML('afterbegin',res.새문제?.length?`<div class="warn edit-msg" role="alert">저장했어요. 다만 앱 검사에서 새로 걸린 점이 있어요. 고쳐 주세요.<ul>${res.새문제.map(x=>`<li>${esc(x)}</li>`).join('')}</ul></div>`:'<p class="ok-line edit-msg" role="status">저장했어요. 홍보물·관광객 화면·내려받기에 반영됐어요.</p>');}
      catch(err){f.querySelector('.err').textContent=err.message;f.querySelectorAll('button').forEach(x=>x.disabled=false);}};
    f.onsubmit=ev=>{ev.preventDefault();const F=new FormData(f);
      보내기(base.종류==='장면'?{제목:F.get('제목'),본문:F.get('본문'),말풍선:{포롱이:F.get('포롱이'),여울이:F.get('여울이')}}:{글:F.get('글')});};
    f.querySelector('.edit-reset')?.addEventListener('click',()=>{if(window.confirm('이 문구를 AI가 쓴 원래 문구로 되돌릴까요?'))보내기({되돌리기:true});});
  };
}
// 12/04 덜 급한 5가지 ②: 장면 카드 아래 '사실 근거 가정값 · 경고 근거 없음 · 주연 너구리 · 발견' 같은 내부 말을 직원이 읽는 말로.
// 출처 ID(KTO-CR 등)는 직원 검토용으로 남기고, 배치세트 이름(발견·설명·엔딩)은 화면에서 뺀다.
const 캐릭터이름={너구리:'포롱이',족제비:'여울이'};
// 12/04 ⑮ 사용자 "W1 이런건 안나와야지, 교차값 아님 이런건 직원이 볼 내용이 아니지 않아?"
// + "운영일·시각·식당 확인 같은 건 홍보가 아니라 코스 검증할 때 떠야 하는 거 아냐?":
// 운영 정보·시각·기존 상품 겹침·숙소는 코스 화면(plan.js 보완할 점)에서 이미 확인하므로 여기서는 뺀다.
// 홍보 칸에는 직원이 문구 자체를 봐야 하는 것만 남긴다(지금은 용어집에 없는 번역 표기). 원문은 '자세한 기록'·저장 파일에 남음.
const 장면주의규칙=[
  [/용어집/,'번역 표기를 확인해 주세요(용어집에 없는 이름)'],
];
function 장면주의(w){
  const 마디=String(w??'').replace(/자동 조회값\s*\([^)]*\)/g,'자동 조회값').replace(/[()]/g,' · ').split(/\.\s|\.$|\s[·/]\s|,\s|:\s|;\s/).map(s=>s.trim()).filter(Boolean);
  const out=[];
  for(const m of 마디){
    const 규칙=장면주의규칙.find(([re])=>re.test(m));
    if(규칙&&규칙[1]&&!out.includes(규칙[1]))out.push(규칙[1]);
  }
  return out;
}
function 장면설명(c,주연,시안){
  const f=factText(c.사실근거).trim();
  const 없음=!f||/^(가정값|미정)$/.test(f);
  // 출처 번호(KTO-GD · R63)는 직원 검토용이라 지우지 않고 마우스를 올리면 보이게, 화면엔 개수만.
  const ids=f.split(/\s·\s|,\s/).filter(Boolean);
  const 근거=없음?'<span class="warn">확인된 자료 없음</span>':f==='연결문장'?'장면을 잇는 문장':`<span title="${esc(f)}">근거 자료 ${ids.length}건</span>`;
  const 주의=장면주의(text(c.경고));
  // 12/04 ⑭ '그림: 포롱이가 앞에 · 포즈' 는 문구 검토와 상관없어 뺀다(그림은 ① 홍보물에서 본다).
  return 주의.length?`${근거} · <span class="warn">주의: ${esc(주의.join(' · '))}</span>`:근거;
}
// 12/04 ⑭ 검토 칸 다시 짜기(사용자 요청 "캐릭터만 계속 보여 조잡, 확인·수정이 어려움"):
// 장면마다 반복되던 캐릭터 그림·밤 배경을 빼고 '언제·어디 | 문구 | 고치기' 한 줄로. 고칠 문제가 걸린 장면은 표시한다.
// 번역을 볼 때는 한국어 원문 제목을 함께 보여 줘 원문과 대조하기 쉽게 한다.
function 장면카드(c,시안,칸,번역,lang,톤,문제){
  const 주연=캐릭터(시안&&시안.주연)||'동등';
  const tr=lang!=='한국어'?번역.find(t=>t.언어===lang):null;
  const 풍선=o=>o&&typeof o==='object'?Object.entries(o).filter(([,v])=>v).map(([k,v])=>`<p class="sc-line"><b>${esc(k)}</b><span>${esc(v)}</span></p>`).join(''):'';
  const 고친=tr?tr.담당자수정:c.담당자수정;const 없음=tr===undefined&&lang!=='한국어';
  const 장소=(칸?.장소명||'').replace(/\s*\(.*?\)/g,'');
  const 글=tr?(()=>{const [제목,본문]=번역나누기(tr.번역);const l=언어코드(lang)||'zh';
      return `<div lang="${l}">${제목?`<h4>${esc(제목)}</h4><p class="sc-text">${esc(본문)}</p>`:`<p class="sc-text">${esc(본문)}</p>`}${풍선(tr.말풍선)}</div>`
        +`<p class="sc-ref"><span>한국어 원문</span>${esc(c.제목)}</p><p class="sc-ref"><span>역번역</span>${esc(tr.역번역||'없음')} · ${esc(tr.상태||'AI 초안')}${tr.담당자수정?' (직접 고치기 전 기준)':''}</p>`;})()
    :없음?`<p class="warn">이 장면의 ${esc(lang)} 번역이 없어요.</p>`:`<h4>${esc(c.제목)}</h4><p class="sc-text">${esc(c.본문)}</p>${풍선(c.말풍선)}`;
  return `<article class="scene${문제?' has-problem':''}" data-k="${esc((c.안||'공통')+'|'+c.장면ID)}">
    <div class="sc-when"><b>${esc(c.장면ID)}</b><span>${esc(칸?.시간칸||'')}${칸?.시각?' · 약 '+esc(칸.시각):''}</span>${장소?`<span class="sc-place">${esc(장소)}</span>`:''}
      ${문제?'<span class="sc-flag">고칠 문제</span>':''}${고친?'<span class="edited-badge">직접 고침</span>':''}</div>
    <div class="scene-body">${글}<p class="meta">${장면설명(c,주연,시안)}</p></div>
    <div class="text-edit">${없음?'':`<button type="button" class="btn${문제?' primary':''} edit-open" data-kind="장면" data-lang="${esc(lang)}">고치기</button>`}</div></article>`;
}
// 12/03 산출물 화면 다시 짜기(기획자 흐름): ① 홍보물 확인 → ② 검토 → ③ 파일 받기·보내기.
// - 맨 위에 '이 코스로 만든 홍보물' 버전 줄: 다른 버전 첫 장을 나란히 보고 눌러서 바꾼다.
// - ① SNS 카드뉴스는 모든 장을 작은 그림으로 한눈에(누르면 크게). 내려받기 링크는 ③ 한 곳에만.
// - ② 검토는 파일을 만들기 전에 보는 자리로 앞당긴다(예전엔 받기 뒤에 있었다).
// - ③ '홍보물 그림 ZIP'과 '홍보물 묶음'은 같은 홍보물이라 한 줄로 합친다.
// 12/04 검사·대조 문장에서 장면과 언어를 찾는다 → [['안|장면ID', 언어], …]. 장면ID가 없는 옛 문장(용어집 표기)은 그 이름이 든 장면을 찾는다.
function 문제장면(msg,h,langs){
  const 목록=h.문구목록||[];const L=langs.find(l=>l!=='한국어'&&String(msg).includes(l))||'한국어';
  const 키=c=>(c.안||'공통')+'|'+c.장면ID;
  let 찾음=목록.filter(c=>new RegExp('(^|[^가-힣A-Za-z0-9-])'+String(c.장면ID).replace(/[-]/g,'\\-')+'(?![0-9])').test(msg));
  if(!찾음.length){const m=String(msg).match(/^번역 용어집 표기 불일치: (.+?) \//);if(m)찾음=목록.filter(c=>JSON.stringify([c.제목,c.본문,c.말풍선]).includes(m[1]));}
  return [...new Set(찾음.map(키))].slice(0,4).map(k=>[k,L]);
}
// 장면 열기: 언어를 맞추고 '문구·번역 고치기'를 펼쳐 그 장면으로 간다.
document.addEventListener('click',e=>{const b=e.target.closest?.('.dv-jump');if(!b)return;
  const L=b.dataset.lang,pill=[...document.querySelectorAll('.lang-tabs .pill')].find(x=>x.dataset.lang===L);
  if(pill&&pill.getAttribute('aria-pressed')!=='true')pill.click();
  const box=document.getElementById('reviewBox');if(box)box.open=true;
  const art=[...document.querySelectorAll('#scenes .scene')].find(x=>x.dataset.k===b.dataset.k);if(!art)return;
  art.classList.remove('dv-flash');void art.offsetWidth;art.classList.add('dv-flash');
  // 12/04 ⑭ 장면으로 가기만 하지 않고 그 장면의 고치기 칸을 바로 연다
  if(!art.querySelector('.text-form'))art.querySelector('.edit-open')?.click();
  // 무엇을 고쳐야 하는지 입력칸 바로 위에 같이 보여 준다(위의 문제 상자까지 다시 올라가지 않게)
  const 왜=b.closest('li')?.querySelector('span')?.textContent,f=art.querySelector('.text-form');
  if(왜&&f&&!f.querySelector('.form-why'))f.insertAdjacentHTML('afterbegin',`<p class="form-why" role="note">고칠 점: ${esc(왜)}</p>`);
  art.scrollIntoView({behavior:덜움직임()?'auto':'smooth',block:'center'});});
// 12/04 덜 급한 5가지 ①: '(적용 근거: R01 · R02 · … R332)' 긴 번호 나열을 '근거 자료 N개'로 줄인다(원본은 저장 기록에 그대로).
const 근거줄임=s=>String(s??'').replace(/\s*\(적용 근거:([^)]*)\)/g,(m,ids)=>{const n=ids.split(/[·,]/).filter(x=>x.trim()).length;return n?` (근거 자료 ${n}개)`:'';});
const 날짜글=s=>{const m=String(s||'').match(/\d{4}-(\d\d)-(\d\d)T(\d\d:\d\d)/);return m?`${+m[1]}/${+m[2]} ${m[3]}`:'';};
function 홍보화면(홍보id,r,ctx){
  const h=r.홍보,확인=r.확인||{},card=h.코스카드||{};const 톤=확인.톤앤매너||'A';
  const 칸=Object.fromEntries((r.칸||[]).map(x=>[(x.안||'공통')+'|'+x.칸ID,x]));
  const 시안=Object.fromEntries(((h.시안||{}).장면별||[]).map(x=>[(x.안||'공통')+'|'+x.장면ID,x]));
  const langs=['한국어',...new Set((h.번역목록||[]).map(t=>t.언어))];
  const 검사=(r.검사?.검사결과||[]).filter(x=>x!=='통과');
  const 필터=h.표현필터||[];const 산=r.산출물;
  const 빠짐=r.검토사항||[];
  // 12/04 산출물 화면 급한 3가지: ① 문제가 남았는데 '파일 완성'으로만 보이던 것 ② 문제가 어느 장면·언어인지 몰라 11장면을 뒤지던 것
  // ③ 세 파일 대조의 '다름'이 '자세한 기록' 안에 숨어 있던 것. 파일 만들기는 예전처럼 막지 않는다(검사 문제는 경고로 넘기는 설계).
  const 대조다름=(산?.대조?.항목||[]).filter(x=>x.결과==='다름');
  const 남은문제=검사.length+대조다름.length;
  const 장면바로=msg=>문제장면(msg,h,langs).map(([k,L])=>`<button type="button" class="btn link dv-jump" data-k="${esc(k)}" data-lang="${esc(L)}">${esc(k.split('|')[1])}${L!=='한국어'?' · '+esc(L):''} 고치기</button>`).join('');
  // 12/04 ⑭ 버튼 이름이 '고치기'로 짧아져 예전에 저장된 검사 문장의 안내도 맞춰 보여 준다(저장 원문은 그대로)
  const 문제줄=msg=>`<li><span>${esc(String(msg).replace('→ "이 장면 문구 고치기"로','→ 이 장면의 "고치기"로'))}</span>${장면바로(msg)}</li>`;
  const 제목=card.코스이름&&card.코스이름!=='미정'?card.코스이름:(확인.코스이름||'코스 이름 미정');
  // 12/04 ⑭ 고칠 문제가 걸린 장면(언어별)을 목록에서 바로 표시한다
  const 문제키=new Set([...검사,...대조다름.map(x=>`${x.항목}: ${x.다른곳}`)].flatMap(m=>문제장면(m,h,langs).map(([k,L])=>k+'@'+L)));
  const render=lang=>짧은글목록(h,lang)+`<h4 class="sc-group">장면별 문구</h4>`+(h.문구목록||[]).map(c=>{const k=(c.안||'공통')+'|'+c.장면ID;return 장면카드(c,시안[k],칸[k],(h.번역목록||[]).filter(t=>(t.안||'공통')+'|'+t.장면ID===k),lang,톤,문제키.has(k+'@'+lang));}).join('');
  const 막힘=r.다시확인필요||!r.코스확정;
  const 톤이름=(톤설명[톤]||[톤])[0];
  const 만들기양식=`<form id="deliverForm" class="order dv-make">
      ${필터.length?`<div class="dv-filter"><b>근거 확인이 필요한 표현 ${필터.length}개</b><p class="note">최상급·운영시간·제공 서비스처럼 근거가 있어야 쓰는 표현이에요. 모두 처리해야 파일을 만들 수 있어요.</p><table class="tbl"><thead><tr><th>장면</th><th>표현</th><th>종류</th><th>처리</th></tr></thead><tbody>${필터.map((f,i)=>`<tr><td>${esc(f.장면ID)}</td><td>${esc(f.표현)}</td><td>${esc(f.종류)}</td><td><select data-key="${esc(r.필터키[i])}" aria-label="${esc(f.표현)} 처리"><option value="미처리">미처리</option><option value="그대로둠">근거 확인 · 사용</option><option value="고침필요">수정 필요</option></select></td></tr>`).join('')}</tbody></table></div>`:''}
      <div class="q"><span>제안서 받는 쪽<small>3단계 운영 주체 후보</small></span><select name="받는쪽"><option value="">[담당자 기입]으로 비워 두기</option>${(r.받는쪽후보||[]).map(x=>`<option>${esc(x)}</option>`).join('')}</select></div>
      <label class="agree check"><input type="checkbox" name="홍보확인"> ② 검토에서 검사 결과와 문구·번역을 확인했어요.</label>
      <div class="go"><span class="err" id="deliverErr"></span><button class="btn primary big" id="deliverGo" type="submit" ${막힘?'disabled':''}>${r.다시확인필요?'최신 코스로 홍보물 재작성 필요':!r.코스확정?'먼저 코스 제목을 확정해 주세요':산?'고친 내용으로 파일 다시 만들기':'결재 파일 · 제안서 만들기'}</button></div>
    </form>`;
  // ③ 받을 파일: 한 줄에 이름 · 설명 · 버튼 하나(+ 보조 링크 하나)
  const 파일줄=(이름,설명,주버튼,보조)=>`<li class="dv-file"><div><b>${이름}</b><small>${설명}</small></div><div class="dv-file-acts">${보조||''}${주버튼}</div></li>`;
  const 홍보줄=r.디자인?파일줄('홍보물',`고른 시안 그림 전부${langs.length>1?' · 한국어와 번역본':''} (ZIP)`,`<a class="btn primary" href="${esc(r.디자인.다운로드)}" download>ZIP 받기</a>`,
    `<a class="btn link" href="${esc(산?.문서?.홍보물||r.디자인.미리보기)}" target="_blank" rel="noopener">인쇄용 보기</a>`):'';
  const 문서줄=산?[['결재','결재 파일','기관 내부 보고용 · 결재란이 맨 위'],['제안서','제안서','여행사·운영 주체 후보에게 보내는 제안']].map(([k,t,s])=>
    파일줄(t,s+' · Word(한글에서도 열려요)',`<a class="btn primary" href="${esc(산.문서[k])}&format=docx" download>Word 받기</a>`,`<a class="btn link" href="${esc(산.문서[k])}" target="_blank" rel="noopener">미리 보기</a>`)).join(''):'';
  // 12/03 사용자 결정: 판매 페이지 미리보기는 빼고, 구매자 화면(QR로 열리는 휴대폰 화면)만 ③ 목록 한 줄에서 휴대폰 틀로 본다
  const 구매자줄=r.디자인?.랜딩?파일줄('구매자 화면','홍보물 QR로 열리는 휴대폰 화면 · 관광객이 보는 모습',`<button type="button" class="btn" id="phoneGo" data-src="${esc(r.디자인.랜딩)}">휴대폰으로 보기</button>`,''):'';
  $('main').innerHTML=`${guide(4,{끝:!!산})}
    <section class="card dv-head"><button class="btn link" id="backCourse">← 코스로 돌아가기</button>
      ${r.다시확인필요?`<p class="warn" role="alert">${esc(r.진행.재확인안내)}</p>`:''}
      <div class="dv-title"><h2>${esc(제목)}</h2><button type="button" class="btn link name-toggle" id="nameToggle" aria-expanded="${!r.코스확정}" aria-controls="resultNameForm">제목 고치기</button></div>
      <p class="dv-meta"><span>${esc(r.진행.안id)}안 ${esc(r.진행.버전)}번째 초안</span><span>톤 · ${esc(톤이름)}</span><span>${esc(langs.join(', '))}</span><span class="dv-state ${산?(남은문제?'warn':'done'):''}">${산?(남은문제?`파일 있음 · 확인할 문제 ${남은문제}건`:'파일 완성'):'파일 만들기 전'}</span></p>
      <form id="resultNameForm" class="name-confirm" ${r.코스확정?'hidden':''}><label>코스 제목 <input name="코스이름" maxlength="40" value="${esc(확인.코스이름||'')}" placeholder="홍보물과 랜딩에 쓸 이름"></label><button class="btn" type="submit" ${r.다시확인필요?'disabled':''}>${r.코스확정?'제목 바꾸기':'이 코스로 확정'}</button><span class="err" id="nameErr" role="alert"></span><p class="note">${r.코스확정?'제목만 바뀌어요. 홍보물과 랜딩에 새 제목이 들어가요.':'이 코스로 확정하면 홍보물과 랜딩에 반영돼요. 제목은 비워도 돼요.'}</p></form>
      <details class="dv-course"><summary>코스 한눈에 보기</summary><p class="who">${esc(text(card.대상문장))}</p><p class="flow">${esc(text(card.한눈에))}</p><p class="note">식사는 개별 선택·개별 결제예요.</p></details>
      <div class="dv-versions" id="dvVersions" hidden></div>
    </section>

    <section class="card promo-step dv-step" id="stepView">
      <div class="dv-step-head"><h2><span class="step-num">1</span>홍보물 확인</h2>
      ${langs.length>1?`<div class="lang-tabs" role="group" aria-label="홍보물 언어">${langs.map((l,i)=>`<button type="button" class="pill" aria-pressed="${i===0}" data-lang="${esc(l)}">${esc(l==='한국어'?'한국어':l)}</button>`).join('')}</div>`:''}</div>
      ${r.디자인?시안틀영역(r,langs):'<p class="note">홍보물 그림이 아직 없어요.</p>'}
    </section>

    <section class="card promo-step dv-step review" id="stepReview">
      <div class="dv-step-head"><h2><span class="step-num">2</span>검토</h2><p class="note">여기 내용은 홍보물·공개 화면·제출 파일에 나가지 않아요.</p></div>
      ${/* 12/03 사용자 결정: 검토 칸은 '실제 홍보물에 틀린 글이 나갈 수 있는 앱 검사 문제'만 앞에 둔다.
           '남은 경고'는 W1·W2 같은 번호뿐이고 같은 내용이 '공개에서 빠지는 안내'에 설명과 함께 있어 화면에서 뺀다.
           '공개에서 빠지는 안내'(대부분 1~2단계 자료 근거 경고)는 직원 검토용으로 보존해 '자세한 기록' 안에 둔다. */''}
      ${남은문제?`<div class="dv-problem" role="alert">${검사.length?`<b>홍보물에 나가기 전에 고칠 문제 ${검사.length}건</b><ul>${검사.map(문제줄).join('')}</ul>`:''}
          ${대조다름.length?`<b>세 파일(결재·제안서·홍보물) 대조에서 다른 곳 ${대조다름.length}건</b><ul>${대조다름.map(x=>문제줄(`${x.항목}: ${x.다른곳}`)).join('')}</ul>`:''}
          <p class="note">버튼을 누르면 그 장면의 고치기 칸이 바로 열려요. 저장하면 앱이 다시 검사해요.${산?' 고친 뒤 ③의 <b>파일 다시 만들기</b>를 눌러야 파일에도 들어가요.':''}</p></div>`
        :`<p class="dv-pass"><span class="dv-dot" aria-hidden="true"></span><b>앱 검사 통과</b><span class="note">장면 ID·후보 식당·용어집 표기·출처 ID를 확인했어요. 번역이 자연스러운지는 사람이 봐 주세요.</span></p>`}
      <details class="dv-edit" id="reviewBox"${남은문제?' open':''}><summary><b>문구·번역 고치기</b><small>장면 ${(h.문구목록||[]).length}개 · 글자만 바꾸고 AI는 다시 돌리지 않아요</small></summary>
        <p class="note">① 홍보물 확인의 언어 버튼을 누르면 여기 문구도 그 언어로 바뀌어요.</p>
        <div class="scenes" id="scenes">${render('한국어')}</div></details>
      <details class="dv-more"><summary>자세한 기록 <small>공개에서 빠지는 안내 ${빠짐.length}건 · 장면별 홍보물 표${산?' · 세 파일 대조':''}${r.디자인?' · 예전 디자인':''}</small></summary>
        <h4>공개에서 빠지는 안내 ${빠짐.length}건</h4><p class="note">앞 단계(자료·코스)에서 나온 확인 사항이에요. 직원 검토용으로만 남기고 홍보물·공개 화면·제출 파일에는 넣지 않아요.</p>
        ${빠짐.length?`<ul>${빠짐.map(w=>`<li>${esc(근거줄임(w.경고))} · ${esc(근거줄임(w.대상))}</li>`).join('')}</ul>`:''}${(r.공개제외||[]).length?`<h4>공개에서 뺀 안내</h4><ul>${r.공개제외.map(w=>`<li>${esc(근거줄임(w))}</li>`).join('')}</ul>`:''}
        <h4>장면 → 홍보물</h4><table class="tbl"><thead><tr><th>장면</th><th>장소</th><th>홍보물</th><th>상태</th></tr></thead><tbody>${(h.대응표||[]).map(d=>`<tr><td>${esc(d.장면ID)}</td><td>${esc(d.장소)}</td><td>${esc(text(d.홍보물))}</td><td>${esc(d.상태)}</td></tr>`).join('')}</tbody></table>
        ${산?`<h4>세 파일 대조</h4><table class="tbl"><thead><tr><th>항목</th><th>결과</th><th>다른 곳</th></tr></thead><tbody>${산.대조.항목.map(x=>`<tr class="r-${esc(x.결과)}"><td>${esc(x.항목)}</td><td>${esc(x.결과)}</td><td>${esc(x.다른곳)}</td></tr>`).join('')}</tbody></table>`:''}
        ${r.디자인?`<div class="old-design"><h4>예전 디자인 (SVG 시안)</h4><p class="note">새 시안 틀을 팀이 정하기 전까지 남겨 둔 예전 그림이에요.</p><a class="btn" id="designBig" href="${esc(r.디자인.미리보기)}" target="_blank" rel="noopener">예전 디자인 열기</a></div>`:''}
      </details>
    </section>

    <section class="card promo-step dv-step deliver" id="stepGet">
      <div class="dv-step-head"><h2><span class="step-num">3</span>파일 받기 · 보내기</h2>${산?`<p class="note">${esc(날짜글(산.만든시각))}에 만든 파일이에요. AI는 다시 돌리지 않아요.</p>`:''}</div>
      ${산&&남은문제?`<p class="dv-warnline" role="note">② 검토에 확인할 문제 ${남은문제}건이 남아 있어요. 보내기 전에 고치고 아래 <b>파일 다시 만들기</b>를 눌러 주세요.</p>`:''}
      <ul class="dv-files">${홍보줄}${문서줄}${구매자줄}</ul>
      ${산?'':`<div class="dv-makebox"><p class="lead">결재 파일과 제안서는 검토를 마친 뒤 한 번 만들면 위 목록에 생겨요.</p>${만들기양식}</div>`}
      <div class="dv-send"><b>보내기</b><div class="dv-send-btns"><button class="btn" type="button" id="mailGo" aria-expanded="false" aria-controls="mailBox" ${!산?'disabled':r.다시확인필요?'disabled title="최신 코스로 파일을 다시 만든 뒤 보낼 수 있어요"':''}>메일로 보내기</button>${r.디자인?`<button class="btn" type="button" id="instaGo" ${막힘?'disabled title="확정한 최신 코스만 보낼 수 있어요"':''}>인스타에 올리기</button>`:''}</div>${산?'':'<small class="note">메일은 결재 파일·제안서를 만든 뒤 보낼 수 있어요.</small>'}</div>
      <div class="mail-box" id="mailBox" hidden></div><div class="insta-box" id="instaBox" hidden></div>
      ${산?`<details class="remake-files"><summary>문구를 고쳤다면 파일 다시 만들기</summary>${만들기양식}</details>`:''}
    </section>


    <section class="remake-zone"><div><b>AI로 처음부터 다시 만들기</b><p class="note">톤(색·분위기)이나 홍보물 종류를 바꾸고 싶을 때만 써요. 몇 분 걸리고, 직접 고친 문구는 새 초안에 들어가지 않아요. 지금 초안은 위 버전 줄에 남아요.</p></div><button class="btn" type="button" id="remake">톤 바꿔 다시 만들기…</button></section>`;
  if($('instaGo'))$('instaGo').onclick=()=>인스타확인(홍보id,langs,틀언어);
  if($('mailGo'))$('mailGo').onclick=()=>$('mailBox').hidden?메일창(홍보id):메일닫기();
  $('backCourse').onclick=()=>ctx.돌아가기();
  $('remake').onclick=()=>{if(!window.confirm('AI로 홍보 문구·번역을 처음부터 다시 만들까요?\n몇 분 걸리고, 직접 고친 문구는 새 초안에 들어가지 않아요.\n(지금 초안은 목록에 그대로 남아요)'))return;
    확인화면({...ctx,id:r.진행.시험id,rec:{...ctx.rec,안id:r.진행.안id,버전:r.현재코스버전},이전확인:r.확인,이전버전:r.진행.버전});};
  $('nameToggle').onclick=()=>{const f=$('resultNameForm');f.hidden=!f.hidden;$('nameToggle').setAttribute('aria-expanded',String(!f.hidden));if(!f.hidden)f.querySelector('input').focus();};
  // 언어 버튼은 ① 한 곳: 홍보물 그림 · ② 문구 고치기 · 예전 디자인 링크가 같이 바뀐다
  document.querySelectorAll('.lang-tabs .pill').forEach(b=>b.onclick=()=>{const L=b.dataset.lang;document.querySelectorAll('.lang-tabs .pill').forEach(x=>x.setAttribute('aria-pressed',String(x.dataset.lang===L)));$('scenes').innerHTML=render(L);틀언어=L;시안틀새로();
    if(r.디자인){const big=$('designBig');if(big)big.href=r.디자인.미리보기+(L==='한국어'?'':'&lang='+encodeURIComponent(L));}});
  시안틀연결(r,홍보id);if($('phoneGo'))$('phoneGo').onclick=e=>휴대폰창열기(e.currentTarget.dataset.src);
  버전줄(홍보id,ctx);
  문구고치기연결($('scenes'),h,홍보id,ctx);
  const forms=[...document.querySelectorAll('#deliverForm')];
  $('resultNameForm').onsubmit=async e=>{e.preventDefault();const button=e.target.querySelector('button');button.disabled=true;$('nameErr').textContent='';
    try{await post('/api/plan/confirm',{시험id:r.진행.시험id,안id:r.진행.안id,버전:r.진행.버전,코스이름:e.target.코스이름.value.trim(),확인동의:true});await 결과화면(홍보id,ctx);}
    catch(err){$('nameErr').textContent=err.message;button.disabled=false;}
  };
  for(const f of forms){
  for(const sel of f.querySelectorAll('select[data-key]'))sel.value=r.산출물선택?.표현처리?.[sel.dataset.key]||'미처리';
  f.받는쪽.value=r.산출물선택?.받는쪽||'';
  f.onsubmit=async e=>{e.preventDefault();const err=f.querySelector('#deliverErr'),go=f.querySelector('#deliverGo');err.textContent='';
    if(!f.홍보확인.checked){err.textContent='② 검토에서 검사 결과와 문구·번역을 먼저 확인해 주세요.';return;}
    if([...f.querySelectorAll('select[data-key]')].some(x=>x.value!=='그대로둠')){err.textContent='근거 확인이 필요한 표현을 먼저 처리해 주세요.';return;}
    if(!window.confirm('최종 파일을 만들까요?\n선택한 코스와 문구를 사용하고 내부 경고·검토 기록은 파일에서 제외합니다.\n공개에서 제외한 안내 '+(r.공개제외||[]).length+'건을 검토했는지 확인해 주세요.\n식사는 개별 선택·개별 결제이며 새 AI 실행은 없습니다.'))return;
    go.disabled=true;
    const 처리={};f.querySelectorAll('select[data-key]').forEach(s=>처리[s.dataset.key]=s.value);
    try{await post('/api/promo/deliver',{홍보id,홍보확인:f.홍보확인.checked,표현처리:처리,받는쪽:f.받는쪽.value});
      await 결과화면(홍보id,ctx);document.querySelector('.deliver')?.scrollIntoView({behavior:'smooth'});}
    catch(x){err.textContent=x.message;go.disabled=false;}};
  }
}
// 12/03 이 코스(같은 기획)로 만든 홍보물 버전을 첫 장 그림으로 나란히. 멈춘 것은 뺀다. 하나뿐이면 줄을 숨긴다.
async function 버전줄(홍보id,ctx){
  const box=$('dvVersions');if(!box)return;const 차례=화면차례;
  let 목록;try{({목록}=await get('/api/promo/list?id='+encodeURIComponent(홍보id.split('/').slice(0,2).join('/'))));}catch{return;}
  if(차례!==화면차례)return;
  const 쓸것=목록.filter(x=>['홍보완료','산출물완료'].includes(x.상태)||x.홍보id===홍보id);
  if(쓸것.length<2)return;
  box.hidden=false;
  // 12/04 덜 급한 5가지 ③: 톤·초안 번호가 같으면 카드가 똑같아 보였다 → 만든 차례 번호(1이 가장 먼저)·홍보물 종류·파일 유무를 보여 준다.
  const 차례번호=Object.fromEntries([...쓸것].sort((a,b)=>String(a.시작시각).localeCompare(String(b.시작시각))).map((x,i)=>[x.홍보id,i+1]));
  const 파일말={산출물완료:'결재 파일·제안서까지 있음',홍보완료:'홍보물만 있음 · 파일 만들기 전'};
  box.innerHTML=`<h3>이 코스로 만든 홍보물 <small>${쓸것.length}개 · 번호가 클수록 나중에 만든 것 · 눌러서 바꿔 보기</small></h3><div class="dv-vlist">${쓸것.map(x=>{const 지금=x.홍보id===홍보id;
    const kind=(x.홍보물||[]).includes('SNS 카드뉴스')?'&kind='+encodeURIComponent('SNS 카드뉴스'):'';
    return `<button type="button" class="dv-v${지금?' now':''}" data-id="${esc(x.홍보id)}" ${지금?'aria-current="true"':''}><span class="dv-v-cover"><iframe tabindex="-1" aria-hidden="true" loading="lazy" src="/plan/design?id=${encodeURIComponent(x.홍보id)}${kind}&view=cover"></iframe></span>
      <span class="dv-v-text"><b><span class="dv-v-no">${차례번호[x.홍보id]}</span>${esc(날짜글(x.시작시각))} 만듦</b><small>${esc((x.홍보물||[]).join(' · ')||'종류 미정')}</small><small>톤 ${esc((톤설명[x.톤앤매너]||[x.톤앤매너||'미정'])[0])} · ${esc(x.안id)}안 ${esc(x.버전)}번째 초안</small><small class="dv-v-file">${esc(파일말[x.상태]||상태말[x.상태]||x.상태)}${x.다시확인필요?' · 예전 코스로 만듦':''}</small><span class="st st-${esc(x.상태)}">${지금?'지금 보는 중':'눌러서 보기'}</span></span></button>`;}).join('')}</div>`;
  box.querySelectorAll('.dv-v:not(.now)').forEach(b=>b.onclick=()=>{결과화면(b.dataset.id,ctx);window.scrollTo?.({top:0});});
}
// 12/02 예진 시안 틀(PR #41): 같은 홍보 데이터(번역 포함)로 다른 틀을 열어 비교한다. AI는 다시 돌리지 않는다.
// 카드를 누르면 미리보기만 바뀌고, '이 시안으로 정하기'를 눌러야 저장된다. 정한 시안이 ZIP의 '새시안' 폴더에 언어마다 들어간다.
// 12/03: SNS 카드뉴스(톤 틀)는 문서 하나를 통째로 끼우던 것을 그만두고, 모든 장을 작은 그림으로 한눈에 보여 준다(누르면 크게).
const 틀크기={'SNS 카드뉴스':[1080,1350],'리플릿':[1123,1588],'포스터':[1123,1587],'스탬프 투어 북':[1123,794]};
let 틀언어='한국어',시안틀새로=()=>{};
// 구매자 화면을 이 페이지 위에 휴대폰 틀로 띄운다(페이지를 떠나지 않아 뒤로가기 문제가 없다). Esc·닫기로 닫힘.
function 휴대폰창열기(src){
  let d=$('dvPhone');
  if(!d){document.body.insertAdjacentHTML('beforeend',`<dialog class="dv-phonebox" id="dvPhone" aria-label="구매자 화면 미리보기"><div class="dv-phone-frame"><iframe title="구매자 화면 미리보기"></iframe></div><div class="dv-phone-side"><b>구매자 화면</b><p class="note">관광객이 홍보물 QR로 들어와 보는 화면이에요. 안에서 눌러 볼 수 있어요.</p><a class="btn link" target="_blank" rel="noopener">새 탭에서 열기</a><button type="button" class="btn primary dv-lb-x">닫기</button></div></dialog>`);
    d=$('dvPhone');d.addEventListener('click',e=>{if(e.target.closest('.dv-lb-x')||e.target===d)d.close();});}
  const f=d.querySelector('iframe');
  // 12/04 덜 급한 5가지 ⑤: 컴퓨터 스크롤 막대(세로·가로)가 휴대폰 틀 안에 보이던 것 → 실제 휴대폰처럼 막대를 숨긴다(같은 사이트 화면이라 넣을 수 있음).
  f.onload=()=>{try{const doc=f.contentDocument;if(doc&&!doc.getElementById('dvPhoneCss'))doc.head.insertAdjacentHTML('beforeend','<style id="dvPhoneCss">html{scrollbar-width:none;overflow-x:hidden}html::-webkit-scrollbar{display:none}</style>');}catch{}};
  if(f.getAttribute('src')!==src)f.src=src;d.querySelector('a').href=src;d.showModal();
}
function 시안틀영역(r,langs){
  const list=r.디자인?.새시안;if(!list?.length)return '';
  const 선택=r.디자인.시안선택||{};
  const 탭=list.map(k=>[k.종류,k.톤틀?'':(선택[k.종류]?' ✓':'')]);
  return `<div class="tpl-pick">
  ${탭.length>1?`<div class="kind-tabs" role="tablist" aria-label="홍보물 종류">${탭.map(([n,v],i)=>`<button type="button" role="tab" class="kind-tab" aria-selected="${i===0}" data-show="${esc(n)}">${esc(n)}${v}</button>`).join('')}</div>`:''}
  ${list.map((k,i)=>{const 숨김=i?' hidden':'';if(k.톤틀){const t=k.톤틀,설명=톤설명[t.톤]?.[0]||t.톤;
    // 12/02 예진 요청: SNS 카드뉴스는 톤마다 틀이 하나 → 고를 카드 없이 그 톤의 틀만 보여 준다.
    return `<section class="tpl-kind tpl-tone" data-kind="${esc(k.종류)}" data-src="${esc(t.주소)}"${숨김}>
    <p class="dv-tone"><span class="tone-chip">톤 · ${esc(설명)}</span><b>${esc(t.이름)} 틀</b><small>${esc(t.설명)}</small></p>
    <div class="dv-grid" aria-busy="true"><p class="note">그림을 불러오는 중…</p></div>
    <p class="note dv-under">그림을 누르면 크게 볼 수 있어요. 그림 파일은 ③에서 ZIP으로 받아요. 다른 톤은 맨 아래 <b>톤 바꿔 다시 만들기</b>로 만들어요.</p></section>`;}
    const saved=k.시안.find(x=>x.id===선택[k.종류]&&x.가능),cur=saved||k.시안.find(x=>x.가능)||k.시안[0];
    return `<section class="tpl-kind" data-kind="${esc(k.종류)}" data-saved="${esc(saved?.id||'')}"${숨김}>
    <p class="note dv-pickhint">카드를 눌러 비교하고, 쓸 시안을 <b>이 시안으로 정하기</b>로 골라 주세요. 정한 시안이 ZIP에 들어가요.</p>
    <div class="tpl-cards" role="radiogroup" aria-label="${esc(k.종류)} 시안">${k.시안.map(x=>`<button type="button" class="tpl-card" role="radio" aria-checked="${x.id===cur.id}" data-id="${esc(x.id)}" data-src="${esc(x.주소)}" data-pages="${x.쪽}" ${x.가능?'':'disabled'}><img src="${esc(x.썸네일)}" alt=""><b>${esc(x.이름)}</b><small>${esc(x.가능?x.설명:x.이유)}</small>${saved?.id===x.id?'<em>사용할 시안</em>':''}</button>`).join('')}</div>
    <div class="tpl-view"><div class="tpl-box"><iframe title="${esc(k.종류)} 시안 미리보기" loading="lazy"></iframe></div></div>
    ${k.안내?.length?`<details class="dv-note-more"><summary>틀에 넣으며 바뀐 점 ${k.안내.length}건</summary><ul>${k.안내.map(x=>`<li>${esc(x)}</li>`).join('')}</ul></details>`:''}
    <div class="dv-under"><span class="note tpl-msg" role="status">${saved?'':'아직 정하지 않았어요. 정하지 않으면 첫 시안이 ZIP에 들어가요.'}</span><a class="btn link tpl-open" target="_blank" rel="noopener">인쇄용으로 열기</a><button type="button" class="btn primary tpl-save">이 시안으로 정하기</button></div></section>`;}).join('')}</div>`;
}
// 크게 보기: 화면 위에 한 장씩. ←/→ 키와 버튼으로 넘기고 Esc로 닫는다(<dialog> 기본 동작).
const 그림창={목록:[],지금:0};
function 그림창열기(목록,i){
  let d=$('dvBox');
  if(!d){document.body.insertAdjacentHTML('beforeend',`<dialog class="dv-lightbox" id="dvBox" aria-label="홍보물 크게 보기"><img alt=""><div class="dv-lb-bar"><button type="button" class="btn" data-go="-1" aria-label="앞 장">‹ 앞 장</button><span class="dv-lb-n" aria-live="polite"></span><button type="button" class="btn" data-go="1" aria-label="다음 장">다음 장 ›</button><button type="button" class="btn dv-lb-x">닫기</button></div></dialog>`);
    d=$('dvBox');
    d.addEventListener('click',e=>{const g=e.target.closest('[data-go]');if(g)return 그림창넘기기(Number(g.dataset.go));if(e.target.closest('.dv-lb-x')||e.target===d)d.close();});
    d.addEventListener('keydown',e=>{if(e.key==='ArrowRight')그림창넘기기(1);if(e.key==='ArrowLeft')그림창넘기기(-1);});}
  그림창.목록=목록;그림창.지금=i;그림창넘기기(0);d.showModal();
}
function 그림창넘기기(n){const d=$('dvBox'),L=그림창.목록.length;if(!d||!L)return;그림창.지금=(그림창.지금+n+L)%L;
  d.querySelector('img').src=그림창.목록[그림창.지금];d.querySelector('img').alt=`${그림창.지금+1}장`;d.querySelector('.dv-lb-n').textContent=`${그림창.지금+1} / ${L}`;}
const 그림모음={};   // 주소 → 그림 목록(같은 화면 안에서 언어·탭을 오갈 때 다시 받지 않게)
async function 한눈그림(sec,src){
  const grid=sec.querySelector('.dv-grid');grid.setAttribute('aria-busy','true');
  try{
    if(!그림모음[src]){const t=await (await fetch(src+'&view=grid')).text();
      그림모음[src]=[...new DOMParser().parseFromString(t,'text/html').querySelectorAll('.g .t img')].map(x=>x.getAttribute('src'));}
    const 목록=그림모음[src];if(sec.dataset.now!==src)return;
    grid.innerHTML=목록.length?목록.map((u,i)=>`<button type="button" class="dv-thumb" data-i="${i}" aria-label="${i+1}장 크게 보기"><img src="${u}" alt="" loading="lazy"><span>${i+1}</span></button>`).join(''):'<p class="note">그릴 장면이 없어요.</p>';
    grid.querySelectorAll('.dv-thumb').forEach(b=>b.onclick=()=>그림창열기(목록,Number(b.dataset.i)));
  }catch{grid.innerHTML='<p class="err">그림을 불러오지 못했어요. 새로고침해 주세요.</p>';}
  finally{grid.removeAttribute('aria-busy');}
}
function 시안틀연결(r,홍보id){
  틀언어='한국어';const 새로=[];
  document.querySelectorAll('.tpl-tone').forEach(sec=>{
    const show=()=>{const src=sec.dataset.src+(틀언어==='한국어'?'':'&lang='+encodeURIComponent(틀언어));sec.dataset.now=src;한눈그림(sec,src);};
    새로.push(show);show();
  });
  document.querySelectorAll('.tpl-kind:not(.tpl-tone)').forEach(sec=>{
    const kind=sec.dataset.kind,frame=sec.querySelector('iframe'),view=sec.querySelector('.tpl-view'),open=sec.querySelector('.tpl-open'),msg=sec.querySelector('.tpl-msg'),save=sec.querySelector('.tpl-save');
    const pick=()=>sec.querySelector('.tpl-card[aria-checked="true"]');
    const show=()=>{const b=pick();if(!b)return;const [w0,h]=틀크기[kind]||[1123,1587],w=kind==='SNS 카드뉴스'?w0*Number(b.dataset.pages||1):w0;
      const s=kind==='SNS 카드뉴스'?.28:Math.min(.6,((view.clientWidth||700)-2)/w);
      frame.style.width=w+'px';frame.style.height=h+'px';frame.style.transform=`scale(${s})`;
      const box=view.firstElementChild;box.style.width=Math.ceil(w*s)+'px';box.style.height=Math.ceil(h*s)+'px';
      const src=b.dataset.src+(틀언어==='한국어'?'':'&lang='+encodeURIComponent(틀언어));frame.src=src;open.href=src;
      save.disabled=b.dataset.id===sec.dataset.saved;save.textContent=save.disabled?'이 시안으로 정해졌어요':'이 시안으로 정하기';};
    새로.push(show);show();sec._맞춤=show;
    sec.querySelectorAll('.tpl-card').forEach(b=>b.onclick=()=>{sec.querySelectorAll('.tpl-card').forEach(x=>x.setAttribute('aria-checked',String(x===b)));show();});
    save.onclick=async()=>{const b=pick();if(!b)return;save.disabled=true;
      try{const res=await post('/api/promo/template',{홍보id,시안id:b.dataset.id});sec.dataset.saved=b.dataset.id;r.디자인.시안선택=res.시안선택;
        sec.querySelectorAll('.tpl-card em').forEach(x=>x.remove());b.insertAdjacentHTML('beforeend','<em>사용할 시안</em>');
        msg.textContent=`'${b.querySelector('b').textContent}' 시안을 쓰기로 했어요. ZIP에 이 시안이 들어가요.`;show();
        const tab=document.querySelector(`.kind-tab[data-show="${CSS.escape(kind)}"]`);if(tab&&!tab.textContent.endsWith('✓'))tab.textContent+=' ✓';}
      catch(e){msg.textContent=e.message;save.disabled=false;}};
  });
  시안틀새로=()=>새로.forEach(f=>f());
  // 홍보물 종류 탭: 고른 종류 하나만 보이고, 숨어 있던 동안 못 잰 크기를 다시 잰다
  document.querySelectorAll('.tpl-pick .kind-tab').forEach(b=>b.onclick=()=>{
    document.querySelectorAll('.tpl-pick .kind-tab').forEach(x=>x.setAttribute('aria-selected',String(x===b)));
    document.querySelectorAll('.tpl-pick .tpl-kind').forEach(sec=>{sec.hidden=sec.dataset.kind!==b.dataset.show;if(!sec.hidden)sec._맞춤?.();});});
}
window.홍보화면={붙이기,결과화면,확인화면,멈추기,알림};
})();
