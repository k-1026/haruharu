// 담당자에게 보여 주는 말만 정리한다. 원본 코스·근거·검사 기록은 수정하지 않는다.
(function(root){
  function 문장(value){
    let text=String(value??'');
    const interest=/관심/.test(text);
    const countNote=interest&&/((?:19|20)\d{2})\s*년?\s*\d+\s*번/.test(text)&&!/실제 방문.*아니/.test(text);
    text=text.replace(/((?:19|20)\d{2})\s*년?\s*(\d+)\s*번/g,(_,year,n)=>
      interest?`${year}년 관심 관광지 목록에 ${n}회 등장`:`${year}년 자료에 ${n}회 기록`);
    // 4-F3(11/30): 'R114는 …'처럼 ID 바로 뒤에 조사가 붙으면 ID만 지울 때 조사만 남아 문장이 깨진다. 그 자리는 '근거 자료'로 바꾼다.
    const 조사={은:'는',는:'는',이:'가',가:'가',을:'를',를:'를',와:'와',과:'와',으로:'로',로:'로',의:'의',에서:'에서',도:'도'};
    text=text.replace(/\b(?:S3-[A-Z]+\d*|[RWSO]\d+)(?:[~～·,\s]*(?:[RWSO]\d+))*(으로|에서|은|는|이|가|을|를|와|과|로|의|도)(?=[\s,.)]|$)/g,(_,p)=>'근거 자료'+조사[p]);
    text=text
      .replace(/\b(?:S3-[A-Z]+\d*|[RWSO]\d+)(?:[~～·,\s]*(?:[RWSO]\d+))*/g,'')
      .replace(/(?:희망|후보)-\d+\s*(?:반영)?/g,'')
      .replace(/(낮오후|낮|점심|저녁|밤|숙박)-\d+/g,(_,slot)=>(slot==='낮오후'?'오후':slot)+' 일정')
      .replace(/2일-오전-\d+/g,'둘째 날 오전')
      .replace(/\([^)]*운영시트[^)]*\)/g,'')
      .replace(/치킨선택 필드는 미선택 그대로입니다\.?/g,'치킨 식사 여부는 아직 정하지 않았어요.')
      .replace(/저장소에서 확인된/g,'확보한 자료에서 확인된')
      .replace(/2단계에도/g,'수요 분석 자료에도')
      .replace(/\(\s*\)|\[\s*\]/g,'')
      .replace(/\(\s*[,·]\s*/g,'(').replace(/\s+([,.])/g,'$1')
      .replace(/\(\s+/g,'(').replace(/\s{2,}/g,' ').trim();
    return text+(countNote?' 관심 목록에 포함된 횟수이며 실제 방문자 수는 아니에요.':'');
  }
  function 짧게(value,max=140){
    const text=문장(value);
    return text.length>max?text.slice(0,max-1).trimEnd()+'…':text;
  }
  function 상태(rec){
    const groups=rec.분류||{};
    if(!rec.검사함)return {종류:'대기',제목:'아직 검토가 끝나지 않았어요',설명:'코스는 초안이에요. 일정과 운영 정보를 확인한 뒤 진행해 주세요.'};
    if((groups.AI수정||[]).length||(groups.자료보완||[]).length||rec.검증==='반려')
      return {종류:'보완',제목:'일정에 보완할 점이 있어요',설명:'이동·운영 정보 등 확인이 남아 있어요. 지금은 확정 전 초안으로 검토해 주세요.'};
    if(rec.검증!=='통과')return {종류:'대기',제목:'코스 검토가 더 필요해요',설명:'기본 점검 이후의 검토가 아직 끝나지 않았어요.'};
    return {종류:'확인',제목:'초안 검토를 마쳤어요',설명:'담당자가 장소·시간과 운영 조건을 확인한 뒤 확정해 주세요.'};
  }
  function 할일(rec){
    const texts=[...(rec.분류?.사람결정||[]).map(x=>x.문구||''),...(rec.요약?.확인할것||[])];
    const result=[];const seen=new Set();let unknown=false;
    const add=(제목,설명)=>{if(!seen.has(제목)){seen.add(제목);result.push({제목,설명});}};
    for(const text of texts){
      if(/좌표|희망.*(?:일부|못지킴)/.test(text))continue;
      if(/시작|종료/.test(text))add('여행의 시작과 끝','집결·해산 장소와 시각을 정해 주세요.');
      else if(/2일|둘째|오전선택/.test(text))add('둘째 날 오전','관광·자유시간·바로 귀가 중 어떻게 보낼지 골라 주세요.');
      else if(/숙박|숙소/.test(text))add('숙박 일정','숙소와 도착·다음 날 출발 시각을 확인해 주세요.');
      else if(/식사|식당|식비/.test(text))add('식사 방식','식사 시간과 권역·후보를 확인해 주세요. 식사는 개별 선택·개별 결제입니다.');
      else if(/운영\s*방식|단체|개별/.test(text))add('여행 운영 방식','단체 동행 또는 개별 이동 방식을 골라 주세요.');
      else if(/겹침|노선/.test(text))add('기존 상품과의 겹침','겹치는 구간을 유지할지 조정할지 골라 주세요.');
      else if(text)unknown=true;
    }
    if(unknown)add('추가 확인','그 밖의 담당자 확인 사항이 있어요. 팀 검토 후 진행해 주세요.');
    return result;
  }
  function 보완요약(rec){
    const texts=[...(rec.분류?.AI수정||[]),...(rec.분류?.자료보완||[])].map(x=>x.문구||'');
    const notes=[];
    for(const text of texts){
      const travel=text.match(/이동[^.]*?(\d+)분[^.]*?상한\s*(\d+)분/)||text.match(/대중교통\s*(\d+)분[^.]*?상한\s*(\d+)분/);
      if(travel)notes.push(`한 구간의 이동이 ${travel[1]}분으로 기준 ${travel[2]}분을 넘어요.`);
      else if(/일정 겹침|시간.*겹/.test(text))notes.push('일부 일정의 시간이 겹쳐 조정이 필요해요.');
      else if(/선택 지역 밖|범위 밖 후보|필수 조건 지역 못지킴/.test(text))notes.push('선택한 지역 밖 장소가 있어 동선을 조정해야 해요.');
      else if(/야시장/.test(text)&&/요일|동계|운영|휴무/.test(text))notes.push('야시장 운영 요일과 시간을 확인해야 해요.');
      else if(/운영시간|운영 시간/.test(text))notes.push('일부 방문 장소의 운영시간 확인이 남아 있어요.');
    }
    return [...new Set(notes)].slice(0,2);
  }
  function 위치안내(s){
    const safe=value=>String(value??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
    const lines=[s.위치설명,s.진입안내].filter(Boolean).map(x=>`<p class="note">${safe(x)}</p>`).join('');
    const proof=s.위치근거URL?`<a href="${safe(s.위치근거URL)}" target="_blank" rel="noopener">위치 근거</a>`:'';
    const map=s.지도링크?`<a href="${safe(s.지도링크)}" target="_blank" rel="noopener">카카오맵에서 보기 ↗</a>`:'';
    return lines||proof||map?`<details class="location-info"><summary>위치 정보</summary>${lines}<p>${[proof,map].filter(Boolean).join(' · ')}</p></details>`:'';
  }
  // 결정사항 2차 결정 1·3항: 보여 줄 후보 중 다음 일정까지 가장 먼 후보로 묶음을 판정한다.
  function 묶음판정(후보,이름,다음일정){
    const find=n=>(후보||[]).find(c=>c.장소명===n);
    const out=c=>{const legs=(c.후보이동||[]).filter(l=>l.출발===c.장소명);return legs.find(l=>l.도착===다음일정)||legs[legs.length-1]||null;};
    const 단계=(leg)=>leg?.판정?.단계||(Number.isFinite(leg?.분)?(leg.분<=15?'통과':leg.분<=20?'주의':'대중교통 확인 필요'):'미확인');
    const shown=(이름||[]).map(find).filter(c=>c&&!(c.오류||[]).length);
    if(!shown.length)return {단계:'없음',최대분:null,가장먼후보:null,미확인후보:[]};
    const known=shown.map(c=>({c,leg:out(c)})).filter(x=>Number.isFinite(x.leg?.분));
    const 미확인후보=shown.filter(c=>!Number.isFinite(out(c)?.분)).map(c=>c.장소명);
    if(!known.length)return {단계:'미확인',최대분:null,가장먼후보:null,미확인후보};
    const far=known.reduce((a,b)=>b.leg.분>a.leg.분?b:a);
    let step=단계(far.leg);if(미확인후보.length&&step==='통과')step='미확인';
    return {단계:step,최대분:far.leg.분,가장먼후보:far.c.장소명,미확인후보};
  }
  function 저녁검토(s){
    const safe=value=>String(value??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
    const all=s.식당후보||[],idx=n=>all.findIndex(c=>c.장소명===n);
    const base=(s.저장후보||[]).length?s.저장후보:(s.제안후보||[]);
    const active=(Array.isArray(s.임시선택)?s.임시선택:base).filter(n=>idx(n)>=0);
    const dirty=Array.isArray(s.임시선택)&&JSON.stringify(active)!==JSON.stringify(base.filter(n=>idx(n)>=0));
    const legOf=(c,inbound)=>(c.후보이동||[]).find(l=>inbound?l.도착===c.장소명:l.출발===c.장소명);
    const cls={'통과':'ok','주의':'warn','경고':'err','대중교통 확인 필요':'err','미확인':'unk'};
    const word={'통과':'통과','주의':'조금 멂','경고':'가족에게 멂','대중교통 확인 필요':'교통 확인','미확인':'미확인'};
    const cell=(leg,move)=>{const st=leg?.판정?.단계||(Number.isFinite(leg?.분)?(leg.분<=15?'통과':leg.분<=20?'주의':'대중교통 확인 필요'):'미확인');const bus=Number.isFinite(move?.대중교통분)?`<small class="bus" title="${safe([move.노선,move.출처,move.확인일].filter(Boolean).join(' · '))}">대중교통 ${move.대중교통분}분${move.상태==='확인'?'':' · 확인 전'}</small>`:'';const auto=/^자동/.test(leg?.시간근거||'')&&Number.isFinite(leg?.분)?`<small class="auto">자동${leg.사람확인?' · 확인 권장':''}</small>`:'';return `<span class="mv ${cls[st]||'unk'}"><b>${Number.isFinite(leg?.분)?leg.분+'분':'–'}</b><em>${word[st]||'미확인'}</em>${auto}${bus}</span>`;};
    const 선택=선택후보(s);
    const rows=active.map((n,k)=>{const i=idx(n),c=all[i],bad=(c.오류||[]).length;
      const sub=bad?`${safe(c.오류[0])} · 관광객에게 안 보여요`:[c.운영시간,c.휴무?'휴무 '+c.휴무:''].filter(Boolean).map(safe).join(' · ')||safe(c.상태||'');
      return `<li class="meal-row${bad?' hidden-t':''}${선택===n?' sel':''}" data-meal-row="${i}" draggable="true"><span class="rank"><span class="n">${k+1}</span><button type="button" class="grip" data-meal-grip="${i}" aria-label="${safe(c.이름||n)} 순서 옮기기 (스페이스로 들고 위아래 화살표)">⋮⋮</button></span>
        <span class="nm"><b>${c.치킨&&!c.구역형?'<span class="chk">대구 치킨</span>':''}${safe(c.이름||n)}</b><small class="${bad?'bad':''}">${sub}</small></span>${cell(legOf(c,true),c.이동)}${cell(legOf(c,false))}
        <button type="button" class="rm" data-meal-remove="${i}" aria-label="${safe(c.이름||n)} 후보에서 빼기" title="후보에서 빼기">✕</button></li>`;}).join('');
    const rest=all.map((c,i)=>({c,i})).filter(x=>x.c.장소명&&!active.includes(x.c.장소명));
    const v=묶음판정(all,active,s.다음일정);
    const far=v.가장먼후보?safe((all[idx(v.가장먼후보)]||{}).이름||v.가장먼후보):'';
    const allBad=active.length>0&&v.단계==='없음';
    const 문구={'통과':'어느 식당을 골라도 다음 일정까지 걸어갈 수 있어요','주의':'가장 먼 식당에서는 다음 일정까지 조금 걸어요','경고':'가장 먼 식당은 가족에게 먼 거리예요','대중교통 확인 필요':'가장 먼 식당에서는 대중교통 확인이 필요해요','미확인':'이동시간을 모르는 후보가 있어요','없음':allBad?'지금 후보는 모두 일정이나 영업 문제가 있어요':'관광객에게 보여 줄 후보가 없어요'}[v.단계];
    const hint=far?`가장 먼 후보 ${far} → ${safe(s.다음일정표시||s.다음일정||'다음 일정')}`:v.미확인후보.length?'이동 자료를 보완해 주세요':allBad?'줄의 빨간 사유를 확인하고 일정을 조정해 주세요':'뺀 후보를 다시 넣어 주세요';
    const verdict=`<div class="meal-verdict ${({'통과':'ok','주의':'warn','미확인':'unk','없음':'err'})[v.단계]||'err'}" id="mealVerdict" role="status"><span class="big">${v.최대분??'!'}${v.최대분!=null?'<small>분</small>':''}</span><span class="t">${문구}</span><span class="s">${hint}</span></div>`;
    // 보여 줄 후보가 하나도 없을 때는 막다른 길이 되지 않도록 원인과 다음 행동(식당 다시 구성·일정 조정)을 함께 보여 준다.
    // ② 후보 대부분이 앞뒤 일정에서 20분 넘게 걸리면 식당 문제가 아니라 저녁 위치·순서 문제라고 알려 준다.
    const shortName=v=>문장(String(v||'').split(/\s+[—–]\s+/)[0]).replace(/^대구광역시\s*(중구|동구)\s*/,'');
    const legsKnown=active.map(n=>all[idx(n)]).filter(c=>[legOf(c,true),legOf(c,false)].some(l=>Number.isFinite(l?.분)));
    const farOnes=legsKnown.filter(c=>[legOf(c,true),legOf(c,false)].some(l=>Number.isFinite(l?.분)&&l.분>20));
    const detour=legsKnown.length>0&&farOnes.length*2>=legsKnown.length&&farOnes.length>=2;
    const prevName=shortName(active.map(n=>legOf(all[idx(n)],true)?.출발).find(Boolean)||'앞 일정');
    const detourLine=detour?`저녁 후보 대부분이 앞 일정(${safe(prevName)})이나 다음 일정(${safe(s.다음일정표시||s.다음일정||'다음 일정')})에서 20분 넘게 떨어져 있어요. 저녁을 두 일정 사이 지역으로 옮기거나 일정 순서를 바꾸면 걷는 시간을 줄일 수 있어요.`:'';
    const fixBox=(allBad||detour)?(()=>{
      const t=x=>typeof x==='string'?x:x?.값||'';
      const 일정문제=active.filter(n=>(all[idx(n)].오류||[]).some(e=>/이동시간 부족/.test(e)));
      const b=일정문제.length?all[idx(일정문제[0])].비교기준:null,end=t(b?.종료시각),nextAt=t(b?.인접일정?.[1]?.시각);
      const mins=x=>{const m=/^(\d\d):(\d\d)$/.exec(x);return m?Number(m[1])*60+Number(m[2]):null;};
      const gap=mins(end)!=null&&mins(nextAt)!=null?mins(nextAt)-mins(end):null;
      const need=일정문제.map(n=>legOf(all[idx(n)],false)?.분).filter(Number.isFinite);
      const range=need.length?(Math.min(...need)===Math.max(...need)?`${need[0]}분`:`${Math.min(...need)}~${Math.max(...need)}분`):'';
      const why0=gap!=null?`저녁이 ${safe(end)}에 끝나고 ${safe(s.다음일정표시||s.다음일정||'다음 일정')}은 ${safe(nextAt)}에 시작해서 이동할 시간이 ${gap}분이에요.${range?` 후보 식당에서는 ${range}이 걸려요.`:''}`:'후보마다 빨간 사유가 있어 관광객에게 보여 줄 식당이 없어요.';
      const why=allBad?why0+(detourLine?' '+detourLine:''):detourLine;
      const suggest=(s.제안후보||[]).filter(n=>idx(n)>=0);
      const helps=suggest.some(n=>!(all[idx(n)].오류||[]).length)&&JSON.stringify(suggest)!==JSON.stringify(active);
      return `<div class="meal-fix"><p class="why">${why}</p>${helps||!allBad?'':'<p class="note">식당을 바꿔도 해결되지 않아요. 일정 시간을 조정해 주세요.</p>'}<div class="acts">${helps&&allBad?'<button type="button" class="btn primary" data-meal-suggest>자동 추천으로 다시 구성</button>':''}<button type="button" class="btn" data-meal-retime>일정 시간 조정 요청</button></div></div>`;
    })():'';
    // 4-F2(11/30): 일부 후보만 멀어 경고가 나면 원인과 함께 다음 행동(어느 후보를 빼면 통과하는지, 빼기 버튼, 일정 조정)을 보여 준다.
    const trimBox=(!allBad&&!fixBox&&['주의','경고','대중교통 확인 필요'].includes(v.단계))?(()=>{
      const shownN=active.filter(n=>!(all[idx(n)].오류||[]).length);
      const outMin=n=>legOf(all[idx(n)],false)?.분;
      const isChicken=n=>{const c=all[idx(n)];return !!(c.치킨&&!c.구역형);};
      const farN=shownN.filter(n=>Number.isFinite(outMin(n))&&outMin(n)>15);
      const chickens=shownN.filter(isChicken);
      const keepChicken=chickens.length&&chickens.every(n=>farN.includes(n))?chickens.reduce((a,b)=>outMin(b)<outMin(a)?b:a):null;
      const trim=farN.filter(n=>n!==keepChicken);
      const left=shownN.filter(n=>!trim.includes(n));
      const nm=n=>safe(all[idx(n)].이름||n);
      const 받침=w=>{const c=String(w).charCodeAt(String(w).length-1);return c>=0xAC00&&c<=0xD7A3&&(c-0xAC00)%28>0;};
      const josa=(w,a,b)=>w+(받침(w)?a:b);
      const retime='<button type="button" class="btn" data-meal-retime>일정 시간 조정 요청</button>';
      if(trim.length&&left.length){
        const after=Math.max(...left.map(outMin).filter(Number.isFinite));
        const note=keepChicken?` ${josa(nm(keepChicken),'은','는')} 마지막 치킨 후보라 남겨 둬요.`:'';
        return `<div class="meal-fix"><p class="why">${josa(trim.map(nm).join('·'),'을','를')} 빼면 가장 먼 후보가 ${after}분으로 줄어요.${note} 빼지 않으려면 일정 시간을 조정해 주세요.</p><div class="acts"><button type="button" class="btn primary" data-meal-trim="${trim.map(idx).join(',')}">먼 후보 빼기</button>${retime}</div></div>`;
      }
      return keepChicken?`<div class="meal-fix"><p class="why">${josa(nm(keepChicken),'은','는')} 마지막 치킨 후보라 뺄 수 없어요. 일정 시간을 조정하거나 다음 일정을 가까운 곳으로 바꿔 주세요.</p><div class="acts">${retime}</div></div>`:'';
    })():'';
    const chicken=active.some(n=>{const c=all[idx(n)];return c.치킨&&!c.구역형;})?'':'<p class="meal-error">치킨 후보가 없어요. 아래에서 치킨 후보를 다시 넣어 주세요.</p>';
    const hid=active.filter(n=>(all[idx(n)].오류||[]).length).length;
    // ③ 직원이 저장한 묶음이 있으면 자동 추천으로 돌아갈 길을 항상 보여 준다. 이미 같으면 버튼 대신 상태를 말한다.
    const sugList=(s.제안후보||[]).filter(n=>idx(n)>=0);
    const sugBar=(s.저장후보||[]).length&&sugList.length?(JSON.stringify(sugList)===JSON.stringify(active)?'<span class="sug-state">자동 추천과 같은 목록이에요</span>':'<button type="button" class="btn ghost sug" data-meal-suggest>자동 추천으로 바꾸기</button>'):'';
    return `<section class="meal-review" data-meal-slot="${safe(s.시간칸)}"><p class="eyebrow">${safe(s.일차)}일차 · 저녁</p><h3>저녁 후보</h3><p class="note">위에서부터 관광객에게 보이는 순서예요. 번호를 끌어 순서를 바꾸고, 줄을 누르면 지도에 그 식당을 거쳐 가는 길이 보여요.</p>${verdict}${fixBox}${trimBox}${chicken}
      <div class="meal-cols" aria-hidden="true"><span></span><span>식당</span><span>앞 일정에서</span><span>다음 일정까지</span><span></span></div>
      <ol class="meal-rows" id="mealRows">${rows||'<li class="note">보여 줄 후보가 없어요.</li>'}</ol>
      ${rest.length?`<div class="meal-removed"><span>뺀 후보</span>${rest.map(({c,i})=>`<button type="button" data-meal-restore="${i}" title="다시 넣기">↶ ${safe(c.이름||c.장소명)}</button>`).join('')}</div>`:''}
      <div class="meal-savebar">${sugBar}<span class="msg">${dirty?`<b>저장하지 않은 변경</b>${hid?` · ${hid}곳은 관광객에게 안 보여요`:''}`:(s.저장후보||[]).length?'직원이 저장한 후보예요.':'자동으로 구성했어요. 바꿀 때만 저장해요.'}</span>
        <button type="button" class="btn ghost" id="mealBundleReset" ${dirty?'':'hidden'}>되돌리기</button><button type="button" class="btn primary" id="mealBundleSave" ${dirty?'':'hidden'}>변경 저장</button></div>
      <p id="bundleMessage" role="status"></p><div id="candidatePreview" role="status"></div></section>`;
  }
  function 식사묶음(s){return 저녁검토(s);}
  function 활성후보(s){
    const all=s.식당후보||[],ok=n=>all.some(c=>c.장소명===n),base=(s.저장후보||[]).length?s.저장후보:(s.제안후보||[]);
    return (Array.isArray(s.임시선택)?s.임시선택:base).filter(ok);
  }
  // 지도 안내 상자에 보여 줄 후보: 직원이 고른 줄, 없으면 다음 일정까지 가장 먼 후보(판정의 이유를 바로 보여 주기 위해).
  function 선택후보(s){
    const active=활성후보(s);if(s.선택후보&&active.includes(s.선택후보))return s.선택후보;
    return 묶음판정(s.식당후보,active,s.다음일정).가장먼후보||active[0]||null;
  }
  function 저녁길안내(s){
    const safe=value=>String(value??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
    const n=선택후보(s),c=(s.식당후보||[]).find(x=>x.장소명===n);if(!c)return '';
    const far=묶음판정(s.식당후보,활성후보(s),s.다음일정).가장먼후보===n;
    const inbound=(c.후보이동||[]).find(l=>l.도착===n),out=(c.후보이동||[]).find(l=>l.출발===n);
    const cls={'통과':'ok','주의':'warn','경고':'err','대중교통 확인 필요':'err'};
    const chip=l=>Number.isFinite(l?.분)?`<span class="mm ${cls[l.판정?.단계]||'unk'}">${l.분}분</span>`:'<span class="mm unk">미확인</span>';
    const short=v=>safe(문장(String(v||'').split(/\s+[—–]\s+/)[0]).replace(/^대구광역시\s*중구\s*/,''));
    return `<span class="k">${far?'다음 일정까지 가장 먼 후보예요':'선택한 후보'}</span><b>${safe(c.이름||n)} 경유 길</b><span class="seq"><span>${short(inbound?.출발||'앞 일정')}</span>${chip(inbound)}<span>${safe(c.이름||n)}</span>${chip(out)}<span>${short(s.다음일정표시||out?.도착||'다음 일정')}</span></span>`;
  }
  // 12/01 사용자 결정: 점심에도 식당 후보(치킨 제외)를 랜덤으로 뽑아 관광객이 고르게 한다. 직원은 '다시 뽑기'만 한다.
  function 점심후보표(s){
    const safe=value=>String(value??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
    const list=s.점심후보||[];
    const rows=list.length?`<ul class="lunch-picks">${list.map(c=>`<li><b>${safe(c.이름)}</b>${c.추천음식?` <span class="survey-food">외국인 추천 음식 ${safe(c.추천음식.순위)}위 · ${safe(c.추천음식.음식)}</span>`:''} <small>${Number.isFinite(c.걷는분)?`앞뒤 걸어서 최대 ${safe(c.걷는분)}분`:'이동시간 확인 중'}${c.운영시간?' · '+safe(c.운영시간):''}${c.휴무?' · 휴무 '+safe(c.휴무):''}</small></li>`).join('')}</ul>`
      :'<p class="note">이 주변에서 걸어서 20분 안에 쓸 수 있는 점심 식당 자료가 아직 없어요. 관광객은 주변에서 자유롭게 고릅니다.</p>';
    return `<section><h3>점심 식당 후보 · 관광객이 고름</h3><p class="note">등록된 식당 중 앞뒤 걸어서 20분 안인 곳에서 랜덤으로 최대 3곳을 뽑았어요(치킨 제외). 쓸 수 있는 곳이 있으면 1곳 이상은 외국인 추천 음식(대구관광실태조사 2024) 식당이에요. 같은 코스는 다시 열어도 같아요. 관광객은 다른 곳을 골라도 돼요.</p>${rows}<button type="button" data-lunch-redraw>다시 뽑기</button><p id="lunchRedrawMessage" role="status"></p></section>`;
  }
  function 장소패널(s){
    const safe=value=>String(value??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
    if(s.시간칸==='저녁'&&s.식사권역&&(s.식당후보||[]).length)return `<button type="button" class="meal-collapse" data-meal-collapse aria-label="저녁 후보 목록 접기" title="목록 접기"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 6l6 6-6 6"/></svg></button><button type="button" class="panel-close" data-place-close aria-label="저녁 후보 닫기"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg></button>${저녁검토(s)}`;
    if(s.시간칸==='점심')return `<button type="button" class="panel-close" data-place-close aria-label="장소 설명 닫기">×</button><p>${safe(s.일차)}일차 · 점심</p><h2>점심 고르기</h2>${s.자유권역?`<h3>${safe(s.자유권역.이름)} · 점심 권역</h3><p>${safe(s.자유권역.설명)}</p>`:''}${점심후보표(s)}<p>후보 말고도 주변에서 원하는 곳을 골라 자유롭게 식사해도 됩니다. 재집결 장소는 지정하지 않습니다.</p><p>식사는 개별 선택·개별 결제입니다.</p><p class="note">지도 점선은 앞뒤 관광지의 연결 관계입니다. 실제 식당 경유 경로나 소요시간이 아닙니다.</p>`;
    const name=문장((s.표시명||s.장소명||'장소 미정').split(/\s+[—–]\s+/)[0]),info=s.장소안내||{};
    const candidates=s.식당후보||[];
    return `<button type="button" class="panel-close" data-place-close aria-label="장소 설명 닫기"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg></button><p class="eyebrow">${safe(s.일차)}일차 · ${safe(s.시간표시||s.시간칸||'자유시간')}</p>
      <h2 tabindex="-1" id="placeTitle">${safe(name)}</h2><p>${safe(info.소개||'아직 장소 소개가 등록되지 않은 일정입니다.')}</p>
      ${info.이용시간||info.휴무?`<section class="place-facts"><h3>이용 참고 <small>보유 자료 기준</small></h3>${info.이용시간?`<p>이용시간 · ${safe(info.이용시간)}</p>`:''}${info.휴무?`<p>휴무 · ${safe(info.휴무)}</p>`:''}<p class="note">운영일·시간은 방문 전에 다시 확인해 주세요.${info.확인일?' 자료 확인일 '+safe(info.확인일):''}</p></section>`:''}
      ${info.주소?`<p class="note">${safe(info.주소)}</p>`:''}
      ${s.식사권역&&['점심','저녁'].includes(s.시간칸)?식사묶음(s):s.식사권역?`<section><h3>식당 후보</h3><p class="note">시간·권역은 유지하고 식당은 자유롭게 고릅니다. ${s.경로선택후보?'선택한 경로 기준: '+safe(s.경로선택후보):'현재 지도는 기존 식사 기준점 경유 예시입니다. 식당 확정이 아닙니다.'}</p>${s.시간칸==='저녁'&&!candidates.some(c=>c.치킨&&c.반영가능)?'<p class="note">바로 선택할 수 있는 치킨 후보가 없습니다. 아래 후보의 영업·위치·이동 확인 사항을 살펴보세요.</p>':''}${candidates.length?candidates.map((c,i)=>`<button type="button" class="candidate-choice" data-explore-candidate="${i}">${c.치킨?'치킨 · ':''}${safe(c.이름)} <small>${safe(c.상태||'미리보기')}${c.경로선택됨?' · 경로 기준':''}${c.좌표?'':' · 위치 확인 중'}</small></button>`).join(''):'<p class="note">아직 등록된 식당 후보가 없습니다. 권역만 표시합니다.</p>'}<div id="candidatePreview" role="status"></div></section>`:''}
      ${!s.좌표&&!s.경로좌표&&!s.권역표시?.중심?'<p class="note">이 일정은 아직 지도 위치가 정해지지 않았습니다. 목록에는 계속 남겨 둡니다.</p>':''}
      ${위치안내(s)}${info.출처URL?`<p><a target="_blank" rel="noopener" href="${safe(info.출처URL)}">장소 안내 출처 ↗</a></p>`:''}
      ${s.장소명?`<details class="place-report"><summary>위치가 이상해요</summary><form data-place-report><label for="placeReport">무엇이 이상한지 적어 주세요</label><textarea id="placeReport" name="내용" maxlength="300" required></textarea><button type="submit" class="btn">관리자에게 알리기</button><p class="note" data-report-msg role="status"></p></form></details>`:''}`;
  }
  const 닭=`<svg class="drum" viewBox="0 0 24 24" aria-hidden="true"><path d="M10.6 14.8 5 20" stroke="#8A4B1F" stroke-width="4.4" stroke-linecap="round"/><circle cx="4.1" cy="19.1" r="1.9" fill="#FFF3DC" stroke="#8A4B1F" stroke-width=".8"/><circle cx="5.9" cy="20.9" r="1.9" fill="#FFF3DC" stroke="#8A4B1F" stroke-width=".8"/><path d="M10.6 14.8 5 20" stroke="#FFF3DC" stroke-width="2.6" stroke-linecap="round"/><path d="M8.6 13.9C7.4 10.6 8.4 6.6 11.5 4.6C12.6 3.9 13.4 4.1 14.4 3.6C15.6 3 16.6 2.9 17.7 3.6C18.7 4.2 19 5.1 19.9 5.8C20.9 6.6 21.6 7.4 21.4 8.8C21.3 9.9 20.5 10.6 20.4 11.7C20.3 12.9 20.1 13.9 19 14.8C17.6 15.9 16.3 15.6 15 16C13.6 16.4 12.6 17 11.2 16.5C10 16 9.2 15.2 8.6 13.9Z" fill="#C8701A" stroke="#8A4B1F" stroke-width=".8" stroke-linejoin="round"/><path d="M11.4 7.2c1.1-1.6 2.8-2.4 4.4-2.2" stroke="#F4BE63" stroke-width="1.1" stroke-linecap="round" fill="none"/><g fill="#F4BE63"><circle cx="16.8" cy="8.2" r=".75"/><circle cx="14" cy="10.6" r=".7"/><circle cx="18.4" cy="11.6" r=".6"/><circle cx="12.4" cy="13.4" r=".55"/></g></svg>`;
  const 치킨장소=name=>/닭|치킨|치맥/.test(String(name||''));
  function 입장화면(){return `<div class="entry-backdrop" aria-hidden="true"><svg class="bk-sky" viewBox="0 0 1440 640" preserveAspectRatio="none"><defs><linearGradient id="bSky" x1="0" x2="1"><stop offset="0" stop-color="#FFF5DD"/><stop offset=".55" stop-color="#FFEBCF"/><stop offset="1" stop-color="#FCD9B8"/></linearGradient><linearGradient id="bNight" x1="0" x2="1"><stop offset=".5" stop-color="#F6C3A0" stop-opacity="0"/><stop offset=".7" stop-color="#E9AE9A" stop-opacity=".7"/><stop offset=".86" stop-color="#A88AA6"/><stop offset="1" stop-color="#5C6290"/></linearGradient></defs><rect width="1440" height="640" fill="url(#bSky)"/><rect class="night-veil" width="1440" height="640" fill="url(#bNight)"/><path class="sky-path" d="M100 84 Q740 -70 1300 110" fill="none" stroke="#fff" stroke-width="3.4" stroke-linecap="round" stroke-dasharray="1 13" vector-effect="non-scaling-stroke" opacity=".95"/></svg><svg class="bk-sun" viewBox="0 0 240 240"><g class="sun"><circle cx="120" cy="120" r="96" fill="#FFE7AE" opacity=".55"/><circle cx="120" cy="120" r="50" fill="#FFCF72" opacity=".9"/></g><g fill="#fff" opacity=".7"><ellipse cx="200" cy="190" rx="40" ry="9"/></g></svg><svg class="bk-moon" viewBox="0 0 520 340"><g class="night-sky"><path d="M362 76a34 34 0 1 0 20 62a28 28 0 1 1-20-62z" fill="#FFF1D2"/><g fill="#FFEBB5"><path d="M0-7L1.9-1.9 7 0 1.9 1.9 0 7-1.9 1.9-7 0-1.9-1.9z" transform="translate(446 50) scale(0.9)"/><path d="M0-7L1.9-1.9 7 0 1.9 1.9 0 7-1.9 1.9-7 0-1.9-1.9z" transform="translate(486 186) scale(0.6)"/><path d="M0-7L1.9-1.9 7 0 1.9 1.9 0 7-1.9 1.9-7 0-1.9-1.9z" transform="translate(310 226) scale(0.5)"/><path d="M0-7L1.9-1.9 7 0 1.9 1.9 0 7-1.9 1.9-7 0-1.9-1.9z" transform="translate(410 258) scale(0.5)"/><path d="M0-7L1.9-1.9 7 0 1.9 1.9 0 7-1.9 1.9-7 0-1.9-1.9z" transform="translate(92 48) scale(0.45)"/><path d="M0-7L1.9-1.9 7 0 1.9 1.9 0 7-1.9 1.9-7 0-1.9-1.9z" transform="translate(340 300) scale(0.4)"/><path d="M0-7L1.9-1.9 7 0 1.9 1.9 0 7-1.9 1.9-7 0-1.9-1.9z" transform="translate(108 214) scale(0.45)"/><path d="M0-7L1.9-1.9 7 0 1.9 1.9 0 7-1.9 1.9-7 0-1.9-1.9z" transform="translate(470 110) scale(0.5)"/></g></g></svg><svg class="bk-ridge" viewBox="0 0 1440 140" preserveAspectRatio="none"><defs><linearGradient id="bRidge" x1="0" x2="1"><stop offset="0" stop-color="#EBCFA5"/><stop offset=".55" stop-color="#E7B48F"/><stop offset=".8" stop-color="#9D86A0"/><stop offset="1" stop-color="#6E6A93"/></linearGradient></defs><path d="M0 118C110 96 190 66 300 78S470 34 570 56S700 26 790 48S930 74 1010 64S1170 88 1250 94S1390 104 1440 100V140H0z" fill="url(#bRidge)" opacity=".55"/></svg><svg class="bk-tower" viewBox="0 0 360 180"><g fill="#6E6A93" opacity=".62"><path d="M30 180Q180 124 330 180z"/><rect x="174" y="58" width="12" height="104"/><ellipse cx="180" cy="72" rx="26" ry="14"/><ellipse cx="180" cy="60" rx="12" ry="6"/><rect x="178.5" y="10" width="3" height="46"/><rect x="246" y="136" width="30" height="44"/><rect x="282" y="120" width="26" height="60"/><rect x="314" y="142" width="30" height="38"/><rect x="40" y="146" width="28" height="34"/><rect x="74" y="132" width="24" height="48"/></g><g class="bk-lights" fill="#FFE3A0"><rect x="168" y="70" width="5" height="4" rx="1"/><rect x="178" y="70" width="5" height="4" rx="1"/><rect x="188" y="70" width="5" height="4" rx="1"/><rect x="288" y="130" width="4" height="5"/><rect x="297" y="146" width="4" height="5"/><rect x="254" y="148" width="4" height="5"/><rect x="322" y="154" width="4" height="5"/><rect x="80" y="142" width="4" height="5"/></g></svg><svg class="bk-drumstars" viewBox="176 2 122 84"><g class="drum-stars"><g fill="none" stroke="#FFEBB5" stroke-width="1.3" stroke-linecap="round" opacity=".6"><polygon points="238,20 264,12 288,24 286,50 260,60 236,46"/><path d="M238 44L196 64M196 64L185 55M196 64L189 75"/></g><g fill="#FFF1C8"><circle cx="238" cy="20" r="3.2"/><circle cx="264" cy="12" r="2.6"/><circle cx="288" cy="24" r="3"/><circle cx="286" cy="50" r="2.4"/><circle cx="260" cy="60" r="2.8"/><circle cx="236" cy="46" r="2.6"/><circle cx="196" cy="64" r="2.4"/><circle cx="185" cy="55" r="2.8"/><circle cx="189" cy="75" r="2.6"/></g></g></svg><svg class="bk-cloud" viewBox="0 0 200 60"><g fill="#fff" opacity=".75"><ellipse cx="90" cy="34" rx="64" ry="14"/><ellipse cx="130" cy="24" rx="36" ry="14"/></g></svg></div><section class="entry-screen"><div class="entry-copy"><h1>대구의 낮과 밤을,<br>하나의 여행으로</h1><p class="entry-lead">조건을 고르면 AI가 낮 관광부터 저녁, 숙박까지 이어지는 대구 코스 초안을 만들어요</p><div class="entry-actions"><button class="btn primary big" id="entryNew">새 코스 기획하기</button></div></div><section class="entry-recent" aria-labelledby="recentTitle"><div class="recent-head"><h2 id="recentTitle">이어서 보기</h2><button class="btn link" id="entrySaved">지난 코스 전체</button></div><div class="recent-list" id="recentList"><p class="empty">불러오는 중…</p></div><p class="note">저장된 코스와 지도는 AI 실행 없이 다시 볼 수 있어요</p></section><div class="entry-band"><ol class="entry-flow" aria-label="기획 순서"><li><b>조건 고르기</b><small>계절·언어권·지역·체류 기간</small></li><li><b>AI 초안 받기</b><small>A안과 대안을 함께 만들어요</small></li><li><b>지도로 검토</b><small>동선·운영시간·이동 시간</small></li><li><b>홍보물·결재 파일</b><small>확정한 안으로 이어서</small></li></ol><button type="button" class="scroll-cue" id="toDay">코스가 이어지는 하루 보기<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg></button></div></section><h2 class="day-title" id="dayTitle">코스가 이어지는 하루<span>낮 관광에서 저녁, 밤과 숙박까지 이렇게 이어서 기획해요</span></h2><section class="entry-day" aria-label="코스가 이어지는 하루"><div class="day-scene" aria-hidden="true"><svg class="scene-svg" viewBox="0 0 1200 260" preserveAspectRatio="xMidYMax slice" aria-hidden="true"><defs><linearGradient id="skyG" x1="0" x2="1"><stop offset="0" stop-color="#FFF4DA"/><stop offset=".42" stop-color="#FFE2BA"/><stop offset=".62" stop-color="#F6B183"/><stop offset=".8" stop-color="#8F5F7B"/><stop offset="1" stop-color="#2A3155"/></linearGradient><linearGradient id="hillG" x1="0" x2="1"><stop offset="0" stop-color="#F4DDB4"/><stop offset=".55" stop-color="#EDB48C"/><stop offset=".8" stop-color="#6E4F6E"/><stop offset="1" stop-color="#363C62"/></linearGradient><linearGradient id="cityG" x1="0" x2="1"><stop offset="0" stop-color="#E7C58F"/><stop offset=".5" stop-color="#D88A5C"/><stop offset=".78" stop-color="#4B3A57"/><stop offset="1" stop-color="#1F2542"/></linearGradient><linearGradient id="groundG" x1="0" x2="1"><stop offset="0" stop-color="#FBEBCB"/><stop offset=".55" stop-color="#F5C9A2"/><stop offset=".8" stop-color="#7A5A74"/><stop offset="1" stop-color="#2C3354"/></linearGradient></defs><rect width="1200" height="260" fill="url(#skyG)"/><circle cx="130" cy="72" r="58" fill="#FFE9B5" opacity=".7"/><circle cx="130" cy="72" r="34" fill="#FFC861"/><g fill="#fff" opacity=".75"><ellipse cx="300" cy="58" rx="48" ry="12"/><ellipse cx="330" cy="50" rx="28" ry="12"/><ellipse cx="470" cy="86" rx="36" ry="9"/></g><path d="M1088 34a26 26 0 1 0 16 47a22 22 0 1 1-16-47z" fill="#FFF0C9"/><g fill="#FFE6A6"><path d="M0-7L1.9-1.9 7 0 1.9 1.9 0 7-1.9 1.9-7 0-1.9-1.9z" transform="translate(980 40) scale(1)"/><path d="M0-7L1.9-1.9 7 0 1.9 1.9 0 7-1.9 1.9-7 0-1.9-1.9z" transform="translate(1040 88) scale(0.7)"/><path d="M0-7L1.9-1.9 7 0 1.9 1.9 0 7-1.9 1.9-7 0-1.9-1.9z" transform="translate(1150 36) scale(0.8)"/><path d="M0-7L1.9-1.9 7 0 1.9 1.9 0 7-1.9 1.9-7 0-1.9-1.9z" transform="translate(1160 110) scale(0.55)"/><path d="M0-7L1.9-1.9 7 0 1.9 1.9 0 7-1.9 1.9-7 0-1.9-1.9z" transform="translate(900 60) scale(0.5)"/><path d="M0-7L1.9-1.9 7 0 1.9 1.9 0 7-1.9 1.9-7 0-1.9-1.9z" transform="translate(1120 140) scale(0.45)"/><path d="M0-7L1.9-1.9 7 0 1.9 1.9 0 7-1.9 1.9-7 0-1.9-1.9z" transform="translate(820 34) scale(0.45)"/></g><path d="M0 196 C120 170 220 184 330 176 S560 160 700 178 S900 150 1010 168 S1140 160 1200 172 V260 H0z" fill="url(#hillG)" opacity=".85"/><g fill="url(#cityG)"><path d="M176 212V148h18v-28l9-26 9 26v28h28v-28l9-26 9 26v28h18v64z"/><rect x="205" y="78" width="2" height="12"/><rect x="200" y="82" width="12" height="2"/><path d="M300 182q50-20 100 0l-8 5q-42-15-84 0z"/><rect x="314" y="186" width="72" height="26"/><path d="M500 212v-38l18-12h204l18 12v38z"/><path d="M880 212q40-46 100-40t60 40z"/><rect x="928" y="96" width="9" height="90"/><ellipse cx="932.5" cy="110" rx="18" ry="10"/><rect x="931.5" y="58" width="2.5" height="42"/><rect x="990" y="160" width="40" height="52"/><rect x="1036" y="146" width="34" height="66"/><rect x="1084" y="166" width="36" height="46"/><rect x="1130" y="154" width="40" height="58"/></g><g fill="#FFD47A"><rect x="1000" y="170" width="5" height="6" rx="1"/><rect x="1012" y="184" width="5" height="6" rx="1"/><rect x="1000" y="198" width="5" height="6" rx="1"/><rect x="1046" y="156" width="5" height="6" rx="1"/><rect x="1058" y="170" width="5" height="6" rx="1"/><rect x="1046" y="184" width="5" height="6" rx="1"/><rect x="1058" y="198" width="5" height="6" rx="1"/><rect x="1094" y="176" width="5" height="6" rx="1"/><rect x="1106" y="190" width="5" height="6" rx="1"/><rect x="1094" y="204" width="5" height="6" rx="1"/><rect x="1140" y="164" width="5" height="6" rx="1"/><rect x="1152" y="178" width="5" height="6" rx="1"/><rect x="1140" y="192" width="5" height="6" rx="1"/><rect x="1152" y="206" width="5" height="6" rx="1"/></g><g class="chick-sign"><rect x="691.5" y="140" width="2.6" height="34" fill="#6b3f22"/><circle cx="693" cy="122" r="19" fill="#C2551F" stroke="#FFD089" stroke-width="2"/><g transform="translate(678 107) scale(1.25)"><path d="M10.6 14.8 5 20" stroke="#8A4B1F" stroke-width="4.4" stroke-linecap="round"/><circle cx="4.1" cy="19.1" r="1.9" fill="#FFF3DC" stroke="#8A4B1F" stroke-width=".8"/><circle cx="5.9" cy="20.9" r="1.9" fill="#FFF3DC" stroke="#8A4B1F" stroke-width=".8"/><path d="M10.6 14.8 5 20" stroke="#FFF3DC" stroke-width="2.6" stroke-linecap="round"/><path d="M8.6 13.9C7.4 10.6 8.4 6.6 11.5 4.6C12.6 3.9 13.4 4.1 14.4 3.6C15.6 3 16.6 2.9 17.7 3.6C18.7 4.2 19 5.1 19.9 5.8C20.9 6.6 21.6 7.4 21.4 8.8C21.3 9.9 20.5 10.6 20.4 11.7C20.3 12.9 20.1 13.9 19 14.8C17.6 15.9 16.3 15.6 15 16C13.6 16.4 12.6 17 11.2 16.5C10 16 9.2 15.2 8.6 13.9Z" fill="#C8701A" stroke="#8A4B1F" stroke-width=".8" stroke-linejoin="round"/><path d="M11.4 7.2c1.1-1.6 2.8-2.4 4.4-2.2" stroke="#F4BE63" stroke-width="1.1" stroke-linecap="round" fill="none"/><g fill="#F4BE63"><circle cx="16.8" cy="8.2" r=".75"/><circle cx="14" cy="10.6" r=".7"/><circle cx="18.4" cy="11.6" r=".6"/><circle cx="12.4" cy="13.4" r=".55"/></g></g></g><g class="steam" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round" opacity=".7"><path d="M560 150c-5-6 5-10 0-16"/><path d="M590 146c-5-6 5-10 0-16"/><path d="M620 150c-5-6 5-10 0-16"/></g><g fill="#FFC15E" class="lanterns"><circle cx="538" cy="166" r="4.5"/><circle cx="572" cy="162" r="4.5"/><circle cx="606" cy="166" r="4.5"/><circle cx="640" cy="162" r="4.5"/><circle cx="674" cy="166" r="4.5"/><circle cx="708" cy="162" r="4.5"/></g><path d="M520 162 Q620 176 720 162" stroke="#7a4a2a" stroke-width="1.2" fill="none" opacity=".5"/><path d="M0 214 C200 206 380 222 600 216 S980 204 1200 214 V260 H0z" fill="url(#groundG)"/><path d="M40 240 C240 222 400 252 600 236 S900 222 1160 238" fill="none" stroke="#fff" stroke-width="3.2" stroke-linecap="round" stroke-dasharray="1 11" opacity=".95"/><g stroke="#fff" stroke-width="3"><circle cx="200" cy="234" r="8" fill="#E69628"/><circle cx="600" cy="236" r="8" fill="#C2551F"/><circle cx="1000" cy="230" r="8" fill="#252D4A"/></g></svg><img class="walker weasel" src="/plan/characters/transparent/weasel-side.png" alt=""><img class="walker raccoon" src="/plan/characters/transparent/raccoon-side.png" alt=""></div><div class="t-day"><span class="t-when">낮</span><b>중구·동구 관광</b><span class="eve-opts"><i class="opt-chicken">${닭}치킨은 장소 해설·이야기로</i><i>근대골목</i><i>서문시장</i></span></div><div class="t-eve"><span class="t-when">저녁</span><b>대구 음식 중에서 고르기</b><span class="eve-opts"><i class="opt-chicken">${닭}평화시장 닭똥집골목</i><i>동성로 닭요리</i><i>다른 대구 음식</i></span></div><div class="t-night"><span class="t-when">밤</span><b>근거리는 귀가, 원거리는 하룻밤</b><span class="eve-opts"><i>야경</i><i>숙박</i><i>가족 코스는 술 없이</i></span></div></section>`;}
  function 식사비교(v){
    const safe=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
    const mins=x=>Number.isFinite(x)?x+'분':'자료 없음';
    const rows=(v.후보이동||[]).map((leg,i)=>{const old=(v.기존이동||[])[i]||{},delta=Number.isFinite(old.분)&&Number.isFinite(leg.분)?leg.분-old.분:null;
      return `<tr><td>${safe(leg.출발)} → ${safe(leg.도착)}</td><td>${mins(old.분)}</td><td>${mins(leg.분)}${delta===null?'':` (${delta>0?'+':''}${delta}분)`}</td></tr>`;}).join('');
    return `<h4>${safe(v.이름||v.장소명)} · 경로 비교</h4><p>영업 ${safe(v.운영시간||'미확인')} · 휴무 ${safe(v.휴무||'미확인')}</p><p class="note">지도는 후보 경유 미리보기입니다. 저장된 일정은 바뀌지 않았습니다.</p><table class="meal-comparison"><thead><tr><th>앞뒤 구간 · 도보</th><th>기존</th><th>후보</th></tr></thead><tbody>${rows||'<tr><td colspan="3">인접 방문 장소가 미정입니다.</td></tr>'}</tbody></table>${(v.후보이동||[]).map(l=>`<p class="note">${safe(l.시간근거||'이동 미확인')} · ${safe(l.출처||'')} ${safe(l.확인일||'')}</p>`).join('')}${(v.오류||[]).map(x=>`<p class="meal-error">${safe(x)}</p>`).join('')}${(v.확인필요||[]).length?`<ul class="note">${v.확인필요.map(x=>`<li>${safe(x)}</li>`).join('')}</ul>`:''}<p class="note">기존 식사 시간·권역과 다른 관광 일정은 유지합니다. 후보 체크 후 묶음을 저장하세요. 식당은 관광객이 선택합니다.</p><button type="button" class="btn" id="mealCancel">기존 경로로 돌아가기</button><p id="mealMessage" role="status"></p>`;
  }
  function 개인식사안내(candidate){
    if(!candidate)return '<section class="personal-meal-result"><h4>내 점심을 골라보세요</h4><p>아래 식당 이름을 누르면 이 지도의 식당 위치와 이동시간이 바뀝니다.</p></section>';
    const safe=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
    const mins=n=>Number.isFinite(n)?n+'분':'자료 없음';
    return `<section class="personal-meal-result"><h4>내 점심 · ${safe(candidate.이름||candidate.장소명)}</h4>${(candidate.후보이동||[]).map((leg,i)=>{
      const before=candidate.기존이동?.[i]?.분,after=leg.분,delta=Number.isFinite(before)&&Number.isFinite(after)?after-before:null;
      return `<p>${safe(leg.출발)} → ${safe(leg.도착)}<br><strong>이동 ${mins(before)} → ${mins(after)}</strong>${delta===null?'':` · ${delta===0?'변경 없음':Math.abs(delta)+'분 '+(delta<0?'감소':'증가')}`}</p>`;
    }).join('')}<p>이 식당을 거치도록 개인 지도를 바꿨어요. 나머지 일정과 시간은 그대로예요.</p><small>왼쪽 목록과 지도에서 ‘내 점심’을 확인하세요. 직원이 저장한 공통 코스는 바뀌지 않습니다.</small></section>`;
  }
  // 12/01 먼저 보여 주기: 첫 코스는 저장됐고 AI 검사·보완이 뒤에서 이어지는 중인지
  function 먼저보기(p){return !!(p&&p.상태==='진행중'&&p.초안보기&&p.시험id);}
  // 12/01 화면 나누기: AI 진행 상자는 'AI 작업' 화면에서만 크게 보이고,
  // 그 작업의 코스를 볼 때는 코스 안의 한 줄로, 다른 화면에서는 머리 줄의 작은 알림으로만 보인다.
  function 작업종류(p){return (p?.활동||[]).some(a=>a.에이전트==='담당자'&&/^부분 수정/.test(a.하는일||''))?'수정':'새코스';}
  function 진행자리(p,화면,보는id,닫음=false){
    if(!p)return '없음';
    if(화면==='run')return '작업실';
    const 진행=p.상태==='진행중';
    if(화면==='course'&&p.시험id&&보는id===p.시험id){
      if(!진행&&(p.상태==='완료'||닫음))return '없음';
      return 작업종류(p)==='수정'?'수정칸':'코스위';
    }
    return 진행?'알림':'없음';
  }
  function 작업줄(p){
    const safe=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
    const 진행=p.상태==='진행중';const 수정=작업종류(p)==='수정';const w=p.일하는중;
    const 제목=진행?(수정?'AI가 수정본을 만들고 다시 검사하고 있어요':'AI가 이 코스를 다듬고 검사하고 있어요'):(수정?'코스 수정이 멈췄어요':'AI 작업이 멈췄어요');
    // 하는일에 '낮-1, 낮-5' 같은 내부 칸 번호가 섞여 오면 '낮 일정'처럼 담당자 말로 바꾸고 같은 말은 한 번만 쓴다
    const 하는일=w?문장(String(w.하는일||'').replace(/(?:(?:낮오후|낮|점심|저녁|밤|숙박)-\d+(?:\s*,\s*)?)+/g,m=>
      [...new Set(m.match(/(낮오후|낮|점심|저녁|밤|숙박)(?=-)/g).map(x=>x==='낮오후'?'오후':x))].join('·')+' 일정 ')):'';
    const 설명=진행?`${w?`지금 ${safe(w.에이전트)} — ${safe(하는일)}`:'다음 차례를 준비하고 있어요'}. 끝나면 이 화면이 최신 결과로 바뀌어요.`
      :`${safe(짧게(p.안내||'원인을 확인하지 못했어요.'))} ${수정?'요청 내용이나 범위를 고쳐 다시 보내 주세요.':'과정을 열어 멈춘 단계를 확인해 주세요.'}`;
    return `<span class="run-dot ${진행?'on':'stop'}" aria-hidden="true"></span><div class="run-text"><b>${제목}</b><small>${설명}${진행&&w?.시작?` <span class="run-time" data-since="${safe(w.시작)}"></span>`:''}</small></div>`
      +`<div class="run-acts"><button type="button" class="btn" data-run-open>과정 자세히 보기</button>${진행?'':'<button type="button" class="btn link" data-run-close>닫기</button>'}</div>`;
  }
  // 12/01 A·B 차이 3줄: 서버가 센 값(안비교)만 쓴다. 걷기는 이동 자료가 확인된 구간만 더한 값이라 구간 수를 함께 적는다.
  function 안차이(me,other,otherId){
    if(!me)return [];
    const 짧은=n=>String(n).replace(/^(대구광역시\s*)?(중구|동구)\s+/,'');
    const 걷기=x=>x.도보구간?`약 ${x.도보분}분(${x.도보구간}구간)`:'확인된 구간 없음';
    const lines=[];
    if(other){const 없는=(me.장소||[]).filter(x=>!(other.장소||[]).includes(x)).map(짧은);
      lines.push(없는.length?`${otherId}안에 없는 곳 ${없는.length}곳: ${없는.slice(0,2).join(' · ')}${없는.length>2?` 외 ${없는.length-2}곳`:''}`:`관광 장소는 ${otherId}안과 같아요`);}
    else lines.push(`관광 ${me.관광수||0}곳`);
    lines.push(`확인된 걷기 ${걷기(me)}`+(other?` · ${otherId}안 ${걷기(other)}`:''));
    lines.push(`확인할 점 ${me.확인수||0}개`+(other?` · ${otherId}안 ${other.확인수||0}개`:''));
    return lines;
  }
  // 12/01 A·B 나란히 비교표: 같은 날·같은 시간대(오전·점심·오후·저녁·밤·숙박)의 n번째 칸끼리 한 줄에 놓고, 서로 다른 칸을 색칠한다.
  // 12/01 ①안: 요약·정하기·수정 버튼은 표 위, 표는 하루씩(1일차/2일차), 오른쪽에 A·B 지도. 한 칸은 한 줄('근대골목'). 12/03: 머무는 분은 표시하지 않음.
  // 이동 시간: 확인된 값(출처·확인일 있는 자료)은 진하게, 없으면 저장된 TMAP 걷는 길의 '지도 추정'을 흐리게 따로, 장소가 정해지지 않은 칸은 '장소 미정'.
  function 비교표(cols,{day=null,결정='',크게=false,빠진B=null}={}){
    const safe=x=>String(x??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
    const 짧은=n=>String(n||'').replace(/^(대구광역시\s*)?(중구|동구)\s+/,'');
    const 순서=['오전','점심','오후','저녁','밤','숙박'];
    const 묶기=일정=>{const g=new Map();let d=null,lunch=false;
      for(const r of 일정||[]){if(r.일차!==d){d=r.일차;lunch=false;}
        const t=r.시간칸;const label=['낮','낮오후','2일차오전'].includes(t)?(lunch||t==='낮오후'?'오후':'오전'):t;
        if(t==='점심')lunch=true;
        const key=`${r.일차??1}|${label}`;if(!g.has(key))g.set(key,[]);g.get(key).push(r);}
      return g;};
    const groups=cols.map(c=>묶기(c.자료?.일정));
    const keys=[...new Set(groups.flatMap(g=>[...g.keys()]))].sort((a,b)=>{const [da,la]=a.split('|'),[db,lb]=b.split('|');
      return (Number(da)-Number(db))||((순서.indexOf(la)+1||9)-(순서.indexOf(lb)+1||9));});
    const days=[...new Set(keys.map(k=>k.split('|')[0]))];const 오늘=days.includes(String(day))?String(day):days[0]||'1';
    const n=cols.length;
    const 이동=c=>c.도보분!=null||c.대중교통분!=null?`<small class="ab-move">↓ ${[c.도보분!=null?`도보 ${safe(c.도보분)}분`:'',c.대중교통분!=null?`버스 ${safe(c.대중교통분)}분`:''].filter(Boolean).join(' · ')}</small>`
      :c.추정도보분!=null?`<small class="ab-move est" title="확인된 이동 자료가 없어 지도(TMAP 걷는 길)로 추정한 값이에요. 일정·검사에는 쓰지 않아요.">↓ 지도 추정 약 ${safe(c.추정도보분)}분</small>`
      :c.장소미정?'<small class="ab-move none">↓ 장소 미정이라 이동 시간 없음</small>'
      :c.위치없음?'<small class="ab-move none">↓ 위치 자료가 없어 이동 시간 없음</small>':'';
    // 12/03 가안: 저녁 줄에는 '후보 N곳 · 수정' 버튼을 보이게 달아, 큰 지도에 가지 않고 이 표에서 바로 펼쳐 고친다.
    // 12/03: AI 검사 중(수정 불가)에도 버튼을 숨기지 않고 흐리게(누를 수 없게) 보여 준다. 사라지면 고장으로 보이기 때문.
    const 저녁수정=(c,i)=>c.시간칸==='저녁'&&c.저녁후보수&&c.칸ID&&cols[i]&&!cols[i].수정?`<button type="button" class="ab-meal-edit" disabled title="AI 검사가 끝나면 고칠 수 있어요">저녁 후보 확인·수정</button>`
      :c.시간칸==='저녁'&&c.저녁후보수&&c.칸ID&&cols[i]?.수정?`<button type="button" class="ab-meal-edit" data-meal-edit="${safe(cols[i].안id)}" data-meal-slot="${safe(c.칸ID)}" data-meal-day="${safe(c.일차??1)}" aria-expanded="false" title="저녁 후보 ${safe(c.저녁후보수)}곳">저녁 후보 확인·수정</button>`:'';
    // 12/04 지도 번호(A1·B2)를 표 칸에도 같은 색으로 달아, 표와 지도를 바로 맞춰 보게 한다(지도와 같은 규칙: 그날 위치가 있는 곳만 차례로 셈)
    const 지도번호=new Map();
    cols.forEach((c,i)=>{const cnt=new Map();for(const r of c.자료?.일정||[]){if(!r.좌표)continue;const d=String(r.일차??1);cnt.set(d,(cnt.get(d)||0)+1);지도번호.set(r,{t:`${c.안id}${cnt.get(d)}`,color:['#16884C','#2F6FD0'][i]||'#555'});}});
    const 번호표=c=>{const x=지도번호.get(c);return x?`<span class="ab-no" style="--c:${x.color}">${safe(x.t)}</span>`:'';};
    const 칸=(c,i)=>c?`<div class="ab-cell ab-c${i}" role="cell"><span class="ab-name" title="${safe(c.이름)}">${번호표(c)}<b>${safe(짧은(c.이름))}</b></span>${이동(c)}${저녁수정(c,i)}</div>`
      :`<div class="ab-cell ab-c${i} ab-none" role="cell"><span>없음</span></div>`;
    let body='';
    for(const key of keys){const [d,label]=key.split('|');const rows=groups.map(g=>g.get(key)||[]);const len=Math.max(...rows.map(r=>r.length));
      for(let k=0;k<len;k++){const cells=rows.map(r=>r[k]);const names=cells.map(c=>c?짧은(c.이름):'');const 다름=new Set(names).size>1;
        body+=`<div class="ab-row${다름?' ab-diff':''}${k===0?' ab-first':''}" role="row" data-day="${safe(d)}"${d===오늘?'':' hidden'}><div class="ab-label" role="rowheader">${k===0?`<b>${safe(label)}</b>`:''}</div>${cells.map(칸).join('')}</div>`;}}
    const 장소들=cols.map(c=>c.자료?.장소||[]);
    // 안 카드: 누르면 그 안을 살펴봄(표 열·지도·검토 메모 강조). 귀퉁이 '수정'은 그 안을 바로 고치는 서랍을 연다.
    const 카드=(c,i)=>{const 없는=장소들[i].filter(x=>!장소들.some((y,j)=>j!==i&&y.includes(x))).length;const z=c.자료||{};
      return `<div class="ab-plan ab-c${i}${c.보는중?' is-current':''}"><button type="button" class="ab-plan-pick" data-pick-plan="${safe(c.안id)}" aria-pressed="${!!c.보는중}" title="${safe(c.이유)}"><span class="ab-plan-top"><b>${safe(c.이름)}</b>${c.확정표?`<span class="ab-badge">${safe(c.확정표)}</span>`:''}</span>`
        +`<span class="ab-facts">관광 <b>${z.관광수||0}곳</b>${n>1?`(다른 안에 없는 곳 ${없는}곳)`:''} · 확인된 걷기 <b>${z.도보구간?`약 ${safe(z.도보분)}분`:'없음'}</b>${z.도보구간?`(${z.도보구간}구간)`:''} · 확인할 점 <b>${z.확인수||0}개</b></span></button>`
        +`${c.수정?`<button type="button" class="ab-plan-edit" data-edit-plan="${safe(c.안id)}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4Z"/></svg>${safe(c.안id)}안 코스 수정하기</button>`:''}</div>`;};
    const dayTabs=days.length>1?`<div class="seg" role="group" aria-label="비교할 날">${days.map(d=>`<button type="button" class="seg-btn" data-ab-day="${safe(d)}" aria-pressed="${d===오늘}">${safe(d)}일차</button>`).join('')}</div>`:'';
    const mapTabs=`<div class="ab-chips" role="group" aria-label="지도에 보일 안">${[...cols.map((c,i)=>[c.안id,`${c.안id}안`,i]),['all','둘 다',-1]].map(([k,t,i])=>`<button type="button" class="ab-chip${i>=0?` lg-${i}`:''}" data-ab-show="${safe(k)}" aria-pressed="${k==='all'}">${safe(t)}</button>`).join('')}</div>`;
    // 12/03: B안이 없어도 예전 세로 목록 대신 같은 표 모양으로 보여 준다. B 자리에는 '미생성' 카드와 이유.
    const B자리=n===1&&빠진B?`<div class="ab-plan ab-c1 ab-missing"><div class="ab-plan-pick" aria-disabled="true"><span class="ab-plan-top"><b>B안 · 다른 볼거리 코스</b><span class="ab-badge">${safe(빠진B.표시||'미생성')}</span></span><span class="ab-facts">${safe(빠진B.이유||'이번에는 B안이 만들어지지 않았어요.')}</span></div></div>`:'';
    return `<section class="ab-compare${n===1?' ab-single':''}" aria-label="${n>1?'A·B안 나란히 비교':'코스 한눈에 보기'}" data-day="${safe(오늘)}"><div class="ab-head"><h3>${n>1?'A·B안 한눈에 비교':`${safe(cols[0]?.안id||'A')}안 한눈에 보기`}</h3>${dayTabs}</div>`
      +`<div class="ab-plans" role="group" aria-label="살펴볼 안 고르기" style="--cols:${B자리?2:n}">${cols.map(카드).join('')}${B자리}</div>`
      +`<div class="ab-body"><div class="ab-tablewrap"><div class="ab-table" role="table" style="--cols:${n}" data-cur="${cols.findIndex(c=>c.보는중)}"><div class="ab-row ab-top" role="row"><div class="ab-label" role="columnheader"></div>${cols.map((c,i)=>`<div class="ab-cell ab-c${i} ab-colhead" role="columnheader"><b>${safe(c.안id)}안</b></div>`).join('')}</div>${body}</div>`
      +`<p class="note ab-key">${n>1?'<span class="ab-diffkey">색칠된 줄</span> 두 안이 다른 곳 · ':''}<span class="est">지도 추정</span> 확인 자료가 없어 지도 길로 어림한 값(일정·합계에 안 씀)${cols.some(c=>c.수정)?' · <span class="ab-editkey">저녁 후보 확인·수정</span> 이 화면에서 바로 후보를 빼거나 순서를 바꿔요':''}</p></div>`
      +`<div class="ab-mapcol"><div class="ab-maptools"><b>${n>1?'동선 비교':'동선'}</b>${n>1?mapTabs:''}${크게?`<button type="button" class="ab-big" data-open-big title="${safe(cols.find(c=>c.보는중)?.안id||'')}안을 큰 지도에서 자세히(장소 설명·식당 후보·시간표)">고른 안 크게 보기</button>`:''}</div><div class="ab-map" id="abMap" aria-label="A·B안 동선 지도"><p class="note">지도를 불러오는 중…</p></div><p class="note ab-maplegend">${n>1?'<span class="lg lg-same"></span>번호가 두 개인 곳은 두 안 모두 가는 곳(A2·B5처럼 표의 순서) · ':''}점선은 저장된 길이 없어 곧게 이은 것</p></div></div>${결정}</section>`;
  }
  // 12/01 화면 방식 C: 첫 코스와 최종 코스를 날짜별 장소 묶음으로 비교해 '바뀐 점' 한두 줄을 만든다.
  // 칸ID로 비교하면 고쳐 쓰며 자리가 밀린 장소가 줄줄이 '→'로 보여(실제 AI 17:22 확인) 추가·빠짐으로 묶는다. 점심은 자유 권역이라 뺀다.
  function 바뀐점(전,후){
    const 이름=x=>문장(String(x.표시명||x.장소명||'').split(/\s*[—–]\s*/)[0]).replace(/^(중구|동구)\s+/,'')||'일정 미정';
    const 날별=list=>{const m=new Map();for(const x of list||[]){if(/점심/.test(x.시간칸||''))continue;const d=x.일차||1;if(!m.has(d))m.set(d,[]);m.get(d).push(이름(x));}return m;};
    const a=날별(전&&전.일정),b=날별(후&&후.일정),바뀜=[];
    for(const d of [...new Set([...a.keys(),...b.keys()])].sort((x,y)=>x-y)){
      const 전목록=a.get(d)||[],후목록=b.get(d)||[];
      const 추가=후목록.filter(n=>!전목록.includes(n)),빠짐=전목록.filter(n=>!후목록.includes(n));
      if(추가.length===1&&빠짐.length===1)바뀜.push(`${d}일차 ${빠짐[0]} → ${추가[0]}`);
      else if(추가.length||빠짐.length)바뀜.push(`${d}일차 `+[추가.length?`${추가.join('·')} 추가`:'',빠짐.length?`${빠짐.join('·')} 빠짐`:''].filter(Boolean).join(', '));
      else if(전목록.join('|')!==후목록.join('|'))바뀜.push(`${d}일차 방문 순서 바뀜`);
    }
    const 줄=[바뀜.length?`${(후&&후.안id)||'A'}안: ${바뀜.join(' · ')}`:'장소는 그대로예요. AI가 운영·이동 검사를 마쳤어요.'];
    if(후&&후.B새로)줄.push('B안이 새로 나왔어요.');
    return 줄;
  }
  // 12/03 수요 요약 한 항목을 '알 수 있는 것'과 '주의할 점'으로 나눈다. 새 글은 '(주의: …)'로 온다.
  // 예전 글(여러 문장)은 문장마다: '다만 …'·한계 말(없·아니·단정·부족 등)이 든 문장은 주의, '…지만'이 든 문장은 앞은 앎·뒤는 주의, 나머지는 앎. 줄은 \n으로 잇는다
  function 요약나누기(t){
    const 글=String(t||'').trim();
    let m=글.match(/^(.*?)\s*[(（]\s*주의\s*[:：]\s*(.+?)\s*[)）]\s*\.?$/)||글.match(/^(.*?)\s*[·|/]?\s*주의\s*[:：]\s*(.+)$/);
    if(m&&m[1].trim())return{앎:m[1].trim(),주의:m[2].trim()};
    // 끝맺기: 확인되→확인된다, 앞서→앞선다, 올라가→올라간다, 그치→그친다, 그 밖(이·많 등)은 +다
    const 끝=x=>{x=x.trim();const 바꿈={'되':'된다','서':'선다','가':'간다','치':'친다'}[x.slice(-1)];return(바꿈?x.slice(0,-1)+바꿈:x+'다')+'.';};
    const 한계=/없|아니|단정|어렵|부족|이르|않|대리값|합친 값|따로 본/;
    const 앎=[],주의=[];
    for(const 문 of 글.split(/(?<=다\.)\s+/).map(x=>x.trim()).filter(Boolean)){
      if(/^다만[,\s]/.test(문)){주의.push(문.replace(/^다만[,\s]+/,''));continue;}
      const n=문.match(/^(.+?)지만,?\s+(.+)$/)||문.match(/^(.+?에 그치)며,?\s+(.+)$/)||문.match(/^(.+?가)도,?\s+(.+)$/)||문.match(/^(.+?[았었했])으나,?\s+(.+)$/)||문.match(/^(.+?)나,\s+(.+)$/);
      if(n&&!한계.test(n[1])){앎.push(끝(n[1]));주의.push(n[2].trim());continue;}
      (한계.test(문)?주의:앎).push(문);
    }
    return{앎:앎.join('\n'),주의:주의.join('\n')};
  }
  const 마디나누기=t=>String(t||'').split(/\n+|(?<=(?:고|며)),\s+/).map(x=>x.trim()).filter(Boolean);
  const api={요약나누기,마디나누기,먼저보기,바뀐점,작업종류,진행자리,작업줄,안차이,비교표,문장,짧게,상태,할일,보완요약,위치안내,장소패널,식사비교,개인식사안내,입장화면,닭,치킨장소,묶음판정,저녁검토,저녁길안내,선택후보};
  if(typeof module!=='undefined'&&module.exports)module.exports=api;
  root.기획표시=api;
})(typeof globalThis!=='undefined'?globalThis:this);

if(typeof document!=='undefined'){
// 담당자 화면: ① 조건 고르기 → ② AI 에이전트들이 코스를 만드는 모습 → ③ 코스 확인(동선·시간표).
const $=id=>document.getElementById(id);
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const plain=s=>esc(기획표시.문장(s));
const short=s=>esc(기획표시.짧게(s));
const slotName=s=>({'낮오후':'오후','2일차오전':'둘째 날 오전'}[s]||s);
const stopName=s=>s.개인선택후보?`내 ${s.시간칸||'식사'} · ${s.개인선택후보}`:기획표시.문장((s.표시명||s.장소명||(s.시간칸==='2일차오전'?'둘째 날 오전':slotName(s.시간칸))||'일정 미정').split(/\s*[—–]\s*/)[0]);
async function get(url){const r=await fetch(url);const d=await r.json();if(!r.ok)throw new Error(d.오류||'불러오기 실패');return d;}
let token=null,poll=null,tick=null,last=null,savedItems=null,viewingId=null,earlyShown=null,earlySnap=null;
// 화면 나누기: 지금 화면(landing·form·course·run), 코스 안 단계 칸, 끝났지만 아직 안 본 작업, 닫은 멈춤 줄
let reviewScroll=false,currentView='landing',courseTab='비교',tabFor=null,viewing=null,runDone=null,runClosed=null;
async function post(url,body){
  token=token||(await get('/api/session')).token;
  const r=await fetch(url,{method:'POST',headers:{'Content-Type':'application/json','X-Admin-Token':token},body:JSON.stringify(body)});
  const d=await r.json();if(!r.ok)throw Object.assign(new Error(d.오류||'요청 실패'),{status:r.status});return d;
}
// 12/02 작업 순서 띠: 첫 화면 안내와 같은 4단계를 모든 화면의 같은 자리(카드 위)에 그린다.
// 코스 화면에서는 3·4단계가 눌러서 옮겨 가는 버튼이 된다(탭). 띠 색은 아침→밤으로 하루가 흐르는 모양.
const 단계이름=['조건 고르기','AI가 코스 만들기','코스 검토 · 확정','홍보물 · 제출 파일'];
function 작업단계(n,{칸={},곁=null,끝=false}={}){
  const li=단계이름.map((t,i)=>{const k=i+1,c=칸[k];
    const cls=[k===n?'on':'',c?.잠김?'locked':''].filter(Boolean).join(' ');
    const 안=`<b>${k}</b><span>${t}${c?.설명?`<small>${esc(c.설명)}</small>`:''}</span>`;
    return `<li${cls?` class="${cls}"`:''}${k===n?' aria-current="step"':''}>${c?`<button type="button" class="guide-btn" id="tab-${c.탭}" data-tab="${c.탭}" aria-controls="panel-${c.탭}" aria-pressed="${k===n}">${안}</button>`:안}</li>`;}).join('');
  const aside=곁?`<button type="button" class="guide-aside" id="tab-${곁.탭}" data-tab="${곁.탭}" aria-controls="panel-${곁.탭}" aria-pressed="false">${esc(곁.이름)}</button>`:'';
  return `<nav class="guide-bar" aria-label="작업 순서"><ol class="guide${끝?' final':''}">${li}</ol>${aside}</nav>`;
}
globalThis.작업단계=작업단계;
const guide=n=>작업단계(n);
const 칸색=s=>s.일차===2&&s.시간칸==='2일차오전'?'day':['저녁'].includes(s.시간칸)?'eve':['밤','숙박'].includes(s.시간칸)?'night':'day';

// ---------- 지난 코스 목록 ----------
async function loadList(select){
  const box=$('saved');
  try{
    const runs=await get('/api/course/recent');const items=[];  // 실행마다 따로 묻지 않고 한 번에 받아 첫 화면 목록이 빨리 뜨게
    runs.forEach(run=>{for(const t of run.시험목록||[])if(t.시험id)items.push({...t,id:t.시험id,조건:run.조건,시각:t.기록시각||''});});
    items.sort((a,b)=>b.시각.localeCompare(a.시각));
    savedItems=items.filter(x=>!x.보관);renderRecent();  // 첫 화면 '최근 코스'에는 보관한 코스를 빼고 보여 준다
    renderSaved(items);
    if(select)show(select,(items.find(x=>x.id===select)||{}).조건||{});
    return items;
  }catch(e){box.innerHTML=`<p class="empty">${esc(e.message)}</p>`;return [];}
}
// 12/02 지난 코스: 위쪽 탭(진행 중 | 보관함) + 카드 왼쪽 동그라미로 고르기 + 고르면 아래에 할 일 띠.
// 하나든 여러 개든 고르는 방법은 같다. 카드 본문을 누르면 코스가 열리고, 하나라도 골라 둔 동안에는 카드를 눌러도 고르기가 된다.
// 완전 삭제는 보관함 안에서만, 확인 창을 거친다(서버도 보관함에 있는 코스만 지운다). 보관은 알림의 '되돌리기'로 바로 취소할 수 있다.
let savedTab='지금',savedPicked=new Set(),allSaved=[];
const 조건글=it=>{const c=it.조건||{};return [c.계절,c.체류기간,(c.언어권||[]).join('·'),(c.지역||[]).join('·')].filter(Boolean).join(' · ');};
const 코스이름=it=>it.코스이름||조건글(it)||'조건 미기록';
function savedRow(it){
  const picked=savedPicked.has(it.id);
  const 상태=[it.확정?`${it.확정} 확정`:'확정 전',it.홍보물?'홍보물 있음':'',it.제출파일?'제출 파일 있음':''].filter(Boolean);
  return `<div class="saved-row${picked?' picked':''}" data-row="${esc(it.id)}">`
    +`<button type="button" class="pick" role="checkbox" aria-checked="${picked}" aria-label="${esc(코스이름(it))} 고르기" data-pick="${esc(it.id)}"><span aria-hidden="true"></span></button>`
    +`<button type="button" class="saved-open${it.id===viewingId?' on':''}" data-id="${esc(it.id)}">`
    // 12/02 촘촘하게: 날짜는 조건 줄 끝에 짧게(12/02 10:41) 붙여 카드 한 줄을 아낀다
    +`<b>${esc(코스이름(it))}</b><span class="saved-cond">${it.코스이름?`${esc(조건글(it))} · `:''}<time>${esc(it.시각.slice(5,16).replace('-','/').replace('T',' '))}</time></span>${it.장소?.length?`<span class="saved-places">${esc(it.장소.join(' → '))}</span>`:''}<span class="saved-state">${상태.map(t=>`<em class="${t==='확정 전'?'todo':''}">${esc(t)}</em>`).join('')}</span></button>`
    +`</div>`;
}
function renderSaved(items){
  if(items)allSaved=items;
  const box=$('saved');const 지금=allSaved.filter(x=>!x.보관),보관=allSaved.filter(x=>x.보관);
  const 목록=savedTab==='보관'?보관:지금;
  savedPicked=new Set([...savedPicked].filter(id=>목록.some(x=>x.id===id)));
  const 탭=(k,이름,n)=>`<button type="button" role="tab" id="savedTab-${k}" aria-selected="${savedTab===k}" aria-controls="savedList" data-tab="${k}">${이름}<span class="count">${n}</span></button>`;
  const 빈칸=savedTab==='보관'?'<p class="empty">다 본 코스를 보관해 두면 여기에 모여요.</p>':'<p class="empty">진행 중인 코스가 없어요.</p>';
  const n=savedPicked.size,전부=n===목록.length;
  const 띠=n?`<div class="pick-bar" role="region" aria-label="고른 코스"><div class="pick-count"><span><b>${n}개</b> 골랐어요</span><button type="button" class="pick-all" data-pick-all aria-pressed="${전부}"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="8.5"/>${전부?'':'<path d="M8.2 12.3l2.6 2.6 5-5.4"/>'}</svg>${전부?'전체 해제':'전체 선택'}</button><button type="button" class="pick-clear" data-pick-cancel aria-label="고른 것 모두 풀기"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 7l10 10M17 7 7 17"/></svg></button></div><div class="pick-actions">`
    +(savedTab==='보관'?`<button type="button" class="btn" data-pick-act="restore">꺼내기</button><button type="button" class="btn danger" data-pick-act="delete">완전히 삭제</button>`
      :`<button type="button" class="btn primary" data-pick-act="archive">보관함으로</button>`)+`</div></div>`:'';
  box.innerHTML=`<div class="saved-top"><div class="saved-tabs" role="tablist" aria-label="지난 코스 나누기">${탭('지금','진행 중',지금.length)}${탭('보관','보관함',보관.length)}</div></div>`
    +`<div class="saved-list${n?' picking':''}" id="savedList" role="tabpanel" aria-labelledby="savedTab-${savedTab}">${목록.length?목록.map(savedRow).join(''):빈칸}</div>`+띠;
  const 탭바꾸기=k=>{savedTab=k;savedPicked.clear();renderSaved();box.querySelector(`#savedTab-${k}`)?.focus();};
  box.querySelectorAll('[role=tab]').forEach(b=>b.onclick=()=>{if(savedTab!==b.dataset.tab)탭바꾸기(b.dataset.tab);});
  box.querySelector('[role=tablist]').onkeydown=e=>{if(!['ArrowLeft','ArrowRight'].includes(e.key))return;e.preventDefault();탭바꾸기(savedTab==='지금'?'보관':'지금');};
  const 고르기=(id,초점)=>{savedPicked.has(id)?savedPicked.delete(id):savedPicked.add(id);renderSaved();box.querySelector(`${초점}[data-${초점==='.pick'?'pick':'id'}="${CSS.escape(id)}"]`)?.focus();};
  box.querySelectorAll('.pick').forEach(b=>b.onclick=()=>고르기(b.dataset.pick,'.pick'));
  box.querySelectorAll('.saved-open').forEach(b=>b.onclick=()=>{
    const id=b.dataset.id;
    if(savedPicked.size)return 고르기(id,'.saved-open');  // 고르는 중에는 카드를 눌러도 고르기
    const it=allSaved.find(x=>x.id===id);hideHistory();show(it.id,it.조건||{});});
  const c=box.querySelector('[data-pick-cancel]');if(c)c.onclick=()=>{savedPicked.clear();renderSaved();};
  const a=box.querySelector('[data-pick-all]');if(a)a.onclick=()=>{savedPicked=전부?new Set():new Set(목록.map(x=>x.id));renderSaved();box.querySelector('[data-pick-all]')?.focus();};
  box.querySelectorAll('[data-pick-act]').forEach(b=>b.onclick=()=>courseAction(b.dataset.pickAct,[...savedPicked]));
}
// 보관·꺼내기·완전 삭제를 한 곳에서. 여러 개를 골랐어도 같은 길을 쓴다.
async function courseAction(act,ids){
  if(!ids.length)return;
  const 이름들=ids.map(id=>allSaved.find(x=>x.id===id)).filter(Boolean);
  if(act==='delete'&&!(await confirmDelete(이름들)))return;
  const 실패=[];
  for(const id of ids){
    try{act==='delete'?await post('/api/course/delete',{시험id:id}):await post('/api/course/archive',{시험id:id,보관:act==='archive'});}
    catch(e){실패.push(e.message);}
  }
  const 된수=ids.length-실패.length;
  savedPicked.clear();
  if(act==='delete'&&ids.includes(viewingId)&&된수)showLanding();
  await loadList();if(viewingId)mark(viewingId);
  if(실패.length){toast(`${된수?`${된수}개는 처리했지만 `:''}${실패.length}개는 못 했어요. ${실패[0]}`);return;}
  const 몇=ids.length>1?`코스 ${ids.length}개를`:'코스를';
  if(act==='archive')toast(`${몇} 보관함으로 옮겼어요.`,{sub:'첫 화면에서는 빠져요. 보관함 탭에서 다시 꺼낼 수 있어요.',undo:()=>courseAction('restore',ids)});
  else if(act==='restore')toast(`${몇} 진행 중 목록으로 꺼냈어요.`);
  else toast(`${몇} 완전히 지웠어요.`);
}
// 완전 삭제 확인 창: 홍보물·제출 파일이 있는 코스는 무엇이 같이 사라지는지 먼저 보여 준다. 기본 초점은 '취소'.
function confirmDelete(items){
  return new Promise(resolve=>{
    let d=$('deleteDialog');
    if(!d){d=document.createElement('dialog');d.id='deleteDialog';d.className='confirm-dialog';document.body.append(d);}
    const 홍보=items.filter(x=>x.홍보물||x.제출파일);
    d.innerHTML=`<h2>${items.length>1?`코스 ${items.length}개를`:'이 코스를'} 완전히 지울까요?</h2>`
      +`<ul class="confirm-list">${items.slice(0,5).map(x=>`<li><b>${esc(코스이름(x))}</b>${x.홍보물||x.제출파일?`<span>${[x.홍보물?'홍보물':'',x.제출파일?'제출 파일':''].filter(Boolean).join('·')} 있음</span>`:''}</li>`).join('')}${items.length>5?`<li class="more">외 ${items.length-5}개</li>`:''}</ul>`
      +(홍보.length?`<p class="confirm-warn">홍보물을 만든 코스가 ${홍보.length}개 있어요. 지우면 그 홍보물·제출 파일·관광객 화면 주소도 더 열리지 않아요.</p>`:'')
      +`<p class="confirm-note">지운 코스는 되돌릴 수 없어요.</p>`
      +`<div class="confirm-actions"><button type="button" class="btn" value="no">취소</button><button type="button" class="btn danger" value="yes">완전히 삭제</button></div>`;
    const 끝=v=>{d.close();resolve(v);};
    d.querySelector('[value=no]').onclick=()=>끝(false);
    d.querySelector('[value=yes]').onclick=()=>끝(true);
    d.oncancel=e=>{e.preventDefault();끝(false);};
    d.onclick=e=>{if(e.target===d)끝(false);};  // 창 바깥(어두운 곳)을 누르면 취소
    d.showModal();d.querySelector('[value=no]').focus();
  });
}
// 화면 아래 짧은 알림. 되돌리기가 있으면 7초 동안 보여 준다.
let toastTimer=null;
function toast(msg,{sub='',undo=null}={}){
  let t=$('toast');
  if(!t){t=document.createElement('div');t.id='toast';t.className='toast';t.setAttribute('role','status');t.setAttribute('aria-live','polite');document.body.append(t);}
  t.innerHTML=`<div><b>${esc(msg)}</b>${sub?`<span>${esc(sub)}</span>`:''}</div>${undo?'<button type="button" class="toast-undo">되돌리기</button>':''}<button type="button" class="toast-close" aria-label="알림 닫기"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 7l10 10M17 7 7 17"/></svg></button>`;
  t.hidden=false;t.classList.remove('show');void t.offsetWidth;t.classList.add('show');
  const 닫기=()=>{t.classList.remove('show');clearTimeout(toastTimer);toastTimer=setTimeout(()=>{t.hidden=true;},200);};
  t.querySelector('.toast-close').onclick=닫기;
  if(undo)t.querySelector('.toast-undo').onclick=()=>{닫기();undo();};
  clearTimeout(toastTimer);toastTimer=setTimeout(닫기,undo?7000:4000);
}
function renderRecent(){
  const box=$('recentList');if(!box||!savedItems)return;
  if(!savedItems.length){box.innerHTML='<div class="recent-empty"><img src="/plan/characters/promo/raccoon-front.png" alt=""><p>아직 만든 코스가 없어요.<br>첫 코스를 기획해 보세요.</p></div>';return;}
  box.innerHTML=savedItems.slice(0,3).map(it=>{const c=it.조건||{};return `<button type="button" class="recent-item stay-${c.체류기간==='당일'?'day':'night'}" data-id="${esc(it.id)}"><span class="recent-band" aria-hidden="true"></span><b>${esc([c.계절,c.체류기간].filter(Boolean).join(' · ')||'조건 미기록')}</b><span>${esc([(c.언어권||[]).join('·'),(c.지역||[]).join('·')].filter(Boolean).join(' · '))}</span><small>${esc(it.시각.replace('T',' ').slice(0,16))}</small></button>`;}).join('');
  box.querySelectorAll('[data-id]').forEach(b=>b.onclick=()=>{const it=savedItems.find(x=>x.id===b.dataset.id);show(it.id,it.조건||{});});
  fitBackdrop();
}
function fitBackdrop(){
  const b=document.querySelector('.entry-backdrop'),e=document.querySelector('.entry-screen');
  if(!b||!e){removeEventListener('resize',fitBackdrop);return;}
  b.style.height=Math.round(e.getBoundingClientRect().bottom+scrollY+150)+'px';  // 첫 화면 내용 아래 150px에 대구 지평선
}
function setView(v){
  globalThis.홍보화면?.멈추기?.();  // 홍보물을 만드는 중에 다른 코스·화면으로 옮기면 그 화면이 덮어쓰지 않게 멈춘다
  currentView=v;홍보보는중=false;document.body?.setAttribute?.('data-view',v);syncRun();}
// 12/02: 화면을 바꿀 때 주소 끝(#)에 표시를 남긴다. 그래야 브라우저 뒤로가기가 첫 화면이 아니라 바로 전 화면으로 가고, 새로고침해도 보던 화면이 남는다.
// 첫 화면: (표시 없음) · 새 코스 조건: #new · 만드는 중: #run · 코스: #course/<시험id> · 코스 지도: #course/<시험id>/map
let 경로복원=false;  // 뒤로가기로 화면을 되살리는 동안에는 기록을 또 쌓지 않는다
// 12/03 홍보물 화면: #course/<시험id>/promo/<홍보id>. 홍보 화면을 보는 동안 표시해 두어야
// 뒤로가기로 같은 코스 주소에 왔을 때 코스 화면을 다시 그린다.
let 홍보보는중=false;
globalThis.하루주소={홍보(시험id,홍보id){홍보보는중=true;주소기록('#course/'+encodeURIComponent(시험id)+'/promo/'+encodeURIComponent(홍보id));}};
const 지금주소=()=>globalThis.location?.hash||'';
const 기본주소=()=>(globalThis.location?.pathname||'')+(globalThis.location?.search||'');
function 주소기록(hash){
  if(경로복원||지금주소()===hash)return;
  globalThis.history?.pushState?.({하루:true},'',hash||기본주소());
}
async function 주소따라가기(){
  경로복원=true;
  try{
    const [화면,raw,지도,raw2]=지금주소().slice(1).split('/');
    const id=raw?decodeURIComponent(raw):'';
    if(!(화면==='course'&&지도==='map'&&viewingId===id))closeMap();
    if(화면==='new')newForm();
    else if(화면==='run'&&last)openRun();
    else if(화면==='course'&&id&&지도==='promo'&&raw2&&globalThis.홍보화면){
      // 12/03 홍보물 화면 되살리기(새로고침·다른 페이지에서 뒤로 왔을 때)
      if(!allSaved.length&&!savedItems)await loadList();
      const it=[...allSaved,...(savedItems||[])].find(x=>x.id===id),cond=it?.조건||{};
      mark(id);setView('course');viewingId=id;
      await globalThis.홍보화면.결과화면(decodeURIComponent(raw2),{id,cond,돌아가기:()=>show(id,cond)});
    }
    else if(화면==='course'&&id){
      if(!(viewingId===id&&(currentView==='course'||currentView==='map')&&!홍보보는중)){
        if(!allSaved.length&&!savedItems)await loadList();
        const it=[...allSaved,...(savedItems||[])].find(x=>x.id===id);
        await show(id,it?.조건||{});
      }
      if(지도==='map'&&currentView!=='map')($('openMap')||document.querySelector('[data-open-big]'))?.click();
    }else{showLanding();if(지금주소())globalThis.history?.replaceState?.(null,'',기본주소());}
  }finally{경로복원=false;}
}
globalThis.addEventListener?.('popstate',주소따라가기);
function mark(id){$('saved').querySelectorAll('.saved-open').forEach(x=>x.classList.toggle('on',x.dataset.id===id));}
function hideHistory(){const panel=$('historyPanel');if(panel)panel.hidden=true;$('historyBtn')?.setAttribute('aria-expanded','false');}
function showHistory(){const panel=$('historyPanel');if(!panel)return;panel.hidden=false;$('historyBtn').setAttribute('aria-expanded','true');$('historyClose').focus();}
function showLanding(){주소기록('');hideHistory();mark(null);viewingId=null;setView('landing');$('main').innerHTML=기획표시.입장화면();$('entryNew').onclick=()=>newForm();$('entrySaved').onclick=showHistory;$('toDay').onclick=()=>$('dayTitle').scrollIntoView({behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth',block:'start'});renderRecent();fitBackdrop();addEventListener('resize',fitBackdrop);}

// ---------- ① 조건 고르기 (주문서) ----------
const 선택지={계절:['봄','여름','가을','겨울'],언어권:['영어권','일본어','중국어 간체','중국어 번체'],지역:['중구','동구'],체류기간:['당일','1박2일']};
const 여러개={언어권:1,지역:1};
function newForm(){주소기록('#new');viewingId=null;globalThis.scrollTo?.(0,0);  // 12/02: 첫 화면에서 내려와 있던 위치를 이어받으면 작업 순서 띠가 가려져서 맨 위에서 시작
  
  hideHistory();
  mark(null);setView('form');
  // 12/02 여러 개 고르는 줄: 고른 버튼에만 ✓(CSS), 줄 이름 아래 '여러 개 선택' → 고르면 'N개 골랐어요'
  const q=(name,label,help)=>{const 여럿=!!여러개[name];
    return `<div class="q${여럿?' q-multi':''}"><span>${label}${여럿?`<small class="q-hint">여러 개 선택</small>`:''}</span><div class="pills${여럿?' multi':''}" data-name="${name}">${선택지[name].map(v=>`<button type="button" class="pill" aria-pressed="false" data-v="${esc(v)}">${esc(v)}</button>`).join('')}</div></div>`;};
  $('main').innerHTML=`${guide(1)}<section class="card">
    <h2>어떤 코스를 만들까요?</h2>
    <p class="lead">꼭 지킬 조건을 고르면 AI가 자료 확인부터 코스 초안까지 이어서 만들어요. 시작·종료 장소나 식사 방식은 정하지 않아도 돼요.</p>
    <form class="order order-layout" id="order"><div class="order-fields">
      <section class="og" aria-labelledby="og-cond"><div class="og-head"><h3 id="og-cond">여행 조건</h3><span class="og-tag must">꼭 골라요</span></div>
        <p class="og-help">고른 지역과 조건 안에서만 코스를 제안해요.</p>
        <div class="og-rows">${q('계절','계절')}${q('언어권','대상 언어권','여러 개 고를 수 있어요')}${q('지역','지역','여러 개 고를 수 있어요')}${q('체류기간','체류 기간')}</div>
      </section>
      <section class="og" aria-labelledby="og-wish"><div class="og-head"><h3 id="og-wish">바라는 점</h3><span class="og-tag">선택</span></div>
        <p class="og-help">지키기 어려우면 AI가 이유를 남기고 조정해요.</p>
        <div class="og-rows">
        <label class="q"><span>목표</span><input name="목표" maxlength="300" placeholder="예: 필수 대상은 일본인 커플, 중구에서 저녁과 숙박으로 연결"></label>
        <label class="q"><span>희망 사항</span><textarea name="희망" rows="3" placeholder="한 줄에 하나씩 적어 주세요&#10;예: 저녁 이후 야경을 넣고 싶어요&#10;이동을 줄이고 여유롭게 식사하고 싶어요"></textarea></label>
        </div>
      </section>
      <section class="og upload-data" aria-labelledby="og-data"><div class="og-head"><h3 id="og-data">가지고 있는 자료</h3><span class="og-tag">선택</span></div>
        <p class="og-help">기관 조사표(CSV·엑셀)를 올리면 수요 근거에 더해요.</p>
        <label class="drop" id="dropZone"><input type="file" id="dataFile" class="sr-only" accept=".csv,.xlsx">
          <svg class="drop-ic" viewBox="0 0 24 24" aria-hidden="true"><path d="M7 3.5h7l4.5 4.5v12a.5.5 0 0 1-.5.5H7a.5.5 0 0 1-.5-.5V4a.5.5 0 0 1 .5-.5Z"/><path d="M14 3.5V8h4.5M12 17v-5.5M9.5 14l2.5-2.5 2.5 2.5"/></svg>
          <span class="drop-text"><b id="dropName">파일을 끌어다 놓거나 눌러서 고르세요</b><span>CSV·엑셀 · 1MB 이하 · 시트당 100행까지</span></span>
          <span class="drop-btn" aria-hidden="true">파일 고르기</span>
        </label>
        <p class="upload-state" id="uploadState" aria-live="polite">올리지 않으면 기존 자료만 써요.</p>
        <div id="uploadPreview" aria-live="polite"></div>
        <button type="button" class="btn" id="uploadRemove" hidden>자료 빼기</button>
        <details class="drop-help"><summary>필요한 열 · 예시 파일</summary><p>출처·기간·지역·대상·항목·값·단위·표본수 열이 있어야 해요.</p><p class="drop-samples">시연용 가상 자료 <a href="/plan/examples/demo.csv" download>CSV 받기</a><a href="/plan/examples/demo.xlsx" download>엑셀 받기</a></p></details>
      </section>
      </div><aside class="order-summary" aria-label="만들어질 코스 미리보기"><div class="peek" aria-hidden="true"><img src="/plan/characters/promo/raccoon-front.png" alt=""></div><h3>만들어질 코스</h3><div class="sum-chips" id="sumChips"></div><ol class="sum-day" id="sumDay" aria-label="하루 순서"></ol><p class="sum-day-note" id="sumDayNote"></p>
      <p class="go-later">홍보물·문서는 코스 확인 뒤 만들어요.</p>
      ${last&&last.상태==='진행중'?'<p class="note">지금 만들고 있는 코스가 있어요. 한 번에 하나씩 만들어요. 끝난 뒤 시작해 주세요.</p>':''}
      <div class="go"><span class="note" id="need"></span><span class="err" id="newErr"></span><button class="btn primary big" id="newGo" type="submit" disabled>코스 만들기 시작</button></div></aside>
    </form></section>`;
  const f=$('order');
  let appliedUpload=null,uploadPending=false,uploadVersion=0,uploadError='';
  const 값=()=>{const v={};for(const n in 선택지){const on=[...f.querySelectorAll(`[data-name="${n}"] [aria-pressed=true]`)].map(b=>b.dataset.v);v[n]=여러개[n]?on:on[0]||'';}return v;};
  // 12/02 아직 안 고른 조건은 따로 상자로 띄우지 않고 시작 버튼 글자가 말해 준다(조건이 네 줄뿐이라 버튼 하나로 충분)
  const 조건이름={계절:'계절',언어권:'언어권',지역:'지역',체류기간:'체류 기간'};
  const check=()=>{const v=값();const miss=Object.keys(선택지).filter(n=>!v[n]||!v[n].length);const need=$('need');
    need.className='note';need.textContent=uploadPending?(uploadError||'파일 미리보기 아래의 「내용 확인 · 이 자료 적용」을 눌러 주세요.'):'';
    // 버튼은 늘 '코스 만들기 시작'(하는 일을 이름으로). 덜 골랐으면 같은 줄 오른쪽에 고른 개수만 조용히(예: 2/4)
    const 전체=Object.keys(선택지).length;$('newGo').innerHTML=miss.length?`<span>코스 만들기 시작</span><small class="go-count" aria-label="조건 ${전체-miss.length}개 고름, ${전체}개 중">${전체-miss.length}/${전체}</small>`:'<span>코스 만들기 시작</span>';
    f.querySelectorAll('.pills.multi').forEach(ps=>{const h=ps.closest('.q')?.querySelector('.q-hint');const n=ps.querySelectorAll('[aria-pressed=true]').length;if(h)h.textContent=n?`${n}개 골랐어요`:'여러 개 선택';ps.closest('.q')?.classList.toggle('picked',n>0);});
    $('newGo').disabled=miss.length>0||uploadPending;미리보기(v);};
  const 미리보기=v=>{
    // 12/02 글이 많아 보인다는 의견 → 글 대신 그림(점심·저녁은 같은 식사 그림, 저녁에만 작은 닭다리 표시 — 점심 후보엔 치킨 없음): 조건은 아이콘+값 2칸×2줄, 하루 순서는 아이콘 띠 + 한 줄 설명(사용자 선택 '글 대신 그림')
    const 그림=d=>`<svg viewBox="0 0 24 24" aria-hidden="true">${d}</svg>`;
    const 아이콘={
      봄:'<circle cx="12" cy="12" r="2.4"/><path d="M12 9.6C12 6 14.5 4.5 14.5 4.5S17 6 12 9.6M14.4 12c3.6 0 5.1 2.5 5.1 2.5S18 17 14.4 12M12 14.4c0 3.6-2.5 5.1-2.5 5.1S7 18 12 14.4M9.6 12C6 12 4.5 9.5 4.5 9.5S6 7 9.6 12"/>',
      여름:'<circle cx="12" cy="12" r="4"/><path d="M12 3v2M12 19v2M3 12h2M19 12h2M5.6 5.6l1.4 1.4M17 17l1.4 1.4M5.6 18.4 7 17M17 7l1.4-1.4"/>',
      가을:'<path d="M5 19c0-8 5-13 14-14-1 9-6 14-14 14z"/><path d="M5 19 13 11"/>',
      겨울:'<path d="M12 3v18M4.2 7.5l15.6 9M4.2 16.5l15.6-9"/><path d="M10 4.5 12 6l2-1.5M10 19.5 12 18l2 1.5"/>',
      당일:'<circle cx="12" cy="12" r="8"/><path d="M12 8v4l2.5 2"/>',
      '1박2일':'<path d="M19 14.5A7.5 7.5 0 1 1 9.5 5a6 6 0 0 0 9.5 9.5z"/>',
      언어:'<path d="M4 6.5A2.5 2.5 0 0 1 6.5 4h11A2.5 2.5 0 0 1 20 6.5v7a2.5 2.5 0 0 1-2.5 2.5H10l-4 4v-4h0A2 2 0 0 1 4 14z"/>',
      지역:'<path d="M12 21s-6.5-6-6.5-11a6.5 6.5 0 0 1 13 0c0 5-6.5 11-6.5 11z"/><circle cx="12" cy="10" r="2.3"/>',
      기간:'<circle cx="12" cy="12" r="8"/><path d="M12 8v4l2.5 2"/>',
      계절:'<circle cx="12" cy="12" r="4"/><path d="M12 3v2M12 19v2M3 12h2M19 12h2"/>',
      관광:'<path d="M4 8.5A1.5 1.5 0 0 1 5.5 7H8l1.5-2h5L16 7h2.5A1.5 1.5 0 0 1 20 8.5v9a1.5 1.5 0 0 1-1.5 1.5h-13A1.5 1.5 0 0 1 4 17.5z"/><circle cx="12" cy="12.5" r="3.2"/>',
      식사:'<path d="M7 3v7a2 2 0 0 0 2 2v9M11 3v7a2 2 0 0 1-2 2M9 3v6"/><path d="M17 21V3c-2 1.5-3 4-3 7v3h3"/>',
      밤:'<path d="M19 14.5A7.5 7.5 0 1 1 9.5 5a6 6 0 0 0 9.5 9.5z"/>',
      집:'<path d="M4 11 12 4l8 7"/><path d="M6 10v9h12v-9M10 19v-5h4v5"/>'};
    const 조건칸=[['계절',v.계절,아이콘[v.계절]||아이콘.계절],['체류 기간',v.체류기간,아이콘[v.체류기간]||아이콘.기간],['언어권',v.언어권||[],아이콘.언어],['지역',v.지역||[],아이콘.지역]];
    // 여러 개 고르면 '영어권 외 3'처럼 첫 번째 + 개수(칸 모양 유지, 전체는 왼쪽 버튼에 보임)
    const 칸값=값=>Array.isArray(값)?(값.length>1?`${esc(값[0])} <small>외 ${값.length-1}</small>`:esc(값[0]||'')):esc(값||'');
    const 읽기=값=>Array.isArray(값)?값.join(', '):(값||'');
    $('sumChips').innerHTML=`<ul class="sum-conds">${조건칸.map(([k,값,ic])=>`<li class="${칸값(값)?'':'empty'}" aria-label="${k}: ${칸값(값)?esc(읽기(값)):'아직 안 고름'}">${그림(ic)}<span>${칸값(값)||k}</span></li>`).join('')}</ul>`;
    const 닭그림=기획표시.닭;
    const 낮=[['day','오전','관광'],['lunch','점심','식사'],['day','오후','관광']];
    const 단계=v.체류기간==='1박2일'?[...낮,['eve','저녁','식사'],['night','밤','밤'],['day2','다음 날','관광']]:[...낮,['eve','저녁','식사'],['home','귀가','집']];
    const 설명=v.체류기간==='1박2일'?'저녁은 닭요리 포함 후보 중에서 고르고, 밤에는 야경 뒤 숙박해요.':v.체류기간==='당일'?'저녁은 닭요리 포함 후보 중에서 고르고 귀가해요.':'체류 기간을 고르면 하루 흐름이 정해져요.';
    $('sumDay').className='sum-day'+(v.체류기간?'':' is-empty');
    $('sumDay').innerHTML=단계.map(([k,t,ic])=>`<li class="s-${k}"><i>${그림(아이콘[ic])}${k==='eve'?`<b class="chick-badge" title="저녁 후보에 닭요리 포함">${닭그림}</b>`:''}</i><span>${t}</span></li>`).join('');
    $('sumDayNote').textContent=설명;
  };
  f.querySelectorAll('.pills').forEach(g=>g.addEventListener('click',e=>{const b=e.target.closest('.pill');if(!b)return;
    if(!여러개[g.dataset.name])g.querySelectorAll('.pill').forEach(x=>x!==b&&x.setAttribute('aria-pressed','false'));
    b.setAttribute('aria-pressed',b.getAttribute('aria-pressed')==='true'?'false':'true');check();}));
  $('uploadRemove').onclick=()=>{uploadVersion++;appliedUpload=null;uploadPending=false;uploadError='';$('dataFile').value='';$('uploadPreview').innerHTML='';$('uploadState').textContent='자료를 뺐어요. 기존 자료만 써요.';$('uploadRemove').hidden=true;파일표시(null);check();};
  // 12/02 자료 칸: 고른 파일 이름을 칸 안에 보여 주고, 파일을 끌어다 놓아도 고른 것과 같게 처리한다
  const 파일표시=file=>{const n=$('dropName'),z=$('dropZone');if(n)n.textContent=file?file.name:'파일을 끌어다 놓거나 눌러서 고르세요';z?.classList?.toggle('has-file',!!file);const b=z?.querySelector?.('.drop-btn');if(b)b.textContent=file?'다른 파일':'파일 고르기';};
  const dz=$('dropZone');
  if(dz?.addEventListener){
    ['dragenter','dragover'].forEach(k=>dz.addEventListener(k,e=>{e.preventDefault();dz.classList.add('over');}));
    ['dragleave','drop'].forEach(k=>dz.addEventListener(k,()=>dz.classList.remove('over')));
    dz.addEventListener('drop',e=>{e.preventDefault();const fs=e.dataTransfer?.files;if(!fs?.length)return;$('dataFile').files=fs;$('dataFile').onchange();});
  }
  $('dataFile').onchange=async()=>{
    const version=++uploadVersion,file=$('dataFile').files[0];appliedUpload=null;uploadError='';파일표시(file);
    if(!file){$('uploadRemove').onclick();return;}
    uploadPending=true;$('uploadRemove').hidden=false;$('uploadPreview').innerHTML='';$('uploadState').textContent='파일을 읽고 숫자·열을 검사하고 있어요.';check();
    try{
      if(file.size>1024*1024)throw new Error('1MB 이하 파일을 골라 주세요.');
      const bytes=new Uint8Array(await file.arrayBuffer());let binary='';for(let i=0;i<bytes.length;i+=8192)binary+=String.fromCharCode(...bytes.subarray(i,i+8192));
      const data=await post('/api/plan/upload',{파일명:file.name,내용:btoa(binary)});
      if(version!==uploadVersion||$('order')!==f)return;
      const sheets=data.시트.filter(s=>s.행수>0);
      $('uploadPreview').innerHTML=`<label>사용할 시트 <select id="uploadSheet">${sheets.map((s,i)=>`<option value="${i}">${esc(s.이름)} (${s.행수}행)</option>`).join('')}</select></label><div id="uploadRows"></div><button type="button" class="btn primary" id="uploadApply">내용 확인 · 이 자료 적용</button>`;
      const preview=()=>{appliedUpload=null;uploadPending=true;const s=sheets[Number($('uploadSheet').value)];
        $('uploadRows').innerHTML=`<p>${esc(data.안내)}</p><div class="upload-table"><table><thead><tr><th>항목</th><th>값</th><th>대상</th><th>기간·지역</th><th>출처</th></tr></thead><tbody>${s.행.slice(0,5).map(r=>`<tr><td>${esc(r.항목)} ${esc(r.세부항목||'')}</td><td>${esc(r.값)}${esc(r.단위)}</td><td>${esc(r.대상)}</td><td>${esc(r.기간)} · ${esc(r.지역)}</td><td>${esc(r.출처)}</td></tr>`).join('')}</tbody></table></div><p class="note">${s.행수}행 중 처음 5행을 보여 줍니다. 다른 지역·계절 행은 코스에 적용할 때 제외해요.</p>${s.경고.map(w=>`<p class="err">${esc(w)}</p>`).join('')}${data.시트.filter(x=>!x.행수).map(x=>`<p class="note">${esc(x.이름)}: 읽을 수 있는 표가 없어 사용하지 않아요.</p>`).join('')}`;
        $('uploadState').textContent='원하는 시트인지 확인한 뒤 적용해 주세요.';$('uploadApply').disabled=false;check();};
      $('uploadSheet').onchange=preview;preview();
      $('uploadApply').onclick=()=>{const s=sheets[Number($('uploadSheet').value)];appliedUpload={업로드id:data.업로드id,시트:s.이름,확인:true};uploadPending=false;$('uploadState').textContent=`${data.파일명} · ${s.이름} ${s.행수}행을 함께 검토해요.`;$('uploadApply').disabled=true;check();};
    }catch(e){if(version===uploadVersion&&$('order')===f){uploadError='업로드 실패: '+(e.status===404?'실행 중인 서버가 업로드 기능을 지원하지 않습니다. 서버를 재시작하고 화면을 새로고침해 주세요.':e.message);$('uploadState').textContent=uploadError;check();}}
  };
  check();
  f.onsubmit=async e=>{e.preventDefault();$('newGo').disabled=true;$('newErr').textContent='';
    try{if(uploadPending)throw new Error('자료 내용을 확인하고 적용하거나 빼 주세요.');const p=await post('/api/plan/start',{...값(),목표:f.목표.value.trim(),희망:f.희망.value.split('\n').map(x=>x.trim()).filter(Boolean),자동진행동의:true,...(appliedUpload?{기관업로드:appliedUpload}:{})});  // 시작 버튼 옆 안내 문구를 보고 누르는 것이 동의
      last=p;openRun();watch(p.기획id);}
    catch(err){$('newErr').textContent=err.message;check();}};
}

// ---------- ② 진행 상황: 지금 일하는 에이전트 ----------
const 아이콘=[ // 돋보기 · 막대그래프 · 지도핀 · 체크 (직접 그린 단순 도형)
  '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="10.5" cy="10.5" r="6"/><path d="m15 15 5 5"/></svg>',
  '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M5 20V11M12 20V5M19 20v-6"/></svg>',
  '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 21s-6-5.6-6-10.5a6 6 0 0 1 12 0C18 15.4 12 21 12 21z"/><circle cx="12" cy="10.5" r="2.2"/></svg>',
  '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="m5 12.5 4.5 4.5L19 7.5"/></svg>',
  '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="6" r="2.5"/><circle cx="5" cy="18" r="2.5"/><circle cx="19" cy="18" r="2.5"/><path d="M12 8.5v4M12 12.5 6.5 16M12 12.5l5.5 3.5"/></svg>'];
const 걸린=(a,b)=>{const s=Math.max(0,Math.round(((b?new Date(b):new Date())-new Date(a))/1000));return s<60?`${s}초`:`${Math.floor(s/60)}분 ${s%60}초`;};
// 큰 진행 상자는 'AI 작업' 화면(run)에서만 그린다. 다른 화면에서는 syncRun이 작은 줄·알림으로 바꿔 보여 준다.
let 걸음시작=null;
function renderProgress(p){
  const box=$('progress');const c=p.조건||{};const 진행=p.상태==='진행중';const 먼저=기획표시.먼저보기(p);
  const head=먼저?'첫 코스가 나왔어요 · AI가 다듬고 검사하는 중이에요':({진행중:'AI 에이전트들이 코스를 만들고 있어요',완료:'코스 초안이 나왔어요',멈춤:'진행이 멈췄어요',중단됨:'실행이 끊겼어요'}[p.상태]||p.상태);
  const cards=(p.단계||[]).map((s,i)=>{const cls={진행중:'now',완료:'done',실패:'fail'}[s.상태]||'';
    const st=s.상태==='진행중'?`일하는 중 · <span data-since="${esc(s.시작)}">${걸린(s.시작)}</span>`:s.상태==='완료'?`완료 · ${s.시작?걸린(s.시작,s.끝):''}`:s.상태==='실패'?'멈춤':'차례 기다리는 중';
    return `<div class="agent ${cls}"><span class="tag">${s.AI===false?'코드':'AI'}</span><div class="ic">${아이콘[i]||''}</div><b>${esc(s.에이전트||s.이름)}</b><p>${esc(s.하는일||s.이름)}</p><div class="st">${st}</div></div>`;}).join('');
  const w=p.일하는중;
  const msg=먼저?`<div class="working">첫 코스가 나왔어요. 지금 <b>${esc(w?.에이전트||'총괄 에이전트')}</b>가 일하고 있어요 — ${esc(w?.하는일||'다듬기·검사')}. 검사까지 끝나면 코스 화면으로 저절로 넘어가요.</div>`
    :진행&&w?`<div class="working">지금 <b>${esc(w.에이전트)}</b>가 일하고 있어요 — ${esc(w.하는일)}. 몇 분 걸릴 수 있어요. 창을 닫거나 새로고침해도 이어서 볼 수 있어요.</div>`
    :p.상태==='완료'?`<div class="working ok">${esc(p.안내||'')}</div>`:`<div class="working ${진행?'':'stop'}">${esc(p.안내||'')}</div>`;
  const 활동=(p.활동||[]).slice(-8).reverse();
  const 로그=활동.length?`<details><summary>만드는 과정 자세히 보기</summary><ol class="log">${활동.map(a=>`<li class="${a.상태==='진행중'?'now':a.상태==='실패'?'fail':''}"><b>${esc(a.에이전트)}</b> ${plain(a.하는일)}${a.결정?`<br><span class="note">${short(a.결정)}</span>`:''}<span class="when">${a.상태==='진행중'?'일하는 중':a.시작?걸린(a.시작,a.끝):''}</span></li>`).join('')}</ol></details>`:'';
  const 정리=p.정리;const 남은=정리?정리.사람이정할것:((p.검사&&p.검사.남은문제)||[]);
  진행띠(guide(p.상태==='완료'?3:2));
  box.innerHTML=`${진행?'<div class="progress-walk" aria-hidden="true"><span class="pw-path"></span><img class="walker weasel" src="/plan/characters/transparent/weasel-side.png" alt=""><img class="walker raccoon" src="/plan/characters/transparent/raccoon-side.png" alt=""></div>':''}<div class="top"><div><h2>${esc(head)}</h2><span class="note">${esc([c.계절,(c.언어권||[]).join('·'),(c.지역||[]).join('·'),c.체류기간].filter(Boolean).join(' · '))}${p.목표?' · 목표: '+esc(p.목표):''}</span></div>
    <div>${p.상태==='완료'&&p.시험id&&!기록상자(p)?`<button class="btn primary" id="seeNew">${earlyShown===p.기획id&&viewingId===p.시험id?'최종 코스 보기':'만든 코스 보기'}</button> `:''}${진행?'':'<button class="btn" id="closeP">닫기</button>'}</div></div>
    ${msg}<div class="agents">${cards}</div>
    ${로그}
    ${남은.length?'<p class="note">담당자가 정할 항목은 만든 코스에서 간단히 확인할 수 있어요.</p>':''}
    ${p.희망&&p.희망.length?`<p class="note">바라는 점: ${p.희망.map(esc).join(' / ')}</p>`:''}`;
  // 12/03 3초마다 다시 그려 걸음이 처음부터 다시 시작돼 칸 앞쪽에서만 맴돌았음 → 처음 걷기 시작한 때부터 이어지게 지연 값을 맞춘다(16초 한 바퀴)
  if(진행){걸음시작??=Date.now();const 지난=(Date.now()-걸음시작)%16000;box.querySelectorAll('.progress-walk .walker').forEach(x=>x.style.animationDelay=`${-(지난+(x.classList.contains('weasel')?1100:0))}ms`);}else 걸음시작=null;
  코스보기버튼(p);
  if($('seeNew'))$('seeNew').onclick=()=>{earlySnap=null;loadList(p.시험id);};
  if($('closeP'))$('closeP').onclick=()=>showLanding();
}
// 12/02: 진행 화면의 작업 순서 띠도 큰 카드 안이 아니라 카드 위(다른 화면과 같은 자리)에 둔다. 상자 안에 상자가 겹쳐 보여서.
function 진행띠(html){
  const box=$('progress');if(!box)return;let h=$('progressSteps');
  if(!h&&document.createElement&&box.before){h=document.createElement('div');h.id='progressSteps';box.before(h);}
  if(h){h.innerHTML=html;h.hidden=box.hidden;}
}
function showProgress(p){
  last=p;syncRun();
  clearInterval(tick);if(p&&p.상태==='진행중')tick=setInterval(()=>document.querySelectorAll('[data-since]').forEach(x=>x.textContent=걸린(x.dataset.since)),1000);
}
const runKey=p=>p?p.기획id+'|'+(p.완료시각||''):'';
// 지금 화면에 맞게 AI 진행 표시 자리를 정한다: 작업 화면의 큰 상자 / 그 코스 안의 한 줄 / 머리 줄 알림
function syncRun(){
  const p=last;const 자리=기획표시.진행자리(p,currentView,viewingId,runClosed===runKey(p));
  const box=$('progress');
  if(box){box.hidden=자리!=='작업실';if(자리==='작업실')renderProgress(p);const 띠=$('progressSteps');if(띠)띠.hidden=box.hidden;}
  const 창열림=!$('panel-수정')?.hidden;
  const 줄자리=자리==='수정칸'&&!창열림?'코스위':자리;
  for(const [id,where] of [['courseRun','코스위'],['editRun','수정칸']]){
    const el=$(id);if(!el)continue;el.hidden=줄자리!==where;if(el.hidden){el.innerHTML='';continue;}
    el.innerHTML=기획표시.작업줄(p);
    el.querySelectorAll?.('[data-since]').forEach(x=>x.textContent=걸린(x.dataset.since));
    const open=el.querySelector('[data-run-open]');if(open)open.onclick=openRun;
    const close=el.querySelector('[data-run-close]');if(close)close.onclick=()=>{runClosed=runKey(p);syncRun();};
  }
  // 수정본을 만드는 동안에는 수정 칸의 입력 양식을 숨기고, 단계 칸에 '작업 중' 점을 단다
  const 수정중=자리==='수정칸'&&p.상태==='진행중';
  const editBody=$('editBody');if(editBody)editBody.hidden=수정중;
  $('main')?.querySelector?.('[data-open-edit]')?.classList?.toggle('working',수정중);
  const chip=$('runChip');if(!chip)return;
  let label='',kind='';
  if(자리==='알림'){label='AI 작업 중 · 보기';kind='on';}
  else if(p&&p.상태!=='진행중'&&runDone===p.기획id&&currentView!=='run'&&viewingId!==p.시험id){
    label=p.상태==='완료'?'AI 작업 끝남 · 코스 보기':'AI 작업 멈춤 · 확인하기';kind=p.상태==='완료'?'done':'stop';}
  chip.hidden=!label;
  if(label){chip.className='btn run-chip '+kind;chip.innerHTML=`<span class="run-dot ${kind}" aria-hidden="true"></span>${esc(label)}`;}
}
// AI 작업 화면: 에이전트들이 일하는 과정만 크게 보여 준다
function openRun(){
  if(!last)return showLanding();
  주소기록('#run');hideHistory();mark(null);viewingId=null;runDone=null;$('main').innerHTML=작성판그리기(last);setView('run');
  맞추기(last);
  window.scrollTo?.({top:0});
}
let watching=null;
function watch(id){
  clearInterval(poll);watching=id;
  poll=setInterval(async()=>{
    try{받기(await get('/api/plan/status?id='+encodeURIComponent(id)));}
    catch{clearInterval(poll);}
  },3000);
}
// 진행 상황 하나를 받았을 때(3초 조회 또는 알림 통로의 agent.status)
function 받기(p){
  if(!p||(watching&&p.기획id!==watching))return;
  if(last&&last.기획id===p.기획id&&last.상태!=='진행중'&&p.상태==='진행중')return;  // 늦게 도착한 옛 상태는 버린다
  const 끝남처음=p.상태!=='진행중'&&!(last&&last.기획id===p.기획id&&last.상태===p.상태&&last.완료시각===p.완료시각);
  // 12/03 사용자 결정: 첫 코스가 나와도 코스 화면으로 먼저 넘기지 않는다(검사 전 화면이 덜 된 옛 화면처럼 보여서).
  // 다 끝날 때까지(보통 1분) AI 작업 화면에 두고, 끝나면 자동으로 코스 화면을 연다 → 아래 끝나면코스로.
  const 보던진행=!!(last&&last.기획id===p.기획id&&last.상태==='진행중');
  showProgress(p);
  // 알림 통로가 없을 때는 저장된 값을 바로 채운다(애니메이션 없음). 있을 때는 상태 바로 뒤에 오는 ui.patch가
  // 재생줄에 들어갈 틈을 준 뒤 빠진 칸만 채운다(놓친 이벤트 보충).
  clearTimeout(맞추기대기);
  if(!알림살아있음)맞추기(p);else{작성판머리(p);맞추기대기=setTimeout(()=>맞추기(p),1200);}
  if(p.상태!=='진행중'&&끝남처음){clearInterval(poll);clearInterval(tick);
    const 보던=currentView==='course'&&viewing&&viewing.id===p.시험id;
    if(!보던&&currentView!=='run')runDone=p.기획id;  // 다른 화면에 있으면 머리 줄 알림으로 알려 준다
    // 화면 방식 C(12/01 사용자 결정): 먼저 보던 첫 코스는 저절로 바꾸지 않고 '최종 코스 보기' 버튼과 바뀐 점만 띄운다
    if(보던&&earlyShown===p.기획id&&(p.상태==='완료'||p.상태==='멈춤'))finalReady(p);
    else if(보던){if(p.상태==='완료')courseTab='비교';loadList();show(viewing.id,viewing.cond,viewing.안id);}  // 보던 코스는 최신 결과로
    else if(p.상태==='완료'&&보던진행&&currentView==='run')끝나면코스로(p);
    else if(p.상태==='완료'||p.상태==='멈춤')loadList();
    syncRun();}
}
// 12/03: 작업 화면에서 끝까지 지켜본 코스는 기록판 글자가 다 써진 뒤 코스 화면으로 저절로 옮긴다(최대 15초 기다림).
async function 끝나면코스로(p){
  const 까지=Date.now()+15000;
  while((재생줄.length||재생중)&&Date.now()<까지)await 잠깐(300);
  await 잠깐(900);   // 마지막 줄을 읽을 틈
  if(currentView!=='run'||!last||last.기획id!==p.기획id)return;   // 그사이 다른 화면으로 갔으면 끌고 가지 않는다
  earlySnap=null;courseTab='비교';loadList(p.시험id);
}

async function finalReady(p){
  loadList();  // 목록만 새로 받고 지금 보는 코스 화면은 그대로 둔다
  let 줄=[];
  if(p.상태==='완료'){
    const snap=earlySnap&&earlySnap.id===p.시험id?earlySnap:null;
    try{const rec=await get('/api/plan/record?id='+encodeURIComponent(p.시험id)+(snap?'&안='+encodeURIComponent(snap.안id):''));
      const B새로=!!snap&&!snap.B있음&&(rec.정리?.안||[]).some(a=>a.안id==='B');
      줄=기획표시.바뀐점(snap,{일정:rec.요약?.일정,안id:rec.안id,B새로});}
    catch{줄=['최종 코스를 불러오지 못했어요. 버튼을 눌러 다시 열어 주세요.'];}
  }else 줄=[기획표시.문장(p.안내||'AI 다듬기가 중간에 멈췄어요. 지금까지 저장된 결과를 볼 수 있어요.')];
  if(viewingId!==p.시험id)return;  // 그사이 다른 화면으로 옮겼으면 띄우지 않는다
  const html=`<div class="review-status state-확인 final-ready" role="status"><b>${p.상태==='완료'?'AI가 다듬기와 검사를 마쳤어요':'AI 다듬기가 멈췄어요'}</b><p>지금 화면은 처음 나온 코스예요. 버튼을 누르면 최종 코스로 바뀌어요.</p>${줄.map(t=>`<p class="note">${/^[AB]안:/.test(t)?'바뀐 점 · ':''}${esc(t)}</p>`).join('')}<button class="btn primary" id="seeFinal">${p.상태==='완료'?'최종 코스 보기':'최신 결과 보기'}</button></div>`;
  const old=document.querySelector('#main .checking-now');
  if(old)old.outerHTML=html;else $('main').insertAdjacentHTML('afterbegin',html);
  $('seeFinal').onclick=()=>{earlySnap=null;courseTab='비교';$('progress').hidden=true;show(p.시험id);};
}

// ---------- ②-1 실시간 작성판 ----------
// 원리(12/01): 서버 도구가 값을 파일에 저장한 뒤 '어느 칸이 이 값이 됐다'는 이벤트(ui.patch)를 /api/events로 보낸다.
// 화면은 그 값을 도착 순서대로 한 글자씩 채워 재생할 뿐이라, 보이는 것과 저장된 것이 어긋나지 않고 새로고침해도 같은 값이 나온다.
const 작성판={기획id:null,값:{}};
const 재생줄=[];let 재생중=false,알림=null,알림살아있음=false,쓰는중대상=null,맞추기대기=null;
const 잠깐=ms=>new Promise(r=>setTimeout(r,ms));
const 움직임줄이기=()=>matchMedia('(prefers-reduced-motion: reduce)').matches;
const 자료칸=[['자료.근거','근거 자료','조건에 맞는 자료를 고르는 중'],['자료.요약','수요 해석','근거를 읽고 요약을 쓰는 중'],['자료.후보','후보 장소','코스에 넣을 후보를 고르는 중']];
const 칸표시=c=>c?`${c.일차?c.일차+'일차 ':''}${칸이름[c.시간칸]||c.시간칸||''}`:'';
function 작성판그리기(p){
  if(!p)return '';
  if(작성판.기획id!==p.기획id){작성판.기획id=p.기획id;작성판.값={};}
  const 안=(id,이름,설명)=>`<div class="lb-plan" data-plan="${id}"><h4>${이름} <small>${설명}</small></h4><ol class="lb-slots"></ol><p class="lb-wait"><span class="lb-skel"></span><span class="lb-skel short"></span><span class="lb-skel"></span></p></div>`;
  return `<section class="card live-board" id="liveBoard" data-plan-id="${esc(p.기획id)}" aria-label="AI가 쓰는 코스 작성판">
    <div class="lb-head"><span class="lb-dot" aria-hidden="true"></span><h3 id="lbTitle"></h3><span class="note">이미 저장된 값만 이곳에 써져요. 새로고침해도 같은 값이 나와요.</span></div>
    <div class="lb-sources">${자료칸.map(([k,이름,대기])=>`<div class="lb-field ${k==='자료.요약'?'lb-summary':'lb-stat'}" data-target="${k}"><span class="lb-label">${이름}</span><span class="lb-val" data-wait="${esc(대기)}"></span><div class="lb-shape"></div><span class="lb-who"></span></div>`).join('')}</div>
    <p class="lb-legend"><b>AI</b>표시가 있는 칸은 AI 에이전트가 정했고, 나머지는 코드 도구가 자료에서 채웠어요.</p>
    <div class="lb-plans">${안('A','A안','기본 코스')}${안('B','B안','대안 코스')}</div>
    <div class="lb-feed-wrap"><b>작업 기록</b><ol class="lb-feed" id="lbFeed" aria-live="polite"></ol></div>
  </section>`;
}
function 작성판머리(p){
  const t=$('lbTitle');if(!t||!p)return;
  const 진행=p.상태==='진행중';$('liveBoard').classList.toggle('done',!진행);
  t.textContent=진행?'AI가 코스를 쓰고 있어요':p.상태==='완료'?'AI가 쓴 코스 기록':'AI 작업이 멈춘 자리까지의 기록';
  코스보기버튼(p);
}
// 12/03: '만든 코스 보기'는 위 진행 상자가 아니라 'AI가 쓴 코스 기록' 상자 머리에 둔다(기록을 본 자리에서 바로 코스로).
// 기록 상자가 없는 화면이면 예전처럼 위 진행 상자에 둔다.
function 기록상자(p){const b=$('liveBoard');return b&&p&&b.dataset.planId===p.기획id?b:null;}
function 코스보기버튼(p){
  const board=기록상자(p);if(!board)return;const head=board.querySelector('.lb-head');if(!head)return;
  let btn=head.querySelector('#seeNew');
  if(!(p.상태==='완료'&&p.시험id)){btn?.remove();return;}
  if(!btn){btn=document.createElement('button');btn.className='btn primary lb-see';btn.id='seeNew';btn.type='button';head.querySelector('h3').after(btn);}
  btn.textContent=earlyShown===p.기획id&&viewingId===p.시험id?'최종 코스 보기':'만든 코스 보기';
  btn.onclick=()=>{earlySnap=null;loadList(p.시험id);};
}
// 저장된 값(p.화면)을 애니메이션 없이 맞춘다. 재생을 기다리는 칸은 건드리지 않는다(곧 글자로 채워짐).
function 맞추기(p){
  const board=$('liveBoard');if(!board||!p||board.dataset.planId!==p.기획id)return;
  작성판머리(p);
  const 대기중=new Set([...재생줄.filter(e=>e.종류==='ui.patch').map(e=>e.값.대상),쓰는중대상]);
  // 저장된 값 + 작성판이 없을 때 받아 둔 값(이벤트는 저장 뒤에 오므로 더 새 값)
  const 값들={...(p.화면||{}),...(작성판.기획id===p.기획id?작성판.값:{})};
  for(const [대상,v] of Object.entries(값들)){
    if(대기중.has(대상))continue;
    const el=board.querySelector(`[data-target="${CSS.escape(대상)}"]`);
    if(el&&el.dataset.v===(v.값||'')&&el.dataset.order===String(v.칸?.순서??el.dataset.order))continue;
    칸쓰기({...v,대상,기획id:p.기획id},false);
  }
  const feed=$('lbFeed');
  if(feed&&!feed.children.length){
    const 줄=[...(p.단계||[]).filter(s=>s.시작).map(s=>({에이전트:s.에이전트,하는일:s.하는일,AI:s.AI!==false})),...(p.활동||[]).map(a=>({에이전트:a.에이전트,하는일:a.하는일,AI:a.에이전트!=='담당자'}))];
    for(const x of 줄.slice(-6))줄쓰기(x,false);
  }
}
function 칸자리(대상,칸){
  const board=$('liveBoard');if(!board)return null;
  let el=board.querySelector(`[data-target="${CSS.escape(대상)}"]`);
  if(el){if(칸)el.dataset.order=칸.순서;}
  const 안=대상.split('.')[0];
  if(!el&&['A','B'].includes(안)){
    const list=board.querySelector(`[data-plan="${안}"] .lb-slots`);if(!list)return null;
    el=document.createElement('li');el.dataset.target=대상;el.dataset.order=칸?.순서??99;
    el.className='lb-slot slot-'+(칸?칸색(칸):'day');
    el.innerHTML=`<span class="lb-when">${esc(칸표시(칸))}</span><span class="lb-val"></span><span class="lb-who"></span>`;
    list.append(el);board.querySelector(`[data-plan="${안}"]`).classList.add('has');
  }
  if(el&&el.parentElement?.classList.contains('lb-slots')){  // 칸 순서가 바뀌면 줄을 다시 세운다
    const list=el.parentElement;[...list.children].sort((a,b)=>Number(a.dataset.order)-Number(b.dataset.order)).forEach(x=>list.append(x));
    if(칸)el.querySelector('.lb-when').textContent=칸표시(칸);
    시간표묶기(list);
  }
  return el;
}
// 12/02 작성판을 하루 시간표처럼: 같은 때(예: 1일차 낮)가 이어지면 때 이름은 첫 줄에만, 날이 바뀌면 사이를 띄운다.
function 시간표묶기(list){
  let 앞때='',앞날='';
  for(const li of list.children){
    const 때=li.querySelector('.lb-when')?.textContent||'';const 날=(때.match(/^(\d+)일차/)||[])[1]||'';
    li.classList.toggle('same-when',!!때&&때===앞때);li.classList.toggle('new-day',!!앞날&&!!날&&날!==앞날);
    앞때=때;if(날)앞날=날;
  }
}
// 12/03 [R113] 같은 출처 번호는 화면에서 뺀다(저장된 기록에는 그대로 남음)
const 출처빼기=t=>String(t||'').replace(/\s*\[(?:R|S)\d+\]/g,'').replace(/\s+([.,)])/g,'$1');
// 12/03 후보 이름은 칸 너비에 들어가는 만큼만 한 줄로 쓰고, 나머지는 '외 N곳'(N은 전체 곳수 기준)으로. 칸 너비가 바뀌면 다시 맞춘다
const 후보줄감시=typeof ResizeObserver==='function'?new ResizeObserver(es=>es.forEach(e=>e.target._맞추기?.())):null;
function 후보줄맞추기(줄,이름들,전체){
  if(!줄)return;
  const 쓰기=k=>{const 남=Math.max(0,전체-k);줄.innerHTML=`<span>${esc(이름들.slice(0,k).join(' · '))}</span>${남?`<span class="lb-more">${k?' ':''}외 ${남}곳</span>`:''}`;};
  줄._맞추기=()=>{줄.style.whiteSpace='nowrap';for(let k=이름들.length;k>=1;k--){쓰기(k);if(줄.scrollWidth<=줄.clientWidth+1)return;}쓰기(1);};
  줄._맞추기();후보줄감시?.observe(줄);
}
// 12/03 자료 칸(근거·후보·요약)은 서버가 준 긴 글을 화면용으로 다듬어 보여 준다: 숫자는 크게, 요약은 앞 문장만, 전체 글(출처 번호 포함)은 '전체 보기' 안에 그대로
function 자료모양(el,값){
  const box=el.querySelector('.lb-shape');if(!box)return;
  const 대상=el.dataset.target;const 글=String(값||'');
  if(!글){box.innerHTML='';el.classList.remove('shaped');return;}
  const 숫자=(re)=>{const m=글.match(re);return m?m[1]:'';};
  if(대상==='자료.근거'){
    const 건=숫자(/근거\s*([\d,]+)\s*건/),경고=숫자(/경고\s*([\d,]+)\s*건/);
    const 종류=글.split(' · ').find(x=>!/근거\s*[\d,]+|경고\s*[\d,]+/.test(x))||'';
    const 종류들=종류.split('·').map(x=>x.trim()).filter(Boolean);
    if(!건){box.innerHTML='';el.classList.remove('shaped');return;}
    // 숫자 세 개 중 앞의 둘(근거 건수 · 살펴본 자료 종류)은 이 칸에서 함께 그린다
    box.innerHTML=`<div class="lb-stat-in"><span class="lb-label">근거 자료</span><p class="lb-num">${esc(건)}<small>건</small></p><p class="lb-sub">${경고?`<span class="lb-warn">경고 ${esc(경고)}건</span>`:'경고 없음'}</p></div>${종류들.length?`<div class="lb-stat-in"><span class="lb-label">살펴본 자료</span><p class="lb-num">${종류들.length}<small>종</small></p><p class="lb-sub">${esc(종류들.join(' · '))}</p></div>`:''}`;
  }else if(대상==='자료.후보'){
    const 곳=숫자(/^\s*([\d,]+)\s*곳/);
    const 이름들=글.replace(/^\s*[\d,]+\s*곳\s*·\s*/,'').replace(/\s*…\s*$/,'').split(/\s*,\s*/).map(x=>x.replace(/\s*\(.*?\)\s*/g,'').trim()).filter(Boolean);
    if(!곳){box.innerHTML='';el.classList.remove('shaped');return;}
    box.innerHTML=`<p class="lb-num">${esc(곳)}<small>곳</small></p><p class="lb-sub lb-fit"></p>`;
    후보줄맞추기(box.querySelector('.lb-fit'),이름들,Number(String(곳).replace(/,/g,'')));
  }else if(대상==='자료.요약'){
    // 요약은 '방문객: … / 좋았던 점: … / … / 해석: …' 줄로 온다. 한 줄은 '해석'(AI가 한 문장으로 씀), 전체 보기는 항목별 전체 글
    const 줄들=출처빼기(글).split(/\n+/).map(x=>x.trim()).filter(Boolean);
    const 항목=줄들.map(x=>{const m=x.match(/^([^:：]{1,8})[:：]\s*(.*)$/);return m?{이름:m[1].trim(),글:m[2]}:{이름:'',글:x};});
    const 해석=항목.find(x=>x.이름==='해석')||(()=>{const m=출처빼기(글).match(/해석[:：]\s*([^\n]+)/);return m?{이름:'해석',글:m[1]}:null;})();
    const 첫=항목[0]?.글||'';const 한줄=(기획표시.요약나누기(해석?.글||'').앎||(첫.match(/^.+?(?:다|요)\.(?=\s|$)/)||[첫])[0]).trim();
    // 12/03 전체 보기는 표(항목 · 알 수 있는 것 · 주의할 점). 긴 문장은 '고, / 며,' 마디마다 줄을 바꾼다
    const 칸글=t=>기획표시.마디나누기(t).map(x=>`<span class="lb-line">${esc(x)}</span>`).join('');
    const 전체=항목.length>1?`<table class="lb-full-table"><thead><tr><th scope="col">항목</th><th scope="col">알 수 있는 것</th><th scope="col">주의할 점</th></tr></thead><tbody>${항목.map(x=>{const n=기획표시.요약나누기(x.글);return `<tr><th scope="row">${esc(x.이름||'')}</th><td>${칸글(n.앎)}</td><td class="lb-caution">${n.주의?칸글(n.주의):'<span class="lb-none">-</span>'}</td></tr>`;}).join('')}</tbody></table>`:`<p>${esc(줄들.join(' '))}</p>`;
    box.innerHTML=`<p class="lb-lead">${esc(한줄)}</p><details class="lb-full"><summary><span class="lb-open">전체 보기</span><span class="lb-close">접기</span></summary>${전체}</details>`;
  }
  el.classList.add('shaped');
}
async function 칸쓰기(v,애니){
  if(!v||!v.대상)return;
  if(v.기획id&&v.기획id!==작성판.기획id){if($('liveBoard')&&작성판.기획id)return;작성판.기획id=v.기획id;작성판.값={};}
  작성판.값[v.대상]={값:v.값,단계:v.단계,AI:v.AI,칸:v.칸};
  const board=$('liveBoard');if(!board||board.dataset.planId!==v.기획id)return;   // 다른 화면을 보는 중이면 값만 기억한다
  const el=칸자리(v.대상,v.칸);if(!el)return;
  const val=el.querySelector('.lb-val'),who=el.querySelector('.lb-who');
  const 빠짐=!v.값;el.classList.toggle('gone',빠짐);
  const 이름=`${v.AI?'AI 에이전트':'코드 도구'} · ${v.단계||''}`;
  who.className='lb-who '+(v.AI?'ai':'code');
  if(빠짐){if(String(v.대상).startsWith('자료.'))자료모양(el,'');val.textContent='이 칸은 다듬으며 빠졌어요';who.textContent=이름;el.dataset.v='';return;}
  if(el.dataset.v===v.값){who.textContent=이름;return;}
  el.dataset.v=v.값;
  if(String(v.대상).startsWith('자료.')){val.textContent=v.값;자료모양(el,v.값);who.textContent=이름;return;}
  const 보일글=출처빼기(v.값);
  if(!애니||움직임줄이기()||document.hidden){val.textContent=보일글;who.textContent=이름;return;}
  쓰는중대상=v.대상;el.classList.add('writing');who.textContent=(v.AI?'AI 에이전트':'코드 도구')+' 쓰는 중';
  el.scrollIntoView?.({block:'nearest',behavior:'smooth'});
  const 빨리=재생줄.length>12;const ms=빨리?8:35;   // 서버 화면알림.py의 글자초(0.035)와 같은 속도
  val.textContent='';
  for(let i=1;i<=보일글.length;i++){val.textContent=보일글.slice(0,i);await 잠깐(ms);}
  쓰는중대상=null;el.classList.remove('writing');el.classList.add('fresh');setTimeout(()=>el.classList.remove('fresh'),1600);
  who.textContent=이름;
  await 잠깐(빨리?60:250);
}
async function 줄쓰기(x,애니){
  const feed=$('lbFeed');if(!feed)return;
  const li=document.createElement('li');li.innerHTML=`<span class="lb-who ${x.AI?'ai':'code'}">${x.AI?'AI':'코드'}</span><b>${esc(x.에이전트)}</b> <span class="t"></span>`;
  feed.prepend(li);while(feed.children.length>6)feed.lastElementChild.remove();
  const t=li.querySelector('.t'),text=기획표시.문장(x.하는일||'');
  if(!애니||움직임줄이기()||document.hidden){t.textContent=text;return;}
  li.classList.add('writing');
  for(let i=1;i<=text.length;i++){t.textContent=text.slice(0,i);await 잠깐(재생줄.length>12?4:18);}
  li.classList.remove('writing');
}
async function 옮기기(v){
  if(v.화면==='작업실'){
    let p=null;try{p=await get('/api/plan/status?id='+encodeURIComponent(v.기획id));}catch{return;}
    last=p;watch(p.기획id);
    if(!(currentView==='course'&&viewing))openRun();   // 다른 코스를 읽는 중이면 끌고 가지 않는다(머리 줄 알림으로 알려 줌)
    showProgress(p);
  }else if(v.화면==='코스'){
    // 12/03: 서버는 첫 코스가 나오면 '코스'로 옮기라고 알리지만, 이제 끝날 때까지 작업 화면에 둔다(받기 → 끝나면코스로).
    return;
  }
}
async function 재생(){
  if(재생중)return;재생중=true;
  try{while(재생줄.length){const e=재생줄.shift();
    try{if(e.종류==='ui.navigate')await 옮기기(e.값);else if(e.종류==='ui.patch')await 칸쓰기(e.값,true);else if(e.종류==='agent.item'&&$('liveBoard')?.dataset.planId===e.값.기획id)await 줄쓰기(e.값,true);}
    catch{}}}
  finally{재생중=false;}
}
function 알림연결(){
  if(!globalThis.EventSource||알림)return;
  알림=new EventSource('/api/events');
  알림.onopen=async()=>{알림살아있음=true;   // (다시) 붙었을 때 그사이 저장된 값을 맞춘다
    if(last?.기획id){try{const p=await get('/api/plan/status?id='+encodeURIComponent(last.기획id));받기(p);맞추기(p);}catch{}}};
  알림.onerror=()=>{알림살아있음=false;};
  // 홍보물 작업(홍보id가 붙은 알림)은 같은 통로로 와서 promo.js 작성판으로 넘긴다(12/02)
  const 홍보로=(k,v)=>{if(!v?.홍보id)return false;globalThis.홍보화면?.알림?.(k,v);return true;};
  알림.addEventListener('agent.status',e=>{try{const v=JSON.parse(e.data);if(!홍보로('agent.status',v))받기(v);}catch{}});
  for(const k of ['ui.navigate','ui.patch','agent.item'])
    알림.addEventListener(k,e=>{let v;try{v=JSON.parse(e.data);}catch{return;}
      if(홍보로(k,v))return;
      // 첫 코스 화면으로 옮기기는 글자 연출 뒤에 줄 세우지 않는다: 연출이 끝나기 전에 AI가 끝나면 '최종 코스 보기' 알림을 놓친다(12/02)
      if(k==='ui.navigate'&&v.화면==='코스'){옮기기(v).catch(()=>{});return;}
      재생줄.push({종류:k,값:v});재생();});
}

// ---------- ③ 코스 확인 ----------
async function show(id,cond,안,버전){
  홍보보는중=false;주소기록('#course/'+encodeURIComponent(id));mark(id);setView('course');viewingId=id;const main=$('main');main.innerHTML='<p class="empty">불러오는 중…</p>';
  try{const rec=await get('/api/plan/record?id='+encodeURIComponent(id)+(안?'&안='+안:'')+(버전?'&버전='+버전:''));if(rec.있음)return showRecord(id,cond||{},rec);}catch{}
  let s;try{s=await get('/api/plan/course?id='+encodeURIComponent(id));}catch(e){main.innerHTML=`<p class="empty">${esc(e.message)}</p>`;return;}
  const k=s.조건||{};cond=cond||{};
  const chips=[cond.계절,(cond.언어권||[]).join('·'),(cond.지역||[]).join('·'),cond.체류기간,k.시작지점&&k.종료지점&&!(k.시작지점==='미확인'&&k.종료지점==='미확인')?`${k.시작지점} → ${k.종료지점}`:'시작·종료 장소 미정'].filter(Boolean);
  const days=s.출발가능요일?.length?`<p>출발 가능 요일: <span class="days">${esc(s.출발가능요일.join(' · '))}</span> <span class="note">(장소별 정기휴무로 계산)</span></p>`:'';
  main.innerHTML=`<div class="cond">${chips.map(c=>`<span class="chip">${esc(c)}</span>`).join('')}</div>
  <section class="card ai"><div class="aihead"><span class="aibadge">AI 코스 초안</span><strong>${s.코스있음?'담당자가 확인할 것':'아직 코스가 없어요'}</strong></div>${days}
    ${s.확인할것.length?`<ul>${s.확인할것.map(x=>`<li>${esc(x)}</li>`).join('')}</ul>`:'<p class="note">확인할 것이 없어요.</p>'}
    <p class="note">이전 방식으로 저장된 초안이에요. 이 기록에는 A·B 비교 정보가 없어요. 아래 시각은 추천 동선을 살펴보는 기준이며 실제 예약·운영시간을 확인해야 해요.</p></section>
  ${s.코스있음?`<section class="card map-launch"><div><h3>동선 · 시간표</h3><p class="note">큰 지도에서 방문 순서와 장소 설명을 살펴보세요.</p></div><button class="btn primary" id="openMap">지도 크게 보기 ↗</button></section>`:''}`;
  if(s.코스있음)$('openMap').onclick=()=>openMap(s.일정,{id,cond});
}
// 12/03 사용자 결정: 검사 원문(AI가 고칠 것·자료 보완·담당자가 정할 것 세 칸)은 직원 화면에서 뺐다. 서비스 운영 로그(/admin)에서 본다.
const 칸이름={낮:'낮',낮오후:'오후',점심:'점심',저녁:'저녁',밤:'밤',숙박:'숙박','2일차오전':'둘째 날 오전'};
function 시간표(일정){
  if(!일정.length)return '<div class="day-schedule"><p class="empty">아직 일정이 없어요.</p></div>';
  let day=null;const days=new Set(일정.map(x=>x.일차)).size;
  const rows=일정.map(x=>{const n=stopName(x),c=칸색(x);const head=days>1&&x.일차!==day?`<li class="ds-day">${esc(x.일차)}일차</li>`:'';day=x.일차;
    const 끝일차=Number.isInteger(x.종료일차)&&x.종료일차!==x.일차?`${x.종료일차}일차 `:'';
    const 범위=x.시간표시||x.시간칸||'자유시간';
    // 12/03 사용자 결정: 장소별 머무는 분(AI 가정값)은 화면에 보이지 않는다. 시간대·순서만 보여 주고 계산에만 쓴다.
    const detail=x.시각&&!x.시각고정?`<details><summary>계산 시각</summary><small>${esc(x.시각)}~${esc(끝일차+(x.종료시각||'미정'))} · 내부 예상값</small></details>`:'';
    return head+`<li class="ds-row slot-${c}"><span class="ds-time">${esc(범위)}${detail}</span><span class="ds-dot" aria-hidden="true"></span><span class="ds-name">${기획표시.치킨장소(n)?`<em class="chick-stop" title="치킨·닭요리 요소">${기획표시.닭}${esc(n)}</em>`:esc(n)}<small>${esc(칸이름[x.시간칸]||x.시간칸||'')}</small></span></li>`;}).join('');
  return `<div class="day-schedule"><h3>하루 동선 <span class="note">시간대·권장 순서</span></h3><ol>${rows}</ol></div>`;
}
function showRecord(id,cond,rec){
  const main=$('main');const 정리=rec.정리;const 안=정리.안.find(a=>a.안id===rec.안id);const s=rec.요약;
  const 원희망=Object.fromEntries((rec.원래요청.희망||[]).map(h=>[h.id,h.내용]));
  const 이전=rec.버전!==안.버전;
  const 검사중=기획표시.먼저보기(last)&&last.시험id===id;  // 첫 코스를 먼저 보는 중: AI 검사·보완이 끝나지 않음
  if(검사중&&!이전)earlySnap={id,안id:rec.안id,일정:s.일정||[],B있음:정리.안.some(a=>a.안id==='B')};  // 화면 방식 C: 끝난 뒤 '바뀐 점' 비교용
  const 상태=기획표시.상태({...rec,검증:이전?'검증 전':안.검증});
  const 주요확인=기획표시.보완요약(rec);
  const 확정=rec.코스확정||null;const 확정유효=!!(확정&&확정.유효);
  // 12/01: 두 안이 있으면 먼저 나란히 비교표로 동선·차이를 보고, 표 맨 아래에서 쓸 안을 정한다(제목은 홍보물 단계에서 추천).
  const 비교자료=rec.안비교||{};const 여러안=정리.안.length>=1&&정리.안.every(a=>비교자료[a.안id]);   // 12/03: 안이 하나여도 같은 표 모양(이름은 그대로 둠)
  // 12/03: B안 방향 = 다른 볼거리 코스. 목표·바라는 점을 안 적었으면 A안은 '내 요청'이 없으니 '대표 코스'라 부른다.
  const 요청있음=!!(String(rec.원래요청?.목표||'').trim()||(rec.원래요청?.희망||[]).length);
  const 이름표=a=>a.안id==='A'?(요청있음?'A안 · 내 요청을 우선한 안':'A안 · 대표 코스'):`${a.안id}안 · 다른 볼거리 코스`;
  const 이유표=a=>a.이유||a.대안설명?.왜||a.설명||'저장된 코스의 동선과 일정을 확인해 보세요.';
  const 확정칸=a=>{
    const 내확정=확정&&확정.안id===a.안id;const 최신버전=비교자료[a.안id]?.버전||a.버전;
    if(검사중)return '<p class="note">AI 검사가 끝나면 정할 수 있어요.</p>';
    if(내확정&&확정.유효)return `<div class="confirmed"><span>✓ 홍보에 쓸 안 · ${esc(확정.버전)}번째 초안</span><button type="button" class="btn link" data-go-promo>② 홍보물로 →</button></div>`;
    return `${내확정?'<p class="note warn-soft">정한 뒤 이 안을 고쳐서 다시 정해야 해요.</p>':''}<button type="button" class="btn confirm-plan" data-confirm-plan="${esc(a.안id)}" data-confirm-version="${esc(최신버전)}" data-and-promo>${esc(a.안id)}안으로 홍보물 만들기</button><small class="note">최신 ${esc(최신버전)}번째 초안 · 다른 안으로 언제든 바꿀 수 있어요</small>`;
  };
  // 12/01 다시 설계: '홍보에 쓸 안' 결정은 두 안을 늘 함께 보여 주는 고르기 줄(비교 칸 맨 아래, 고른 카드와 무관하게 그대로).
  // 수정은 각 카드 귀퉁이의 작은 '수정'. 카드를 누를 때 버튼 글자가 바뀌지 않게 한다.
  const 결정=(()=>{
    if(검사중)return '<div class="ab-decide"><span class="ab-decide-q">홍보에 쓸 안</span><p class="ab-decide-note">AI 검사가 끝나면 고를 수 있어요.</p></div>';
    // 12/04 사용자 의견: '○안으로 정하기' → '홍보물 만들기'를 두 번 누르는 게 어색하다 → 버튼 하나로 합침.
    // 누르면 그 안을 확정 기록으로 남기고(흐름 '확정 → 홍보' 유지) 바로 홍보물 디자인 고르기로 넘어간다.
    const 칸=a=>{const aid=a.안id,v=비교자료[aid]?.버전||a.버전,내=확정&&확정.안id===aid;
      return 내&&확정.유효?`<button type="button" class="ab-opt is-on ab-c${정리.안.indexOf(a)}" aria-current="true" data-go-promo>✓ ${esc(aid)}안으로 홍보물 만들기<small>정한 안 · ${esc(확정.버전)}번째 초안</small></button>`
        :`<button type="button" class="ab-opt ab-c${정리.안.indexOf(a)} confirm-plan" data-confirm-plan="${esc(aid)}" data-confirm-version="${esc(v)}" data-and-promo>${esc(aid)}안으로 홍보물 만들기<small>최신 ${esc(v)}번째 초안</small></button>`;};
    const 상태=확정유효?`<span>지금은 ${esc(확정.안id)}안으로 정해져 있어요. 다른 안 버튼을 누르면 그 안으로 바꿔서 만들어요.</span>`
      :확정?'<span class="warn-soft">정한 안을 고쳤어요. 홍보물을 만들 안을 다시 눌러 주세요.</span>':정리.안.length>1?'<span>두 안을 비교했다면 홍보물로 만들 안을 눌러 주세요. 누른 안이 확정되고 바로 홍보물 단계로 넘어가요.</span>':'<span>코스를 살펴봤다면 눌러 주세요. 이 안이 확정되고 바로 홍보물 단계로 넘어가요.</span>';
    return `<div class="ab-decide" role="group" aria-label="홍보에 쓸 안 고르기"><span class="ab-decide-q">홍보에 쓸 안</span><div class="ab-decide-opts">${정리.안.map(칸).join('')}</div><p class="ab-decide-note">${상태}</p></div>`;})();
  const 확정표=a=>확정&&확정.안id===a.안id?(확정.유효?'✓ 홍보에 쓸 안':'정한 뒤 고침'):'';
  const tabs=여러안?기획표시.비교표(정리.안.map(a=>({안id:a.안id,이름:이름표(a),이유:이유표(a),보는중:a.안id===rec.안id,자료:비교자료[a.안id],확정표:확정표(a),수정:!검사중})),{day:abDay,결정,크게:!!s.코스있음,
      빠진B:정리.안.some(a=>a.안id==='B')?null:{표시:검사중?'만드는 중':'미생성',이유:검사중?'AI가 B안을 이어서 만들고 있어요. 끝나면 여기에 나타나요.':(정리.대안상태?.이유||'이번에는 B안이 만들어지지 않았어요.')}})
    :정리.안.map(a=>{const active=a.안id===rec.안id;
      return `<div class="plan-card${active?' on':''}"><button class="tab plan-choice ${active?'on':''}" aria-pressed="${active}" data-plan="${esc(a.안id)}"><span class="choice-top"><b>${esc(이름표(a))}</b><span class="choice-badge">${active?'보고 있는 코스':'다른 코스 보기'}</span></span><small>${short(이유표(a))}</small></button><div class="plan-confirm">${확정칸(a)}</div></div>`;}).join('')
      +(!정리.안.some(a=>a.안id==='B')?`<div class="tab plan-choice missing-plan"><span class="choice-top"><b>B안 · 다른 볼거리 코스</b><span class="choice-badge">${검사중?'만드는 중':'미생성'}</span></span><small>${검사중?'AI가 B안을 이어서 만들고 있어요. 끝나면 여기에 나타나요.':esc(정리.대안상태?.이유||'이 저장 기록에는 B안과 미생성 사유가 저장되지 않았어요.')}</small></div>`:'');
  const vers=(안.버전들||[]).length>1?`<div class="vers"><span>수정 이력</span> ${안.버전들.map(v=>`<button class="pill" aria-pressed="${v===rec.버전}" data-v="${v}">${v}번째 초안${v===안.버전?' · 최신':''}</button>`).join('')}</div>`:'';
  const 바꾼=Object.entries(안.바꾼희망||{});
  const 설명=안.대안설명||{};
  const alt=바꾼.length||안.대안설명?`<div class="alternative-note"><h3>이 대안은 이렇게 달라요</h3>
    ${바꾼.map(([k,v])=>`<p class="chg"><s>${plain(원희망[k]||'원래 희망')}</s> → <b>${plain(v)}</b></p>`).join('')}
    <p>${short(안.이유||설명.왜||'변경 이유는 팀 검토가 필요해요.')}</p>
    ${설명.남은문제?`<p class="note">더 확인할 점: ${short(설명.남은문제)}</p>`:''}</div>`:'';
  // 이전 버전에는 최신 버전의 희망 반영 설명을 붙이지 않는다.
  const wish=!이전&&(안.희망반영||[]).length?`<section class="card request-card"><h3>요청을 이렇게 반영했어요</h3><ul class="wish">${안.희망반영.map(h=>{
    const status=({지킴:'일정에 반영',일부:'일부 반영',못지킴:'조정 필요'})[h.반영]||'확인 필요';
    const reason=기획표시.문장(h.이유||'반영 이유가 아직 정리되지 않았어요.');
    return `<li class="w-${esc(h.반영)}"><div><span class="tagw">${esc(status)}</span> <b>${plain(h.내용||원희망[h.희망id]||'요청 사항')}</b></div><p>${esc(기획표시.짧게(reason))}</p>${reason.length>140?`<details class="reason-more"><summary>반영 이유 더 보기</summary><p>${esc(reason)}</p></details>`:''}</li>`;
  }).join('')}</ul></section>`:'';
  const 필수=rec.필수조건반영||안.필수조건반영||[];
  const required=필수.length?`<details class="condition-detail"><summary>선택 조건 반영 내용</summary><ul>${필수.map(x=>`<li><b>${plain(x.조건)} · ${plain(x.반영)}</b><p>${plain(x.이유||'이유를 다시 확인해야 합니다.')}</p></li>`).join('')}</ul></details>`:'';
  const 기=rec.부분수정기록;
  const 식사기록=rec.식사선택기록?.버전===rec.버전?rec.식사선택기록:null;
  const 묶음기록=rec.식사후보묶음기록?.버전===rec.버전?rec.식사후보묶음기록:null;
  const 묶음변경=묶음기록?`<section class="edit-result"><h3>식사 후보 저장 이력</h3><p>${(묶음기록.후보||[]).map(plain).join(' · ')}</p><p>${plain(묶음기록.안내)}</p></section>`:'';
  const 부분=식사기록?`<section class="edit-result"><h3>이번 식사 후보 반영</h3><p>${plain(식사기록.이전장소)} → ${plain(식사기록.장소명)}</p><p>${plain(식사기록.안내)}</p><p class="note">${(식사기록.확인필요||[]).map(plain).join(' · ')}</p></section>`:기?`<section class="edit-result"><h3>이번 수정 내역</h3><p>${plain(기.요청)}</p>${기.변경목록?.length?`<ul>${기.변경목록.map(t=>`<li>${plain(t)}</li>`).join('')}</ul>`:''}<p class="note">${plain(기.안내||'변경된 일정과 남은 확인 사항을 검토해 주세요.')}</p></section>`:'';
  // 12/02 검토 메모 정리: 문제가 있을 때만 뜨는 안내(이동·짧은 관광·수정 내역)와 출발 요일은 그대로 보이고,
  // 위 카드·비교표와 겹치는 설명(오전·오후 구성, 대안 설명, 조건 반영)은 '자세히 보기'로 접는다.
  const 낮구성=s.낮구성점검?.length?`<section class="day-density"><h3>오전·오후 구성</h3>${s.낮구성점검.map(x=>`<p>${esc(x.일차)}일차 ${esc(x.시간대)} · ${Number(x.방문수)?`관광 ${esc(x.방문수)}곳`:'일정 없음'}<br><small>${esc(x.설명)}</small></p>`).join('')}${!검사중&&s.낮구성점검.some(x=>x.보완필요)&&!s.낮구성보완안내?`<p class="note">${s.낮구성점검.some(x=>x.보완필요&&!Number(x.방문수))?'일정이 없거나 ':''}짧은 방문만 있는 구간이 있습니다. 저장 코스는 그대로 두고 아래 코스 수정에서 가까운 관광·산책을 보완할 수 있습니다.</p>`:''}${!검사중&&s.낮구성보완안내&&s.낮구성점검.some(x=>x.보완필요)?`<p class="note">${s.낮구성점검.some(x=>x.보완필요&&!Number(x.방문수))?'일정이 없거나 ':''}짧은 방문만 있는 구간이 있어요. AI 자동 보완을 한 번 시도했지만 채우지 못했어요.${s.낮구성보완안내.AI이유?` AI가 밝힌 이유: ${esc(s.낮구성보완안내.AI이유)}`:''} 이 안을 쓰려면 아래 코스 수정에서 짧은 구간을 고쳐 주세요.</p>`:''}</section>`:'';
  const 낮보완=!!s.낮구성점검?.some(x=>x.보완필요);
  const 더보기=(!낮보완&&낮구성)||alt||required?`<details class="memo-more"><summary>자세히 보기<small>오전·오후 구성 · 대안 설명 · 조건 반영</small></summary>${낮보완?'':낮구성}${alt}${required}</details>`:'';
  // 12/03 사용자 결정: 검토 메모는 직원이 볼 일이 있을 때만 펼친다(보완할 점·남은 확인·먼 이동·짧은 구간·검사 중·이전 초안·이번 수정 내역).
  // 문제가 없으면 '검토 마쳤어요'는 위 카드의 '확인할 점 0개'와 같은 말이라 숨기고, 출발 요일 한 줄만 남긴다. 접힌 설명은 팀 검토용 상세로 옮긴다.
  const 메모필요=검사중||이전||상태.종류!=='확인'||주요확인.length>0||!!s.이동주의?.length||낮보완||!!묶음변경||!!부분;
  const 출발요일=s.출발가능요일?.length?`<p class="departure"><b>${여러안?`${esc(rec.안id)}안 `:''}출발 요일 참고</b> ${esc(s.출발가능요일.join(' · '))}<span class="note">정기휴무 기준이에요. 운영 변경 여부는 출발 전 확인해 주세요.</span></p>`:'';
  // 12/01 화면 나누기: 한 화면에 한 가지 일. ① 코스 비교 ② 코스 수정 ③ 확정·홍보물 + 만든 과정(팀 검토)
  if(tabFor!==id){courseTab='비교';tabFor=id;}
  viewing={id,cond,안id:rec.안id};
  // 단계 칸에는 앞으로 나아가는 단계만: ① A·B 비교·확정 → ② 홍보물(제출 파일까지). 수정은 코스 옆 창으로 필요할 때만.
  const 홍보잠김=검사중?'AI가 첫 코스를 다듬고 검사하고 있어요. 끝나면 A·B 중 하나를 확정하고 홍보물을 만들 수 있어요.'
    :!확정유효?(확정?'정한 뒤 코스를 고쳐서 다시 정해야 해요. 3단계 코스 검토에서 최신 초안으로 다시 골라 주세요.':'먼저 3단계 코스 검토에서 홍보에 쓸 안을 골라 주세요.'):'';
  // 12/02: 따로 있던 코스 탭 띠를 없애고, 모든 화면과 같은 작업 순서 띠의 3·4단계를 눌러 옮겨 가게 한다.
  // '만든 과정'은 순서가 아니라 참고 기록이라 띠 끝의 작은 버튼으로 둔다.
  const 지금단계=k=>(k==='홍보'?4:3);
  const steps=작업단계(지금단계(courseTab),{칸:{
      3:{탭:'비교',설명:'A·B 비교 · 지도 · 수정'},
      4:{탭:'홍보',설명:홍보잠김?(검사중?'검사가 끝나면 열려요':'안을 정하면 열려요'):`${확정.안id}안 ${확정.버전}번째 초안으로`,잠김:!!홍보잠김}}});
  // '코스 수정'은 따로 떨어진 칸이 아니라 코스 옆에 붙는 창: 수정 칸을 고르면 코스 비교 내용을 그대로 두고 오른쪽(좁은 화면은 아래)에 연다
  const 보임=k=>k===courseTab||(k==='비교'&&courseTab==='수정');
  const panelOpen=k=>`<div class="course-panel" role="region" id="panel-${k}" data-panel="${k}" aria-labelledby="tab-${k}"${보임(k)?'':' hidden'}>`;
  const chips=[cond.계절,(cond.언어권||[]).join('·'),(cond.지역||[]).join('·'),cond.체류기간].filter(Boolean);
  // 12/02: 'AI가 만든 과정' 칸은 직원 업무에 쓰지 않아 빼고, 기록이 남아 있을 때만 조건 줄 끝에 작은 링크로 둔다.
  closeInlineMeal();
  main.innerHTML=`${steps}<div class="cond">${chips.map(c=>`<span class="chip">${esc(c)}</span>`).join('')}${last&&last.시험id===id?'<button type="button" class="link-btn run-link" data-run-open>AI 작업 과정 보기 ↗</button>':''}</div><div id="courseRun" class="course-run" role="status" hidden></div>
    <div class="course-work" id="courseWork" data-editing="${courseTab==='수정'}">${panelOpen('비교')}
    <section class="card ai recommendation"><div class="aihead"><span class="aibadge">코스 초안</span><h2>코스 제안</h2><span class="draft-badge">${확정유효&&확정.안id===rec.안id&&확정.버전===rec.버전?'홍보에 쓸 안으로 확정됨':'확정 전 초안'}</span>${검사중||여러안?'':`<button type="button" class="btn open-edit" data-open-edit>${esc(rec.안id)}안 수정</button>`}${s.코스있음&&!여러안?`<button class="btn primary compare-map-button" id="openMap" title="동선 · 시간표">지도 크게 보기 ↗</button>`:''}</div>
      <p class="lead">${정리.안.length>1?'두 안을 같은 시간대끼리 비교해 보고, 홍보에 쓸 안을 정해 주세요. 고칠 안이 있으면 그 안의 수정 버튼을 눌러요.':'요청을 바탕으로 만든 코스예요. 동선과 일정을 먼저 살펴보세요.'}</p>
      <div class="plan-choices${여러안?' is-compare':' tabs'}">${tabs}</div>${여러안&&!메모필요?출발요일.replace('class="departure"','class="departure departure-lite"'):''}${여러안&&메모필요?`<div class="review-head" id="planReview"><h3>${esc(rec.안id)}안 검토 메모</h3><small>${이전?`${esc(rec.버전)}번째 초안(이전 수정본)`:'최신 초안'}${정리.안.length>1?' · 다른 안은 위 카드를 눌러 봐요':''}</small></div>`:''}
      ${rec.기관업로드?`<details class="upload-result"><summary>함께 참고한 자료: ${esc(rec.기관업로드.파일명)} · 적용 ${esc(rec.기관업로드.적용행수)}행${rec.기관업로드.가상자료?' (시연용 가상 자료 · 실제 조사 아님)':''}</summary>${(rec.기관업로드.경고||[]).map(w=>`<p class="note">${esc(w)}</p>`).join('')}</details>`:''}
      ${여러안&&!메모필요?'':`${여러안?'<div class="plan-review"><div class="rec-side review-grid">':`<div class="rec-split">${시간표(s.일정||[])}<div class="rec-side">`}
      ${검사중?'<div class="review-status state-대기 checking-now" role="status"><b>AI가 아직 다듬고 검사하고 있어요</b><p>먼저 보는 첫 코스예요. 오전·오후가 짧거나 저녁 앞뒤가 먼 곳은 AI가 이어서 다듬고, 운영·이동도 검사해요. 끝나면 ‘최종 코스 보기’ 버튼과 바뀐 점이 나타나요. 화면은 저절로 바뀌지 않아요. 코스 수정·홍보물 만들기는 최종 코스에서 할 수 있어요.</p></div>':''}
      ${이전?`<div class="review-status state-대기"><b>이전 수정본을 보고 있어요</b><p>최신 코스로 돌아가서 현재 검토 내용을 확인해 주세요.</p><div class="restore-row"><button class="btn" id="latestPlan">최신 코스 보기</button>${검사중?'':`<button class="btn primary" id="restorePlan">이 초안으로 되돌리기</button>`}</div><p class="note">되돌리면 이 초안이 새 최신 초안으로 저장돼요. 지금까지의 초안은 수정 이력에 그대로 남아요.</p><span class="err" id="restoreErr" role="alert"></span></div>`:''}
      <div class="review-status state-${상태.종류}" role="status"><b>${esc(상태.제목)}</b><p>${esc(상태.설명)}</p>${주요확인.length?`<ul>${주요확인.map(t=>`<li>${esc(t)}</li>`).join('')}</ul>`:''}</div>
      ${출발요일}
      ${s.이동주의?.length?`<section class="day-density move-caution" role="note">${[['이동 멂','이동 멂 · 걸어서 20분 넘게 예상'],['이동 주의','이동 주의 · 걸어서 15~20분 예상']].map(([kind,title])=>{const rows=s.이동주의.filter(x=>(x.종류||'이동 주의')===kind);return rows.length?`<h3>${title}</h3>${rows.map(x=>`<p>${esc(x.내용)}</p>`).join('')}`:'';}).join('')}<p class="note">직선거리로 추정한 값이에요. 출발 전에 지도 앱으로 실제 도보 시간을 확인해 주세요.</p></section>`:''}
      ${낮보완?낮구성:''}
      ${묶음변경||부분}${더보기}</div></div>`}</section>
    <section class="card freedom"><h3>어디까지 자유롭게 이용하나요?</h3><p>표시된 순서와 시각은 권장 일정이에요. 관광·식사는 장소의 운영시간 안에서 선택할 수 있도록 기획합니다.</p><p class="note">예약이나 이용권에 실제로 정해진 시간이 있다면 그 조건을 따라야 해요. 미정인 사용처·유효시간·포함 혜택은 아직 확정된 상품 조건이 아니에요. 집결·해산이나 숙소 예약을 먼저 입력할 필요는 없어요.</p></section>
    ${wish}</div>
    <aside class="course-panel edit-side" role="region" aria-label="코스 수정" id="panel-수정" data-panel="수정"${보임('수정')?'':' hidden'}><div class="edit-side-head"><div><h3>${esc(rec.안id)}안 수정하기</h3><p class="note">${검사중?'AI 검사가 끝나면 여기서 코스를 고칠 수 있어요.':'고칠 곳을 고르고, 바꿀 내용을 적어 주세요.'}</p></div><button type="button" class="icon-close" data-close-edit aria-label="코스 수정 닫기"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg></button></div><div id="editRun" class="course-run" role="status" hidden></div>${검사중?'':`<div class="edit-card" id="editBody">${코스편집.화면(rec,이전)}</div>`}</aside></div>
    ${panelOpen('홍보')}${홍보잠김?`<section class="card promo-locked"><h3>홍보물 · 제출 파일</h3><p class="note">${esc(홍보잠김)}</p>${검사중?'':'<button type="button" class="btn" data-go-compare>코스 검토로 가기</button>'}</section>`:''}</div>
        <details class="card technical"><summary>팀 검토용 상세 · 수정 이력</summary><p class="note">${esc(rec.안id)}안은 ${rec.안id==='A'?'원래 요청으로 만든 코스':'구성을 조정한 대안'}이고, ${rec.버전}버전은 같은 코스를 ${rec.버전}번째로 작성한 기록이에요. 서로 다른 여행 상품 ${rec.버전}개를 뜻하지 않아요.</p>${vers}${여러안&&!메모필요?더보기:''}<p class="note">검사 기록은 서비스 운영 로그에서 볼 수 있어요. <a href="/admin/">서비스 운영 로그 보기 ↗</a></p></details></div>`;
  // 지도 역할 나누기: 옆 비교 지도는 두 안 동선 비교, 큰 지도는 고른 안 하나를 자세히(입구는 한 곳)
  if(s.코스있음)[$('openMap'),...main.querySelectorAll('[data-open-big]')].filter(Boolean).forEach(b=>b.onclick=()=>openMap(s.일정,{id,cond,rec}));
  // 홍보물은 '보고 있는 안'이 아니라 '확정한 안·버전'으로 만든다(①에서 확정한 것을 그대로 이어받음)
  if(!검사중&&globalThis.홍보화면)globalThis.홍보화면.붙이기(main,{id,cond,rec:확정유효?{...rec,안id:확정.안id,버전:확정.버전}:rec,잠김:!확정유효,돌아가기:()=>show(id,cond,rec.안id,rec.버전)});  // ④ 홍보물 · ⑤ 산출물 (검사 중에는 확정하지 않게 붙이지 않음)
  if($('latestPlan'))$('latestPlan').onclick=()=>show(id,cond,rec.안id);
  // 12/03 사용자 요청: 예전 초안을 새 최신 버전으로 다시 저장한다(예전 기록은 지우지 않음). AI는 부르지 않는다.
  if($('restorePlan'))$('restorePlan').onclick=async()=>{const b=$('restorePlan');b.disabled=true;b.textContent='되돌리는 중…';$('restoreErr').textContent='';
    try{await post('/api/plan/restore',{시험id:id,안id:rec.안id,기준버전:안.버전,되돌릴버전:rec.버전});show(id,cond,rec.안id);}
    catch(e){$('restoreErr').textContent=e.message;b.disabled=false;b.textContent='이 초안으로 되돌리기';}};
  main.querySelectorAll('[data-plan]').forEach(b=>b.onclick=()=>{reviewScroll=true;show(id,cond,b.dataset.plan);});
  // 표 머리·검토 메모 버튼으로 다른 안을 고르면 다시 그린 뒤 검토 메모 자리로 데려간다(맨 위로 튀지 않게)
  if(reviewScroll){reviewScroll=false;const r=$('planReview');if(r)window.scrollTo({top:r.getBoundingClientRect().top+window.scrollY-100});}
  main.querySelectorAll('.vers .pill').forEach(b=>b.onclick=()=>show(id,cond,rec.안id,b.dataset.v));
  // 단계 칸 바꾸기: 다시 그리지 않고 보이는 칸만 바꾼다. 화살표 키로도 옮길 수 있다.
  const tabsEl=[...main.querySelectorAll('[data-tab]')];
  const pick=(k,focus)=>{courseTab=k;tabsEl.forEach(b=>{const on=b.dataset.tab===(k==='수정'?'비교':k);b.setAttribute('aria-pressed',String(on));if(on&&focus)b.focus();});
    // 띠의 지금 단계(색·굵기)도 함께 옮긴다. '만든 과정'은 단계가 아니라 띠 표시는 그대로 둔다.
    main.querySelectorAll('.guide-bar .guide>li').forEach((li,i)=>{const on=i+1===지금단계(k);li.classList.toggle('on',on);on?li.setAttribute('aria-current','step'):li.removeAttribute('aria-current');});
    main.querySelectorAll('.course-panel').forEach(x=>x.hidden=!(x.dataset.panel===k||(x.dataset.panel==='비교'&&k==='수정')));
    $('courseWork')?.setAttribute('data-editing',String(k==='수정'));syncRun();};
  tabsEl.forEach((b,i)=>{b.onclick=()=>pick(b.dataset.tab);
    b.onkeydown=e=>{const d=e.key==='ArrowRight'?1:e.key==='ArrowLeft'?-1:0;if(!d)return;e.preventDefault();pick(tabsEl[(i+d+tabsEl.length)%tabsEl.length].dataset.tab,true);};});
  main.querySelectorAll('[data-run-open]').forEach(b=>b.onclick=openRun);
  main.querySelectorAll('[data-open-edit]').forEach(b=>b.onclick=()=>pick('수정'));
  // 12/03: 이미 정한 안이면 '홍보물 준비하기' 카드를 한 번 더 거치지 않고 바로 '디자인을 골라 주세요'로 간다.
  // 준비 버튼이 없을 때(잠긴 화면·아직 못 그림)만 예전처럼 홍보 칸을 연다.
  main.querySelectorAll('[data-go-promo]').forEach(b=>b.onclick=()=>{const go=$('promoGo');
    if(go)go.click();else{pick('홍보');window.scrollTo?.({top:0,behavior:'smooth'});}});
  main.querySelectorAll('[data-go-compare]').forEach(b=>b.onclick=()=>pick('비교'));
  // '○안으로 홍보물 만들기': 누르면 그 안을 확정하고 바로 홍보물 디자인 고르기로 간다(12/04 버튼 하나로 합침).
  main.querySelectorAll('[data-confirm-plan]').forEach(b=>b.onclick=async()=>{
    const aid=b.dataset.confirmPlan,ver=Number(b.dataset.confirmVersion),원래=b.innerHTML,홍보로='andPromo' in b.dataset;b.disabled=true;b.textContent=홍보로?'정하고 홍보물로 가는 중…':'정하는 중…';
    try{await post('/api/plan/confirm',{시험id:id,안id:aid,버전:ver,코스이름:확정?.코스이름||'',확인동의:true});await show(id,cond,rec.안id,이전?rec.버전:undefined);
      // 12/04: 버튼 하나로 합침 — 확정을 남긴 뒤 바로 홍보물 디자인 고르기로 간다(이미 확정이라 확정 화면은 건너뜀).
      if(홍보로){const go=$('promoGo');if(go)go.click();}}
    catch(err){b.disabled=false;b.innerHTML=원래;b.insertAdjacentHTML('afterend',`<p class="err" role="alert">${esc(err.message)}</p>`);}
  });
  // ①안 비교: 안마다 수정 버튼(보고 있지 않은 안이면 그 안으로 바꿔 그린 뒤 수정 서랍을 연다)
  main.querySelectorAll('[data-pick-plan]').forEach(b=>b.onclick=()=>{if(b.dataset.pickPlan!==rec.안id)show(id,cond,b.dataset.pickPlan);});
  main.querySelectorAll('[data-edit-plan]').forEach(b=>b.onclick=()=>{const aid=b.dataset.editPlan;
    if(aid===rec.안id&&!이전){pick('수정');return;}courseTab='수정';show(id,cond,aid);});
  // 표·지도는 하루씩. 날을 바꾸면 표 줄만 바꾸고 지도를 그 날로 다시 그린다.
  const abBox=main.querySelector('.ab-compare');
  if(abBox){
    const 지도자료=정리.안.map((a,i)=>({id:a.안id,index:i,일정:비교자료[a.안id]?.일정||[]}));
    const 지도그리기=()=>{const host=$('abMap');if(!host)return;const ver=++abMapVersion;abMap?.destroy?.();abMap=null;
      import('/plan/kakao-map.js').then(m=>m.mountCompare(host,지도자료.map(p=>({...p,stops:p.일정.filter(r=>String(r.일차??1)===String(abBox.dataset.day))})),{show:abShow}))
        .then(c=>{if(ver!==abMapVersion){c?.destroy?.();return;}abMap=c;if(abMeals)c.setMeals?.(abMeals.list,abMeals.index);}).catch(e=>{host.innerHTML=`<p class="note">지도를 불러오지 못했어요. (${esc(e.message)})</p>`;});};
    abBox.querySelectorAll('[data-ab-day]').forEach(b=>b.onclick=()=>{closeInlineMeal();abDay=b.dataset.abDay;abBox.dataset.day=abDay;
      abBox.querySelectorAll('[data-ab-day]').forEach(x=>x.setAttribute('aria-pressed',String(x===b)));
      abBox.querySelectorAll('.ab-row[data-day]').forEach(r=>r.hidden=r.dataset.day!==abDay);지도그리기();});
    abBox.querySelectorAll('[data-ab-show]').forEach(b=>{b.setAttribute('aria-pressed',String(b.dataset.abShow===abShow));
      b.onclick=()=>{abShow=b.dataset.abShow;abBox.querySelectorAll('[data-ab-show]').forEach(x=>x.setAttribute('aria-pressed',String(x===b)));abMap?.show?.(abShow);};});
    지도그리기();
    // 12/03 옆 서랍: 저녁 줄 '수정'을 누르면 오른쪽 서랍에서 고친다(한 번에 한 칸). 표의 그 줄은 색 테두리로 남고, 지도는 그 안의 후보를 찍는다.
    const 칩맞추기=()=>abBox.querySelectorAll('[data-ab-show]').forEach(x=>x.setAttribute('aria-pressed',String(x.dataset.abShow===abShow)));
    let 전에보던=abShow;
    const abCtx={id,cond,rec,
      showMeals:(aid,stop)=>{if(!abMeals)전에보던=abShow;abShow=aid;칩맞추기();
        abMeals={list:후보핀(stop),index:정리.안.findIndex(a=>a.안id===aid)};abMap?.show?.(aid);abMap?.setMeals?.(abMeals.list,abMeals.index);abBox.classList.add('meal-on-map');},
      focusMeal:name=>abMap?.focusMeal?.(name),
      restoreMap:()=>{abMeals=null;abShow=전에보던;칩맞추기();abMap?.setMeals?.(null);abMap?.show?.(abShow);abBox.classList.remove('meal-on-map');},
      refresh:()=>show(id,cond,rec.안id)};
    abBox.querySelectorAll('[data-meal-edit]').forEach(b=>b.onclick=()=>openInlineMeal(b,abCtx));
  }
  main.querySelectorAll('[data-close-edit]').forEach(b=>b.onclick=()=>{pick('비교');main.querySelector('[data-open-edit]')?.focus?.();});
  // 수정 요청을 보내면 맨 위 큰 상자 대신 '코스 수정' 칸 안에 진행 줄을 보여 준다
  if(!검사중)코스편집.연결(main,rec,async payload=>{const r=await post('/api/plan/revise',payload);
    courseTab='수정';runClosed=null;last=r;showRecord(id,cond,rec);showProgress(r);watch(r.기획id);
    $('editRun')?.scrollIntoView?.({behavior:'smooth',block:'nearest'});});
  syncRun();
}
let abDay=null,abShow='all',abMap=null,abMapVersion=0,abMeals=null,inlineMeal=null;
// 12/03 비교표 저녁 수정 옆 서랍: 큰 지도와 같은 수정 칸(bindMealReview·저녁검토)을 쓰고, 다른 점(자리·지도·저장 뒤 처리)만 ui로 넘긴다.
function 후보핀(stop){
  const all=stop.식당후보||[];
  return activeMeals(stop).map(n=>all.find(c=>c.장소명===n)).filter(c=>c&&c.좌표&&!(c.오류||[]).length)
    .map(c=>({장소명:c.장소명,이름:c.이름||c.장소명,좌표:c.좌표,치킨:!!(c.치킨&&!c.구역형)}));
}
function closeInlineMeal(restore=true){
  const m=inlineMeal;if(!m)return;inlineMeal=null;
  m.box.remove();document.removeEventListener('keydown',m.esc);
  m.btn.setAttribute('aria-expanded','false');m.btn.closest('.ab-cell')?.classList.remove('meal-editing');
  if(restore)m.ctx.restoreMap();  // 다른 저녁 칸으로 바로 옮길 때는 지도를 되돌리지 않아, 닫을 때 처음 보던 상태(예: 둘 다)로 돌아간다
}
async function openInlineMeal(btn,ctx){
  if(inlineMeal?.btn===btn){closeInlineMeal();btn.focus();return;}
  closeInlineMeal(false);
  document.querySelector('[data-close-edit]:not([hidden])')?.closest('aside:not([hidden])')&&document.querySelector('[data-close-edit]').click();  // 코스 수정 서랍과 겹쳐 열지 않음
  const aid=btn.dataset.mealEdit,slot=btn.dataset.mealSlot,day=btn.dataset.mealDay,cell=btn.closest('.ab-cell');
  const ci=/ab-c(\d)/.exec(cell.className)?.[1]||'0';
  const box=document.createElement('aside');box.className=`edit-side meal-side ab-c${ci}`;box.setAttribute('role','dialog');box.setAttribute('aria-modal','false');box.tabIndex=-1;
  box.innerHTML=`<div class="edit-side-head"><div><h3><span class="dot" aria-hidden="true"></span>${esc(aid)}안 · ${esc(day)}일차 저녁 후보</h3><p class="note">표에서 색 테두리가 있는 줄을 고치고 있어요.</p></div><button type="button" class="icon-close" data-inline-close aria-label="저녁 후보 수정 닫기"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg></button></div>
    <div class="meal-side-body"><p class="note">저녁 후보를 불러오는 중…</p></div>
    <button type="button" class="btn ghost meal-side-big" data-meal-big hidden>큰 지도에서 자세히 보기 ↗<small>식당을 거쳐 가는 길까지 보여요</small></button>`;
  document.body.append(box);
  btn.setAttribute('aria-expanded','true');cell.classList.add('meal-editing');
  const body=box.querySelector('.meal-side-body');
  const me={box,btn,ctx,aid,slot};inlineMeal=me;
  box.querySelector('[data-inline-close]').onclick=()=>{closeInlineMeal();btn.focus();};
  me.esc=e=>{if(e.key==='Escape'&&inlineMeal===me&&!document.body.classList.contains('map-open')){closeInlineMeal();btn.focus();}};
  document.addEventListener('keydown',me.esc);
  box.focus({preventScroll:true});
  // 지도는 서랍에 또 넣지 않는다: 페이지의 비교 지도가 서랍 옆에 보이도록 본문을 비켜 두고(CSS), 그 지도에 후보 번호를 찍는다.
  try{
    const rec=await get('/api/plan/record?id='+encodeURIComponent(ctx.id)+'&안='+encodeURIComponent(aid));
    if(inlineMeal!==me)return;
    const 일정=rec.요약?.일정||[],k=일정.findIndex(x=>x.칸ID===slot),stop=일정[k];
    if(!stop)throw Error('이 저녁 칸을 최신 코스에서 찾지 못했어요. 화면을 새로 고쳐 주세요.');
    const next=일정[k+1];stop.다음일정=next&&next.일차===stop.일차?(next.장소명||stopName(next)):null;stop.다음일정표시=stop.다음일정?stopName(next):null;
    const draftKey=ctx.id+'|'+aid+'|'+slot;if(mealDraft[draftKey])stop.임시선택=mealDraft[draftKey];
    const title=`${aid}안 · ${stop.일차}일차 저녁`;me.stop=stop;
    const ui={panel:body,map:false,
      html:()=>기획표시.저녁검토(stop).replace('<p class="note">위에서부터 관광객에게 보이는 순서예요. 번호를 끌어 순서를 바꾸고, 줄을 누르면 지도에 그 식당을 거쳐 가는 길이 보여요.</p>','<p class="note">관광객에게 보이는 순서 · 번호를 끌어 바꾸고 ✕로 빼요. 줄을 누르면 지도에 표시돼요.</p>'),
      after:()=>ctx.showMeals(aid,stop),
      onRow:(i,name,r,list)=>{list.querySelectorAll('.meal-row').forEach(x=>x.classList.toggle('sel',x===r));ctx.focusMeal(name);},
      save:()=>saveInlineMeal(me,stop,rec,title),
      retime:()=>{if(aid===ctx.rec.안id){closeInlineMeal();openRetime(stop);}else{const m=body.querySelector('#bundleMessage');if(m)m.textContent=`일정 시간은 ${aid}안 카드를 눌러 ${aid}안을 연 뒤 '수정'에서 요청해 주세요.`;}}};
    body.innerHTML=ui.html();ui.after();bindMealReview(stop,null,draftKey,ui);
    // 큰 지도: 이 안을 열고 이 저녁 칸을 바로 고른다. 고치던 내용(mealDraft)은 그대로 이어진다.
    const big=box.querySelector('[data-meal-big]');big.hidden=false;
    big.onclick=()=>{closeInlineMeal();openMap(일정,{id:ctx.id,cond:ctx.cond,rec});if(Number.isFinite(stop.순번))selectStop(stop.순번);};
  }catch(e){if(inlineMeal!==me)return;body.innerHTML=`<p class="err" role="alert">${esc(e.message)}</p>`;}
}
async function saveInlineMeal(me,stop,rec,title){
  const box=me.box,msg=box.querySelector('#bundleMessage'),button=box.querySelector('#mealBundleSave');  // 서랍 안에서 찾는다
  const names=activeMeals(stop),before=((stop.저장후보||[]).length?stop.저장후보:(stop.제안후보||[])).filter(n=>(stop.식당후보||[]).some(c=>c.장소명===n));
  const {막힘,확인남음}=저녁저장점검(stop,names);if(막힘){msg.textContent=막힘;return;}
  button.disabled=true;msg.textContent=`후보 ${names.length}곳의 이동시간·운영 정보를 확인하는 중… 처음 조회하는 후보가 있으면 수십 초 걸릴 수 있어요.`;
  try{
    await post('/api/plan/meal/bundle',{시험id:me.ctx.id,안id:me.aid,기준버전:rec.버전,칸ID:me.slot,후보:names,미확인동의:확인남음});
    delete mealDraft[me.ctx.id+'|'+me.aid+'|'+me.slot];
    if(inlineMeal===me)closeInlineMeal();
    await me.ctx.refresh();
    // ④ 고친 뒤 알림: 무엇을 바꿨는지 + 되돌리기(바로 전 후보 목록을 새 버전으로 다시 저장)
    mealToast(`${title} 후보를 바꿨어요 · ${names.length}곳`,before.length>=2?async()=>{
      const now=await get('/api/plan/record?id='+encodeURIComponent(me.ctx.id)+'&안='+encodeURIComponent(me.aid));
      await post('/api/plan/meal/bundle',{시험id:me.ctx.id,안id:me.aid,기준버전:now.버전,칸ID:me.slot,후보:before,미확인동의:true});
      await me.ctx.refresh();mealToast(`${title} 후보를 바꾸기 전으로 되돌렸어요`);
    }:null);
  }catch(e){if(box.isConnected){msg.textContent=e.message;button.disabled=false;}}
}
function mealToast(text,undo){
  document.querySelector('.meal-toast')?.remove();
  const t=document.createElement('div');t.className='meal-toast';t.setAttribute('role','status');
  t.innerHTML=`<span class="t">${esc(text)}</span>${undo?'<button type="button" class="undo">되돌리기</button>':''}<button type="button" class="x" aria-label="알림 닫기">✕</button>`;
  document.body.append(t);
  let timer;const close=()=>{clearTimeout(timer);t.remove();},wait=()=>{clearTimeout(timer);timer=setTimeout(close,10000);};wait();
  t.onmouseenter=()=>clearTimeout(timer);t.onmouseleave=wait;t.querySelector('.x').onclick=close;
  const u=t.querySelector('.undo');
  if(u)u.onclick=async()=>{clearTimeout(timer);u.disabled=true;u.textContent='되돌리는 중…';
    try{await undo();if(t.isConnected)t.remove();}catch(e){t.querySelector('.t').textContent=e.message;u.remove();wait();}};
}
let mapController=null,mapVersion=0,explorerStops=[],selectedStop=null,returnFocus=null,mealContext={},mealRequest=0,mealPreview=null,mealDraft={};
function closeMap(){
  mealRequest++;mealPreview=null;
  const view=$('mapView');if(!view||view.hidden)return;
  mapVersion++;mapController?.destroy();mapController=null;view.hidden=true;setView('course');
  document.body.classList.remove('map-open');
  document.querySelector('.wrap').inert=false;document.querySelector('body > header').inert=false;
  (returnFocus?.isConnected?returnFocus:$('openMap'))?.focus();
  // 닫기 버튼·Esc로 지도를 닫으면 주소 기록도 한 칸 되돌려, 다음 뒤로가기가 지도를 다시 열지 않게 한다
  if(!경로복원&&지금주소().endsWith('/map'))globalThis.history?.state?.하루?history.back():globalThis.history?.replaceState?.(null,'',지금주소().replace(/\/map$/,''));
}
function openMap(stops,context={}){
  closeInlineMeal();
  mealContext=context;mealRequest++;mealPreview=null;
  let view=$('mapView');
  if(!view){
    view=document.createElement('section');view.id='mapView';view.className='map-explorer';view.hidden=true;
    view.setAttribute('role','dialog');view.setAttribute('aria-modal','true');view.setAttribute('aria-label','코스 지도 탐색');view.tabIndex=-1;
    document.body.append(view);
    view.addEventListener('keydown',e=>{
      if(e.key==='Escape'){e.preventDefault();closeMap();return;}
      if(e.key==='Tab'){
        const focusable=[...view.querySelectorAll('button,a,summary,[tabindex="0"]')].filter(x=>!x.disabled&&x.getClientRects().length);
        const first=focusable[0],last=focusable.at(-1);
        if(e.shiftKey&&document.activeElement===first){e.preventDefault();last?.focus();}
        else if(!e.shiftKey&&document.activeElement===last){e.preventDefault();first?.focus();}
      }
    });
  }
  if(view.hidden)returnFocus=document.activeElement;
  mapController?.destroy();mapController=null;selectedStop=null;
  explorerStops=stops.map((s,i)=>({...s,표시명:stopName(s),순번:s.순번??i+1}));
  const plans=context.rec?.정리?.안||[],current=context.rec?.안id;
  const tabs=plans.map(a=>`<button type="button" class="explorer-plan ${a.안id===current?'active':''}" aria-pressed="${a.안id===current}" data-explorer-plan="${esc(a.안id)}">${esc(a.안id)}안</button>`).join('');
  let day=null;const list=explorerStops.map((s,index)=>{
    const heading=day!==s.일차?`<h3 class="explorer-day">${esc(s.일차)}일차</h3>`:'';day=s.일차;
    const next=explorerStops[index+1],url=next?코스지도모델.directions(s,next):null,t=s.다음이동||{};
    const route=t.노선&&t.출처&&t.확인일?`<small>보유 노선 · ${esc(t.노선)}<br>${esc(t.출처)} · 확인 ${esc(t.확인일)}</small>`:'';
    const links=url?`${route}<a href="${esc(url)}" target="_blank" rel="noopener">대중교통 길찾기 ↗</a><small>정류장·방향·배차는 출발할 때 지도에서 확인</small>`:'';
    const free=next&&[s,next].some(x=>x.시간칸==='점심');
    // 12/04 ⑬-2: 구간마다 칩 하나만 보이고, 경고 구간만 그 아래 '이 구간 고치기'. 다른 이동 방법·노선 출처·길찾기는 '자세히' 안에 접는다.
    const segment=next&&next.일차===s.일차?`<div class="stop-transfer" id="leg-${s.순번}">${free?'<span class="leg-chip free">점심 자유시간 · 실제 경로 아님</span>':`<span class="leg-chip" data-route-time="${s.순번}">경로 확인 중</span><div class="leg-flag" data-leg-flag="${s.순번}" hidden></div><details class="leg-more"><summary>자세히</summary><p class="leg-alt" data-leg-alt="${s.순번}"></p>${links}</details>`}</div>`:'';
    return heading+`<button type="button" class="explorer-stop slot-${칸색(s)}" data-stop="${s.순번}" aria-pressed="false"><span class="stop-order">${s.순번}</span><span><small>${esc(s.시간표시||s.시간칸||'자유시간')}${(s.저장후보||[]).length?' · 후보 '+s.저장후보.length+'곳 저장':''}</small><b>${기획표시.치킨장소(stopName(s))?기획표시.닭:''}${esc(stopName(s))}</b></span></button>${segment}`;
  }).join('');
  view.innerHTML=`<header class="explorer-header"><button type="button" class="btn" id="backCompare">← 코스 비교</button><h1>${current?esc(current)+'안':'저장 코스'} · 지도 탐색</h1><nav aria-label="비교할 코스">${tabs}</nav>${plans.length&&!plans.some(a=>a.안id==='B')?'<span class="note">B안 아직 없음</span>':''}</header>
    <div class="explorer-body"><nav class="explorer-list" aria-label="방문 순서"><h2>방문 순서</h2><p class="walk-caution-summary" id="walkCautionSummary" hidden></p>${list}</nav>
    <div class="explorer-map"><div id="mapbox"></div><div class="meal-legend" id="mealLegend" hidden></div><button type="button" class="meal-open" id="mealOpen" hidden><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 6h11M9 12h11M9 18h11M4 6h.01M4 12h.01M4 18h.01"/></svg>저녁 후보 <span id="mealOpenCount"></span></button><details class="map-help" id="mapHelp"><summary><span aria-hidden="true">ⓘ</span> 지도 읽는 법</summary><div class="map-help-body"><ul><li>장소 점은 시설·권역의 대표 위치예요. 입구와 다를 수 있어요.</li><li>선은 코스를 이해하기 쉽게 정리한 동선이라 실제 걷는 길과 다를 수 있어요.</li><li>이동 시간은 원본 자료 기준이에요. 실제 길찾기는 구간의 '자세히'에서 지도 앱으로 열어요.</li><li>구간 칩 색: 초록 15분 이하 · 주황 20분까지 주의 · 빨강 20분 넘음(대중교통 확인).</li></ul><div id="mapHelpExtra"></div></div></details></div>
    <aside class="place-panel" id="placePanel" aria-label="선택한 장소 설명" aria-live="polite" hidden></aside></div>`;
  view.hidden=false;view.classList.remove('place-open');document.body.classList.add('map-open');setView('map');
  주소기록(`#course/${encodeURIComponent(context.id||viewingId||'')}/map`);
  document.querySelector('.wrap').inert=true;document.querySelector('body > header').inert=true;
  $('backCompare').onclick=closeMap;
  view.querySelectorAll('[data-stop]').forEach(button=>button.onclick=()=>selectStop(Number(button.dataset.stop)));
  view.querySelectorAll('[data-play-segment]').forEach(button=>button.onclick=()=>mapController?.playLeg?.(Number(button.dataset.playSegment)));
  view.querySelectorAll('[data-explorer-plan]').forEach(button=>button.onclick=async()=>{
    if(button.dataset.explorerPlan===current)return;
    button.disabled=true;const version=mapVersion;
    try{
      const rec=await get('/api/plan/record?id='+encodeURIComponent(context.id)+'&안='+encodeURIComponent(button.dataset.explorerPlan));
      if(view.hidden||mapVersion!==version)return;
      showRecord(context.id,context.cond||{},rec);openMap(rec.요약.일정,{...context,rec});
    }catch{button.disabled=false;button.textContent='불러오기 재시도';}
  });
  if(context.id&&current){const a=document.createElement('a');a.className='btn';a.textContent='관광객 걷기 화면 미리보기 ↗';a.target='_blank';a.rel='noopener';a.href='/plan/walk?'+new URLSearchParams({id:context.id,안:current,버전:context.rec.버전});view.querySelector('.explorer-header').append(a);}
  if(지도수정가능(context))view.querySelector('.explorer-header').insertAdjacentHTML('beforeend',`<button type="button" class="btn primary map-edit-open" id="mapEditOpen" aria-expanded="false">${esc(current)}안 고치기</button>`);
  const editOpen=$('mapEditOpen');if(editOpen)editOpen.onclick=()=>view.classList.contains('edit-mode')?closeMapEdit():openMapEdit();
  $('backCompare').focus();draw(explorerStops);
}
// 12/04 ⑬-2: 큰 지도 안에서 바로 고치기. 오른쪽 칸을 '장소 설명' ↔ '고치기'로 바꿔 쓴다(코스 화면과 같은 양식, id 접두 'map-').
function 지도수정가능(context){
  const rec=context?.rec;if(!rec?.수정대상||!context.id)return false;
  const 안=(rec.정리?.안||[]).find(a=>a.안id===rec.안id);
  if(안&&rec.버전!==안.버전)return false;  // 이전 버전은 고치지 않는다
  return !(기획표시.먼저보기(last)&&last.시험id===context.id);  // AI 검사가 끝나기 전에는 고치지 않는다
}
let mapEditJob=0;
function openMapEdit(prefill={}){
  const view=$('mapView'),panel=$('placePanel'),context=mealContext,rec=context.rec;if(!view||!panel||!rec)return;
  mealRequest++;if(mealPreview){mealPreview=null;draw(explorerStops);}
  selectedStop=null;view.querySelectorAll('[data-stop]').forEach(b=>b.setAttribute('aria-pressed','false'));mealLegend(null);
  view.classList.remove('meal-mode','meal-folded');view.classList.add('place-open','edit-mode');panel.classList.remove('meal-wide');panel.hidden=false;
  panel.setAttribute('aria-label',`${rec.안id}안 고치기`);
  panel.innerHTML=`<button type="button" class="panel-close" data-place-close aria-label="고치기 닫기"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg></button><p class="eyebrow">${esc(rec.안id)}안 · v${esc(rec.버전)}</p><h2>${esc(rec.안id)}안 고치기</h2><p class="map-edit-lead">고칠 곳을 고르고 바꿀 내용을 적으면, AI가 새 버전을 만들어 이 지도에 다시 그려요.</p><div id="mapEditRun" class="map-edit-run" role="status" hidden></div><div id="mapEditBody">${코스편집.화면(rec,false,'map-')}</div>`;
  panel.querySelector('[data-place-close]').onclick=closeMapEdit;
  코스편집.연결(panel,rec,payload=>submitMapEdit(payload,context));
  const form=panel.querySelector('form.course-editor');
  if(form&&prefill.칸ID){form.querySelectorAll('input[name="editStop"]').forEach(x=>{x.checked=!x.disabled&&prefill.칸ID.includes(x.value);});}
  const text=$('map-editText');if(text&&prefill.글)text.value=prefill.글;
  form?.dispatchEvent(new Event('change',{bubbles:true}));
  if(prefill.고칠점)panel.querySelector('.map-edit-lead').innerHTML=`<b>고칠 점</b> ${esc(prefill.고칠점)}`;
  $('mapEditOpen')?.setAttribute('aria-expanded','true');panel.scrollTop=0;text?.focus();
}
function closeMapEdit(){
  const view=$('mapView'),panel=$('placePanel');if(!view||!panel)return;
  panel.hidden=true;view.classList.remove('place-open','edit-mode');
  const open=$('mapEditOpen');open?.setAttribute('aria-expanded','false');open?.focus();
}
// 보낸 뒤: 오른쪽 칸에 진행 줄 → 3초마다 확인 → 끝나면 새 버전으로 지도를 다시 그리고 바뀐 점 한 줄. 멈추면 이유와 양식을 다시 보여 준다.
async function submitMapEdit(payload,context){
  const r=await post('/api/plan/revise',payload);
  const job=++mapEditJob;runClosed=null;showProgress(r);
  const paint=p=>{const run=$('mapEditRun'),body=$('mapEditBody');if(!run)return;
    run.hidden=false;run.className='map-edit-run '+(p.상태==='진행중'?'on':'stop');run.innerHTML=기획표시.작업줄(p);run.querySelector('.run-acts')?.remove();
    run.querySelectorAll('[data-since]').forEach(x=>x.textContent=걸린(x.dataset.since));
    if(body)body.hidden=p.상태==='진행중';};
  paint(r);
  for(;;){
    await 잠깐(3000);
    if(job!==mapEditJob)return;
    if($('mapView')?.hidden){watch(r.기획id);return;}  // 지도를 닫았으면 코스 화면의 진행 표시가 이어받는다
    let p;try{p=await get('/api/plan/status?id='+encodeURIComponent(r.기획id));}catch{continue;}
    if(job!==mapEditJob||$('mapView')?.hidden)continue;
    showProgress(p);paint(p);
    if(p.상태==='진행중')continue;
    if(p.상태!=='완료'){const b=$('map-editSubmit');if(b)b.disabled=false;$('mapEditOpen')?.classList.remove('working');return;}
    let next;try{next=await get('/api/plan/record?id='+encodeURIComponent(context.id)+'&안='+encodeURIComponent(context.rec.안id));}
    catch(e){const run=$('mapEditRun');if(run)run.textContent='새 버전을 불러오지 못했어요. 코스 비교로 돌아가 다시 열어 주세요.';return;}
    if(job!==mapEditJob||$('mapView')?.hidden)return;
    const 줄=기획표시.바뀐점({일정:context.rec.요약?.일정},{일정:next.요약?.일정,안id:next.안id});
    showRecord(context.id,context.cond||{},next);openMap(next.요약.일정,{...context,rec:next});openMapEdit();
    const run=$('mapEditRun');
    if(run){run.hidden=false;run.className='map-edit-run done';run.innerHTML=`<b>새 버전 v${esc(next.버전)}으로 고쳤어요</b>${줄.map(t=>`<p>${esc(t)}</p>`).join('')}<p class="note">지도와 방문 순서가 새 코스로 바뀌었어요. 마음에 안 들면 코스 화면에서 이전 초안으로 되돌릴 수 있어요.</p>`;}
    return;
  }
}
function selectStop(number,fromMap=false){
  if(mealPreview){mealRequest++;mealPreview=null;draw(explorerStops);}
  const stop=explorerStops.find(s=>s.순번===number);if(!stop)return;
  selectedStop=number;
  const view=$('mapView'),panel=$('placePanel');view.classList.add('place-open');view.classList.remove('edit-mode');panel.hidden=false;
  panel.setAttribute?.('aria-label','선택한 장소 설명');view.querySelector?.('#mapEditOpen')?.setAttribute?.('aria-expanded','false');
  const draftKey=mealContext.id+'|'+(mealContext.rec?.안id||'')+'|'+stop.칸ID;
  if(mealDraft[draftKey])stop.임시선택=mealDraft[draftKey];else delete stop.임시선택;
  const idx=explorerStops.indexOf(stop),next=explorerStops[idx+1];
  stop.다음일정=next&&next.일차===stop.일차?(next.장소명||stopName(next)):null;stop.다음일정표시=stop.다음일정?stopName(next):null;
  panel.innerHTML=기획표시.장소패널(stop);
  const dinnerReview=stop.시간칸==='저녁'&&!!stop.식사권역&&(stop.식당후보||[]).length>0;
  panel.classList?.toggle('meal-wide',dinnerReview);
  view.classList[dinnerReview?'add':'remove']('meal-mode');view.classList.remove('meal-folded');
  if(!dinnerReview){mealLegend(null);const open=$('mealOpen');if(open?.id==='mealOpen')open.hidden=true;}
  bindMealReview(stop,number,draftKey);
  view.querySelectorAll('[data-stop]').forEach(button=>button.setAttribute('aria-pressed',String(Number(button.dataset.stop)===number)));
  panel.querySelector('[data-place-close]').onclick=closePlacePanel(number);
  const report=panel.querySelector('[data-place-report]');
  if(report)report.onsubmit=async e=>{e.preventDefault();const msg=report.querySelector('[data-report-msg]');
    try{const r=await post('/api/place-review/report',{장소명:stop.장소명,내용:report.내용.value});msg.textContent=r.안내;report.내용.value='';}
    catch(err){msg.textContent=err.message;}};
  panel.querySelectorAll('[data-explore-candidate]').forEach(button=>button.onclick=()=>showCandidate(number,Number(button.dataset.exploreCandidate)));
  const redraw=panel.querySelector('[data-lunch-redraw]');
  if(redraw)redraw.onclick=()=>redrawLunch(number);
  const tourist=panel.querySelector('#mealTouristPreview');
  if(tourist)tourist.onclick=()=>showTouristPreview(number);
  if(!fromMap)mapController?.selectStop?.(number,{notify:false});
}
function activeMeals(stop){
  const all=stop.식당후보||[],ok=n=>all.some(c=>c.장소명===n);
  const base=(stop.저장후보||[]).length?stop.저장후보:(stop.제안후보||[]);
  return (Array.isArray(stop.임시선택)?stop.임시선택:base).filter(ok);
}
function closePlacePanel(number){
  return ()=>{const view=$('mapView'),panel=$('placePanel');mealRequest++;if(mealPreview){mealPreview=null;draw(explorerStops);}
    panel.hidden=true;view.classList.remove('place-open','meal-mode','meal-folded','edit-mode');mealLegend(null);view.querySelector(`[data-stop="${number}"]`)?.focus();};
}
// 2단계 저녁 후보 검토: 직원은 빼기·순서 바꾸기·다시 넣기만 한다. 임시 순서는 mealDraft에 두고 저장 때만 서버에 보낸다.
// 12/03: 같은 수정 칸을 큰 지도(오른쪽 패널)와 비교표 저녁 줄(펼침 칸) 두 곳에서 쓴다. 다른 점은 ui로만 넘긴다.
function mapMealUI(stop,number){
  const panel=$('placePanel');
  return {panel,map:true,html:()=>기획표시.장소패널(stop),after:()=>{panel.querySelector('[data-place-close]').onclick=closePlacePanel(number);},
    onRow:(i,name,row,list)=>{stop.선택후보=name;list.querySelectorAll('.meal-row').forEach(r=>r.classList.toggle('sel',r===row));mealLegend(stop);showCandidate(number,i);},
    save:()=>saveMealBundle(number),retime:()=>openRetime(stop)};
}
function bindMealReview(stop,number,draftKey,ui=mapMealUI(stop,number)){
  const panel=ui.panel,list=panel.querySelector('#mealRows');if(!list?.querySelectorAll)return;
  const all=stop.식당후보||[],nameAt=i=>all[Number(i)]?.장소명;
  const rerender=(focusIndex,lifted)=>{
    const keep=panel.scrollTop;panel.innerHTML=ui.html();
    ui.after?.();bindMealReview(stop,number,draftKey,ui);panel.scrollTop=keep;
    if(focusIndex!=null){const g=panel.querySelector(`[data-meal-grip="${focusIndex}"]`);g?.focus();if(lifted)g?.closest('.meal-row')?.classList.add('lifted');}
  };
  const apply=(names,focusIndex,lifted)=>{mealDraft[draftKey]=names;stop.임시선택=names;rerender(focusIndex,lifted);};
  const say=t=>{const m=panel.querySelector('#bundleMessage');if(m)m.textContent=t;};
  list.querySelectorAll('[data-meal-row]').forEach(row=>{
    const i=Number(row.dataset.mealRow),name=nameAt(i);
    row.onclick=e=>{if(e.target.closest('button'))return;ui.onRow(i,name,row,list);};
    row.ondragstart=e=>{row.classList.add('dragging');e.dataTransfer.effectAllowed='move';e.dataTransfer.setData('text/plain',String(i));};
    row.ondragend=()=>row.classList.remove('dragging');
    row.ondragover=e=>{e.preventDefault();row.classList.add('over');};
    row.ondragleave=()=>row.classList.remove('over');
    row.ondrop=e=>{e.preventDefault();row.classList.remove('over');const from=nameAt(e.dataTransfer.getData('text/plain'));
      if(!from||from===name)return;const names=activeMeals(stop).filter(n=>n!==from);names.splice(names.indexOf(name),0,from);apply(names);};
  });
  list.querySelectorAll('[data-meal-grip]').forEach(g=>g.onkeydown=e=>{
    const i=Number(g.dataset.mealGrip),name=nameAt(i),row=g.closest('.meal-row');
    if(e.key===' '||e.key==='Enter'){e.preventDefault();const up=!row.classList.contains('lifted');row.classList.toggle('lifted',up);say(up?'위아래 화살표로 옮기고 스페이스로 내려놓으세요.':'순서를 옮겼어요.');return;}
    if(row.classList.contains('lifted')&&(e.key==='ArrowUp'||e.key==='ArrowDown')){e.preventDefault();const names=activeMeals(stop),k=names.indexOf(name),t=k+(e.key==='ArrowUp'?-1:1);
      if(t<0||t>=names.length)return;names.splice(k,1);names.splice(t,0,name);apply(names,i,true);}
  });
  list.querySelectorAll('[data-meal-remove]').forEach(b=>b.onclick=()=>{
    const name=nameAt(b.dataset.mealRemove),names=activeMeals(stop),isChicken=n=>{const x=all.find(y=>y.장소명===n);return !!(x?.치킨&&!x.구역형);};
    if(isChicken(name)&&names.filter(isChicken).length<=1){say('치킨 후보는 1곳 이상 있어야 해요.');return;}
    apply(names.filter(n=>n!==name));
  });
  panel.querySelectorAll('[data-meal-restore]').forEach(b=>b.onclick=()=>apply([...activeMeals(stop),nameAt(b.dataset.mealRestore)]));
  panel.querySelectorAll('[data-meal-trim]').forEach(b=>b.onclick=()=>{
    const drop=b.dataset.mealTrim.split(',').map(nameAt);apply(activeMeals(stop).filter(n=>!drop.includes(n)));
    say('먼 후보를 뺐어요. 확인한 뒤 변경 저장을 눌러 주세요.');
  });
  const reset=panel.querySelector('#mealBundleReset');
  if(reset)reset.onclick=()=>{delete mealDraft[draftKey];delete stop.임시선택;rerender();};
  const save=panel.querySelector('#mealBundleSave');
  if(save)save.onclick=()=>ui.save();
  panel.querySelectorAll('[data-meal-suggest]').forEach(suggest=>{
    suggest.onclick=()=>{
      const list=(stop.제안후보||[]).filter(n=>all.some(c=>c.장소명===n));apply(list);
      const bad=list.every(n=>(all.find(c=>c.장소명===n)?.오류||[]).length);
      say(bad?'자동 추천으로 바꿨지만 자동 추천도 같은 일정 문제가 있어요. 일정 시간 조정을 함께 검토해 주세요.':'자동 추천으로 바꿨어요. 확인한 뒤 변경 저장을 눌러 주세요.');
    };
  });
  const retime=panel.querySelector('[data-meal-retime]');
  if(retime)retime.onclick=()=>ui.retime();
  if(!ui.map)return;
  autoFillTravel(stop,number,rerender);
  mealLegend(stop);
  const view=$('mapView'),open=$('mealOpen');
  const fold=f=>{view.classList.toggle('meal-folded',f);if(open){open.hidden=!f;$('mealOpenCount').textContent=activeMeals(stop).length;}(f?open:panel.querySelector('[data-meal-collapse]'))?.focus();};
  const collapse=panel.querySelector('[data-meal-collapse]');if(collapse)collapse.onclick=()=>fold(true);
  if(open)open.onclick=()=>fold(false);
}
// 일정 문제는 식당이 아니라 시각을 바꿔야 풀린다: 기존 코스 수정 요청 양식을 저녁 칸으로 미리 채워 연다.
function openRetime(stop){
  const 글=`저녁 후보 식당에서 앞뒤 일정까지 이동이 길거나 다음 일정(${stop.다음일정표시||'다음 일정'})까지 시간이 부족해요. 저녁 시간을 앞당기거나 다음 일정 시작을 늦춰 이동 시간을 확보하고, 가능하면 저녁을 앞뒤 일정 사이 지역으로 옮겨 걷는 시간이 20분 안에 들도록 조정해 주세요.`;
  if($('mapEditOpen')&&!$('mapView')?.hidden){openMapEdit({칸ID:[stop.칸ID],글,고칠점:'저녁 앞뒤 이동 시간이 부족해요.'});return;}
  closeMap();
  const form=$('courseEdit');if(!form)return;
  const box=form.closest('details');if(box)box.open=true;
  const target=form.querySelector(`input[name="editStop"][value="${CSS.escape(stop.칸ID||'')}"]`);
  if(target&&!target.disabled){target.checked=true;target.dispatchEvent(new Event('change',{bubbles:true}));}
  const text=$('editText');
  if(text){text.value=글;text.dispatchEvent(new Event('input',{bubbles:true}));}
  (box||form).scrollIntoView({behavior:'smooth',block:'start'});text?.focus({preventScroll:true});
}
// 지도에서 '걷기 긴 구간'의 '이 구간 고치기': 수정 칸을 열고 두 장소와 요청 글을 미리 채운다. AI 수정은 직원이 '수정하기'를 눌러야 시작한다.
function openWalkFix(from,to,stage,button){
  const 글=`${stopName(from||{})} → ${stopName(to||{})} 사이를 걸으면 약 ${stage.분}분이라 길어요. 걷는 시간이 20분 안에 들도록 가까운 곳으로 바꾸거나 순서를 조정해 주세요.`;
  if($('mapEditOpen')){openMapEdit({칸ID:[from?.칸ID,to?.칸ID].filter(Boolean),글,고칠점:`${stopName(from||{})} → ${stopName(to||{})} 도보 약 ${stage.분}분`});return;}
  if(!$('courseEdit')){if(button){button.disabled=true;button.textContent='AI 검사가 끝나면 고칠 수 있어요';}return;}
  const 안=$('mapView')?.querySelector('.explorer-plan.active')?.dataset.explorerPlan;
  closeMap();
  // A·B 비교 화면에는 안마다 '코스 수정하기'(data-edit-plan)가 있고, 한 안만 볼 때는 data-open-edit가 있다.
  if($('panel-수정')?.hidden){const main=$('main');(안&&main?.querySelector(`[data-edit-plan="${CSS.escape(안)}"]`)||main?.querySelector('[data-open-edit]'))?.click();}
  const form=$('courseEdit');if(!form)return;
  form.querySelectorAll('input[name="editStop"]').forEach(x=>{x.checked=false;});
  for(const stop of [from,to]){
    const target=form.querySelector(`input[name="editStop"][value="${CSS.escape(stop?.칸ID||'')}"]`);
    if(target&&!target.disabled)target.checked=true;
  }
  const text=$('editText');
  if(text)text.value=글;
  form.dispatchEvent(new Event('change',{bubbles:true}));
  form.scrollIntoView({behavior:'smooth',block:'start'});text?.focus({preventScroll:true});
}
// 2단계 ①: 이동시간이 비어 있는 후보만 열 때 한 번씩 계산을 요청한다(서버의 경로보완 → 저장 창구).
// 배포판은 서버가 외부 계산을 끄므로 같은 요청이 저장된 값만 돌려준다.
function autoFillTravel(stop,number,rerender){
  const rec=mealContext.rec;if(!rec||stop._자동계산중)return;
  stop._자동시도=stop._자동시도||new Set();
  const names=activeMeals(stop).filter(n=>{const c=(stop.식당후보||[]).find(x=>x.장소명===n);
    return c&&c.좌표&&!stop._자동시도.has(n)&&(c.후보이동||[]).some(l=>!Number.isFinite(l.분));});
  if(!names.length)return;
  stop._자동계산중=true;const context=mealContext;
  (async()=>{
    for(const [k,name] of names.entries()){
      stop._자동시도.add(name);
      const msg=$('bundleMessage');if(msg)msg.textContent=`이동시간을 자동으로 계산하는 중… (${k+1}/${names.length})`;
      try{
        const report=await post('/api/plan/meal/preview',{시험id:context.id,안id:rec.안id,기준버전:rec.버전,칸ID:stop.칸ID,장소명:name});
        if(context!==mealContext||$('mapView').hidden)return;
        const i=(stop.식당후보||[]).findIndex(c=>c.장소명===name);
        if(i>=0)stop.식당후보[i]={...stop.식당후보[i],후보이동:report.후보이동,오류:report.오류,확인필요:report.확인필요,분류:report.분류,상태:report.상태};
      }catch{}
    }
    stop._자동계산중=false;
    if(context===mealContext&&selectedStop===number&&!$('mapView').hidden)rerender();
  })();
}
// 지도 위 안내 상자: 선택한(기본은 가장 먼) 후보를 고른 관광객의 길과 구간 시간.
function mealLegend(stop){
  const box=$('mealLegend');if(box?.id!=='mealLegend')return;
  const html=stop?기획표시.저녁길안내(stop):'';box.innerHTML=html;box.hidden=!html;
}
// 점심 '다시 뽑기': 새 버전을 만들고(이전 버전 보존) 새 랜덤 후보를 다시 불러온다.
async function redrawLunch(number){
  const stop=explorerStops.find(s=>s.순번===number),context=mealContext,rec=context.rec,msg=$('lunchRedrawMessage');
  const button=document.querySelector('[data-lunch-redraw]');if(!rec||!stop)return;
  const request=++mealRequest;if(button)button.disabled=true;if(msg)msg.textContent='점심 후보를 다시 뽑는 중…';
  try{
    await post('/api/plan/meal/bundle',{시험id:context.id,안id:rec.안id,기준버전:rec.버전,칸ID:stop.칸ID,다시뽑기:true});
    if(context!==mealContext||request!==mealRequest||$('mapView').hidden)return;
    const next=await get('/api/plan/record?id='+encodeURIComponent(context.id)+'&안='+encodeURIComponent(rec.안id));
    if(context!==mealContext||request!==mealRequest||$('mapView').hidden)return;
    showRecord(context.id,context.cond||{},next);openMap(next.요약.일정,{...context,rec:next});selectStop(number);
    const m=$('lunchRedrawMessage');if(m)m.textContent=`다시 뽑았어요 · ${next.안id}안 v${next.버전}`;
  }catch(e){if(msg?.isConnected){msg.textContent=e.message;if(button)button.disabled=false;}}
}
// 저장 전 점검(큰 지도·비교표 공통): 2곳 이상, 치킨 1곳 이상. 확인이 남은 후보가 있으면 서버에 '미확인 동의'를 함께 보낸다.
function 저녁저장점검(stop,names){
  const all=stop.식당후보||[],pick=n=>all.find(c=>c.장소명===n)||{};
  if(names.length<2)return {막힘:'관광객이 고를 후보를 2곳 이상 남겨 주세요.'};
  if(!names.some(n=>pick(n).치킨&&!pick(n).구역형))return {막힘:'치킨 후보를 1곳 이상 다시 넣어 주세요.'};
  return {확인남음:names.some(n=>(pick(n).오류||[]).length||(pick(n).확인필요||[]).length)};
}
async function saveMealBundle(number){
  const stop=explorerStops.find(s=>s.순번===number),context=mealContext,rec=context.rec;
  const panel=$('placePanel'),msg=panel?.querySelector('#bundleMessage'),button=panel?.querySelector('#mealBundleSave');if(!rec||!stop||!msg)return;
  const names=activeMeals(stop),{막힘,확인남음}=저녁저장점검(stop,names);
  if(막힘){msg.textContent=막힘;return;}
  const request=++mealRequest;button.disabled=true;msg.textContent=`후보 ${names.length}곳의 이동시간·운영 정보를 확인하는 중… 처음 조회하는 후보가 있으면 수십 초 걸릴 수 있어요.`;
  try{
    await post('/api/plan/meal/bundle',{시험id:context.id,안id:rec.안id,기준버전:rec.버전,칸ID:stop.칸ID,
      후보:names,미확인동의:확인남음});
    delete mealDraft[context.id+'|'+rec.안id+'|'+stop.칸ID];
    if(context!==mealContext||request!==mealRequest||$('mapView').hidden)return;
    const next=await get('/api/plan/record?id='+encodeURIComponent(context.id)+'&안='+encodeURIComponent(rec.안id));
    if(context!==mealContext||request!==mealRequest||$('mapView').hidden)return;
    showRecord(context.id,context.cond||{},next);openMap(next.요약.일정,{...context,rec:next});selectStop(number);
    $('placePanel').querySelector('#bundleMessage').textContent=`저장했어요 · 후보 ${names.length}곳 · ${next.안id}안 v${next.버전}`;
  }catch(e){if(msg.isConnected){msg.textContent=e.message;button.disabled=false;}}
}
async function showTouristPreview(number){
  const stop=explorerStops.find(s=>s.순번===number),context=mealContext,rec=context.rec,request=++mealRequest;
  const panel=$('candidatePreview');if(!rec||!stop||!panel)return;
  panel.textContent='저장된 관광객 후보 묶음을 불러오는 중…';
  try{
    const bundle=await get('/api/plan/meal/options?id='+encodeURIComponent(context.id)+'&안='+encodeURIComponent(rec.안id)+'&버전='+rec.버전);
    if(context!==mealContext||request!==mealRequest||selectedStop!==number||$('mapView').hidden)return;
    const pack=bundle.식사묶음.find(p=>p.칸ID===stop.칸ID);
    if(!pack)throw Error('현재 동선에 맞는 후보 자료를 보완해 주세요.');
    const session=코스지도모델.personalMeals(bundle,window.localStorage,{preview:true});
    const render=()=>{
      const state=session.snapshot();mealPreview={number};draw(state.일정);
      const chosen=pack.후보.find(c=>c.장소명===state.선택[stop.칸ID]);
      panel.innerHTML=`<h4>관광객 화면 미리보기 · 시연용 (QR 연결 전)</h4><p class="note">이예진님 QR 페이지를 대신하는 페이지가 아닙니다. 저장한 후보와 개인 지도 연결 동작만 확인합니다. ${pack.공개준비?'운영·이동 자료의 코드 점검을 충족했습니다.':'현재는 방문일·시각·운영 등 확인이 남은 초안입니다. 관광객 공개 준비 중입니다.'}</p><p>이 기기의 미리보기 선택: <b>${esc(state.선택[stop.칸ID]||'아직 선택하지 않음')}</b></p>
        ${기획표시.개인식사안내(chosen)}${pack.후보.map((c,i)=>`<button type="button" class="candidate-choice" data-personal-meal="${i}" aria-pressed="${state.선택[stop.칸ID]===c.장소명}" ${(c.오류||[]).length?'disabled':''}>${esc(c.이름)}${state.선택[stop.칸ID]===c.장소명?' · 선택됨':''}</button><p class="note">${esc([...(c.오류||[]),...(c.확인필요||[])].join(' · '))}</p>`).join('')}
        <p class="note">개인 선택만 이 브라우저에 저장됩니다. 공통 코스·다른 관광객·직원의 후보 묶음은 변경되지 않습니다. 실제 관광객 선택과 미리보기 저장은 분리됩니다.</p><button type="button" class="btn" id="personalClear">개인 선택 초기화</button><button type="button" class="btn" id="personalClose">직원 후보 구성으로 돌아가기</button><p id="personalMessage" role="status"></p>`;
      panel.querySelectorAll('[data-personal-meal]').forEach(b=>b.onclick=()=>{
        try{session.select(stop.칸ID,pack.후보[Number(b.dataset.personalMeal)].장소명);render();}
        catch(e){$('personalMessage').textContent=e.message;}
      });
      $('personalClear').onclick=()=>{try{session.clear(stop.칸ID);render();}catch(e){$('personalMessage').textContent=e.message;}};
      $('personalClose').onclick=()=>selectStop(number,true);
    };render();
  }catch(e){if(request===mealRequest&&panel.isConnected)panel.textContent=e.message;}
}
async function showCandidate(number,index){
  const stop=explorerStops.find(s=>s.순번===number),candidate=stop?.식당후보?.[index];if(!candidate)return;
  if(selectedStop!==number)selectStop(number,true);
  const panel=$('candidatePreview'),rec=mealContext.rec,request=++mealRequest;
  if(mealPreview){mealPreview=null;draw(explorerStops);}
  if(!rec||!candidate.장소명){if(panel)panel.textContent='기획 기록이 있는 최신 코스에서 후보를 비교해 주세요.';return;}
  panel.textContent='앞뒤 경로와 영업 조건을 비교하는 중…';
  const value={시험id:mealContext.id,안id:rec.안id,기준버전:rec.버전,칸ID:stop.칸ID,장소명:candidate.장소명};
  try{
    const report=await post('/api/plan/meal/preview',value);
    if(request!==mealRequest||selectedStop!==number||$('mapView').hidden)return;
    mealPreview={number,report};panel.innerHTML=기획표시.식사비교(report);
    if(report.권역반경m)panel.insertAdjacentHTML('afterbegin',`<p class="note">기존 식사 기준점 반경 ${Number(report.권역반경m)}m 안에서 비교하는 초안 기준입니다. 권역·다른 일정은 자동 확장하지 않습니다.</p>`);
    if(report.좌표)draw(코스지도모델.candidateStops(explorerStops,number,report));
    $('mealCancel').onclick=()=>{mealRequest++;mealPreview=null;draw(explorerStops);selectStop(number,true);};
  }catch(e){if(request===mealRequest&&panel.isConnected)panel.textContent=e.message;}
}
function draw(stops){
  for(const s of stops){
    const name=$('mapView')?.querySelector(`[data-stop="${Number(s.순번)}"] b`);
    if(name)name.innerHTML=(기획표시.치킨장소(stopName(s))?기획표시.닭:'')+esc(stopName(s));
  }
  const version=++mapVersion;mapController?.destroy();mapController=null;
  const box=$('mapbox');box.innerHTML='<p class="note">큰 지도를 불러오는 중…</p>';
  import('/plan/kakao-map.js').then(m=>{
    if(version!==mapVersion)return null;
    return m.mount(box,stops,{externalDetails:true,planner:true,onSelect:(number,event)=>{
      selectStop(number,true);
      if(event?.playback){$('placePanel').hidden=true;$('mapView').classList.remove('place-open');}
    },onCandidate:showCandidate});
  }).then(controller=>{
    if(!controller)return;if(version!==mapVersion){controller.destroy();return;}
    mapController=controller;if(selectedStop!==null)controller.selectStop?.(selectedStop,{notify:false});
    const extra=$('mapHelpExtra');if(extra)extra.replaceChildren(...box.querySelectorAll('.free-route-legend,[data-map-status]'));
    const cautions=[];
    for(const node of $('mapView').querySelectorAll('[data-route-time]')){
      const leg=controller.routes?.find(leg=>leg.from===Number(node.dataset.routeTime));
      if(!leg){const i=stops.findIndex(x=>x.순번===Number(node.dataset.routeTime));node.textContent=코스지도모델.legFallbackLabel(stops[i],stops[i+1]);continue;}
      const bus=leg.mode==='transit'||leg.mode==='ride';
      const alt=bus?코스지도모델.timeLabel(leg.walkSeconds):leg.transitSeconds?'대중교통 약 '+Math.round(leg.transitSeconds/60)+'분':'대중교통 자료 없음';
      const stage=코스지도모델.walkStage(leg);
      if(stage){const i=stops.findIndex(x=>x.순번===leg.from);cautions.push({stage,from:stops[i],to:stops[i+1]});}
      const level=stage?(stage.단계==='주의'?'caution':'over'):'ok';
      node.className=`leg-chip ${bus?'transit':'foot'} ${level}`;node.textContent=코스지도모델.legTimeLabel(leg);
      const altBox=$('mapView').querySelector(`[data-leg-alt="${leg.from}"]`);if(altBox)altBox.textContent=(bus?'걸으면 ':'다른 방법 · ')+alt;
      const flag=$('mapView').querySelector(`[data-leg-flag="${leg.from}"]`);
      if(flag){flag.hidden=!stage;flag.className='leg-flag '+level;flag.innerHTML=stage?`<small>${esc(stage.단계==='주의'?'15~20분 · 주의':'20분 넘음 · 대중교통 확인')}</small><button type="button" class="walk-fix" data-walk-fix="${leg.from}">이 구간 고치기</button>`:'';}
      // 12/04 ⑬-2: 버튼을 누르면 지도 안 오른쪽 '고치기' 칸이 이 두 곳·요청 글로 미리 채워져 열린다(수정하기는 직원이 누름).
      const fix=flag?.querySelector('[data-walk-fix]');
      if(fix){const i=stops.findIndex(x=>x.순번===leg.from);fix.onclick=e=>{e.stopPropagation();openWalkFix(stops[i],stops[i+1],stage,fix);};}
      const t=leg.transport||{};node.title=[t.노선,t.출처,t.기준요일,t.기준출발시각,t.확인일,t.비고].filter(Boolean).join(' · ');
    }
    const summary=$('walkCautionSummary');
    if(summary&&cautions.length){
      // 원인(어느 구간이 몇 분)과 다음 행동을 함께 보여 준다.
      // 12/04 ⑬-2: 요약은 한 줄 + 구간 이름 버튼(누르면 그 구간으로). 자세한 말은 구간 쪽에만 둔다.
      summary.innerHTML=`<b>걷기 긴 구간 ${cautions.length}곳</b>`+cautions.map(c=>`<button type="button" class="caution-jump ${c.stage.단계==='주의'?'caution':'over'}" data-jump-leg="${c.from?.순번}">${esc(stopName(c.from||{}))} → ${esc(stopName(c.to||{}))} · ${c.stage.분}분</button>`).join('');
      summary.hidden=false;
      summary.querySelectorAll('[data-jump-leg]').forEach(b=>b.onclick=()=>{const leg=$('leg-'+b.dataset.jumpLeg);leg?.scrollIntoView({behavior:'smooth',block:'center'});leg?.querySelector('[data-walk-fix]')?.focus({preventScroll:true});});
    }
    for(const button of $('mapView').querySelectorAll('[data-play-segment]')){
      const leg=controller.routes?.find(leg=>leg.from===Number(button.dataset.playSegment));button.disabled=!leg;
      if(leg)button.textContent=leg.mode==='transit'?'이동 안내':'구간 재생';
    }
  }).catch(()=>{if(version===mapVersion)box.innerHTML='<p class="note">지도를 불러오지 못했습니다. 왼쪽 일정과 장소 설명은 계속 볼 수 있습니다.</p>';});
}

// ---------- 시작 ----------
$('newBtn').onclick=()=>newForm();
$('runChip').onclick=()=>{if(last&&last.상태==='완료'&&last.시험id&&runDone===last.기획id){runDone=null;loadList(last.시험id);}else openRun();};
$('historyBtn').onclick=()=>{$('historyPanel').hidden?showHistory():hideHistory();};
$('historyClose').onclick=()=>{hideHistory();$('historyBtn').focus();};
$('historyPanel').onscroll=e=>e.target.classList.toggle('scrolled',e.target.scrollTop>4);  // 내려 갔을 때만 탭 아래 옅은 그림자
document.addEventListener('keydown',event=>{if(event.key!=='Escape')return;
  if($('deleteDialog')?.open)return;  // 삭제 확인 창은 스스로 닫힌다(취소)
  if(savedPicked.size&&!$('historyPanel').hidden){savedPicked.clear();renderSaved();return;}  // 고른 것부터 풀고, 한 번 더 누르면 창을 닫는다
  if(!$('historyPanel').hidden){hideHistory();$('historyBtn').focus();return;}
  const close=document.querySelector('.edit-side:not([hidden]) [data-close-edit]');if(close)close.click();});
(async()=>{
  알림연결();
  경로복원=true;showLanding();경로복원=false;  // 새로고침한 주소(#)는 아래에서 따라간다
  const items=await loadList();
  let p=null;try{p=(await get('/api/plan/latest')).기획;}catch{}
  if(p&&p.상태==='진행중'){last=p;if(지금주소().length<=1||지금주소()==='#run'){openRun();watch(p.기획id);return;}watch(p.기획id);}
  if(지금주소().length>1)await 주소따라가기();  // 새로고침해도 진행 상황을 이어서 보여 줌
})();

}
