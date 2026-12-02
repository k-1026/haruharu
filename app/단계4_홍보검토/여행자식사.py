"""구매자 모바일 웹의 선택형 저녁 메모. 주문·예약·혜택·인증 기능 없음."""
import json


def 일본어상호():
    """일본어 화면의 식당 이름 {국문 상호: '국문 상호（가타카나 읽기）'}. 번역 용어집 2장(v0.14, 12/01 사람1 · 사람2 합의)에
    적힌 예만 쓴다. 가타카나 읽기는 AI 초안(원어민 검수 전)이고, 용어집에 없는 식당은 지어내지 않고 한글 상호만 보인다."""
    import re
    from pathlib import Path
    text=(Path(__file__).resolve().parents[2]/'지침/4_홍보검토/12_번역_용어집.md').read_text(encoding='utf-8')
    out={ko:f'{ko}（{kana}）' for ko,kana in re.findall(r'`([가-힣][가-힣 ]*?)（([^）`]+)）`',text)}
    # 지점명: '삼덕통닭 동성로점 → サムドクトンダク 東城路店' (장소 표기 + 店)
    for ko,kana in re.findall(r'([가-힣]+ [가-힣]+점) → ([ァ-ヶー]+ [^\s)`]+店)',text):
        out[ko]=f'{ko}（{kana}）'
    return out


def _외국어상호(name):
    """12/02 사용자 결정: 영어·중국어 화면 식당 이름 = 국문 상호 + (로마자 읽기). 규칙으로 만든 AI 초안(낱말.식당이름들)."""
    from app.단계4_홍보검토.낱말 import 식당이름들
    names=식당이름들(name)
    return {'nameI18n':names} if names else {}


def 저녁목록(course, conditions):
    return _식사후보(course, conditions, '저녁')


def 점심목록(course, conditions):
    """12/01 사용자 결정: 점심도 저녁처럼 식당 후보(치킨 제외, 랜덤 최대 3곳)를 보여 주고 고르게 한다. 같은 모양."""
    return _식사후보(course, conditions, '점심')


def _식사후보(course, conditions, 시간칸):
    from app.단계3_코스검토.식사선택 import 후보목록, 기본후보, 이야기치킨
    meals={m.get('칸ID'):m for m in course.get('식사목록',[])}
    ja=일본어상호()
    result=[]
    for row in course.get('칸목록',[]):
        if row.get('시간칸')!=시간칸:continue
        reports=후보목록(course,row,conditions)
        saved=(meals.get(row.get('칸ID'),{}).get('후보묶음') or {}).get('후보',[])
        names=기본후보(course,row,reports)
        order={n:i for i,n in enumerate(names)}
        chosen=sorted([r for r in reports if r['장소명'] in names],key=lambda r:(not r.get('치킨'),bool(r.get('오류')),order.get(r['장소명'],0)))
        # 11/30 사용자 결정: 치킨 이야기 카드의 원주통닭이 자동 후보에서 빠졌으면(걸어서 20분 초과) 관광객 화면에만 맨 뒤
        # '조금 멀어요' 후보로 붙인다. 직원이 저장한 후보 묶음이 있으면 그것을 그대로 따른다. 직원 저장·판정은 바꾸지 않는다.
        far=set()
        if 시간칸=='저녁' and not saved and not any(이야기치킨 in r['장소명'] for r in chosen):
            story=[r for r in reports if 이야기치킨 in r['장소명'] and r.get('치킨') and not r.get('오류') and not r.get('구역형') and r.get('분류')!='불가']
            if story:chosen.append(story[0]);far.add(story[0]['장소명'])
        result.append({'id':row['칸ID'],'day':row.get('일차',1),'candidates':[
            {'id':r['장소명'],'name':r['이름'],**({'nameJa':ja[r['이름']]} if r['이름'] in ja else {}),**_외국어상호(r['이름']),'chicken':bool(r.get('치킨')),'point':r.get('좌표'),
             'available':not r.get('오류') and not r.get('구역형') and r.get('분류')!='불가' and r.get('반영가능',True),
             'walk':next((l.get('분') for l in r.get('후보이동',[]) if l.get('도착')==r['장소명']),None),
             'night':next((l.get('분') for l in r.get('후보이동',[]) if l.get('출발')==r['장소명']),None),'far':r['장소명'] in far or (시간칸=='저녁' and (next((l.get('분') for l in r.get('후보이동',[]) if l.get('도착')==r['장소명']),None) or 0)>20)}
            for r in chosen if not r.get('구역형')]})
    return result


