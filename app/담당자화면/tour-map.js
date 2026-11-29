import {mount} from './three-map.js';
const model=globalThis.코스지도모델,$=id=>document.getElementById(id);
const steps=model.tourSteps(JSON.parse($('tourData').textContent));
const days=[...new Set(steps.map(s=>s.일차))];
let controller=null,current=null,day=null,mountToken=0;
const backToken=new URL(location.href).searchParams.get('c');
$('tourBack').href=backToken?'/tour?c='+encodeURIComponent(backToken):'/plan/';
function button(text,onClick){const b=document.createElement('button');b.type='button';b.textContent=text;b.onclick=onClick;return b;}
function link(text,url){if(!url)return;const a=document.createElement('a');a.textContent=text;a.href=url;a.target='_blank';a.rel='noopener';$('tourDirections').append(a);}
function nextTour(step){return steps.find(s=>s.순번===step.nextTour)||steps.find(s=>s.순번>step.순번&&model.tourism(s));}
function showCard(step){
  current=step;
  const name=step.시간칸==='점심'?'점심 자유시간':step.시간칸==='저녁'?'저녁 자유시간':model.label(step);
  $('tourStep').textContent=`DAY ${step.일차} · ${step.시각||step.시간칸||'관광'} · ${step.순번}번째 일정`;
  $('tourTitle').textContent=name;
  $('tourMapLabel').textContent=`DAY ${step.일차} · ${name}`;
  $('tourDescription').textContent=step.시간칸==='점심'?
    `${step.자유권역?.이름||'주변'}에서 자유롭게 식사해요. 식당이나 재집결 장소를 지정하지 않아요.`:
    step.시간칸==='저녁'?'치킨을 포함한 저녁 후보를 참고하거나 다른 곳에서 자유롭게 식사하세요.':
    step.rest?'여유롭게 쉬어가는 시간이에요. 준비되면 다음 관광부터 둘러보세요.':'지도의 번호로 방문 순서를 살펴보고, 연결된 관광 구간만 재생할 수 있어요.';
  $('tourRest').hidden=!step.rest;$('tourProgress').hidden=true;$('tourPause').hidden=true;
  const route=controller?.routes?.find(l=>l.from===step.순번&&l.canWalk);
  $('tourPlay').hidden=step.rest;$('tourPlay').disabled=!route;
  $('tourStatus').textContent=step.rest?'자유시간에는 걷기 재생을 멈춰요.':route?'이 관광 구간을 캐릭터와 미리 걸어볼 수 있어요.':'연결된 도보 구간이 없어요. 장소 지도나 실제 길찾기를 이용해 주세요.';
  $('tourNext').textContent=step.rest?'다음 관광부터 보기':'다음 일정 보기';$('tourNext').hidden=step.rest;
  const next=step.rest?nextTour(step):steps[steps.indexOf(step)+1];$('tourNext').disabled=!next;
  $('tourContinue').disabled=!next;
  $('tourContinue').textContent=next&&next.일차!==step.일차?'다음 날 관광부터 보기':'다음 관광부터 보기';
  const goNext=()=>{if(next)selectStep(next.순번,{focus:true});};$('tourNext').onclick=goNext;$('tourContinue').onclick=goNext;
  $('tourDirections').replaceChildren();
  const to=steps[steps.indexOf(step)+1];
  if(to&&model.tourism(step)&&model.tourism(to)&&!to.이전연결없음){
    link('지도 앱 도보 길찾기 ↗',model.directions(step,to,'foot'));
    link('지도 앱 대중교통 길찾기 ↗',model.directions(step,to));
  }
  const point=step.시간칸==='점심'?step.자유권역?.중심:step.좌표;
  if(model.valid(point))link(step.시간칸==='점심'?'자유 권역 지도 보기 ↗':'이 장소 지도 보기 ↗','https://map.kakao.com/link/map/'+encodeURIComponent(step.시간칸==='점심'?step.자유권역.이름:name)+','+point.join(','));
  for(const b of $('tourStops').querySelectorAll('button'))b.setAttribute('aria-pressed',String(Number(b.dataset.stop)===step.순번));
}
async function selectStep(number,{focus=false}={}){
  let step=steps.find(s=>s.순번===number);if(!step)return;
  controller?.pause();
  if(day!==step.일차){
    day=step.일차;controller?.destroy();controller=null;const token=++mountToken;
    for(const b of $('tourDays').querySelectorAll('button'))b.setAttribute('aria-pressed',String(b.dataset.day===String(day)));
    $('tourStops').replaceChildren(...steps.filter(s=>s.일차===day).map(s=>{const b=button(s.순번+'. '+(s.시간칸==='점심'?'점심 자유시간':model.label(s)),()=>selectStep(s.순번));b.dataset.stop=s.순번;return b;}));
    showCard(step);
    try{
      const created=await mount($('mapbox'),steps.filter(s=>s.일차===day),{tourist:true,
        onSelect(n,event){if(!event?.playback){const chosen=steps.find(s=>s.순번===n);if(chosen)showCard(chosen);}},
        onJourney(e){$('tourStatus').textContent=e.done?'관광 구간 미리보기를 마쳤어요.':`${model.label(e.from)} → ${model.label(e.to)} · 미리보기 ${Math.round(e.progress*100)}%`;$('tourProgress').hidden=false;$('tourProgress').value=e.progress;if(e.done)$('tourPause').hidden=true;}});
      if(token!==mountToken){created?.destroy();return;}controller=created;step=current||step;
    }catch{if(token!==mountToken)return;$('mapbox').textContent='지도를 불러오지 못했어요. 아래 일정과 지도 앱 링크로 확인할 수 있어요.';step=current||step;}
  }
  if(current?.일차!==step.일차)return;
  controller?.selectStop(step.순번,{notify:false});showCard(step);
  if(step.rest)$('tourRest').scrollIntoView?.({block:'center',behavior:'smooth'});
  else if(focus)$('tourMapLabel').scrollIntoView?.({block:'start',behavior:'smooth'});
}
for(const d of days){const b=button('DAY '+d,()=>selectStep(steps.find(s=>s.일차===d).순번));b.dataset.day=d;$('tourDays').append(b);}
$('tourPlay').onclick=()=>{if(!current||!controller?.playLeg(current.순번))return;$('tourPlay').hidden=true;$('tourPause').hidden=false;$('tourProgress').hidden=false;$('tourStatus').textContent='관광 구간을 미리 걷고 있어요.';};
$('tourPause').onclick=()=>{controller?.pause();$('tourPlay').hidden=!!current?.rest;$('tourPause').hidden=true;$('tourStatus').textContent='잠시 멈췄어요. 구간 재생을 누르면 처음부터 다시 볼 수 있어요.';};
if(steps.length)selectStep(steps[0].순번);else{$('tourTitle').textContent='여행 일정을 준비하고 있어요.';$('tourStatus').textContent='여행 안내에서 코스를 확인해 주세요.';$('tourPlay').hidden=true;$('tourNext').disabled=true;}
