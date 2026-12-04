const {test}=require('node:test');
const assert=require('node:assert/strict');
const ui=require('../담당자화면/plan.js');
const fs=require('node:fs'),vm=require('node:vm'),path=require('node:path');

test('입장 화면은 새 조건과 지난 코스 진입만 제공한다',()=>{
  const html=ui.입장화면();assert.match(html,/entryNew/);assert.match(html,/entrySaved/);
  assert.match(html,/AI 실행 없이/);assert.doesNotMatch(html,/type="submit"|\/api\/plan\/start/);
});

test('지난 코스는 고정 레일이 아닌 닫힌 부유 창이며 두 메뉴 형태가 같다',()=>{
  const html=fs.readFileSync(path.join(path.resolve(__dirname, '..'),'담당자화면/index.html'),'utf8');
  assert.match(html,/class="history-panel"[^>]*hidden/);assert.match(html,/class="service-nav"/);
  assert.match(html,/>코스 기획<\/a>/);assert.match(html,/>서비스 운영 로그 ↗<\/a>/);
});

test('장소마다 배지를 반복하지 않고 위치 정보만 닫힌 상세에 둔다',()=>{
  const html=ui.위치안내({위치설명:'권역 대표 위치 · 관광센터 입구 아님',진입안내:'관광센터 기준, 입구 미확정',위치근거URL:'https://example.org/proof',지도링크:'https://map.kakao.com/link/map/x'});
  assert.doesNotMatch(html,/location-badge/);
  assert.match(html,/<details class="location-info"><summary>위치 정보<\/summary>/);
  assert.doesNotMatch(html,/<details[^>]*\bopen/);
  assert.doesNotMatch(html.split('<details')[0],/관광센터|kakao|위치 근거/);
});

test('비교 화면에는 큰 지도 진입 버튼을 두고 지도를 함께 렌더링하지 않는다',()=>{
  const html=render();
  assert.match(html,/id="openMap"/);assert.match(html,/지도 크게 보기/);
  assert.doesNotMatch(html,/id="mapbox"|id="timeline"/);
  assert.ok(html.indexOf('id="openMap"')<html.indexOf('plan-choices'));
  assert.match(html,/<section class="card freedom">/);
  assert.match(html,/<section class="card request-card">/);
});

test('장소 설명과 후보는 선택한 장소 패널에서만 보여 준다',()=>{
  const html=ui.장소패널({순번:5,표시명:'서문시장 야시장',장소안내:{소개:'저녁 시장 구간',이용시간:'19:00-23:00',휴무:'월~목',출처URL:'https://example.org'},식당후보:[]});
  assert.match(html,/서문시장 야시장/);assert.match(html,/저녁 시장 구간/);
  assert.match(html,/보유 자료 기준/);assert.doesNotMatch(html,/location-badge/);
});

test('왼쪽 일정 선택은 지도 이동과 오른쪽 설명을 함께 갱신하고 지도 선택은 되먹임하지 않는다',()=>{
  const calls=[],pressed={};let closedFocus=false;
  const close={},button={dataset:{stop:'5'},setAttribute:(key,value)=>pressed[key]=value,focus:()=>closedFocus=true};
  const view={classList:{add(){},remove(){}},querySelectorAll:()=>[button],querySelector:()=>button};
  const panel={hidden:true,innerHTML:'',querySelector:selector=>selector==='[data-place-close]'?close:null,querySelectorAll:()=>[]};
  const document={getElementById:id=>id==='mapView'?view:panel};
  const fixture=[{순번:5,표시명:'서문시장 야시장',일차:1,좌표:[35.86,128.58],장소안내:{소개:'야시장 설명'}}];
  const source=fs.readFileSync(path.join(path.resolve(__dirname, '..'),'담당자화면/plan.js'),'utf8').split('// ---------- 시작 ----------')[0];
  vm.runInNewContext(source+'\nexplorerStops=fixture;mapController={selectStop:(...x)=>calls.push(x)};selectStop(5);selectStop(5,true);\n}',{document,fixture,calls,console});
  assert.equal(calls.length,1);assert.equal(calls[0][0],5);assert.equal(calls[0][1].notify,false);
  assert.equal(panel.hidden,false);assert.match(panel.innerHTML,/야시장 설명/);assert.equal(pressed['aria-pressed'],'true');
  close.onclick();assert.equal(panel.hidden,true);assert.equal(closedFocus,true);
});

test('큰 지도는 별도 보기를 열고 돌아가면 원래 화면의 초점과 입력을 복구한다',()=>{
  const elements=new Map(),calls=[];
  const original={isConnected:true,focus:()=>calls.push('focus')},wrap={inert:false},header={inert:false};
  const make=()=>({hidden:true,setAttribute(){},addEventListener(){},classList:{add(){},remove(){}},focus(){},querySelectorAll:()=>[],innerHTML:''});
  const document={activeElement:original,createElement:make,getElementById:id=>elements.get(id),querySelector:selector=>selector==='.wrap'?wrap:header,
    body:{classList:{add(){},remove(){}},append:view=>elements.set(view.id,view)}};
  elements.set('backCompare',make());elements.set('openMap',original);
  const result={};const source=fs.readFileSync(path.join(path.resolve(__dirname, '..'),'담당자화면/plan.js'),'utf8').split('// ---------- 시작 ----------')[0];
  vm.runInNewContext(source+'\ndraw=()=>{mapController={destroy:()=>calls.push("destroy")}};openMap([{일차:1,표시명:"야시장"}]);result.html=document.getElementById("mapView").innerHTML;result.open=!document.getElementById("mapView").hidden;result.inert=wrap.inert;closeMap();result.closed=document.getElementById("mapView").hidden;\n}',{document,result,calls,wrap,console});
  assert.equal(result.open,true);assert.equal(result.inert,true);assert.equal(result.closed,true);assert.equal(wrap.inert,false);
  assert.deepEqual(calls,['destroy','focus']);assert.equal((result.html.match(/시설·권역의 대표 위치/g)||[]).length,1);
  assert.match(result.html,/class="explorer-list"/);assert.match(result.html,/id="placePanel"[^>]*hidden/);
});

