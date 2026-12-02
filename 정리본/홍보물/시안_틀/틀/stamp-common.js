// 스탬프 투어 북 틀: A5 세로 2쪽 펼침 한 장 = A4 가로 1123×794px (인쇄용 3배 3369×2382).
// 왼쪽 쪽 = 표지 제목·캐릭터·오늘의 길(번호 핀 그림)·사용 안내. 오른쪽 쪽 = 도장 장소 후보 칸 + 직접 적는 칸 4개.
// common.js(T)와 course.js(window.COURSE)를 먼저 불러온다.
(function () {
  var C = window.COURSE || {}, K = window.K = { C: C };
  var sc = C.stamp || {}, S = K.stops = C.stops || [];
  K.title = sc.title || '대구 하루 스탬프 투어 북';                        // 표지 제목 (16자 이내)
  K.line = sc.cover_line || '하루를 기록하는 나의 수첩';                    // 표지 한 줄 (20자 이내)
  K.note = sc.example_note || '장소는 예시예요';                           // 표지 아래 작은 표시
  K.fill = ['내가 고른 점심', '내가 고른 저녁', '내가 고른 밤', '메모'];     // 직접 적는 칸 (스탬프 장소 아님)
  K.validate = function () {
    var e = [];
    if (K.title.length > 16) e.push('stamp.title은 16자 이하 (지금 ' + K.title.length + '자)');
    if (K.line.length > 20) e.push('표지 한 줄(stamp.cover_line)은 20자 이하 (지금 ' + K.line.length + '자)');
    if (S.length < 1 || S.length > 6) e.push('스탬프 북 틀은 장소 1~6개 (지금 ' + S.length + '개)');
    S.forEach(function (s, i) {
      ['time', 'place'].forEach(function (k) { if (!s[k]) e.push('stops[' + i + '] ' + k + ' 이(가) 없어요'); });
      if ((s.short || s.place || '').length > 8) e.push('stops[' + i + '] short(짧은 이름)는 8자 이하');
    });
    return e;
  };
  // 왼쪽 쪽의 '오늘의 길': 번호 핀이 지그재그로 이어지는 그림 (실제 지도 아님)
  K.route = function () {
    // 장소가 적으면(1~3곳) 핀 간격을 150px로 줄여 가운데에 모은다. 4곳 이상은 폭 가득
    var n = S.length, gap = n <= 3 ? 150 : 399 / (n - 1), X0 = 280 - gap * (n - 1) / 2, pts = S.map(function (s, i) {
      return { x: X0 + i * gap, y: 395 + (n === 1 ? 0 : i % 2 ? -34 : 34) };
    });
    var d = '';
    pts.forEach(function (p, k) { d += (k ? ' S' + (p.x - 40) + ' ' + (pts[k - 1].y + p.y) / 2 + ' ' : 'M') + p.x + ' ' + p.y; });
    if (n === 1) d = 'M190 395 L370 395';
    var h = '<svg class="rt" width="559" height="560" aria-hidden="true"><path d="' + d + '" fill="none" stroke="var(--road)" stroke-width="22" stroke-linecap="round" stroke-linejoin="round"/><path d="' + d + '" fill="none" stroke="var(--dash)" stroke-width="3" stroke-dasharray="2 9" stroke-linecap="round"/></svg>';
    pts.forEach(function (p, k) {
      var up = k % 2 === 1, s = S[k], night = s.time === '밤';
      h += '<div class="pin' + (night ? ' nt' : '') + '" style="left:' + p.x + 'px;top:' + p.y + 'px"><b>' + (k + 1) + '</b><span style="' + (up ? 'bottom:26px' : 'top:26px') + '">' + T.esc(s.short || s.place) + '</span></div>';
    });
    return h;
  };
  // 오른쪽 쪽의 칸들: 장소 n개 + 직접 적는 4칸, 2열 격자
  K.grid = function () {
    var cells = S.length + 4, rows = Math.ceil(cells / 2), rh = Math.min(150, Math.floor(640 / rows)), dia = Math.min(100, rh - 16), h = '';
    S.forEach(function (s, i) {
      var night = s.time === '밤';
      h += '<div class="cell' + (night ? ' nt' : '') + '" style="height:' + rh + 'px"><div class="dot" style="width:' + dia + 'px;height:' + dia + 'px">' +
        (night ? '<b>★</b><span>야간 스탬프<br>후보</span>' : '<span>도장<br>자리</span>') + '</div><div class="tx"><em>' + String(i + 1).padStart(2, '0') + ' · ' + T.esc(s.time) + '</em><h3>' + T.esc(s.short || s.place) + '</h3><u>날짜</u></div></div>';
    });
    K.fill.forEach(function (f, i) {
      h += '<div class="cell fill" style="height:' + rh + 'px"><div class="tx"><h3>' + T.esc(f) + '</h3>' +
        (i === 3 ? '<u></u><u></u>' : '<u>이름</u><u>날짜</u>') + '</div></div>';
    });
    return '<div class="grid">' + h + '</div>';
  };
  // night: 표지 캐릭터 (둘 다 false = 낮 크로스백. 별랜턴은 저녁·밤 장면에만 쓰는 규칙이라 표지에는 쓰지 않음), extra: 시안이 더하는 장식 HTML
  K.mount = function (night, extra) {
    var errs = K.validate();
    var left = '<div class="pg lf"><h1>' + T.esc(K.title).replace(' 스탬프 투어 북', '<br><em>스탬프 투어 북</em>') + '</h1><p class="ln">' + T.esc(K.line) + '</p><p class="nt2">' + T.esc(K.note) + '</p>' +
      '<div class="rtw">' + K.route() + '</div><p class="cap2">오늘의 길 · 방문 순서는 자유예요 · 그림이에요, 실제 지도가 아니에요</p>' +
      '<ol class="how"><li>도장 자리는 다녀온 뒤 내가 표시해요</li><li>밤 장소만 야간 스탬프 후보 칸이 있어요</li><li>내 기록용 표시예요 · 인증·보상이 아니에요</li></ol>' +
      T.one('porong', night, 345, 150, 785) + T.one('yeouri', night, 435, 165, 785) + (extra || '') + '</div>';
    var right = '<div class="pg rt2"><div class="hd"><small>STAMP CANDIDATES</small><h2>도장 장소 후보</h2><p>장소는 예시예요 · 내 기록용 표시예요</p></div>' + K.grid() + '</div>';
    document.getElementById('deck').innerHTML = left + right + '<div class="spine"></div>';
    window.__errors = errs;
    if (errs.length) document.body.insertAdjacentHTML('beforeend', '<pre style="position:fixed;left:0;top:0;z-index:9;margin:0;padding:10px;background:#c00;color:#fff;font:14px/1.4 sans-serif;white-space:pre-wrap">' + T.esc(errs.join('\n')) + '</pre>');
  };
})();
