"""산출물 HTML(결재 파일·제안서)을 받는 사람이 고쳐 쓸 수 있는 Word(.docx)로 바꾼다(12/02).

- 같은 HTML에서 만들어 두 형식의 내용이 어긋나지 않는다(새 문구·수치를 만들지 않음).
- 외부 라이브러리 없이 표준 라이브러리만 쓴다(팀원 컴퓨터에 설치가 필요 없게).
- 다루는 모양: h1·h2·h3·p·ul/li·표(th/td)·굵게·줄바꿈·링크·경고 글자·결재란(div.sign).
  한글(HWP)에서도 .docx를 열어 고칠 수 있다.
"""
import io
import re
import zipfile
from html.parser import HTMLParser
from xml.sax.saxutils import escape

폭 = 11906 - 2 * 1134   # A4 폭에서 좌우 여백 2cm를 뺀 본문 폭(1/20pt)
_제어 = re.compile(r'[\x00-\x08\x0b\x0c\x0e-\x1f]')


class _읽기(HTMLParser):
    """<main> 안의 글을 블록 목록으로 읽는다. 블록: ('p', 스타일, 런들) · ('표', 행들) · ('결재', 칸이름들)."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.블록, self.안 = [], 0
        self.글 = None          # 지금 쓰는 문단의 런 목록
        self.표 = self.행 = self.칸 = None
        self.결재 = None
        self.굵게 = self.빨강 = self.링크 = 0

    def _런(self):
        if self.칸 is not None:
            return self.칸['런']
        if self.글 is None:
            self.글 = []
            self.블록.append(('p', '', self.글))
        return self.글

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        cls = (a.get('class') or '').split()
        if tag == 'main':
            self.안 += 1
            return
        if not self.안:
            return
        if tag in ('h1', 'h2', 'h3', 'p', 'li'):
            if self.칸 is not None:
                if self.칸['런']:
                    self.칸['런'].append(('\n', False, False, False))
                return
            style = {'h1': 'Title', 'h2': 'Heading1', 'h3': 'Heading2', 'li': 'List'}.get(tag) or ('Meta' if {'meta', 'note'} & set(cls) else '')
            self.글 = []
            self.블록.append(('p', style, self.글))
        elif tag == 'table':
            self.표 = []
            self.블록.append(('표', self.표))
            self.글 = None
        elif tag == 'tr' and self.표 is not None:
            self.행 = []
            self.표.append(self.행)
        elif tag in ('th', 'td') and self.행 is not None:
            self.칸 = {'머리': tag == 'th', '런': []}
            self.행.append(self.칸)
        elif tag == 'div' and 'sign' in cls:
            self.결재 = []
            self.블록.append(('결재', self.결재))
            self.글 = None
        elif tag == 'div' and self.결재 is not None:
            self.결재.append('')
        elif tag == 'br':
            self._런().append(('\n', False, False, False))
        elif tag in ('b', 'strong'):
            self.굵게 += 1
        elif tag == 'span' and 'warn' in cls:
            self.빨강 += 1
        elif tag == 'a':
            self.링크 += 1

    def handle_endtag(self, tag):
        if tag == 'main':
            self.안 -= 1
        if not self.안:
            return
        if tag in ('h1', 'h2', 'h3', 'p', 'li') and self.칸 is None:
            self.글 = None
        elif tag in ('th', 'td'):
            self.칸 = None
        elif tag == 'tr':
            self.행 = None
        elif tag == 'table':
            self.표 = None
        elif tag in ('b', 'strong'):
            self.굵게 = max(0, self.굵게 - 1)
        elif tag == 'span' and self.빨강:
            self.빨강 -= 1
        elif tag == 'a':
            self.링크 = max(0, self.링크 - 1)

    def handle_data(self, data):
        if not self.안:
            return
        if self.결재 is not None and self.결재 and self.표 is None:
            self.결재[-1] += data.strip()
            return
        text = re.sub(r'\s+', ' ', data)
        if not text.strip() and (self.글 is None and self.칸 is None):
            return
        self._런().append((text, bool(self.굵게), bool(self.빨강), bool(self.링크)))


def _t(text):
    return escape(_제어.sub('', text))


def _런xml(런들, 굵게=False):
    out, 앞 = [], True
    for text, b, red, link in 런들:
        if text == '\n':
            out.append('<w:r><w:br/></w:r>')
            앞 = True
            continue
        if 앞:
            text = text.lstrip()
        앞 = False
        if not text:
            continue
        pr = ('<w:b/>' if b or 굵게 else '') + ('<w:color w:val="B42318"/>' if red else '') + \
             ('<w:color w:val="1F5FAD"/><w:u w:val="single"/>' if link else '')
        out.append(f'<w:r>{"<w:rPr>" + pr + "</w:rPr>" if pr else ""}<w:t xml:space="preserve">{_t(text)}</w:t></w:r>')
    return ''.join(out)


def _문단(style, 런들, 가운데=False, 굵게=False):
    pr = (f'<w:pStyle w:val="{style}"/>' if style else '') + ('<w:jc w:val="center"/>' if 가운데 else '')
    if style == 'List':
        런들 = [('• ', False, False, False)] + list(런들)
    return f'<w:p>{"<w:pPr>" + pr + "</w:pPr>" if pr else ""}{_런xml(런들, 굵게)}</w:p>'


def _칸(content, w, 머리=False, 높이=False):
    shade = '<w:shd w:val="clear" w:color="auto" w:fill="F3E7CC"/>' if 머리 else ''
    return f'<w:tc><w:tcPr><w:tcW w:w="{w}" w:type="dxa"/>{shade}<w:vAlign w:val="{"center" if 머리 or 높이 else "top"}"/></w:tcPr>{content}</w:tc>'


def _표xml(행들):
    행들 = [r for r in 행들 if r]
    if not 행들:
        return ''
    n = max(len(r) for r in 행들)
    w = 폭 // n
    out = [f'<w:tbl><w:tblPr><w:tblStyle w:val="Grid"/><w:tblW w:w="{w * n}" w:type="dxa"/><w:tblLayout w:type="fixed"/></w:tblPr>',
           '<w:tblGrid>' + f'<w:gridCol w:w="{w}"/>' * n + '</w:tblGrid>']
    for r in 행들:
        head = all(c['머리'] for c in r)
        out.append('<w:tr>' + ('<w:trPr><w:tblHeader/></w:trPr>' if head else ''))
        for c in r + [{'머리': False, '런': []}] * (n - len(r)):
            out.append(_칸(_문단('Cell', c['런'], 굵게=c['머리']), w, c['머리']))
        out.append('</w:tr>')
    return ''.join(out) + '</w:tbl>'


def _결재xml(칸이름):
    w = 1400
    n = len(칸이름) or 3
    head = ''.join(_칸(_문단('Cell', [(x, True, False, False)], 가운데=True), w, True) for x in 칸이름)
    empty = ''.join(_칸('<w:p/>', w, 높이=True) for _ in 칸이름)
    return (f'<w:p/><w:tbl><w:tblPr><w:tblStyle w:val="Grid"/><w:tblW w:w="{w * n}" w:type="dxa"/><w:jc w:val="right"/><w:tblLayout w:type="fixed"/></w:tblPr>'
            '<w:tblGrid>' + f'<w:gridCol w:w="{w}"/>' * n + '</w:tblGrid>'
            f'<w:tr>{head}</w:tr><w:tr><w:trPr><w:trHeight w:val="1000" w:hRule="atLeast"/></w:trPr>{empty}</w:tr></w:tbl>')


_스타일 = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
<w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Malgun Gothic" w:hAnsi="Malgun Gothic" w:eastAsia="맑은 고딕" w:cs="Malgun Gothic"/><w:sz w:val="21"/><w:szCs w:val="21"/><w:color w:val="2B2118"/><w:lang w:val="ko-KR" w:eastAsia="ko-KR"/></w:rPr></w:rPrDefault>
<w:pPrDefault><w:pPr><w:spacing w:after="120" w:line="300" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>
<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style>
<w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:pPr><w:spacing w:after="80"/></w:pPr><w:rPr><w:b/><w:sz w:val="40"/><w:szCs w:val="40"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:pPr><w:keepNext/><w:spacing w:before="360" w:after="120"/><w:pBdr><w:bottom w:val="single" w:sz="6" w:space="2" w:color="D8C9AE"/></w:pBdr><w:outlineLvl w:val="0"/></w:pPr><w:rPr><w:b/><w:sz w:val="28"/><w:szCs w:val="28"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading2"><w:name w:val="heading 2"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:pPr><w:keepNext/><w:spacing w:before="240" w:after="80"/><w:outlineLvl w:val="1"/></w:pPr><w:rPr><w:b/><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Meta"><w:name w:val="Meta"/><w:basedOn w:val="Normal"/><w:rPr><w:color w:val="6B5D4F"/><w:sz w:val="18"/><w:szCs w:val="18"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="List"><w:name w:val="List"/><w:basedOn w:val="Normal"/><w:pPr><w:spacing w:after="60"/><w:ind w:left="400" w:hanging="200"/></w:pPr></w:style>
<w:style w:type="paragraph" w:styleId="Cell"><w:name w:val="Cell"/><w:basedOn w:val="Normal"/><w:pPr><w:spacing w:before="40" w:after="40" w:line="260" w:lineRule="auto"/></w:pPr><w:rPr><w:sz w:val="19"/><w:szCs w:val="19"/></w:rPr></w:style>
<w:style w:type="table" w:styleId="Grid"><w:name w:val="Table Grid"/><w:tblPr><w:tblBorders>
<w:top w:val="single" w:sz="4" w:color="B8A88C"/><w:left w:val="single" w:sz="4" w:color="B8A88C"/><w:bottom w:val="single" w:sz="4" w:color="B8A88C"/><w:right w:val="single" w:sz="4" w:color="B8A88C"/><w:insideH w:val="single" w:sz="4" w:color="B8A88C"/><w:insideV w:val="single" w:sz="4" w:color="B8A88C"/>
</w:tblBorders><w:tblCellMar><w:left w:w="100" w:type="dxa"/><w:right w:w="100" w:type="dxa"/></w:tblCellMar></w:tblPr></w:style>
</w:styles>"""