test('같은 식사 일정을 다시 누르면 미저장 후보 경로를 복원한다',()=>{
  const calls=[],close={},button={dataset:{stop:'5'},setAttribute(){},focus(){}};
  const view={classList:{add(){},remove(){}},querySelectorAll:()=>[button],querySelector:()=>button};
  const panel={hidden:true,innerHTML:'',querySelector:()=>close,querySelectorAll:()=>[]};
  const document={getElementById:id=>id==='mapView'?view:panel};
  const fixture=[{순번:5,표시명:'식사 권역',일차:1,좌표:[35.86,128.58]}];
  const source=fs.readFileSync(path.join(path.resolve(__dirname,'..'),'담당자화면/plan.js'),'utf8').split('// ---------- 시작 ----------')[0];
  vm.runInNewContext(source+'\nexplorerStops=fixture;selectedStop=5;mealPreview={number:5};draw=()=>calls.push("restore");selectStop(5,true);if(mealPreview!==null)throw Error("후보 경로 잔류");\n}',{document,fixture,calls,console});
  assert.deepEqual(calls,['restore']);
});

test('식당 후보는 지도에 표시하되 방문 연결선에는 넣지 않는다',()=>{
  const {model}=require('../담당자화면/map-model.js');
  const input=[
    {순번:1,일차:1,시간칸:'낮',표시명:'관광A',좌표:[35.86,128.58]},
    {순번:2,일차:1,시간칸:'저녁',표시명:'자유식',좌표:null,식당후보:[{이름:'후보식당',좌표:[35.87,128.60]}]},
    {순번:3,일차:1,시간칸:'낮',표시명:'관광B',좌표:[35.86,128.59]}];
  const data=model(input);
  assert.equal(data.areas[0].candidates[0].이름,'후보식당');
  assert.equal(data.entries.length,3);
  assert.equal(data.entries.filter(s=>s.표시명==='후보식당').length,0);
});

test('점심은 과거 좌표와 후보가 있어도 지도 핀이나 경유지로 쓰지 않는다',()=>{
 const {model}=require('../담당자화면/map-model.js');
 const data=model([{순번:1,일차:1,좌표:[35.86,128.58]},
  {순번:2,일차:1,시간칸:'점심',좌표:[35.87,128.6],경로좌표:[35.87,128.6],식사권역:true,식당후보:[{이름:'식당',좌표:[35.87,128.6]}]},
  {순번:3,일차:1,좌표:[35.86,128.59]}]);
 assert.equal(data.entries[1].point,null);assert.equal(data.areas.length,0);assert.equal(data.legs.length,0);
});

function render(overrides={}){
  const elements=new Map();
  const document={getElementById(id){if(!elements.has(id))elements.set(id,{innerHTML:'',querySelectorAll:()=>[],querySelector:()=>null});return elements.get(id);}};
  const fixture={안id:'A',버전:4,시간칸:['저녁'],요약:{일정:[],코스있음:true,확인할것:[],출발가능요일:null},
    원래요청:{희망:[{id:'희망-1',내용:'야경을 넣고 싶어요'}]},검사함:true,
    분류:{AI수정:[{문구:'저녁-1: 이동시간 39분 초과',출처:'검증'}],자료보완:[],사람결정:[]},
    정리:{안:[{안id:'A',버전:4,버전들:[1,2,3,4],검증:'반려',설명:'원래 요청',
      희망반영:[{희망id:'희망-1',반영:'일부',이유:'일본어 관심 목록에 2025 3번(R154). 운영시간은 확인하지 못했습니다.'}]}]},
    ...overrides};
  const source=fs.readFileSync(path.join(path.resolve(__dirname, '..'),'담당자화면/plan.js'),'utf8').split('// ---------- 시작 ----------')[0];
  vm.runInNewContext(source+'\ndraw=()=>{};showRecord("stored",{},fixture);\n}',{document,fixture,console,코스편집:require('../담당자화면/편집.js')});
  return elements.get('main').innerHTML;
}

test('하루 시간표는 시간대와 계산 시각만 보여 주고 머무는 분은 숨긴다(12/03 결정)',()=>{
  const html=render({요약:{코스있음:true,확인할것:[],일정:[{일차:1,시간칸:'낮',표시명:'관광지',시각:'10:00',종료시각:'11:00',종료일차:1,머무는시간:60}]}});
  assert.doesNotMatch(html,/예상 60분|60분/);
  assert.match(html,/<details><summary>계산 시각<\/summary><small>10:00~11:00 · 내부 예상값/);
});

test('미정 시각은 추정하지 않고 날짜를 넘기는 종료는 다음 일차를 표시한다',()=>{
  const html=render({요약:{코스있음:true,확인할것:[],일정:[
    {일차:1,시간칸:'밤',표시명:'밤 방문',시각:'23:30',종료시각:'00:30',종료일차:2,머무는시간:60},
    {일차:2,시간칸:'낮',표시명:'시각 미정 방문',시각:'',종료시각:'',머무는시간:45}]}});
  assert.match(html,/23:30~2일차 00:30 · 내부 예상값/);
  assert.doesNotMatch(html,/예상 45분/);
  assert.doesNotMatch(html,/undefined|NaN/);
});

test('코스 제안과 동선을 먼저 보여 주고 버전·검사 원문은 접힌 팀 상세에 둔다',()=>{
  const html=render();
  assert.match(html,/코스 제안/);
  assert.ok(html.indexOf('동선 · 시간표')<html.indexOf('팀 검토용 상세'));
  assert.match(html,/<details[^>]*class="[^"]*technical/);
  assert.doesNotMatch(html,/<details[^>]*class="[^"]*technical[^>]*\bopen/);
  const basic=html.split('팀 검토용 상세')[0];
  assert.doesNotMatch(basic,/R154|검사 결과|4버전/);
  assert.match(basic,/2025년 관심 관광지 목록에 3회 등장/);
  assert.match(basic,/보완할 점/);
});

