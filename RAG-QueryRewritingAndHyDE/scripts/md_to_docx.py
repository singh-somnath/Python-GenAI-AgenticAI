"""Convert a small Markdown subset into a self-contained DOCX file.

markdown_to_body turns headings, lists, code fences, tables, and paragraphs
into WordprocessingML. Helper functions build the document's XML parts, and
convert_markdown_to_docx packages them in the ZIP structure used by DOCX.

This utility is separate from the RAG pipeline. Inline Markdown markers are
currently kept as text rather than parsed into bold or italic formatting.
"""

from __future__ import annotations

import html
import re
import sys
import zipfile
from pathlib import Path


def escape_xml(text: str) -> str:
    """Escape text before placing it in Word's XML."""
    return html.escape(text, quote=False)


def paragraph_xml(text: str = "", style: str | None = None) -> str:
    """Wrap text in a Word paragraph, optionally using a named style."""
    style_xml = f'<w:pPr><w:pStyle w:val="{style}"/></w:pPr>' if style else ""
    text_xml = "".join(text_run_xml(part, preserve=True) for part in inline_parts(text))
    return f"<w:p>{style_xml}{text_xml}</w:p>"


def text_run_xml(text: str, bold: bool = False, italic: bool = False, code: bool = False, preserve: bool = False) -> str:
    """Create a Word text run with optional character formatting."""
    props = []
    if bold:
        props.append("<w:b/>")
    if italic:
        props.append("<w:i/>")
    if code:
        props.append('<w:rFonts w:ascii="Consolas" w:hAnsi="Consolas"/><w:color w:val="555555"/>')
    rpr = f"<w:rPr>{''.join(props)}</w:rPr>" if props else ""
    space = ' xml:space="preserve"' if preserve else ""
    return f"<w:r>{rpr}<w:t{space}>{escape_xml(text)}</w:t></w:r>"


# Pattern for basic inline Markdown markers; inline_parts currently leaves them as text.
INLINE_RE = re.compile(r"(`[^`]+`|\*\*[^*]+\*\*|\*[^*]+\*)")


def inline_parts(text: str) -> list[str]:
    """Keep inline Markdown as one text part without parsing its markers."""
    return [text]


def table_xml(rows: list[list[str]]) -> str:
    """Create a Word table from rows of cell text."""
    if not rows:
        return ""
    cols = max(len(r) for r in rows)
    grid = "".join('<w:gridCol w:w="2400"/>' for _ in range(cols))
    out = [f"<w:tbl><w:tblPr><w:tblStyle w:val=\"TableGrid\"/><w:tblW w:w=\"0\" w:type=\"auto\"/></w:tblPr><w:tblGrid>{grid}</w:tblGrid>"]
    for row in rows:
        cells = row + [""] * (cols - len(row))
        out.append("<w:tr>")
        for cell in cells:
            out.append(f"<w:tc><w:tcPr><w:tcW w:w=\"2400\" w:type=\"dxa\"/></w:tcPr>{paragraph_xml(cell.strip())}</w:tc>")
        out.append("</w:tr>")
    out.append("</w:tbl>")
    return "".join(out)


def parse_table(lines: list[str], start: int) -> tuple[str, int]:
    """Read Markdown table rows and return the XML plus the next line index."""
    rows: list[list[str]] = []
    i = start
    while i < len(lines) and lines[i].strip().startswith("|") and lines[i].strip().endswith("|"):
        raw = lines[i].strip().strip("|")
        parts = [p.strip() for p in raw.split("|")]
        if not all(re.fullmatch(r":?-{3,}:?", p or "") for p in parts):
            rows.append(parts)
        i += 1
    return table_xml(rows), i


