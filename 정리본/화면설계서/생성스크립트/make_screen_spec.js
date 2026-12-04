// 화면설계서 생성. 사용: node make_screen_spec.js <출력.docx> [draft]
//  - draft 없으면 빈 틀, draft면 draft.js의 지금 앱 기준 초안을 채움
const fs = require('fs');
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, WidthType, ShadingType,
  AlignmentType, HeadingLevel, PageOrientation, BorderStyle, VerticalAlign, PageBreak,
  Header, Footer, PageNumber, TableOfContents, ImageRun,
} = require('docx');

const D = process.argv[3] === 'draft' ? require('./draft.js') : null;
const VER = D ? D.version : 'v0.1';
const CAPS = process.argv[4];  // 캡처 폴더(선택)
// 장표 왼쪽 칸: 캡처가 있으면 칸 폭(6000 DXA, 여백 빼고 약 4.0in)에 맞춰 비율 유지해 넣고, 없으면 못 찍은 이유를 적는다
function capture(s) {
  if (!CAPS) return null;
  const f = require('path').join(CAPS, `${s.id}.png`);
  if (!fs.existsSync(f)) return [hint(`(캡처 못 함: ${(D.captureMissing || {})[s.id] || '캡처 파일 없음'})`)];
  // 긴 캡처는 <캡처폴더>/조각/<ID>_n.png 로 나눠 둔 것을 위에서부터 차례로 넣는다(한 장이 너무 작아지지 않게)
  const dir = require('path').join(CAPS, '조각');
  const parts = fs.existsSync(dir) ? fs.readdirSync(dir).filter(n => n.startsWith(`${s.id}_`)).sort((a, b) => parseInt(a.slice(s.id.length + 1)) - parseInt(b.slice(s.id.length + 1))).map(n => require('path').join(dir, n)) : [];
  const maxW = s.id.startsWith('T') ? 200 : 385, maxH = 520;  // px(96dpi): 4.0in x 5.4in, 휴대폰 화면은 좁게
  return (parts.length ? parts : [f]).map(p => {
    const buf = fs.readFileSync(p), w = buf.readUInt32BE(16), h = buf.readUInt32BE(20);  // PNG IHDR 크기
    const k = Math.min(maxW / w, maxH / h);
    return new Paragraph({ alignment: AlignmentType.CENTER, children: [new ImageRun({ type: 'png', data: buf, transformation: { width: Math.round(w * k), height: Math.round(h * k) } })] });
  });
}
const FONT = '맑은 고딕';
const W = 15398; // A4 가로 본문 폭 (16838 - 여백 720*2)
const GRAY = '808080';
const HEAD = 'D9E2F3';
const border = { style: BorderStyle.SINGLE, size: 4, color: '999999' };
const borders = { top: border, bottom: border, left: border, right: border };

const p = (text, o = {}) => new Paragraph({ spacing: { after: 80 }, ...o.p, children: [new TextRun({ text, font: FONT, size: 20, ...o.r })] });
const hint = (text) => p(text, { r: { color: GRAY, italics: true } });
const h1 = (text) => new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun(text)] });
const h2 = (text) => new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun(text)] });
const br = () => new Paragraph({ children: [new PageBreak()] });
const gap = () => p('');

// 문자열 안 줄바꿈은 문단으로 나눔 (docx에 \n 금지)
const paras = (t, o) => String(t).split('\n').map((s) => p(s, o));
function cell(text, width, o = {}) {
  const kids = (Array.isArray(text) ? text : [text]).flatMap((t) =>
    t instanceof Paragraph || t instanceof Table ? [t] : paras(t, { r: { bold: !!o.head, color: o.hint ? GRAY : undefined, italics: !!o.hint } }));
  return new TableCell({
    width: { size: width, type: WidthType.DXA }, borders, verticalAlign: o.vAlign || VerticalAlign.CENTER,
    shading: o.head ? { type: ShadingType.CLEAR, color: 'auto', fill: HEAD } : undefined,
    margins: { top: 60, bottom: 60, left: 100, right: 100 }, columnSpan: o.span,
    children: kids,
  });
}
function table(widths, rows, opt = {}) {
  return new Table({
    width: { size: widths.reduce((a, b) => a + b, 0), type: WidthType.DXA }, columnWidths: widths,
    rows: rows.map((r, i) => new TableRow({
      tableHeader: i === 0,
      height: opt.height && i > 0 ? { value: opt.height, rule: 'atLeast' } : undefined,
      children: r.map((c, j) => cell(c, widths[j], { head: i === 0 })),
    })),
  });
}
const blankRows = (n, cols) => Array.from({ length: n }, () => Array(cols).fill(''));
const kv = (widths, pairs) => new Table({
  width: { size: widths[0] + widths[1], type: WidthType.DXA }, columnWidths: widths, alignment: opt0(widths),
  rows: pairs.map(([k, v]) => new TableRow({ children: [cell(k, widths[0], { head: true }), cell(v, widths[1])] })),
});
function opt0(w) { return w[0] + w[1] < W ? AlignmentType.CENTER : undefined; }

