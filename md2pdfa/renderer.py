"""Рендеринг документа в HTML и PDF/A-2b (встроенный движок + опциональный WeasyPrint)."""

from __future__ import annotations

import html
import textwrap
from datetime import datetime, timezone
from pathlib import Path

from md2pdfa.parser import Document, inline_to_html, inline_to_plain
from md2pdfa.themes import Theme

_CYRILLIC_MAP = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "yo",
    "ж": "zh", "з": "z", "и": "i", "й": "y", "к": "k", "л": "l", "м": "m",
    "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "у": "u",
    "ф": "f", "х": "kh", "ц": "ts", "ч": "ch", "ш": "sh", "щ": "shch",
    "ъ": "", "ы": "y", "ь": "", "э": "e", "ю": "yu", "я": "ya",
}


def _to_pdf_ascii(text: str) -> str:
    """Конвертация текста в безопасный WinAnsi/ASCII для стандартных шрифтов Type1.

    При наличии WeasyPrint сохраняется полный Unicode и кириллица.
    """
    out: list[str] = []
    for ch in text:
        low = ch.lower()
        if low in _CYRILLIC_MAP:
            rep = _CYRILLIC_MAP[low]
            out.append(rep.capitalize() if ch.isupper() and rep else rep)
        elif ch in ("—", "–"):
            out.append("-")
        elif ch in ("«", "»", "“", "”"):
            out.append('"')
        elif ch == "…":
            out.append("...")
        elif 32 <= ord(ch) <= 126:
            out.append(ch)
        else:
            out.append(" ")
    return "".join(out)


def _pdf_escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def render_html(doc: Document, theme: Theme, include_toc: bool = True, lang: str = "ru") -> str:
    parts: list[str] = []
    toc_inserted = False

    def toc_html() -> str:
        if not include_toc or not doc.toc:
            return ""
        items = "\n".join(
            f'<li style="margin-left:{(lvl - 1) * 14}px"><a href="#{anchor}">{html.escape(title)}</a></li>'
            for lvl, title, anchor in doc.toc
        )
        return f'<nav class="toc"><strong>Содержание</strong><ul>{items}</ul></nav>'

    for block in doc.blocks:
        if block.kind == "heading":
            parts.append(
                f'<h{block.level} id="{block.anchor}">{inline_to_html(block.text)}</h{block.level}>'
            )
            if not toc_inserted and block.level == 1:
                parts.append(toc_html())
                toc_inserted = True
        elif block.kind == "paragraph":
            parts.append(f"<p>{inline_to_html(block.text)}</p>")
        elif block.kind == "quote":
            parts.append(f"<blockquote>{inline_to_html(block.text)}</blockquote>")
        elif block.kind == "hr":
            parts.append("<hr />")
        elif block.kind == "list":
            tag = "ol" if block.ordered else "ul"
            li = "".join(f"<li>{inline_to_html(item)}</li>" for item in block.items)
            parts.append(f"<{tag}>{li}</{tag}>")
        elif block.kind == "code":
            cls = f' class="language-{html.escape(block.lang)}"' if block.lang else ""
            parts.append(f"<pre><code{cls}>{html.escape(block.text)}</code></pre>")
        elif block.kind == "diagram":
            label = html.escape(block.lang or "diagram")
            parts.append(
                f'<figure class="diagram"><div class="diagram-label">Диаграмма ({label})</div>'
                f'<pre><code>{html.escape(block.text)}</code></pre></figure>'
            )
        elif block.kind == "table" and block.rows:
            head = "".join(f"<th>{inline_to_html(c)}</th>" for c in block.rows[0])
            body = "".join(
                "<tr>" + "".join(f"<td>{inline_to_html(c)}</td>" for c in r) + "</tr>"
                for r in block.rows[1:]
            )
            parts.append(f"<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>")

    if not toc_inserted:
        parts.insert(0, toc_html())

    return f"""<!doctype html>
<html lang="{html.escape(lang)}">
<head>
  <meta charset="utf-8" />
  <title>{html.escape(doc.title)}</title>
  <style>{theme.to_css()}</style>
</head>
<body>
{chr(10).join(parts)}
</body>
</html>
"""