def markdown_to_body(md: str) -> str:
    """Convert supported Markdown blocks into Word document body XML."""
    lines = md.splitlines()
    blocks: list[str] = []
    i = 0
    in_code = False
    code_lines: list[str] = []

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if stripped.startswith("```"):
            # Toggle code-block mode at each Markdown fence.
            if in_code:
                blocks.append(paragraph_xml("\n".join(code_lines), "Code"))
                code_lines = []
                in_code = False
            else:
                in_code = True
            i += 1
            continue

        if in_code:
            code_lines.append(line)
            i += 1
            continue

        if not stripped:
            i += 1
            continue

        if stripped.startswith("|") and stripped.endswith("|"):
            # parse_table also advances the line index past the table.
            tbl, i = parse_table(lines, i)
            blocks.append(tbl)
            continue

        if stripped == "---":
            blocks.append(paragraph_xml(""))
            i += 1
            continue

        heading = re.match(r"^(#{1,6})\s+(.*)$", stripped)
        if heading:
            level = min(len(heading.group(1)), 3)
            blocks.append(paragraph_xml(heading.group(2), f"Heading{level}"))
            i += 1
            continue

        bullet = re.match(r"^[-*]\s+(.*)$", stripped)
        if bullet:
            blocks.append(paragraph_xml("• " + bullet.group(1), "ListParagraph"))
            i += 1
            continue

        ordered = re.match(r"^\d+\.\s+(.*)$", stripped)
        if ordered:
            blocks.append(paragraph_xml(stripped, "ListParagraph"))
            i += 1
            continue

        blocks.append(paragraph_xml(stripped))
        i += 1

    return "".join(blocks)


def content_types_xml() -> str:
    """Declare the XML parts stored inside the DOCX archive."""
    return """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
  <Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>
</Types>"""


def package_relationships_xml() -> str:
    """Point the DOCX package to its main document XML."""
    return """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>"""


def document_relationships_xml() -> str:
    """Link the main document XML to its styles XML."""
    return """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
</Relationships>"""


def styles_xml() -> str:
    """Define the paragraph and table styles used by the converter."""
    return """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/></w:style>
  <w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:basedOn w:val="Normal"/><w:qFormat/><w:pPr><w:spacing w:before="240" w:after="120"/></w:pPr><w:rPr><w:b/><w:sz w:val="32"/></w:rPr></w:style>
  <w:style w:type="paragraph" w:styleId="Heading2"><w:name w:val="heading 2"/><w:basedOn w:val="Normal"/><w:qFormat/><w:pPr><w:spacing w:before="200" w:after="100"/></w:pPr><w:rPr><w:b/><w:sz w:val="26"/></w:rPr></w:style>
  <w:style w:type="paragraph" w:styleId="Heading3"><w:name w:val="heading 3"/><w:basedOn w:val="Normal"/><w:qFormat/><w:pPr><w:spacing w:before="160" w:after="80"/></w:pPr><w:rPr><w:b/><w:sz w:val="22"/></w:rPr></w:style>
  <w:style w:type="paragraph" w:styleId="ListParagraph"><w:name w:val="List Paragraph"/><w:basedOn w:val="Normal"/><w:pPr><w:ind w:left="360"/></w:pPr></w:style>
  <w:style w:type="paragraph" w:styleId="Code"><w:name w:val="Code"/><w:basedOn w:val="Normal"/><w:pPr><w:spacing w:before="80" w:after="80"/><w:ind w:left="240"/></w:pPr><w:rPr><w:rFonts w:ascii="Consolas" w:hAnsi="Consolas"/><w:sz w:val="18"/></w:rPr></w:style>
  <w:style w:type="table" w:styleId="TableGrid"><w:name w:val="Table Grid"/><w:tblPr><w:tblBorders><w:top w:val="single" w:sz="4" w:space="0" w:color="auto"/><w:left w:val="single" w:sz="4" w:space="0" w:color="auto"/><w:bottom w:val="single" w:sz="4" w:space="0" w:color="auto"/><w:right w:val="single" w:sz="4" w:space="0" w:color="auto"/><w:insideH w:val="single" w:sz="4" w:space="0" w:color="auto"/><w:insideV w:val="single" w:sz="4" w:space="0" w:color="auto"/></w:tblBorders></w:tblPr></w:style>
</w:styles>"""


def document_xml(body: str) -> str:
    """Place converted body XML inside a complete Word document."""
    return f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:body>{body}<w:sectPr><w:pgSz w:w="12240" w:h="15840"/><w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440"/></w:sectPr></w:body>
</w:document>"""


def convert_markdown_to_docx(src: Path, dst: Path) -> None:
    """Read Markdown and write the DOCX parts into a ZIP archive."""
    md = src.read_text(encoding="utf-8")
    body = markdown_to_body(md)
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", content_types_xml())
        z.writestr("_rels/.rels", package_relationships_xml())
        z.writestr("word/_rels/document.xml.rels", document_relationships_xml())
        z.writestr("word/styles.xml", styles_xml())
        z.writestr("word/document.xml", document_xml(body))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Usage: python scripts/md_to_docx.py input.md output.docx")
    convert_markdown_to_docx(Path(sys.argv[1]), Path(sys.argv[2]))