test('이전 수정본은 최신 검사 통과 상태로 표시하지 않는다',()=>{
  const html=render({버전:1,정리:{안:[{안id:'A',버전:4,버전들:[1,4],검증:'통과',희망반영:[]}]},
    분류:{AI수정:[],자료보완:[],사람결정:[]}});
  assert.match(html,/이전 수정본/);
  assert.doesNotMatch(html.split('팀 검토용 상세')[0],/초안 검토를 마쳤어요/);
});

test('관심 목록의 연도와 등장 횟수를 풀고 내부 근거 번호를 감춘다',()=>{
  const text=ui.문장('일본어 관심 목록에는 올라 있으나(R133 2024 2번, R154 2025 3번) 실제 방문 수는 아닙니다(W4).');
  assert.match(text,/2025년 관심 관광지 목록에 3회 등장/);
  assert.match(text,/실제 방문 수는 아닙니다/);
  assert.doesNotMatch(text,/R133|R154|W4/);
});

test('구체적 비율과 부정·한계는 바꾸지 않는다',()=>{
  const text=ui.문장('일본 응답 1.7%(R76)라 근거가 약합니다. 운영시간은 확인하지 못했습니다(S69).');
  assert.match(text,/1\.7%/);
  assert.match(text,/근거가 약합니다/);
  assert.match(text,/확인하지 못했습니다/);
  assert.doesNotMatch(text,/R76|S69/);
});

test('일정 내부 이름과 이동 초과를 담당자 문장으로 풀어 쓴다',()=>{
  assert.equal(ui.문장('밤-1에 야시장을 넣었습니다.'),'밤 일정에 야시장을 넣었습니다.');
  const notes=ui.보완요약({분류:{AI수정:[{문구:'김광석길에서 평화시장까지 대중교통 39분으로 상한 30분을 넘는다.'}],자료보완:[]}});
  assert.match(notes[0],/39분/);
  assert.match(notes[0],/30분/);
  assert.doesNotMatch(notes[0],/AI|검증|R\d+/);
});

test('시간 범위 밖과 지역 미확인을 지역 위반으로 단정하지 않는다',()=>{
  const notes=ui.보완요약({분류:{AI수정:[{문구:'일정이 시작·종료 범위 밖입니다.'}],
    자료보완:[{문구:'필수 조건 지역 미확인: 소속 지역 자료 부족'}]}});
  assert.ok(!notes.some(text=>text.includes('지역 밖')));
});

test('반복된 시작·종료 검사와 일차 선택을 한 개의 담당자 할 일로 묶는다',()=>{
  const result=ui.할일({분류:{사람결정:[
    {문구:'시작 장소 담당자 입력 대기'}, {문구:'종료 시각 입력 대기'},
    {문구:'확정조건 미충족: 시작종료확정'}, {문구:'2일차 오전은 담당자가 선택한 값이어야 함'}]},
    요약:{확인할것:['좌표 미확인: 김광석길','숙박 시간 미정']}});
  assert.equal(result.filter(x=>x.제목==='여행의 시작과 끝').length,1);
  assert.ok(result.some(x=>x.제목==='둘째 날 오전'));
  assert.ok(result.some(x=>x.제목==='숙박 일정'));
  assert.doesNotMatch(JSON.stringify(result),/좌표|확정조건|2일차|칸ID/);
});

test('검사가 없거나 보완이 남았으면 문제 없는 코스라고 추천하지 않는다',()=>{
  assert.equal(ui.상태({검사함:false,분류:{},검증:'통과'}).종류,'대기');
  assert.equal(ui.상태({검사함:true,분류:{AI수정:[{문구:'이동 초과'}]},검증:'통과'}).종류,'보완');
  assert.equal(ui.상태({검사함:true,분류:{},검증:'검증 전'}).종류,'대기');
  const result=ui.상태({검사함:true,분류:{},검증:'통과'});
  assert.equal(result.종류,'확인');
  assert.doesNotMatch(result.제목,/확정|판매 가능/);
});

test('이해할 수 없는 내부 항목은 긴 원문 대신 확인 안내를 남긴다',()=>{
  const result=ui.할일({분류:{사람결정:[{문구:"('공통', None) 참조를 확인"}]},요약:{확인할것:[]}});
  assert.equal(result.length,1);
  assert.doesNotMatch(JSON.stringify(result),/None|공통/);
});