// ── 표지
const cover = [
  ...Array(5).fill(0).map(gap),
  new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ text: '화면설계서', font: FONT, size: 56, bold: true })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 200 }, children: [new TextRun({ text: 'IA(메뉴 구조) · 플로우차트 · 화면별 UI와 동작', font: FONT, size: 26, color: '444444' })] }),
  ...(D ? [new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 400 }, children: [new TextRun({ text: D.banner, font: FONT, size: 22, color: 'C00000', bold: true })] })] : [gap()]),
  kv([2000, 7000], D ? D.cover : [['서비스명', ''], ['버전', VER], ['작성일', ''], ['작성자', '이예진 (사람2)'], ['검토자', ''], ['기준 앱 설계', '민지님 앱 설계 (받은 날짜 · 버전 기록)']]),
  br(),
];

// ── 변경 이력 · 목차
const front = [
  h1('변경 이력'),
  table([1500, 2000, 2500, 9398], [['버전', '날짜', '작성자', '바뀐 내용'], ['v0.1', '', '이예진', '틀 작성'], ...(D ? D.history : []), ...blankRows(D ? 3 : 4, 4)]),
  gap(),
  h1('목차'),
  new TableOfContents('목차', { hyperlink: true, headingStyleRange: '1-2' }),
  hint('※ Word에서 목차를 오른쪽 클릭 → 필드 업데이트 하면 채워집니다.'),
  br(),
];

// ── 1. 개요
const overview = [
  h1('1. 개요'),
  table([3000, 12398], [['항목', '내용'], ...(D ? D.overview : [['문서 목적', ''], ['적용 범위', ''], ['사용자', ''], ['사용 환경', ''], ['기준 자료', '']])], { height: 500 }),
  gap(),
  h2('1.1 화면 ID 규칙'),
  table([3000, 6000, 6398], [['구분', '규칙', '예시'], ...(D ? D.idRules : [['화면 ID', '', ''], ['팝업 · 알림', '', '']])]),
  gap(),
  h2('1.2 공통 규칙'),
  table([3000, 12398], [['항목', '내용'], ...(D ? D.common : [['공통 영역(머리말 · 메뉴)', ''], ['버튼 · 입력 규칙', ''], ['오류 · 경고 표시', ''], ['저장 · 확정 방식', '']])], { height: 500 }),
  br(),
];

// ── 2. IA
const ia = [
  h1('2. IA (메뉴 구조)'),
  hint('메뉴를 깊이(1~3단계)별로 적고, 화면마다 화면 ID를 붙입니다. 메뉴 구조 그림을 넣으려면 표 위에 붙여 넣습니다.'),
  table([2600, 2600, 2600, 2400, 5198], [['1단계 메뉴', '2단계 메뉴', '3단계 메뉴', '화면 ID', '비고'], ...(D ? D.ia : blankRows(12, 5))]),
  br(),
];

// ── 3. 플로우차트
const flowBox = new Table({
  width: { size: W, type: WidthType.DXA }, columnWidths: [W],
  rows: [new TableRow({ height: { value: D ? 3000 : 6000, rule: 'atLeast' }, children: [cell(D ? [hint('[플로우차트 그림을 여기에 붙여 넣기] 그리기 전 임시로 화면 ID 흐름을 글로 적어 둠'), ...D.flowText.map((t) => p(t))] : hint('[플로우차트 그림을 여기에 붙여 넣기]'), W)] })],
});
const flow = [
  h1('3. 플로우차트 (화면 흐름)'),
  h2('3.1 기호'),
  table([2400, 5299, 2400, 5299], [['기호', '뜻', '기호', '뜻'], ['둥근 사각형', '시작 · 끝', '마름모', '판단 (예 / 아니요)'], ['사각형', '화면', '평행사변형', '입력 · 출력']]),
  gap(),
  h2('3.2 전체 흐름도'),
  flowBox,
  gap(),
  h2('3.3 흐름 설명'),
  table([1000, 3000, 5398, 3000, 3000], [['번호', '출발 화면 (ID)', '조건 · 사용자 동작', '도착 화면 (ID)', '비고'], ...(D ? D.flows.map((r, i) => [String(i + 1), ...r]) : blankRows(8, 5))]),
  br(),
];

