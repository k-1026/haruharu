// 리플릿(A4 가로 3단 접지, 6면) 공통 코드. common.js(T)와 course.js(window.COURSE)를 먼저 불러온다.
// 겉면 = [뒷면 | 안쪽으로 접히는 날개 | 표지], 안쪽면 = 장소 3칸. 한 면은 1123×794px(A4 가로, 96dpi).
(function () {
  var C = window.COURSE || {}, L = window.L = { C: C, W: 1123, H: 794 };
  var ICON = {
    shoe: '<path d="M8 36h40v8H8z"/><path d="M8 36c0-9 6-14 13-14 5 6 12 7 19 7 4 0 8 3 8 7"/>',
    clock: '<circle cx="28" cy="28" r="18"/><path d="M28 17v12l8 5"/>',
    fork: '<path d="M18 10v14c0 4 3 6 6 6s6-2 6-6V10M24 10v38"/><path d="M42 10c-6 4-8 12-6 20h6v18"/>',
    dot: '<circle cx="28" cy="28" r="10"/>'
  };
  var ORDER = ['shoe', 'clock', 'fork'];
  L.icon = function (i, size) {
    return '<svg viewBox="0 0 56 56" width="' + size + '" height="' + size + '" fill="none" stroke="currentColor" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + (ICON[ORDER[i]] || ICON.dot) + '</svg>';
  };
  // 장소를 순서대로 k칸에 고르게 나눈다 (4곳 → 2·1·1)
  L.groups = function (S, k) {
    var out = [], i = 0, base = Math.floor(S.length / k), extra = S.length % k;
    for (var c = 0; c < k; c++) { var n = base + (c < extra ? 1 : 0); out.push(S.slice(i, i + n)); i += n; }
    return out;
  };
  L.heading = function (g) { var t = []; g.forEach(function (s) { if (t.indexOf(s.time) < 0) t.push(s.time); }); return t.join(' · '); };
  L.photoH = function (count) { return Math.min(330, Math.floor(680 / count) - 195); };
  // 뒷면 아래쪽 '오늘의 순서' 목록 (장소 순서대로)
  L.route = function () {
    return '<ol class="route">' + (C.stops || []).map(function (s, i) { return '<li><b>' + (i + 1) + '</b><span><i>' + T.esc(s.time) + '</i>' + T.esc(s.short || s.place) + '</span></li>'; }).join('') + '</ol>';
  };
  L.qr = function () {   // 앱이 QR 이미지를 줄 때만 그린다 (course.leaflet.qr = {src, label}). 기본값 null = 아무것도 없음
    var q = (C.leaflet || {}).qr;
    if (!q) return '';
    return q.src ? '<img class="qr" src="' + q.src + '" alt="' + T.esc(q.label || 'QR') + '">' : '<div class="qr hold">QR 자리</div>';
  };
  L.validate = function () {
    var e = [], S = C.stops || [], lf = C.leaflet || {};
    if (!C.cover || !C.cover.title) e.push('cover.title 이 없어요');
    if (S.length < 3 || S.length > 6) e.push('리플릿은 장소 3~6개 (지금 ' + S.length + '개)');
    S.forEach(function (s, i) {
      var p = 'stops[' + i + '] ';
      ['time', 'place', 'fact'].forEach(function (k) { if (!s[k]) e.push(p + k + ' 이(가) 없어요'); });
      if ((s.fact || '').length > 64) e.push(p + 'fact는 64자 이하');
      if (s.photo && !s.credit) e.push(p + '사진을 쓰면 credit이 필요해요');
    });
    if ((lf.tips || []).length > 3) e.push('leaflet.tips는 3개까지');
    (lf.tips || []).forEach(function (t, i) { if (t.length > 26) e.push('leaflet.tips[' + i + '] 26자 이하'); });
    if (!C.closing || !C.closing.title) e.push('closing.title 이 없어요');
    return e;
  };
  // 겉면·안쪽면 HTML을 받아 위아래로 쌓고, #0 / #1 로 한 면만 보여 준다
  L.mount = function (outer, inner) {
    var errs = L.validate(), face = location.hash.slice(1);
    document.getElementById('deck').innerHTML = '<section class="face" id="outer">' + outer + '</section><section class="face" id="inner">' + inner + '</section>';
    document.body.style.height = (face === '' ? L.H * 2 : L.H) + 'px';
    document.body.style.marginTop = -L.H * (face || 0) + 'px';
    window.__errors = errs;
    if (errs.length) document.body.insertAdjacentHTML('beforeend', '<pre style="position:fixed;left:0;top:0;z-index:9;margin:0;padding:12px;background:#c00;color:#fff;font:16px/1.4 sans-serif;white-space:pre-wrap">' + T.esc(errs.join('\n')) + '</pre>');
  };
})();