def 선택영역(course, conditions, key):
    data=json.dumps({'key':key,'meals':저녁목록(course,conditions)},ensure_ascii=False).replace('<','\\u003c')
    return '''<section id="dinner"><h2>저녁은 원하는 곳에서</h2><p data-dinner-intro>치킨을 포함한 후보를 참고하거나 다른 곳에서 자유롭게 식사하세요. 식사는 개별 선택·개별 결제입니다.</p><p class="note" data-dinner-note>선택은 이 기기의 식사 메모입니다. 예약·시식권·공통 일정 변경이 아니며, 영업시간과 이동을 확인하고 이용하세요.</p><div id="dinnerChoices"></div><p id="dinnerMessage" role="status"></p></section>
<style>#dinner{scroll-margin-top:70px}#dinner .dinner-options{display:grid;gap:10px}#dinner button{min-height:48px;white-space:normal;overflow-wrap:anywhere;text-align:left;border:1px solid #ded6c7;border-radius:12px;padding:12px;background:#fff;color:#292724;font:inherit;width:100%}#dinner button[aria-pressed=true]{border:2px solid #bc6c1c;background:#fff0d8}#dinner button:disabled{opacity:.6}#dinner .dinner-row{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:6px;align-items:center}#dinner .dinner-row a{padding:10px;font-size:12px}#dinner small{display:block;font-size:12px}#dinner h3{font-size:16px}</style>
<script type="module">
const data=DATA,root=document.getElementById('dinnerChoices'),message=document.getElementById('dinnerMessage');
const key='haruharu:dinner:'+data.key;let selected={};
try{selected=JSON.parse(localStorage.getItem(key)||'{}');if(!selected||typeof selected!=='object'||Array.isArray(selected))selected={};}catch{}
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
function render(){
 const ja=document.documentElement.lang==='ja';
 document.querySelector('#dinner h2').textContent=ja?'夕食はお好きなお店で':'저녁은 원하는 곳에서';
 document.querySelector('[data-dinner-intro]').textContent=ja?'チキンなどの候補を参考に、ほかのお店も自由に選べます。食事は各自で選び、お支払いください。':'치킨을 포함한 후보를 참고하거나 다른 곳에서 자유롭게 식사하세요. 식사는 개별 선택·개별 결제입니다.';
 document.querySelector('[data-dinner-note]').textContent=ja?'この端末の食事メモです。予約・試食券ではありません。営業時間と移動をご確認ください。':'선택은 이 기기의 식사 메모입니다. 예약·시식권·공통 일정 변경이 아니며, 영업시간과 이동을 확인하고 이용하세요.';
 root.innerHTML=data.meals.map((m,i)=>`<h3>DAY ${esc(m.day)} · ${ja?'夕食':'저녁'}</h3><div class="dinner-options">${m.candidates.map((c,j)=>`<div class="dinner-row"><button data-dinner="${i}" data-choice="${j}" aria-pressed="${selected[m.id]===c.id}" ${c.available?'':'disabled'}>${c.chicken?(ja?'チキン · ':'치킨 · '):''}${esc(c.name)}${c.available?'':`<small>${ja?'この日程では選択できません':'현재 일정에서는 선택하기 어려운 후보입니다'}</small>`}</button>${c.point?`<a rel="noopener" href="nmap://place?lat=${c.point[0]}&lng=${c.point[1]}&name=${encodeURIComponent(c.name)}&appname=haruharu">${ja?'NAVER地図':'네이버지도'}</a> <small><a target="_blank" rel="noopener" href="https://map.kakao.com/link/map/${encodeURIComponent(c.name)},${c.point[0]},${c.point[1]}">${ja?'アプリがない場合':'앱이 없으면 웹'}</a></small>`:''}</div>`).join('')}<button data-dinner="${i}" data-choice="free" aria-pressed="${selected[m.id]==='free'}">${ja?'ほかのお店で自由に食事':'다른 곳에서 자유롭게 식사'}</button></div>`).join('') || '<p>이 코스에는 저녁 일정이 없습니다.</p>';
}
root.addEventListener('click',e=>{const b=e.target.closest('[data-dinner]');if(!b||b.disabled)return;const m=data.meals[Number(b.dataset.dinner)],choice=b.dataset.choice==='free'?'free':m.candidates[Number(b.dataset.choice)]?.id;if(!choice)return;
 try{const next={...selected,[m.id]:choice};localStorage.setItem(key,JSON.stringify(next));selected=next;render();message.textContent=document.documentElement.lang==='ja'?'この端末に保存しました。予約・特典の利用とは別です。':'이 기기에 저녁 선택을 저장했습니다. 식당 이용·예약·혜택 사용은 별도입니다.';}catch{message.textContent='이 브라우저에서 개인 선택을 저장할 수 없습니다.';}
});
new MutationObserver(render).observe(document.documentElement,{attributes:true,attributeFilter:['lang']});render();
</script>'''.replace('DATA',data,1)
