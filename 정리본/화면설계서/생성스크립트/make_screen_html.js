// 화면설계서 검토본 HTML — draft.js 내용을 시스템_아키텍처_구성도_검토본.html 과 같은 모양으로.
// 사용: node make_screen_html.js <출력.html> <캡처폴더(출력 기준 상대경로)>
const fs = require('fs'), path = require('path');
const [OUT, CAPREL] = process.argv.slice(2);
const d = require('./draft.js');
const e = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const br = s => e(s).replace(/\n/g, '<br>');
const capDir = path.resolve(path.dirname(OUT), CAPREL);
const table = (head, rows, cls = '') => `<div class="table-wrap card${cls}"><table><thead><tr>${head.map(h => `<th>${e(h)}</th>`).join('')}</tr></thead><tbody>${rows.map(r => `<tr>${r.map(c => `<td>${br(c)}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`;
const who = id => ({ P: '직원 코스 기획실', T: '구매자 모바일 웹', D: '별도 창', A: '운영 로그' }[id[0]]);

const screen = s => {
  const has = fs.existsSync(path.join(capDir, `${s.id}.png`));
  const mobile = s.id.startsWith('T');
  const img = has
    ? `<a href="${CAPREL}/${s.id}.png" target="_blank"><img src="${CAPREL}/${s.id}.png" alt="${e(s.id)} ${e(s.name)} 화면 캡처" loading="lazy"></a>`
    : `<div class="nocap"><b>캡처 못 함</b><span>${e(d.captureMissing?.[s.id] || '')}</span></div>`;
  const more = [['다음 화면', s.next], ['오류 · 예외', s.error], ['참고', s.note]].filter(x => x[1]);
  return `<article class="sheet card" id="${e(s.id)}">
  <div class="sheet-head"><span class="sid">${e(s.id)}</span><h3>${e(s.name)}</h3><span class="tag">${e(who(s.id))}</span><code>${e(s.path)}</code></div>
  <p class="small">IA 위치: ${e(s.ia)} · ${e(s.short)}</p>
  <div class="sheet-body${mobile ? ' mobile' : ''}"><figure class="shot">${img}</figure>
  <div><p>${br(s.desc)}</p>
  <table><thead><tr><th>번호</th><th>UI 요소</th><th>설명 · 동작</th></tr></thead><tbody>${s.items.map((it, i) => `<tr><td>${i + 1}</td><td class="role">${e(it[0])}</td><td>${br(it[1])}</td></tr>`).join('')}</tbody></table>
  ${more.length ? `<dl>${more.map(([k, v]) => `<dt>${k}</dt><dd>${br(v)}</dd>`).join('')}</dl>` : ''}</div></div>
</article>`;
};

const nav = [['overview', '1 개요'], ['ia', '2 메뉴 구조(IA)'], ['flow', '3 화면 흐름'], ['list', '4 화면 목록'], ['sheets', '5 화면 장표'], ['scope', '6 기준과 확인 범위']];
const sec = (id, n, h, lead, body) => `<section id="${id}"><div class="section-head"><span class="num">${n}</span><h2>${h}</h2></div>${lead ? `<p class="lead">${lead}</p>` : ''}${body}</section>`;
const cover = Object.fromEntries(d.cover);
const capN = d.screens.filter(s => fs.existsSync(path.join(capDir, `${s.id}.png`))).length;

const html = `<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>하루하루 화면설계서 ${e(d.version)}</title>
<style>
:root{color-scheme:light;--bg:#f6f7f4;--paper:#fff;--ink:#17221d;--muted:#65736b;--line:#dce3de;--green:#176b48;--green2:#e9f4ee;--blue:#eaf1f8;--amber:#fff4df;--shadow:0 10px 30px #16331b0b}
*{box-sizing:border-box}html{scroll-behavior:smooth;scroll-padding-top:78px}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.7 "Malgun Gothic","Apple SD Gothic Neo",system-ui,sans-serif}a{color:var(--green)}.wrap{max-width:1180px;margin:auto;padding-inline:24px}
.hero{background:#174a31;color:white;padding:52px 0 38px}.eyebrow{font-size:12px;letter-spacing:.12em;text-transform:uppercase;opacity:.78}.hero h1{font-size:clamp(30px,4vw,46px);line-height:1.2;margin:10px 0 14px;letter-spacing:-.04em}.hero p{max-width:830px;color:#e1eee6;margin:0}.meta{margin-top:22px;display:flex;gap:8px;flex-wrap:wrap}.pill{border:1px solid #ffffff50;border-radius:99px;padding:3px 10px;font-size:12px}
nav{position:sticky;top:0;z-index:4;background:color-mix(in srgb,var(--paper) 94%,transparent);backdrop-filter:blur(12px);border-bottom:1px solid var(--line)}nav .wrap{display:flex;gap:18px;overflow:auto;padding-block:12px;white-space:nowrap}nav a{font-size:13px;text-decoration:none;color:var(--muted)}nav a:hover{color:var(--green)}
main{padding:28px 0 64px}section{margin:26px 0 40px}.section-head{display:flex;align-items:baseline;gap:12px;margin-bottom:15px}.num{font-size:12px;font-weight:700;color:var(--green);background:var(--green2);border-radius:99px;padding:3px 9px}.section-head h2{font-size:24px;letter-spacing:-.03em;margin:0}.lead{color:var(--muted);margin:5px 0 18px}.card{background:var(--paper);border:1px solid var(--line);border-radius:14px;padding:20px;box-shadow:var(--shadow)}.note{border-left:4px solid #c69232;background:var(--amber);padding:12px 15px;border-radius:0 10px 10px 0;color:#57451e;font-size:13px;margin:16px 0}.callout{border-left:4px solid var(--green);background:var(--green2);padding:13px 16px;border-radius:0 10px 10px 0;margin:16px 0}
table{width:100%;border-collapse:collapse;font-size:13px}th,td{text-align:left;vertical-align:top;border-bottom:1px solid var(--line);padding:10px 9px}th{color:var(--muted);font-weight:600;background:#f8faf8}code{font:12px/1.5 ui-monospace,Consolas,monospace;background:#f1f3f1;border-radius:4px;padding:1px 4px;overflow-wrap:anywhere}.role{font-weight:700;white-space:nowrap}td:first-child{min-width:76px}.tag{display:inline-block;border:1px solid var(--line);border-radius:99px;padding:1px 7px;font-size:11px;white-space:nowrap}.small{font-size:12px;color:var(--muted)}.table-wrap+.table-wrap{margin-top:14px}
.flowtext{margin:0;padding-left:0;list-style:none;font-size:14px}.flowtext li{padding:4px 0;white-space:pre-wrap}
.shots{display:grid;grid-template-columns:repeat(auto-fill,minmax(170px,1fr));gap:10px;margin-top:14px}.shots a{display:block;text-decoration:none;color:var(--ink);font-size:12px}.shots img{width:100%;aspect-ratio:16/10;object-fit:cover;object-position:top;border:1px solid var(--line);border-radius:8px;background:#fff}.shots .nocap-mini{aspect-ratio:16/10;border:1px dashed #c69232;border-radius:8px;background:var(--amber);display:grid;place-items:center;color:#57451e}
.sheet{margin:0 0 22px}.sheet-head{display:flex;align-items:center;gap:10px;flex-wrap:wrap}.sheet-head h3{margin:0;font-size:19px;letter-spacing:-.02em}.sid{font-weight:700;color:#fff;background:var(--green);border-radius:8px;padding:2px 9px;font-size:13px}.sheet-body{display:grid;grid-template-columns:minmax(0,1.25fr) minmax(0,1fr);gap:20px;margin-top:10px}.sheet-body.mobile{grid-template-columns:300px minmax(0,1fr)}.shot{margin:0}.shot img{width:100%;border:1px solid var(--line);border-radius:10px;display:block}.sheet-body>div>p{margin:0 0 10px}.nocap{border:1px dashed #c69232;background:var(--amber);border-radius:10px;padding:30px 18px;color:#57451e;font-size:13px;display:grid;gap:6px;min-height:200px;align-content:center}
dl{display:grid;grid-template-columns:88px 1fr;gap:4px 10px;font-size:13px;margin:12px 0 0}dt{color:var(--muted);font-weight:600}dd{margin:0}
footer{padding:24px 0;border-top:1px solid var(--line);color:var(--muted);font-size:12px}
@media(max-width:860px){.wrap{padding-inline:16px}.sheet-body,.sheet-body.mobile{grid-template-columns:1fr}.table-wrap{overflow-x:auto}.section-head h2{font-size:21px}}
@media print{body{background:white;font-size:10pt}.hero{background:white;color:#17221d;padding:20px 0;border-bottom:2px solid #174a31}.hero p{color:#425249}nav{display:none}.card{box-shadow:none}.sheet{break-inside:avoid}a{color:inherit;text-decoration:none}}
</style>
</head>
<body>
<header class="hero"><div class="wrap">
  <div class="eyebrow">SCREEN SPECIFICATION · REVIEW DRAFT</div>
  <h1>하루하루 화면설계서</h1>
  <p>직원 코스 기획실 · 운영 로그 · 별도 창 · 구매자 모바일 웹의 메뉴 구조(IA), 화면 흐름, 화면별 UI와 동작을 실제 앱 캡처와 함께 정리했습니다.</p>
  <div class="meta"><span class="pill">${e(cover['버전'])}</span><span class="pill">작성: ${e(cover['작성자'])} · ${e(cover['작성일'])}</span><span class="pill">화면 ${d.screens.length}개 · 캡처 ${capN}장</span></div>
</div></header>
<nav><div class="wrap">${nav.map(([id, t]) => `<a href="#${id}">${t}</a>`).join('')}</div></nav>
<main class="wrap">
<div class="note">${e(d.banner)}. 실행 화면으로 확인하지 못한 내용은 "(확인 필요)"로 표시했습니다.</div>
${sec('overview', '01', '개요', '', table(['항목', '내용'], d.overview) + table(['구분', '규칙', '예시'], d.idRules) + table(['공통 요소', '규칙'], d.common))}
${sec('ia', '02', '메뉴 구조 (IA)', '메뉴 단계와 화면 ID. 화면 ID를 누르면 장표로 갑니다.', `<div class="table-wrap card"><table><thead><tr><th>1단계 메뉴</th><th>2단계 메뉴</th><th>3단계 메뉴</th><th>화면 ID</th><th>비고</th></tr></thead><tbody>${d.ia.map(r => `<tr><td class="role">${e(r[0])}</td><td>${e(r[1])}</td><td>${e(r[2])}</td><td><a href="#${e(r[3])}">${e(r[3])}</a></td><td>${e(r[4])}</td></tr>`).join('')}</tbody></table></div>`)}
${sec('flow', '03', '화면 흐름', '', `<div class="card"><ul class="flowtext">${d.flowText.map(t => `<li>${e(t)}</li>`).join('')}</ul></div>` + table(['번호', '출발 화면', '조건 · 사용자 동작', '도착 화면', '비고'], d.flows.map((f, i) => [i + 1, ...f])))}
${sec('list', '04', '화면 목록', '캡처를 누르면 해당 장표로 갑니다.', table(['화면 ID', '화면명', 'IA 위치', '설명'], d.screens.map(s => [s.id, s.name, s.ia, s.short])) + `<div class="shots">${d.screens.map(s => `<a href="#${e(s.id)}">${fs.existsSync(path.join(capDir, `${s.id}.png`)) ? `<img src="${CAPREL}/${s.id}.png" alt="" loading="lazy">` : '<div class="nocap-mini">캡처 못 함</div>'}<b>${e(s.id)}</b> ${e(s.name)}</a>`).join('')}</div>`)}
${sec('sheets', '05', '화면 장표', '왼쪽 캡처, 오른쪽 UI 요소와 동작. 캡처를 누르면 원본 크기로 열립니다.', d.screens.map(screen).join('\n'))}
${sec('scope', '06', '기준과 확인 범위', '', table(['항목', '내용'], [['기준 앱 설계', cover['기준 앱 설계']], ['검토자', cover['검토자']], ...Object.entries(d.captureMissing || {}).map(([k, v]) => [`${k} 캡처 못 함`, v])]) + table(['버전', '날짜', '작성자', '바뀐 내용'], d.history))}
</main>
<footer><div class="wrap">하루하루 화면설계서 ${e(d.version)} · 생성: make_screen_html.js (내용은 draft.js)</div></footer>
</body>
</html>`;
fs.writeFileSync(OUT, html);
console.log('written', OUT, 'captures', capN);