// ── 4. 화면별 설계 (장표 한 장 = 화면 하나)
function screenSheet(s, last) {
  s = s || { id: '', name: '', path: '', desc: '', items: [], next: '', error: '', note: '' };
  const infoW = [2000, 3133, 2000, 3133, 2000, 3132];
  const infoTable = new Table({
    width: { size: W, type: WidthType.DXA }, columnWidths: infoW,
    rows: [
      new TableRow({ children: [cell('화면 ID', 2000, { head: true }), cell(s.id, 3133), cell('화면명', 2000, { head: true }), cell(s.name, 3133), cell('경로', 2000, { head: true }), cell(s.path, 3132)] }),
      new TableRow({ children: [cell('화면 설명', 2000, { head: true }), cell(s.desc, 13398, { span: 5 })] }),
    ],
  });
  const leftW = D ? 6000 : 8600, rightW = W - leftW;
  const descW = [700, 2300, rightW - 3000];
  const rows = s.items.length ? s.items.map((it, i) => [String(i + 1), it[0], it[1]]) : blankRows(8, 3);
  const desc = new Table({
    width: { size: rightW, type: WidthType.DXA }, columnWidths: descW,
    rows: [['번호', 'UI 요소', '설명 · 동작'], ...rows].map((r, i) => new TableRow({
      tableHeader: i === 0, height: i && !s.items.length ? { value: 520, rule: 'atLeast' } : undefined,
      children: r.map((c, j) => cell(c, descW[j], { head: i === 0 })),
    })),
  });
  const body = new Table({
    width: { size: W, type: WidthType.DXA }, columnWidths: [leftW, rightW],
    rows: [new TableRow({
      height: { value: D ? 4500 : 6200, rule: 'atLeast' },
      children: [
        cell(capture(s) || [hint(D ? '[앱 화면 캡처 붙여 넣기]' : '[화면 그림 붙여 넣기]'), hint('UI 요소 옆에 ①②③ 번호를 달고, 오른쪽 표와 번호를 맞춥니다.')], leftW, { vAlign: VerticalAlign.TOP }),
        new TableCell({ width: { size: rightW, type: WidthType.DXA }, borders, verticalAlign: VerticalAlign.TOP, children: [desc] }),
      ],
    })],
  });
  return [infoTable, gap(), body, gap(), kv([2000, 13398], [['다음 화면', s.next], ['예외 · 오류 처리', s.error], ['비고', s.note]]), ...(last ? [] : [br()])];
}
const list = D ? D.screens : [null, null, null];
const screens = [
  h1('4. 화면별 설계'),
  hint('화면 하나에 한 장씩 씁니다. 화면이 더 필요하면 아래 장을 통째로 복사해 붙입니다.'),
  h2('4.1 화면 목록'),
  table([2000, 3500, 3000, 6898], [['화면 ID', '화면명', 'IA 위치', '설명'], ...(D ? D.screens.map((s) => [s.id, s.name, s.ia, s.short]) : blankRows(10, 4))]),
  br(),
  h2('4.2 화면 장표'),
  ...list.flatMap((s, i) => screenSheet(s, i === list.length - 1)),
];

const doc = new Document({
  styles: {
    default: { document: { run: { font: FONT, size: 20 } } },
    paragraphStyles: [
      { id: 'Heading1', name: 'Heading 1', basedOn: 'Normal', next: 'Normal', quickFormat: true,
        run: { font: FONT, size: 32, bold: true, color: '1F3864' }, paragraph: { spacing: { before: 240, after: 160 }, keepNext: true, outlineLevel: 0 } },
      { id: 'Heading2', name: 'Heading 2', basedOn: 'Normal', next: 'Normal', quickFormat: true,
        run: { font: FONT, size: 24, bold: true, color: '2F5496' }, paragraph: { spacing: { before: 200, after: 100 }, keepNext: true, outlineLevel: 1 } },
    ],
  },
  sections: [{
    properties: { page: { size: { width: 11906, height: 16838, orientation: PageOrientation.LANDSCAPE }, margin: { top: 720, bottom: 720, left: 720, right: 720 } } },
    headers: { default: new Header({ children: [new Paragraph({ alignment: AlignmentType.RIGHT, children: [new TextRun({ text: `화면설계서 ${VER}${D ? ' · 지금 앱 기준 초안' : ''}`, font: FONT, size: 16, color: GRAY })] })] }) },
    footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ children: [PageNumber.CURRENT], font: FONT, size: 16, color: GRAY })] })] }) },
    children: [...cover, ...front, ...overview, ...ia, ...flow, ...screens],
  }],
});

Packer.toBuffer(doc).then((b) => { fs.writeFileSync(process.argv[2], b); console.log('written', process.argv[2]); });
