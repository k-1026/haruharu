(function(root){
  const esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const 빈구간예시='오전·오후의 빈 구간에 가까운 관광·산책을 보완하고 점심은 관광 동선 가까운 권역으로 잡아 주세요.';
  // 빈 구간을 채우려면 새 일정을 더해야 한다. '개별 일정'은 고른 칸만 바꿔서 AI가 수정불가로 멈춘다(12/01 실측).
  // '실내 관광을 늘려' 같은 말도 새 일정이 필요하다(12/01 실측: 점심 한 칸 범위로 보내 실패). '머무는 시간을 늘려'는 해당 없음.
  const 빈구간요청=t=>/빈 구간|빈 시간|채워|더해|보완|(관광|일정|장소|방문|산책|체험|볼거리)[^\n.]{0,6}(늘려|늘리)/.test(t||'');
  const 범위안내='관광을 늘리거나 빈 구간을 채우려면 새 일정을 더해야 해요. 수정 범위를 \'하루\'로 바꾸거나 수정 방식을 \'일정 추가\'로 골라 주세요.';
  function 요청값(rec,v){
    if(!(v.요청||'').trim())throw new Error('수정 요청을 적어 주세요.');
    if(v.요청.length>1000)throw new Error('수정 요청은 1000자 이내로 적어 주세요.');
    if(v.범위==='일정'&&!(v.칸ID||[]).length)throw new Error('바꿀 개별 일정을 선택해 주세요.');
    // 머무는 시간·식사 구성은 새 일정 없이 그 칸에서 끝나므로 막지 않는다.
    if(v.범위==='일정'&&['요청','교체','순서'].includes(v.작업||'요청')&&빈구간요청(v.요청))throw new Error(범위안내);
    if(v.작업==='체류시간'&&(!Number.isInteger(v.머무는분)||v.머무는분<5||v.머무는분>480))throw new Error('머무는 시간은 5~480분으로 입력해 주세요.');
    return {기획id:rec.기획id,안id:rec.안id,기준버전:rec.버전,요청:v.요청.trim(),수정:{...v,요청:undefined}};
  }
  const 예시=[['빈 시간 채우기',빈구간예시],['걷는 시간 줄이기','걷는 시간을 줄여 주세요.'],['실내 위주로','실내 관광 위주로 바꿔 주세요.'],['다른 곳으로','다른 장소로 바꿔 주세요.']];
  const 짧은이름=v=>String(v||'').split(/\s+[—–]\s+/)[0].replace(/^대구광역시\s*(중구|동구)\s*/,'');
  const 을를=w=>{const c=String(w||'').trim().slice(-1).charCodeAt(0);return c>=0xAC00&&c<=0xD7A3?((c-0xAC00)%28?'을':'를'):'을(를)';};
  function 화면(rec,이전=false,접두=''){
    // 12/04: 큰 지도 안 수정 칸에서도 같은 양식을 쓴다. 코스 화면 양식과 id가 겹치지 않게 접두(예 'map-')를 붙인다.
    const I=x=>esc(접두+x);
    if(!rec.수정대상)return '<p class="note">새 수정 화면을 불러오려면 서비스 서버를 다시 시작한 뒤 코스를 다시 열어 주세요.</p>';
    const days=[...new Set(rec.수정대상.map(r=>r.일차))];
    const 시간=new Map();days.forEach(d=>{let 점심뒤=false;rec.수정대상.filter(r=>r.일차===d).forEach(r=>{const t=r.시간칸||'';if(t==='점심')점심뒤=true;시간.set(r,['낮','낮오후','2일차오전'].includes(t)?(점심뒤||t==='낮오후'?'오후':'오전'):t);});});
    // 12/03 밤 2차(사용자: 한눈에 안 보이고 길고 많다): 한 화면에 ①어디를(작은 버튼) ②어떻게(짧은 글 칸) → 수정하기만.
    // 장소 지정·머무는 분·재방문 칸은 없앴다. 글로 적으면 AI가 반영한다(예: "약령시로 바꿔 주세요", "90분으로").
    const 줄=r=>`<label class="edit-target${r.수정가능?'':' edit-locked'}"${r.수정가능?'':' title="이 칸은 그대로 둬요"'}><input type="checkbox" name="editStop" value="${esc(r.칸ID)}" ${r.수정가능?'':'disabled'}><span class="et-slot" data-t="${esc(시간.get(r)||'')}">${esc(시간.get(r)||'')}</span><span class="et-name">${esc(짧은이름(r.장소명))}</span></label>`;
    return `<form id="${I('courseEdit')}" class="course-editor" data-pre="${esc(접두)}"><fieldset ${이전?'disabled':''}><legend class="sr-only">코스 수정 요청</legend>
      ${이전?'<p class="err">이전 버전은 수정할 수 없어요. 최신 코스로 돌아가 주세요.</p>':''}
      <div class="edit-step" role="group" aria-labelledby="${I('editPickTitle')}"><p class="edit-q" id="${I('editPickTitle')}"><i>1</i>어디를 고칠까요?</p>
      <div id="${I('editTargets')}" class="edit-targets">${days.map(d=>`<div class="edit-day">${days.length>1?`<h4>${esc(d)}일차</h4>`:''}${rec.수정대상.filter(r=>r.일차===d).map(줄).join('')}</div>`).join('')}</div>
      <p id="${I('editKeep')}" class="edit-keep" aria-live="polite"></p></div>
      <div class="edit-step"><label for="${I('editText')}" class="edit-q"><i>2</i>어떻게 바꿀까요?</label>
      <textarea id="${I('editText')}" maxlength="1000" rows="3" placeholder="예: 실내 위주로, 걷는 시간은 줄여 주세요."></textarea>
      <div class="edit-examples" aria-label="자주 쓰는 요청 (누르면 글 칸에 들어가요)">${예시.map(([짧게,t])=>`<button type="button" class="pill" data-edit-example="${esc(t)}">${esc(짧게)}</button>`).join('')}</div></div>
      <p id="${I('editHint')}" class="note edit-hint" aria-live="polite"></p>
      <button class="btn primary edit-submit" id="${I('editSubmit')}" type="submit">수정하기</button><p id="${I('editError')}" class="err" role="alert"></p>
      <p class="note edit-foot">마음에 안 들면 이전 초안으로 되돌릴 수 있어요.</p>
      </fieldset></form>`;
  }
  // 12/03 칸 줄이기(사용자: 누를 게 많고 겹친다, 고르기만으로는 원하는 방향이 없을 수 있다 → 글 칸이 주인공):
  // 수정 방식·범위·날짜 칸을 없애고 고른 것에서 정한다.
  //  범위: 안 고름=전체 · 고른 날의 수정 가능한 곳을 모두 고름=하루 · 아니면 일정. 빈 구간·관광 늘리기 글이면 새 일정이 필요해 고른 날 하루(여러 날이면 전체)로 넓힘.
  //  방식: 장소를 정하면 교체 · 분을 적으면 머무는 시간 · 아니면 자유 요청(AI가 글을 보고 바꾸기·빼기·더하기·순서를 정함).
  function 연결(container,rec,onSubmit){
    const form=container.querySelector('form.course-editor');if(!form)return;
    const pre=form.dataset?.pre||'',$=id=>form.querySelector('#'+pre+id);
    const 가능=rec.수정대상.filter(r=>r.수정가능);
    const 고른=()=>[...form.querySelectorAll('[name=editStop]:checked')].map(x=>x.value);
    function 값(){
      const 칸ID=고른(),요청=$('editText').value,장소=form.querySelector('[name=editPlace]:checked')?.value||'',분=($('editMinutes')?.value||'').trim();
      const 날=[...new Set(가능.filter(r=>칸ID.includes(r.칸ID)).map(r=>r.일차))];
      const 그날전부=날.length===1&&가능.filter(r=>r.일차===날[0]).every(r=>칸ID.includes(r.칸ID));
      const 작업=칸ID.length&&장소?'교체':칸ID.length&&분?'체류시간':'요청';
      let 범위=!칸ID.length?'전체':그날전부?'하루':'일정';
      if(범위==='일정'&&작업==='요청'&&빈구간요청(요청))범위=날.length===1?'하루':'전체';
      return {범위,일차:날[0]??가능[0]?.일차,작업,칸ID,요청,대체장소:작업==='교체'?장소:'',머무는분:분?Number(분):undefined,재방문허용:!!$('editRepeat')?.checked};
    }
    function 갱신(){
      const v=값(),이름=가능.filter(r=>v.칸ID.includes(r.칸ID)).map(r=>`${rec.수정대상.some(x=>x.일차!==r.일차)?r.일차+'일차 ':''}${짧은이름(r.장소명)}`);
      // 상태 한 줄: 무엇을 고치는지 같은 말투('~를 고쳐요')로. 안 고르면 전체라는 설명도 여기서만 한다.
      $('editKeep').dataset.picked=v.칸ID.length?'1':'';
      $('editKeep').textContent=!v.칸ID.length?'아무것도 안 고르면 코스 전체를 고쳐요.':v.범위==='일정'?`${이름.join(', ')}${을를(이름[이름.length-1])} 고쳐요.`
        :v.범위==='하루'?`${v.일차}일차 전체를 고쳐요.${그날말(v)}`:'새 일정이 필요해서 코스 전체를 고쳐요.';
      $('editText').placeholder=v.칸ID.length?`${이름.slice(0,2).join(', ')}${이름.length>2?' 등':을를(이름[Math.min(이름.length,2)-1])} 어떻게 바꿀까요? 예: 실내 관광지로 바꿔 주세요.`:'예: 실내 위주로, 걷는 시간은 줄여 주세요.';
    }
    const 그날말=v=>v.작업==='요청'&&빈구간요청(v.요청)&&v.칸ID.length<가능.filter(r=>r.일차===v.일차).length?' 빈 시간을 채우려면 새 일정이 필요해서요.':'';
    form.addEventListener('change',갱신);form.addEventListener('input',갱신);
    form.querySelectorAll('[data-edit-example]').forEach(b=>b.onclick=()=>{
      $('editText').value=[$('editText').value.trim(),b.dataset.editExample].filter(Boolean).join('\n');
      갱신();$('editText').focus();});
    form.onsubmit=async e=>{e.preventDefault();$('editError').textContent='';
      try{const v=값();
        const payload=요청값(rec,v);$('editSubmit').disabled=true;await onSubmit(payload);}
      catch(err){$('editError').textContent=err.message;$('editSubmit').disabled=false;}};
    갱신();
  }
  const api={화면,요청값,연결};if(typeof module!=='undefined'&&module.exports)module.exports=api;root.코스편집=api;
})(typeof globalThis!=='undefined'?globalThis:this);
