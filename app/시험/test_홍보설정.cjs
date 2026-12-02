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

test("홍보 코스 요약은 읽기 전용이며 일정 선택 폼이 없다",()=>{const html=확정요약({안id:"B",버전:2,기본값:{코스이름:"테스트"},코스요약:[{일차:1,시간칸:"낮",장소명:"<script>bad</script>"}]});assert.match(html,/B안 · 2버전/);assert.doesNotMatch(html,/<input|<select|<script>/);assert.match(html,/&lt;script&gt;/);});

test('홍보 작성판 장면 카드는 실제 홍보물 톤대로 낮·저녁·밤 색을 고른다',()=>{
  const {칸묶음,어두움}=require('../담당자화면/promo.js');
  assert.equal(칸묶음('낮'),'day');assert.equal(칸묶음('점심'),'day');assert.equal(칸묶음('저녁'),'eve');assert.equal(칸묶음('숙박'),'night');
  assert.equal(어두움('A+B','밤'),true);assert.equal(어두움('A+B','낮'),false);assert.equal(어두움('B','낮'),true);assert.equal(어두움('A','밤'),false);
});