test('운영 입력 화면으로 보내지 않고 자율 이용과 없는 B안을 설명한다',()=>{
  const html=render();
  assert.match(html,/A안 · 내 요청을 우선한 안/);
  assert.match(html,/B안 · 다른 볼거리 코스/);   // 12/03 이름 바꿈
  assert.match(html,/미생성/);
  assert.match(html,/어디까지 자유롭게 이용하나요/);
  assert.match(html,/예약이나 이용권에 실제로 정해진 시간/);
  assert.doesNotMatch(html,/코스 수정 화면|href=["'][^"']*admin\/(?:course|edit)/);
  assert.doesNotMatch(html.split('팀 검토용 상세')[0],/href=["'][^"']*admin/);
});

test('B안 미생성 이유와 가상 업로드 경고를 생략하거나 HTML로 실행하지 않는다',()=>{
  const reason='후보가 부족합니다. '+ '사유 '.repeat(80)+'<script>oops</script>';
  const html=render({정리:{안:[{안id:'A',버전:4,버전들:[4],검증:'검증 전'}],대안상태:{상태:'미생성',이유:reason}},
    기관업로드:{파일명:'가상.csv',적용행수:13,가상자료:true,경고:['실제 조사 아님']}});
  assert.match(html,/&lt;script&gt;oops&lt;\/script&gt;/);
  assert.match(html,/시연용 가상 자료 · 실제 조사 아님/);
  assert.match(html,/적용 13행/);
});

test('저장된 실제 B안은 미생성 안내 대신 비교 카드로 표시한다',()=>{
  const html=render({정리:{안:[
    {안id:'A',버전:1,버전들:[1],검증:'검증 전'},
    {안id:'B',버전:1,버전들:[1],검증:'검증 전',설명:'이동을 줄인 구성'}]}});
  assert.match(html,/B안 · 다른 볼거리 코스/);   // 12/03 이름 바꿈
  assert.doesNotMatch(html,/missing-plan/);
});

test('장소 설명에 위치 신고 양식이 있다', () => {
  const html = ui.장소패널({순번: 2, 장소명: '대구광역시 중구 김광석길', 표시명: '중구 김광석길', 장소안내: {}, 식당후보: []});
  assert.match(html, /위치가 이상해요/);
  assert.match(html, /data-place-report/);
  assert.match(html, /maxlength="300"/);
});

test('4-F3: 근거 ID 뒤 조사만 남지 않게 지운 자리를 근거 자료로 바꾼다',()=>{
  const t=ui.문장('R114는 권역 응답, R113은 야시장 응답, R53은 단일 비율이라 순위로 읽을 수 없다.');
  assert.doesNotMatch(t,/^는|, 은|, 는/);
  assert.match(t,/^근거 자료는 권역 응답, 근거 자료는 야시장 응답, 근거 자료는 단일 비율이라/);
  assert.equal(ui.문장('근대골목(R53) 방문'),'근대골목 방문');
  assert.match(ui.문장('R12를 보면'),/^근거 자료를 보면/);
});

test('4-F3: B안 카드에는 고쳐 쓴 버전의 수정 메모 대신 이 대안이 어떻게 다른지를 보여 준다',()=>{
  const B={안id:'B',버전:2,버전들:[1,2],검증:'반려',설명:'구성을 조정한 대안',이유:'2일차 마지막 방문을 근대 주제로 바꿔 이동 부담을 줄임',
    대안설명:{무엇을:'보완 요청에 맞춰 근거 없는 표현을 뺐다',왜:'R114는 권역 응답이라 순위로 읽을 수 없기 때문이다.'},희망반영:[]};
  const html=render({정리:{안:[{안id:'A',버전:4,버전들:[1,2,3,4],검증:'반려',설명:'원래 요청',희망반영:[]},B]}});
  const card=html.split('data-plan="B"')[1].split('</button>')[0];
  assert.match(card,/2일차 마지막 방문을 근대 주제로 바꿔 이동 부담을 줄임/);
  assert.doesNotMatch(card,/권역 응답|근거 없는 표현/);
});

test('4-F6: 마지막 날 오후 일정이 없으면 관광 0곳 대신 일정 없음으로 보여 준다',()=>{
  const html=render({요약:{코스있음:true,확인할것:[],일정:[],낮구성점검:[{일차:2,시간대:'오후',방문수:0,관람분:0,보완필요:true,설명:'마지막 날 오후 일정 없음 · 가까운 관광·산책 보완 검토'}]}});
  assert.match(html,/2일차 오후 · 일정 없음/);assert.doesNotMatch(html,/관광 0곳/);
  assert.match(html,/일정이 없거나 짧은 방문만 있는 구간/);
});

test('이동 주의: 낮 구성 보완이 남긴 15~20분 구간을 직원 화면에 보여 준다',()=>{
  const html=render({요약:{코스있음:true,확인할것:[],일정:[],낮구성점검:[],이동주의:[{칸ID:'낮-6',내용:'약령시 한의약박물관 → 국채보상운동기념관 직선 약 1.1km(걸어서 15~20분 예상).'}]}});
  assert.match(html,/이동 주의 · 걸어서 15~20분 예상/);assert.match(html,/약령시 한의약박물관 → 국채보상운동기념관/);
  assert.match(html,/지도 앱으로 실제 도보 시간/);
  assert.doesNotMatch(render({요약:{코스있음:true,확인할것:[],일정:[],낮구성점검:[]}}),/이동 주의/);
});

test('이동 멂: 걸어서 20분 넘는 구간을 이동 주의와 나눠 먼저 보여 준다',()=>{
  const html=render({요약:{코스있음:true,확인할것:[],일정:[],낮구성점검:[],이동주의:[
    {종류:'이동 멂',칸ID:'낮-3',내용:'서문시장 → 국채보상운동기념관 직선 약 1.9km(걸어서 20분 넘게 예상).'},
    {종류:'이동 주의',칸ID:'낮-2',내용:'향촌문화관 → 근대골목 직선 약 1.1km(걸어서 15~20분 예상).'}]}});
  assert.match(html,/이동 멂 · 걸어서 20분 넘게 예상/);assert.match(html,/이동 주의 · 걸어서 15~20분 예상/);
  assert.ok(html.indexOf('이동 멂 ·')<html.indexOf('이동 주의 ·'));
  const only=render({요약:{코스있음:true,확인할것:[],일정:[],낮구성점검:[],이동주의:[{종류:'이동 멂',칸ID:'낮-3',내용:'가 → 나'}]}});
  assert.doesNotMatch(only,/이동 주의 ·/);
});

test('먼저 보여 주기: 첫 코스가 저장되고 진행 중일 때만 먼저 볼 수 있다',()=>{
  assert.equal(ui.먼저보기({상태:'진행중',초안보기:true,시험id:'a/01회차/t'}),true);
  assert.equal(ui.먼저보기({상태:'진행중',초안보기:false,시험id:'a/01회차/t'}),false);
  assert.equal(ui.먼저보기({상태:'완료',초안보기:true,시험id:'a/01회차/t'}),false);
  assert.equal(ui.먼저보기({상태:'진행중',초안보기:true}),false);
  assert.equal(ui.먼저보기(null),false);
});

test('먼저 보는 코스는 검사 중 안내를 보이고 코스 수정·B안 미생성 표시를 미룬다',()=>{
  const elements=new Map();
  const document={getElementById(id){if(!elements.has(id))elements.set(id,{innerHTML:'',querySelectorAll:()=>[],querySelector:()=>null});return elements.get(id);}};
  const fixture={안id:'A',버전:1,시간칸:[],요약:{일정:[],코스있음:true,확인할것:[]},원래요청:{희망:[]},검사함:false,분류:{},
    정리:{안:[{안id:'A',버전:1,버전들:[1]}],대안상태:{이유:'저장 안 됨'}}};
  const source=fs.readFileSync(path.join(path.resolve(__dirname,'..'),'담당자화면/plan.js'),'utf8').split('// ---------- 시작 ----------')[0];
  const run=진행=>{vm.runInNewContext(source+`\nlast=${JSON.stringify(진행)};draw=()=>{};showRecord("x/01회차/t",{},fixture);\n}`,{document,fixture,console,코스편집:require('../담당자화면/편집.js')});return elements.get('main').innerHTML;};
  const 검사중=run({상태:'진행중',초안보기:true,시험id:'x/01회차/t'});
  assert.match(검사중,/AI가 아직 다듬고 검사하고 있어요/);
  assert.match(검사중,/만드는 중/);
  assert.doesNotMatch(검사중,/id="editBody"/);assert.match(검사중,/AI 검사가 끝나면 여기서 코스를 고칠 수 있어요/);
  const 끝=run({상태:'완료',초안보기:true,시험id:'x/01회차/t'});
  assert.doesNotMatch(끝,/AI가 아직 다듬고 검사하고 있어요/);
  assert.match(끝,/미생성/);
  assert.match(끝,/id="editBody"/);
  const 다른코스=run({상태:'진행중',초안보기:true,시험id:'y/01회차/t'});
  assert.doesNotMatch(다른코스,/AI가 아직 다듬고 검사하고 있어요/);
});

test('12/01 화면 나누기: AI 진행 상자는 작업 화면에서만 크고, 그 코스에선 한 줄, 다른 화면에선 머리 줄 알림',()=>{
  const 새=ui.진행자리;const p={상태:'진행중',시험id:'a/01회차/t',활동:[]};
  assert.equal(새(p,'run',null),'작업실');
  assert.equal(새(p,'course','a/01회차/t'),'코스위');
  assert.equal(새(p,'course','b/01회차/t'),'알림');  // 지난 코스로 다른 여행을 열면 큰 상자 대신 알림만
  assert.equal(새(p,'landing',null),'알림');
  const 수정={...p,활동:[{에이전트:'담당자',하는일:'부분 수정 요청 — 유지: 없음'}]};
  assert.equal(ui.작업종류(수정),'수정');
  assert.equal(새(수정,'course','a/01회차/t'),'수정칸');  // 수정은 '코스 수정' 칸 안에
  assert.equal(새({...수정,상태:'완료'},'course','a/01회차/t'),'없음');
  assert.equal(새({...수정,상태:'멈춤'},'course','a/01회차/t'),'수정칸');  // 멈춘 이유와 다음 행동은 닫을 때까지 남김
  assert.equal(새({...수정,상태:'멈춤'},'course','a/01회차/t',true),'없음');
  assert.equal(새({...p,상태:'완료'},'landing',null),'없음');
  assert.equal(새(null,'run',null),'없음');
});

test('12/01 작업 줄은 원인과 다음 행동을 함께 보여 주고 HTML을 실행하지 않는다',()=>{
  const 진행=ui.작업줄({상태:'진행중',일하는중:{에이전트:'<b>총괄</b>',하는일:'검사',시작:'2026-12-01T10:00:00'},활동:[]});
  assert.match(진행,/AI가 이 코스를 다듬고 검사하고 있어요/);
  const 칸번호=ui.작업줄({상태:'진행중',일하는중:{에이전트:'코스 검토 에이전트',하는일:'A안 낮-1, 낮-5, 점심-1, 저녁-1 다시 짜는 중'},활동:[]});
  assert.match(칸번호,/A안 낮·점심·저녁 일정 다시 짜는 중/);assert.doesNotMatch(칸번호,/낮-1/);assert.match(진행,/&lt;b&gt;총괄/);assert.match(진행,/data-run-open/);
  const 멈춤=ui.작업줄({상태:'멈춤',안내:'부분 수정 실패: 범위가 좁아요',활동:[{에이전트:'담당자',하는일:'부분 수정 요청'}]});
  assert.match(멈춤,/코스 수정이 멈췄어요/);assert.match(멈춤,/다시 보내 주세요/);assert.match(멈춤,/data-run-close/);
});

test('12/01 코스 화면은 단계 칸으로 나뉘고 처음엔 코스 비교 칸만 보인다',()=>{
  const html=render();
  assert.match(html,/<nav class="guide-bar" aria-label="작업 순서">/);   // 12/02: 모든 화면과 같은 작업 순서 띠
  assert.doesNotMatch(html,/class="course-steps"/);
  for(const k of ['비교','수정','홍보'])assert.match(html,new RegExp(`data-panel="${k}"`));
  assert.match(html,/data-panel="비교" aria-labelledby="tab-비교">/);
  assert.match(html,/<aside class="course-panel edit-side"[^>]*data-panel="수정"[^>]*hidden>/);
  assert.match(html,/id="courseWork" data-editing="false"/);
  assert.match(html,/data-open-edit/);
  // 12/04: '기록' 칸은 없어지고 수정 이력·검사 기록은 칸 밖 '팀 검토용 상세' 접기로 옮겨짐
  assert.doesNotMatch(html,/data-panel="기록"/);
  assert.match(html,/<details class="card technical"><summary>팀 검토용 상세/);
  assert.ok(html.indexOf('코스 제안')<html.indexOf('data-panel="수정"'));
});

test('12/01 홍보물을 만드는 화면은 다른 화면으로 옮기면 새로 그리기를 멈춘다',()=>{
  const src=fs.readFileSync(path.join(path.resolve(__dirname,'..'),'담당자화면/promo.js'),'utf8');
  assert.match(src,/function 멈추기\(\)\{clearInterval\(poll\);clearInterval\(초시계\);화면차례\+\+;\}/);  // 12/02: 작성판 시계도 함께 멈춤
  assert.match(src,/if\(차례!==화면차례\)return;/);
  assert.match(src,/window\.홍보화면=\{[^}]*멈추기/);
  const plan=fs.readFileSync(path.join(path.resolve(__dirname,'..'),'담당자화면/plan.js'),'utf8');
  assert.match(plan,/function setView\(v\)\{\s*globalThis\.홍보화면\?\.멈추기\?\.\(\)/);
});

test('12/01 코스 수정은 코스 옆 창: 수정 칸을 고르면 코스 비교 내용도 함께 보인다',()=>{
  const elements=new Map();
  const document={getElementById(id){if(!elements.has(id))elements.set(id,{innerHTML:'',querySelectorAll:()=>[],querySelector:()=>null});return elements.get(id);}};
  const fixture={안id:'A',버전:1,시간칸:[],요약:{일정:[],코스있음:true,확인할것:[]},원래요청:{희망:[]},검사함:true,분류:{},
    정리:{안:[{안id:'A',버전:1,버전들:[1]}]}};
  const source=fs.readFileSync(path.join(path.resolve(__dirname,'..'),'담당자화면/plan.js'),'utf8').split('// ---------- 시작 ----------')[0];
  vm.runInNewContext(source+'\ncourseTab="수정";tabFor="x";draw=()=>{};showRecord("x",{},fixture);\n}',{document,fixture,console,코스편집:require('../담당자화면/편집.js')});
  const html=elements.get('main').innerHTML;
  assert.match(html,/id="courseWork" data-editing="true"/);
  assert.match(html,/data-panel="비교" aria-labelledby="tab-비교">/);   // 코스는 그대로 보임
  assert.match(html,/<aside class="course-panel edit-side" role="region" aria-label="코스 수정" id="panel-수정" data-panel="수정">/);
  assert.doesNotMatch(html,/id="tab-수정"/);   // 수정은 단계 칸이 아니라 지도 버튼 옆 버튼으로 연다
  assert.match(html,/data-tab="비교" aria-controls="panel-비교" aria-pressed="true"/);   // 12/02: 코스 화면도 모든 화면과 같은 작업 순서 띠(3단계)
  assert.match(html,/data-panel="홍보" aria-labelledby="tab-홍보" hidden>/);
  assert.match(html,/data-close-edit/);
});

test('12/01 A·B 나란히 비교표: 같은 시간대끼리 놓고 다른 칸을 색칠하며, 표 아래에서 한 번에 정한다',()=>{
  assert.deepEqual(ui.안차이({장소:['중구 근대골목','중구 계산성당','중구 김광석길'],관광수:3,도보분:51,도보구간:3,확인수:7},
    {장소:['중구 근대골목'],관광수:1,도보분:15,도보구간:2,확인수:1},'B'),
    ['B안에 없는 곳 2곳: 계산성당 · 김광석길','확인된 걷기 약 51분(3구간) · B안 약 15분(2구간)','확인할 점 7개 · B안 1개']);
  const 일정A=[{일차:1,시간칸:'낮',이름:'중구 근대골목',머무는시간:90,도보분:12},{일차:1,시간칸:'점심',이름:'점심 자유시간',장소미정:true},
    {일차:1,시간칸:'낮',이름:'중구 계산성당',머무는시간:40,추정도보분:9},{일차:1,시간칸:'저녁',이름:'저녁 고르기'},
    {일차:2,시간칸:'2일차오전',이름:'중구 봉산문화거리',위치없음:true},{일차:2,시간칸:'2일차오전',이름:'중구 김광석길',머무는시간:120}];
  const 일정B=[{일차:1,시간칸:'낮',이름:'중구 근대골목',머무는시간:60},{일차:1,시간칸:'낮',이름:'중구 향촌문화관',머무는시간:50},
    {일차:1,시간칸:'점심',이름:'점심 자유시간'},{일차:1,시간칸:'저녁',이름:'저녁 고르기'}];
  const 비교={A:{버전:2,장소:['중구 근대골목','중구 계산성당'],관광수:2,도보분:12,도보구간:1,확인수:2,일정:일정A},
    B:{버전:1,장소:['중구 근대골목','중구 향촌문화관'],관광수:2,도보분:0,도보구간:0,확인수:1,일정:일정B}};
  const 표=ui.비교표([{안id:'A',이름:'A안',이유:'원래 요청',보는중:true,자료:비교.A},{안id:'B',이름:'B안',이유:'<b>조정</b>',자료:비교.B,확정표:'✓ 홍보에 쓸 안',수정:true}],{결정:'<div class="ab-decide">결정</div>'});
  assert.match(표,/data-day="1"><div class="ab-label" role="rowheader"><b>오전<\/b>/);assert.match(표,/<b>오후<\/b>/);
  assert.match(표,/<div class="ab-row ab-first" role="row" data-day="1">[^]*?근대골목/);           // 오전 첫 칸은 같은 곳 → 색칠 안 함
  assert.match(표,/<div class="ab-row ab-diff" role="row" data-day="1">[^]*?ab-none[^]*?향촌문화관/); // 오전 둘째 칸: A 없음 · B 향촌문화관
  assert.match(표,/<b>근대골목<\/b><\/span>/);assert.doesNotMatch(표,/90분/);                          // 한 칸은 이름 한 줄(머무는 분 숨김, 12/03)
  assert.match(표,/data-day="2" hidden>/);assert.match(표,/data-ab-day="2" aria-pressed="false">2일차/);  // 표는 하루씩
  assert.match(ui.비교표([{안id:'A',이름:'A',자료:비교.A},{안id:'B',이름:'B',자료:비교.B}],{day:2}),/data-day="1" hidden>/);
  assert.match(표,/class="ab-move">↓ 도보 12분/);assert.doesNotMatch(표,/도보 0분|도보 undefined/);
  assert.match(표,/class="ab-move est"[^>]*>↓ 지도 추정 약 9분/);                                   // 확인 자료 없는 구간은 흐린 추정으로 따로
  assert.match(표,/↓ 장소 미정이라 이동 시간 없음/);assert.match(표,/↓ 위치 자료가 없어 이동 시간 없음/);
  assert.match(표,/확인된 걷기 <b>약 12분<\/b>\(1구간\)/);                                           // 걷기 합계는 확인된 값만
  assert.match(표,/title="&lt;b&gt;조정/);
  assert.match(표,/data-pick-plan="A" aria-pressed="true"/);assert.match(표,/data-pick-plan="B" aria-pressed="false"/);  // 카드는 고르기만
  assert.match(표,/class="ab-badge">✓ 홍보에 쓸 안/);
  assert.match(표,/<div class="ab-decide">결정<\/div><\/section>/);                                  // 결정 줄은 비교 칸 맨 아래 하나
  assert.match(표,/data-edit-plan="B"><svg[^]*?<\/svg>B안 코스 수정하기<\/button>/);assert.doesNotMatch(표,/data-edit-plan="A"/);  // 12/03: 카드 아래 넓은 'B안 코스 수정하기'(줄 때만)
  assert.match(표,/다른 안에 없는 곳 1곳/);
  assert.match(표,/id="abMap"/);assert.match(표,/data-ab-show="all" aria-pressed="true">둘 다/);
  assert.ok(표.indexOf('data-edit-plan')<표.indexOf('class="ab-table"'));                              // 수정은 표 위 카드에
  const 안=[{안id:'A',버전:2,버전들:[1,2]},{안id:'B',버전:1,버전들:[1]}];
  const 전=render({버전:2,안비교:비교,코스확정:null,정리:{안}});
  assert.match(전,/class="plan-choices is-compare"/);
  assert.match(전,/id="planReview"><h3>A안 검토 메모<\/h3>/);assert.doesNotMatch(전,/data-plan="A"/);   // 12/02: 위 카드와 같은 일을 하던 A/B 버튼은 없앰
  assert.match(전,/<div class="plan-review"><div class="rec-side review-grid">/);
  assert.doesNotMatch(전,/class="rec-split"/);   // 두 안이면 시간표를 비교표 아래에 다시 그리지 않음
  assert.match(전,/data-confirm-plan="A" data-confirm-version="2" data-and-promo>A안으로 홍보물 만들기<small>최신 2번째 초안/);
  assert.match(전,/data-confirm-plan="B" data-confirm-version="1" data-and-promo>B안으로 홍보물 만들기/);
  assert.doesNotMatch(전,/id="openMap"/);assert.match(전,/data-open-big[^>]*>고른 안 크게 보기/);  // 두 안이면 큰 지도 입구는 비교 지도 머리 한 곳   // 결정은 두 안을 늘 함께(고른 카드와 무관)
  assert.match(전,/data-edit-plan="A"[^>]*>[^]*?A안 코스 수정하기</);assert.match(전,/data-edit-plan="B"[^>]*>[^]*?B안 코스 수정하기</);assert.doesNotMatch(전,/data-open-edit/);
  assert.doesNotMatch(전,/A안으로 홍보물 만들기[^]*A안으로 홍보물 만들기/);                       // 같은 결정 버튼이 두 번 나오지 않음
  assert.doesNotMatch(전,/코스 제목|코스이름/);    // 정할 때 제목은 묻지 않음(홍보물 단계에서 추천)
  assert.match(전,/<li class="locked"><button type="button" class="guide-btn" id="tab-홍보"/);assert.match(전,/<nav class="guide-bar" aria-label="작업 순서">/);
  const 후=render({버전:2,안비교:비교,코스확정:{안id:'B',버전:1,유효:true},정리:{안}});
  assert.match(후,/class="ab-badge">✓ 홍보에 쓸 안</);assert.doesNotMatch(후,/data-confirm-plan="B"/);assert.match(후,/data-go-promo>✓ B안으로 홍보물 만들기<small>정한 안 · 1번째 초안/);assert.match(후,/지금은 B안으로 정해져 있어요/);
  assert.match(후,/B안 1번째 초안으로/);
  const 풀림=render({버전:2,안비교:비교,코스확정:{안id:'A',버전:1,유효:false},정리:{안}});
  assert.match(풀림,/정한 안을 고쳤어요/);assert.match(풀림,/<li class="locked"><button type="button" class="guide-btn" id="tab-홍보"/);
});

test('화면 방식 C: 첫 코스와 최종 코스의 바뀐 점을 한두 줄로 만든다(점심은 뺌)',()=>{
  const 전={안id:'A',일정:[{칸ID:'낮-1',일차:1,시간칸:'낮오전',장소명:'근대골목'},{칸ID:'점심-1',일차:1,시간칸:'점심',장소명:'근대골목 주변'},{칸ID:'밤-1',일차:1,시간칸:'밤',장소명:'대구 동성로거리'}]};
  const 후={안id:'A',B새로:true,일정:[{칸ID:'낮-1',일차:1,시간칸:'낮오전',장소명:'근대골목'},{칸ID:'점심-1',일차:1,시간칸:'점심',장소명:'서문시장 주변'},{칸ID:'낮-2',일차:1,시간칸:'낮오후',장소명:'약령시 한의약박물관'},{칸ID:'밤-1',일차:1,시간칸:'밤',장소명:'국채보상운동기념공원'}]};
  const 줄=ui.바뀐점(전,후);
  assert.equal(줄.length,2);
  assert.match(줄[0],/^A안: /);
  assert.match(줄[0],/1일차 약령시 한의약박물관·국채보상운동기념공원 추가, 대구 동성로거리 빠짐/);
  assert.doesNotMatch(줄[0],/서문시장/);
  assert.equal(줄[1],'B안이 새로 나왔어요.');
  assert.deepEqual(ui.바뀐점(전,{안id:'A',일정:전.일정}),['장소는 그대로예요. AI가 운영·이동 검사를 마쳤어요.']);
});

test('바뀐 점: 고쳐 쓰며 자리가 밀려도 줄줄이 → 대신 추가·빠짐으로 묶는다(실제 AI 17:22 기록)',()=>{
  const 칸=(id,d,n,c='낮')=>({칸ID:id,일차:d,시간칸:c,장소명:n});
  const 전={일정:[칸('낮-1',1,'중구 근대골목'),칸('낮-2',1,'중구 이상화고택'),칸('점심-1',1,'점심 자유시간','점심'),칸('낮-3',1,'중구 계산성당'),칸('낮-5',1,'중구 약령시 한의약박물관'),칸('밤-1',1,'중구 대구 동성로거리','밤'),칸('낮-4',2,'중구 김광석길')]};
  const 후={안id:'A',일정:[칸('낮-1',1,'중구 근대골목'),칸('낮-2',1,'중구 약령시 한의약박물관'),칸('점심-1',1,'점심 자유시간','점심'),칸('낮-3',1,'중구 대구근대역사관'),칸('낮-5',1,'중구 향촌문화관'),칸('밤-1',1,'중구 대구 동성로거리','밤'),칸('낮-4',2,'중구 김광석길')]};
  assert.deepEqual(ui.바뀐점(전,후),['A안: 1일차 대구근대역사관·향촌문화관 추가, 이상화고택·계산성당 빠짐']);
  const 하나={안id:'A',일정:전.일정.map(x=>x.칸ID==='밤-1'?{...x,장소명:'중구 국채보상운동기념공원'}:x)};
  assert.deepEqual(ui.바뀐점(전,하나),['A안: 1일차 대구 동성로거리 → 국채보상운동기념공원']);
  const 순서={안id:'A',일정:[전.일정[0],전.일정[3],전.일정[2],전.일정[1],전.일정[4],전.일정[5],전.일정[6]]};
  assert.deepEqual(ui.바뀐점(전,순서),['A안: 1일차 방문 순서 바뀜']);
});

test('12/03 AI 검사 중에도 저녁 후보 수정 버튼은 사라지지 않고 흐리게(누를 수 없게) 보인다',()=>{
  const 일정=[{일차:1,시간칸:'저녁',이름:'저녁 고르기',칸ID:'저녁-1',저녁후보수:3}];
  const 자료={버전:1,장소:[],관광수:0,도보분:0,도보구간:0,확인수:0,일정};
  const 검사중=ui.비교표([{안id:'A',이름:'A안',보는중:true,자료,수정:false},{안id:'B',이름:'B안',자료,수정:false}],{});
  assert.match(검사중,/<button type="button" class="ab-meal-edit" disabled title="AI 검사가 끝나면 고칠 수 있어요">저녁 후보 확인·수정<\/button>/);
  assert.doesNotMatch(검사중,/data-meal-edit=/);   // 누르는 연결이 붙지 않는다
  const 끝남=ui.비교표([{안id:'A',이름:'A안',보는중:true,자료,수정:true},{안id:'B',이름:'B안',자료,수정:true}],{});
  assert.match(끝남,/data-meal-edit="A"/);assert.doesNotMatch(끝남,/ab-meal-edit" disabled/);
});

test('12/03 첫 코스가 나와도 먼저 넘기지 않고, 끝까지 지켜본 작업은 끝나면 코스 화면으로 저절로 넘어간다',()=>{
  const src=fs.readFileSync(path.join(path.resolve(__dirname,'..'),'담당자화면/plan.js'),'utf8');
  assert.doesNotMatch(src,/id="seeEarly"/);   // '첫 코스 먼저 보기' 버튼 없음
  assert.match(src,/else if\(v\.화면==='코스'\)\{[\s\S]{0,200}?return;\s*\}/);   // 서버의 이른 '코스' 이동 알림은 무시
  assert.match(src,/p\.상태==='완료'&&보던진행&&currentView==='run'\)끝나면코스로\(p\)/);
  assert.match(src,/async function 끝나면코스로\(p\)\{[\s\S]*?loadList\(p\.시험id\)/);
});

test('12/03 B안이 없어도 예전 세로 목록 대신 같은 표 모양: A안 열 + B 자리에 미생성 카드와 이유',()=>{
  const 일정=[{일차:1,시간칸:'낮',이름:'중구 근대골목',머무는시간:60},{일차:1,시간칸:'저녁',이름:'저녁 고르기',칸ID:'저녁-1',저녁후보수:3}];
  const 표=ui.비교표([{안id:'A',이름:'A안',보는중:true,자료:{관광수:1,일정},수정:true}],{빠진B:{표시:'미생성',이유:'후보가 부족해요'}});
  assert.match(표,/A안 한눈에 보기/);
  assert.match(표,/class="ab-plan ab-c1 ab-missing"[\s\S]*미생성[\s\S]*후보가 부족해요/);
  assert.doesNotMatch(표,/색칠된 줄|둘 다/);   // 비교할 안이 없으니 차이 색·'둘 다' 버튼 없음
  assert.match(표,/data-meal-edit="A"/);
});

test('12/03 수요 해석은 알 수 있는 것과 주의할 점으로 나눠 표로 그린다',()=>{
  assert.deepEqual(ui.요약나누기('서문시장이 많이 찾는 곳이다 [R01] (주의: 중구만 따로 본 값은 아니다)'),{앎:'서문시장이 많이 찾는 곳이다 [R01]',주의:'중구만 따로 본 값은 아니다'});
  assert.deepEqual(ui.요약나누기('같은 방향이지만 표본 144명이다.'),{앎:'같은 방향이다.',주의:'표본 144명이다.'});   // 예전 긴 문장
  assert.deepEqual(ui.요약나누기('문화유산 관심이 높다.'),{앎:'문화유산 관심이 높다.',주의:''});
  assert.deepEqual(ui.마디나누기('높게 나타났고, 확인된다.'),['높게 나타났고','확인된다.']);
  assert.deepEqual(ui.요약나누기('관광호텔이 많았다. 다만 대구 전체 값이라 단정할 수 없다.'),{앎:'관광호텔이 많았다.',주의:'대구 전체 값이라 단정할 수 없다.'});   // '다만' 문장은 주의로
  const 소스=fs.readFileSync(path.join(__dirname,'../담당자화면/plan.js'),'utf8');
  assert.match(소스,/class="lb-full-table"[\s\S]*알 수 있는 것[\s\S]*주의할 점/);
  const 지시=fs.readFileSync(path.join(__dirname,'../../.claude/agents/수요요약.md'),'utf8');
  assert.match(지시,/\(주의: 한계\)/);
});
