// 카드뉴스 틀 공통 코드. 페이지는 window.COURSE(course.json 내용)를 읽어 카드를 그린다.
// 카드 수 = 표지 1 + 장소 stops.length + 마무리 1 (최대 10장 → stops 최대 8, 이 틀들은 6까지)
(function () {
  var C = window.COURSE || {}, T = window.T = { C: C };
  var TIMES = ['낮', '점심', '저녁', '밤'];
  var ESC = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };

  T.esc = function (s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return ESC[c]; }); };
  T.br = function (s) { return T.esc(s).replace(/\n/g, '<br>'); };
  T.flat = function (s) { return T.esc(s).replace(/\n/g, ' '); };
  T.hl = function (s, words) { var h = T.br(s); (words || []).forEach(function (w) { h = h.replace(w, '<em>' + w + '</em>'); }); return h; };
  T.asset = function (f) { return (C.assets || '../assets/') + f; };
  T.night = function (kind) { return kind === '밤' || kind === 'closing'; };   // 별랜턴은 밤·마무리 장에만
  T.wy = function (x) { return 1170 + 38 * Math.sin(x / 170 + 0.5); };          // 이어지는 길의 높이

  // 캐릭터 한 명: 아래 끝(bottom) 기준으로 높이 h
  T.one = function (who, night, left, h, bottom) {
    return '<img class="duo" src="' + T.asset(who + '-' + (night ? 'night' : 'day') + '.webp') + '" alt="' +
      (night ? '별랜턴을 든 ' : '') + (who === 'yeouri' ? '여울이' : '포롱이') + '" style="left:' + left + 'px;top:' + ((bottom || 1340) - h) + 'px;height:' + h + 'px">';
  };
  // 두 캐릭터. cfg[주연] = {p:[x,높이], y:[x,높이]}, cfg.bottom = 바닥 y
  T.pair = function (cfg, lead, night) {
    var c = cfg[lead] || cfg.yeouri;
    return T.one('porong', night, c.p[0], c.p[1], cfg.bottom) + T.one('yeouri', night, c.y[0], c.y[1], cfg.bottom);
  };
  T.lead = function (s) { return s.lead || (s.time === '밤' ? 'porong' : 'yeouri'); };   // 낮·점심·저녁 설명=여울이, 밤 발견=포롱이
  T.photoPos = function (s) { return s.photo_pos || '50% 50%'; };

  T.validate = function (max) {
    var e = [], S = C.stops || [];
    if (!C.cover || !C.cover.title) e.push('cover.title 이 없어요');
    if (S.length < 1 || S.length > max) e.push('stops는 1~' + max + '개여야 해요 (지금 ' + S.length + '개)');
    S.forEach(function (s, i) {
      var p = 'stops[' + i + '] ';
      if (TIMES.indexOf(s.time) < 0) e.push(p + 'time은 낮/점심/저녁/밤 중 하나');
      ['place', 'title', 'fact', 'react'].forEach(function (k) { if (!s[k]) e.push(p + k + ' 이(가) 없어요'); });
      (s.title || '').split('\n').forEach(function (l) { if (l.length > 9) e.push(p + 'title 한 줄은 9자 이하 (줄바꿈 \\n 사용)'); });
      if ((s.fact || '').length > 64) e.push(p + 'fact(여울이 사실 문장)는 64자 이하');
      if ((s.react || '').length > 13) e.push(p + 'react(포롱이 말)는 13자 이하');
      if ((s.short || '').length > 8) e.push(p + 'short(짧은 이름)는 8자 이하');
      if (s.photo && !s.credit) e.push(p + '사진을 쓰면 credit(출처)이 필요해요');
    });
    if (!C.closing || !C.closing.title) e.push('closing.title 이 없어요');
    return e;
  };

  // 디자인 쪽에서 cover / stop / closing 함수를 넘기면 카드를 만든다
  T.mount = function (d) {
    var errs = T.validate(d.maxStops || 6), S = C.stops || [], n = S.length + 2;
    var kinds = ['cover'].concat(S.map(function (s) { return s.time; }), ['closing']);
    var html = d.pre ? d.pre({ n: n, kinds: kinds }) : '';
    kinds.forEach(function (k, i) {
      var x = { i: i, n: n, kind: k, night: T.night(k), x0: i * 1080 };
      var inner = i === 0 ? d.cover(x) : i === n - 1 ? d.closing(x) : d.stop(S[i - 1], x);
      html += '<section class="pg' + (x.night ? ' n' : '') + ' k-' + k + '" style="left:' + x.x0 + 'px">' + inner + '</section>';
    });
    document.body.style.width = n * 1080 + 'px';
    document.getElementById('deck').innerHTML = html;
    document.body.style.marginLeft = -1080 * (location.hash.slice(1) || 0) + 'px';
    window.__errors = errs;
    if (errs.length) document.body.insertAdjacentHTML('beforeend', '<pre style="position:fixed;left:0;top:0;z-index:9;margin:0;padding:16px;background:#c00;color:#fff;font:24px/1.4 sans-serif;white-space:pre-wrap">' + T.esc(errs.join('\n')) + '</pre>');
  };
})();