_종류 = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>
<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>
<Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/>
<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/></Types>"""

_관계 = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/></Relationships>"""

_문서관계 = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="footer1.xml"/></Relationships>"""

# 쪽 번호(가운데 '- 1 -'). 인쇄해 결재할 때 순서가 섞이지 않게.
_바닥 = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:ftr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:p><w:pPr><w:pStyle w:val="Meta"/><w:jc w:val="center"/></w:pPr>
<w:r><w:t xml:space="preserve">- </w:t></w:r><w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText xml:space="preserve"> PAGE </w:instrText></w:r><w:r><w:fldChar w:fldCharType="separate"/></w:r><w:r><w:t>1</w:t></w:r><w:r><w:fldChar w:fldCharType="end"/></w:r><w:r><w:t xml:space="preserve"> -</w:t></w:r></w:p></w:ftr>"""


def _정보xml(정보):
    """제목 아래 문서 정보 표(항목 | 내용). 결재권자·받는 곳이 한눈에 보게 HTML의 한 줄 요약 대신 쓴다."""
    left, right = 2000, 폭 - 2000
    rows = ''.join(f'<w:tr>{_칸(_문단("Cell", [(k, True, False, False)]), left, True)}{_칸(_문단("Cell", [(v, False, False, False)]), right)}</w:tr>'
                   for k, v in 정보 if v)
    return (f'<w:tbl><w:tblPr><w:tblStyle w:val="Grid"/><w:tblW w:w="{폭}" w:type="dxa"/><w:tblLayout w:type="fixed"/></w:tblPr>'
            f'<w:tblGrid><w:gridCol w:w="{left}"/><w:gridCol w:w="{right}"/></w:tblGrid>{rows}</w:tbl><w:p/>')


