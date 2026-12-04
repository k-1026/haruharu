const {test}=require('node:test');
const assert=require('node:assert/strict');
const {재생성설정,확정요약}=require('../담당자화면/promo.js');

test('재생성은 확정 코스의 기본값과 이전 디자인 선택을 유지한다',()=>{
  const p={버전:2,기본값:{코스이름:'자동 제목',시작시각:'10:00'},선택지:{홍보물:['SNS','리플릿','포스터']}};
  const ctx={이전버전:2,이전확인:{코스이름:'내 제목',시작시각:'11:00',톤앤매너:'C',홍보물:['포스터']}};
  const before=JSON.stringify({p,ctx});const actual=재생성설정(p,ctx);
  assert.equal(actual.기본값.시작시각,'10:00');assert.equal(actual.기본값.코스이름,'자동 제목');
  assert.equal(actual.톤앤매너,'C');assert.deepEqual(actual.홍보물,['포스터']);
  assert.equal(JSON.stringify({p,ctx}),before);
});

test('코스 버전이 바뀌면 새 일정 기본값을 쓰고 디자인 선택만 유지한다',()=>{
  const p={버전:3,기본값:{시작시각:'09:00'},선택지:{홍보물:['SNS','리플릿']}};
  const actual=재생성설정(p,{이전버전:2,이전확인:{시작시각:'11:00',톤앤매너:'B',홍보물:['SNS']}});
  assert.equal(actual.기본값.시작시각,'09:00');assert.equal(actual.톤앤매너,'B');assert.deepEqual(actual.홍보물,['SNS']);
});

test('12/03 새로 만들 때 기본 홍보물은 SNS 카드뉴스·리플릿·포스터 세 가지(스탬프 투어 북은 직접 고름)',()=>{
  const p={버전:1,기본값:{},선택지:{홍보물:['SNS 카드뉴스','리플릿','포스터','스탬프 투어 북']}};
  assert.deepEqual(재생성설정(p,{}).홍보물,['SNS 카드뉴스','리플릿','포스터']);
});

test("홍보 코스 요약은 읽기 전용이며 일정 선택 폼이 없다",()=>{const html=확정요약({안id:"B",버전:2,기본값:{코스이름:"테스트"},코스요약:[{일차:1,시간칸:"낮",장소명:"<script>bad</script>"}]});assert.match(html,/B안 · 2버전/);assert.doesNotMatch(html,/<input|<select|<script>/);assert.match(html,/&lt;script&gt;/);});

test('홍보 작성판 장면 카드는 실제 홍보물 톤대로 낮·저녁·밤 색을 고른다',()=>{
  const {칸묶음,어두움}=require('../담당자화면/promo.js');
  assert.equal(칸묶음('낮'),'day');assert.equal(칸묶음('점심'),'day');assert.equal(칸묶음('저녁'),'eve');assert.equal(칸묶음('숙박'),'night');
  assert.equal(어두움('A+B','밤'),true);assert.equal(어두움('A+B','낮'),false);assert.equal(어두움('B','낮'),true);assert.equal(어두움('A','밤'),false);
});

test('12/02 SNS 카드뉴스는 고를 카드 없이 고른 톤의 틀 하나만 보이고, 다른 홍보물은 카드로 고른다',()=>{
  const {시안틀영역}=require('../담당자화면/promo.js');
  const r={디자인:{시안선택:{},새시안:[
    {종류:'SNS 카드뉴스',안내:[],시안:[],톤틀:{톤:'C',이름:'초록 정보형',설명:'초록 틀',주소:'/plan/design?id=h&kind=SNS+%EC%B9%B4%EB%93%9C%EB%89%B4%EC%8A%A4'}},
    {종류:'리플릿',안내:[],시안:[{id:'leaflet-a',이름:'사진 안내형',설명:'',주소:'/plan/design/tpl?t=leaflet-a',썸네일:'/t',쪽:1,가능:true}]}]}};
  const html=시안틀영역(r,['한국어']);
  const sns=html.split('data-kind="리플릿"')[0];
  assert.match(sns,/class="tpl-kind tpl-tone"/);
  assert.match(sns,/초록 정보형 틀/);
  assert.match(sns,/톤 · 정보 안내형/);
  assert.doesNotMatch(sns,/tpl-card|tpl-save/);
  assert.match(html,/data-id="leaflet-a"/);
  assert.match(html,/이 시안으로 정하기/);
});