def _build_xmp(title: str, author: str) -> bytes:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    safe_title = html.escape(title)
    safe_author = html.escape(author)
    xml = f"""<?xpacket begin="" id="W5M0MpCehiHzreSzNTczkc9d"?>
<x:xmpmeta xmlns:x="adobe:ns:meta/">
  <rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">
    <rdf:Description rdf:about=""
      xmlns:pdfaid="http://www.aiim.org/pdfa/ns/id/"
      xmlns:dc="http://purl.org/dc/elements/1.1/"
      xmlns:xmp="http://ns.adobe.com/xap/1.0/">
      <pdfaid:part>2</pdfaid:part>
      <pdfaid:conformance>B</pdfaid:conformance>
      <dc:title><rdf:Alt><rdf:li xml:lang="x-default">{safe_title}</rdf:li></rdf:Alt></dc:title>
      <dc:creator><rdf:Seq><rdf:li>{safe_author}</rdf:li></rdf:Seq></dc:creator>
      <xmp:CreateDate>{now}</xmp:CreateDate>
      <xmp:ModifyDate>{now}</xmp:ModifyDate>
      <xmp:CreatorTool>md2pdfa 0.1.0</xmp:CreatorTool>
    </rdf:Description>
  </rdf:RDF>
</x:xmpmeta>
<?xpacket end="w"?>"""
    return xml.encode("utf-8")


def _layout_lines(doc: Document, include_toc: bool) -> list[tuple[str, int, str]]:
    """Возвращает список (стиль, размер_шрифта, текст) для простой вёрстки PDF."""
    out: list[tuple[str, int, str]] = []
    toc_done = False

    for b in doc.blocks:
        if b.kind == "heading":
            size = {1: 20, 2: 15, 3: 13}.get(b.level, 11)
            out.append(("space", 6, ""))
            for ln in textwrap.wrap(_to_pdf_ascii(inline_to_plain(b.text)), width=65):
                out.append(("bold", size, ln))
            if not toc_done and b.level == 1 and include_toc and doc.toc:
                out.append(("space", 4, ""))
                out.append(("bold", 11, "Table of Contents"))
                for lvl, title, _ in doc.toc:
                    indent = "  " * (lvl - 1)
                    out.append(("muted", 9, f"{indent}- {_to_pdf_ascii(title)}"))
                toc_done = True
        elif b.kind == "paragraph":
            for ln in textwrap.wrap(_to_pdf_ascii(inline_to_plain(b.text)), width=86):
                out.append(("normal", 10, ln))
            out.append(("space", 4, ""))
        elif b.kind == "quote":
            for ln in textwrap.wrap(_to_pdf_ascii(inline_to_plain(b.text)), width=80):
                out.append(("muted", 10, f"| {ln}"))
            out.append(("space", 4, ""))
        elif b.kind == "list":
            for idx, item in enumerate(b.items, 1):
                prefix = f"{idx}. " if b.ordered else "* "
                wrapped = textwrap.wrap(_to_pdf_ascii(inline_to_plain(item)), width=82)
                for j, ln in enumerate(wrapped):
                    out.append(("normal", 10, (prefix if j == 0 else "  ") + ln))
            out.append(("space", 3, ""))
        elif b.kind in ("code", "diagram"):
            if b.kind == "diagram":
                out.append(("muted", 9, f"[Diagram: {b.lang or 'diagram'}]"))
            for raw in b.text.splitlines()[:40]:
                out.append(("mono", 9, _to_pdf_ascii(raw)[:90]))
            out.append(("space", 4, ""))
        elif b.kind == "table":
            for row in b.rows:
                line = " | ".join(_to_pdf_ascii(inline_to_plain(c)) for c in row)
                out.append(("mono", 9, line[:92]))
            out.append(("space", 4, ""))
        elif b.kind == "hr":
            out.append(("muted", 10, "-" * 72))
    return out