def 만들기(html_text, 정보=None):
    """산출물 HTML 글자 → .docx bytes.
    정보: [(항목, 내용)]을 주면 제목 아래 한 줄 요약(p.meta) 대신 문서 정보 표로 보여 준다.
    결재란(div.sign)은 공문처럼 맨 위 오른쪽에 둔다(결재권자가 넘기지 않고 바로 서명)."""
    if isinstance(html_text, bytes):
        html_text = html_text.decode('utf-8')
    p = _읽기()
    p.feed(html_text)
    p.close()
    body, sign = [], ''
    for i, block in enumerate(p.블록):
        if block[0] == 'p':
            if not any(t.strip() for t, *_ in block[2]):
                continue
            if block[1] == 'Title':
                body.append(_문단('Title', block[2], 가운데=True))
                if 정보:
                    body.append(_정보xml(정보))
                continue
            if 정보 and block[1] == 'Meta' and i > 0 and p.블록[i - 1][0] == 'p' and p.블록[i - 1][1] == 'Title':
                continue
            body.append(_문단(block[1], block[2]))
        elif block[0] == '표':
            body.append(_표xml(block[1]))
        elif block[0] == '결재':
            sign = _결재xml([x for x in block[1] if x] or ['담당', '검토', '결재'])
    if sign:
        body.insert(0, sign.replace('<w:p/>', '', 1) + '<w:p/>')
    title = re.search(r'<title>(.*?)</title>', html_text, re.S)
    title = _t(title.group(1).strip()) if title else '문서'
    doc = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
           '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'
           + ''.join(body) + '<w:p/>'
           '<w:sectPr xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><w:footerReference w:type="default" r:id="rId2"/><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1134" w:right="1134" w:bottom="1134" w:left="1134" w:header="567" w:footer="567" w:gutter="0"/></w:sectPr>'
           '</w:body></w:document>')
    core = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
            f'xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>{title}</dc:title><dc:language>ko-KR</dc:language></cp:coreProperties>')
    out = io.BytesIO()
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml', _종류)
        z.writestr('_rels/.rels', _관계)
        z.writestr('word/_rels/document.xml.rels', _문서관계)
        z.writestr('word/document.xml', doc)
        z.writestr('word/styles.xml', _스타일)
        z.writestr('word/footer1.xml', _바닥)
        z.writestr('docProps/core.xml', core)
    return out.getvalue()
