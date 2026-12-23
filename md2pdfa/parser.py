"""Минималистичный Markdown-парсер (stdlib) для конвертации в HTML и PDF/A."""

from __future__ import annotations

import html
import re
from dataclasses import dataclass, field


@dataclass
class Block:
    kind: str  # heading | paragraph | list | code | diagram | quote | table | hr
    text: str = ""
    level: int = 0
    items: list[str] = field(default_factory=list)
    rows: list[list[str]] = field(default_factory=list)
    ordered: bool = False
    lang: str = ""
    anchor: str = ""


@dataclass
class Document:
    title: str
    blocks: list[Block]
    toc: list[tuple[int, str, str]]  # (level, title, anchor)
    links: list[tuple[str, str]]  # (label, url)


LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)\s]+)\)")
BOLD_RE = re.compile(r"\*\*([^*]+)\*\*")
ITALIC_RE = re.compile(r"(?<!\*)\*([^*\n]+)\*(?!\*)")
CODE_RE = re.compile(r"`([^`]+)`")
DIAGRAM_LANGS = {"mermaid", "plantuml", "dot", "graphviz", "diagram"}


def slugify(text: str) -> str:
    cleaned = re.sub(r"[^\w\s-]", "", text.lower(), flags=re.UNICODE)
    cleaned = re.sub(r"[\s_]+", "-", cleaned).strip("-")
    return cleaned or "section"


def parse_markdown(source: str, fallback_title: str = "Document") -> Document:
    lines = source.replace("\r\n", "\n").split("\n")
    blocks: list[Block] = []
    toc: list[tuple[int, str, str]] = []
    links: list[tuple[str, str]] = []
    used_anchors: dict[str, int] = {}
    i = 0

    def register_links(text: str) -> None:
        for label, url in LINK_RE.findall(text):
            links.append((label, url))

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        # Горизонтальная линия
        if re.fullmatch(r"(-{3,}|\*{3,}|_{3,})", stripped):
            blocks.append(Block(kind="hr"))
            i += 1
            continue

        # Блок кода / диаграмма
        fence = re.match(r"^```([\w+-]*)\s*$", stripped)
        if fence:
            lang = fence.group(1).lower()
            i += 1
            buf: list[str] = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                buf.append(lines[i])
                i += 1
            i += 1  # пропустить закрывающий ```
            kind = "diagram" if lang in DIAGRAM_LANGS else "code"
            blocks.append(Block(kind=kind, text="\n".join(buf), lang=lang))
            continue

        # Заголовок
        heading = re.match(r"^(#{1,6})\s+(.+?)\s*$", stripped)
        if heading:
            level = len(heading.group(1))
            text = heading.group(2).strip()
            base_anchor = slugify(text)
            count = used_anchors.get(base_anchor, 0) + 1
            used_anchors[base_anchor] = count
            anchor = base_anchor if count == 1 else f"{base_anchor}-{count}"
            toc.append((level, text, anchor))
            register_links(text)
            blocks.append(Block(kind="heading", level=level, text=text, anchor=anchor))
            i += 1
            continue

        # Цитата
        if stripped.startswith(">"):
            qbuf: list[str] = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                qbuf.append(lines[i].strip().lstrip(">").strip())
                i += 1
            text = " ".join(qbuf)
            register_links(text)
            blocks.append(Block(kind="quote", text=text))
            continue

        # Таблица
        if "|" in stripped and i + 1 < len(lines) and re.fullmatch(
            r"\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)+\|?", lines[i + 1].strip()
        ):
            def split_row(raw: str) -> list[str]:
                return [cell.strip() for cell in raw.strip().strip("|").split("|")]

            rows = [split_row(stripped)]
            i += 2  # пропускаем заголовок и разделитель
            while i < len(lines) and "|" in lines[i].strip():
                row_cells = split_row(lines[i])
                for cell in row_cells:
                    register_links(cell)
                rows.append(row_cells)
                i += 1
            blocks.append(Block(kind="table", rows=rows))
            continue

        # Маркированный или нумерованный список
        if re.match(r"^([-*+]\s+|\d+\.\s+)", stripped):
            ordered = bool(re.match(r"^\d+\.\s+", stripped))
            items: list[str] = []
            pat = r"^\d+\.\s+(.*)$" if ordered else r"^[-*+]\s+(.*)$"
            while i < len(lines):
                m = re.match(pat, lines[i].strip())
                if not m:
                    break
                item = m.group(1).strip()
                register_links(item)
                items.append(item)
                i += 1
            blocks.append(Block(kind="list", items=items, ordered=ordered))
            continue

        # Обычный абзац
        pbuf: list[str] = [stripped]
        i += 1
        while i < len(lines):
            nxt = lines[i].strip()
            if (
                not nxt
                or nxt.startswith(("#", ">", "```"))
                or re.match(r"^([-*+]\s+|\d+\.\s+)", nxt)
                or re.fullmatch(r"(-{3,}|\*{3,}|_{3,})", nxt)
            ):
                break
            pbuf.append(nxt)
            i += 1
        text = " ".join(pbuf)
        register_links(text)
        blocks.append(Block(kind="paragraph", text=text))

    title = next((t for lvl, t, _ in toc if lvl == 1), fallback_title)
    return Document(title=title, blocks=blocks, toc=toc, links=links)


def inline_to_html(text: str) -> str:
    escaped = html.escape(text)
    escaped = CODE_RE.sub(lambda m: f"<code>{m.group(1)}</code>", escaped)
    escaped = LINK_RE.sub(
        lambda m: f'<a href="{html.escape(m.group(2), quote=True)}">{m.group(1)}</a>',
        escaped,
    )
    escaped = BOLD_RE.sub(r"<strong>\1</strong>", escaped)
    escaped = ITALIC_RE.sub(r"<em>\1</em>", escaped)
    return escaped


def inline_to_plain(text: str) -> str:
    text = LINK_RE.sub(r"\1 (\2)", text)
    text = BOLD_RE.sub(r"\1", text)
    text = ITALIC_RE.sub(r"\1", text)
    text = CODE_RE.sub(r"\1", text)
    return text
