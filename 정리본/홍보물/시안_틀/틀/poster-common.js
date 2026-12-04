// 포스터(A3 세로) 공통 코드. common.js(T)와 course.js(window.COURSE)를 먼저 불러온다.
// 한 장 = 1123×1587px (A3·A2 세로 비율, 96dpi). 인쇄용은 3배(3369×4761)로 저장한다.
(function () {
  var C = window.COURSE || {}, P = window.P = { C: C, W: 1123, H: 1587 };
  var pc = C.poster || {};
  P.headline = pc.headline || (C.cover || {}).title || '';          // 큰 문장 (18자 이내, \n 줄바꿈 가능)
  P.sub = pc.sub || (C.cover || {}).subtitle || '';                  // 작은 문장 (40자 이내)
  P.stops = C.stops || [];
  P.nightPhoto = function () {
    for (var i = P.stops.length - 1; i >= 0; i--) if (P.stops[i].time === '밤' && P.stops[i].photo) return P.stops[i];
    return P.stops.filter(function (s) { return s.photo; })[0] || null;
  };
  // 쓴 사진의 출처를 한 줄로 모은다
  P.credits = function (list) {
    var labels = [], srcs = [];
    list.forEach(function (s) {
      if (!s || !s.photo || !s.credit) return;
      var i = s.credit.lastIndexOf(' · '), lb = i < 0 ? '' : s.credit.slice(0, i), sr = i < 0 ? s.credit : s.credit.slice(i + 3);
      if (lb && labels.indexOf(lb) < 0) labels.push(lb);
      if (srcs.indexOf(sr) < 0) srcs.push(sr);
    });
    return (labels.length ? labels.join(' / ') + ' · ' : '') + srcs.join(' / ');
  };
  // S자 길: t(0~1)에서 좌표. 포스터마다 시작·끝과 폭을 다르게 쓴다
  P.qr = function (style) {   // 앱이 QR 이미지를 줄 때만 그린다 (course.poster.qr = {src, label}). 기본값 null = 아무것도 없음
    var q = pc.qr;
    if (!q) return '';
    var box = q.src ? '<img src="' + q.src + '" alt="' + T.esc(q.label || 'QR') + '" style="width:100%;height:100%;object-fit:contain">' : '<span style="font-size:20px;font-weight:700">QR 자리</span>';
    return '<div style="position:absolute;' + (style || 'right:60px;bottom:200px') + ';width:170px;height:170px;background:#fff;border-radius:18px;padding:10px;display:flex;align-items:center;justify-content:center;color:#222">' + box + '</div>' +
      (q.label ? '<p style="position:absolute;' + (style || 'right:60px;bottom:200px').replace('bottom:', 'bottom:-') + '"></p>' : '');
  };
  P.validate = function () {
    var e = [], S = P.stops;
    var hl = P.headline.replace(/\n/g, '');
    if (!hl) e.push('poster.headline(또는 cover.title)이 없어요');
    if (hl.length > 18) e.push('큰 문장은 18자 이하 (지금 ' + hl.length + '자)');
    if (P.sub.length > 40) e.push('작은 문장은 40자 이하 (지금 ' + P.sub.length + '자)');
    if (S.length < 2 || S.length > 6) e.push('포스터는 장소 2~6개 (지금 ' + S.length + '개)');
    S.forEach(function (s, i) {
      var p = 'stops[' + i + '] ';
      ['time', 'place'].forEach(function (k) { if (!s[k]) e.push(p + k + ' 이(가) 없어요'); });
      if ((s.short || s.place || '').length > 8) e.push(p + 'short(짧은 이름)는 8자 이하');
      if (s.photo && !s.credit) e.push(p + '사진을 쓰면 credit이 필요해요');
    });
    return e;
  };
  // 폭 맞춤: 글자 수가 같아도 일본어는 훨씬 넓게 차서(18자 → 1440px) 화면 밖으로 잘린다.
  // 큰 문장(h1)은 가장 긴 줄이 포스터 폭 안에 들어오게 글자를 줄이고, 줄인 만큼 위쪽을 내려 같은 자리에 둔다.
  // 작은 문장(.sub)은 원래 한 줄 자리 + 28px 안에 들어오도록 줄인다(아래 핀·길과 겹침 방지). 24px 아래로는 줄이지 않는다.
  P.fit = function () {
    var h1 = document.querySelector('h1'), sub = document.querySelector('.sub'), info = window.__fit = {};
    var px = function (el) { return parseFloat(getComputedStyle(el).fontSize); };
    if (h1) {
      var maxW = h1.clientWidth - 150, r = document.createRange(), measure = function () {
        r.selectNodeContents(h1);
        var w = 0, rects = r.getClientRects(), i;
        for (i = 0; i < rects.length; i++) w = Math.max(w, rects[i].width);
        return w;
      };
      var w0 = measure(), f0 = px(h1), h0 = h1.getBoundingClientRect().height;
      if (w0 > maxW) {
        h1.style.fontSize = Math.max(70, Math.floor(f0 * maxW / w0)) + 'px';
        h1.style.top = (parseFloat(getComputedStyle(h1).top) + (h0 - h1.getBoundingClientRect().height) / 2) + 'px';
      }
      info.h1 = { from: f0, to: px(h1), widest: Math.round(Math.min(w0, maxW)) };
    }
    if (sub) {
      sub.style.padding = '0 70px';   // 가장자리에 붙지 않게
      var limit = sub.getBoundingClientRect().top + parseFloat(getComputedStyle(sub).lineHeight === 'normal' ? px(sub) * 1.5 : getComputedStyle(sub).lineHeight) + 28, f = px(sub);
      while (sub.getBoundingClientRect().bottom > limit && f > 24) { f -= 1; sub.style.fontSize = f + 'px'; }
      info.sub = { to: f, lines: Math.round(sub.getBoundingClientRect().height / (f * 1.5)) };
    }
  };
  P.mount = function (html) {
    var errs = P.validate();
    document.getElementById('deck').innerHTML = html;
    // 글꼴(Do Hyeon 등)이 올라온 뒤에 재야 정확하다
    (document.fonts && document.fonts.ready ? document.fonts.ready : Promise.resolve()).then(P.fit);
    window.__errors = errs;
    if (errs.length) document.body.insertAdjacentHTML('beforeend', '<pre style="position:fixed;left:0;top:0;z-index:9;margin:0;padding:12px;background:#c00;color:#fff;font:18px/1.4 sans-serif;white-space:pre-wrap">' + T.esc(errs.join('\n')) + '</pre>');
  };
})();