def render_pdfa_builtin(
    doc: Document,
    theme: Theme,
    author: str = "md2pdfa",
    include_toc: bool = True,
) -> bytes:
    """Генерация PDF 1.7 с XMP-метаданными PDF/A-2b (без внешних зависимостей)."""
    page_w, page_h = 595, 842  # A4
    margin_x, top_y, bottom_y = 50, 790, 55
    lines = _layout_lines(doc, include_toc)

    pages_streams: list[bytes] = []
    heading_rgb = theme.pdf_rgb(theme.heading)
    text_rgb = theme.pdf_rgb(theme.text)
    muted_rgb = theme.pdf_rgb(theme.muted)

    def new_page_cmds() -> list[str]:
        return []

    cmds = new_page_cmds()
    y = top_y
    for style, size, txt in lines:
        if style == "space":
            y -= size
            continue
        step = size + 4
        if y - step < bottom_y:
            pages_streams.append("\n".join(cmds).encode("latin-1"))
            cmds = new_page_cmds()
            y = top_y

        if style == "bold":
            font, rgb = "/F2", heading_rgb
        elif style == "mono":
            font, rgb = "/F3", text_rgb
        elif style == "muted":
            font, rgb = "/F1", muted_rgb
        else:
            font, rgb = "/F1", text_rgb

        cmds.append(
            f"BT {font} {size} Tf {rgb[0]:.3f} {rgb[1]:.3f} {rgb[2]:.3f} rg "
            f"{margin_x} {y} Td ({_pdf_escape(txt)}) Tj ET"
        )
        y -= step
    if cmds or not pages_streams:
        pages_streams.append("\n".join(cmds).encode("latin-1"))

    # Сборка PDF-объектов
    objs: list[bytes] = []

    def add_obj(body: bytes) -> int:
        objs.append(body)
        return len(objs)

    f_regular = add_obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    f_bold = add_obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>")
    f_mono = add_obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Courier >>")

    xmp_bytes = _build_xmp(_to_pdf_ascii(doc.title), _to_pdf_ascii(author))
    meta_id = add_obj(
        f"<< /Type /Metadata /Subtype /XML /Length {len(xmp_bytes)} >>\nstream\n".encode("ascii")
        + xmp_bytes
        + b"\nendstream"
    )
    info_id = add_obj(
        f"<< /Title ({_pdf_escape(_to_pdf_ascii(doc.title))}) "
        f"/Author ({_pdf_escape(_to_pdf_ascii(author))}) "
        f"/Producer (md2pdfa 0.1.0 PDF/A-2b) >>".encode("latin-1")
    )

    page_ids: list[int] = []
    pages_placeholder_id = len(objs) + 1
    objs.append(b"")  # место под /Pages

    for stream in pages_streams:
        content_id = add_obj(
            f"<< /Length {len(stream)} >>\nstream\n".encode("ascii")
            + stream
            + b"\nendstream"
        )
        page_id = add_obj(
            f"<< /Type /Page /Parent {pages_placeholder_id} 0 R "
            f"/MediaBox [0 0 {page_w} {page_h}] "
            f"/Resources << /Font << /F1 {f_regular} 0 R /F2 {f_bold} 0 R /F3 {f_mono} 0 R >> >> "
            f"/Contents {content_id} 0 R >>".encode("ascii")
        )
        page_ids.append(page_id)

    kids = " ".join(f"{pid} 0 R" for pid in page_ids)
    objs[pages_placeholder_id - 1] = (
        f"<< /Type /Pages /Count {len(page_ids)} /Kids [ {kids} ] >>".encode("ascii")
    )

    catalog_id = add_obj(
        f"<< /Type /Catalog /Pages {pages_placeholder_id} 0 R "
        f"/Metadata {meta_id} 0 R /MarkInfo << /Marked true >> >>".encode("ascii")
    )

    out = bytearray(b"%PDF-1.7\n%\xe2\xe3\xcf\xd3\n")
    offsets = [0]
    for idx, body in enumerate(objs, 1):
        offsets.append(len(out))
        out.extend(f"{idx} 0 obj\n".encode("ascii"))
        out.extend(body)
        out.extend(b"\nendobj\n")

    xref_pos = len(out)
    out.extend(f"xref\n0 {len(objs) + 1}\n".encode("ascii"))
    out.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        out.extend(f"{off:010d} 00000 n \n".encode("ascii"))
    out.extend(
        f"trailer\n<< /Size {len(objs) + 1} /Root {catalog_id} 0 R /Info {info_id} 0 R >>\n"
        f"startxref\n{xref_pos}\n%%EOF\n".encode("ascii")
    )
    return bytes(out)


def convert_markdown_to_pdfa(
    input_path: Path,
    output_path: Path,
    theme: Theme,
    engine: str = "auto",
    include_toc: bool = True,
    author: str = "md2pdfa",
    emit_html: Path | None = None,
) -> tuple[str, Path]:
    from md2pdfa.parser import parse_markdown

    source = input_path.read_text(encoding="utf-8")
    doc = parse_markdown(source, fallback_title=input_path.stem)
    html_text = render_html(doc, theme, include_toc=include_toc)

    if emit_html is not None:
        emit_html.parent.mkdir(parents=True, exist_ok=True)
        emit_html.write_text(html_text, encoding="utf-8")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    if engine in ("auto", "weasyprint"):
        try:
            import weasyprint  # type: ignore

            weasyprint.HTML(string=html_text, base_url=str(input_path.parent)).write_pdf(
                str(output_path), pdf_variant="pdf/a-2b"
            )
            return "weasyprint", output_path
        except ImportError:
            if engine == "weasyprint":
                raise RuntimeError("WeasyPrint не установлен: pip install md-to-pdfa[weasyprint]")

    pdf_bytes = render_pdfa_builtin(doc, theme, author=author, include_toc=include_toc)
    output_path.write_bytes(pdf_bytes)
    return "builtin", output_path
