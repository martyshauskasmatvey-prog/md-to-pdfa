"""CLI утилиты md2pdfa."""

from __future__ import annotations

import argparse
from pathlib import Path

from md2pdfa.renderer import convert_markdown_to_pdfa
from md2pdfa.themes import BUILTIN_THEMES, load_theme


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="md2pdfa",
        description="Конвертация Markdown-документации в PDF/A-2b с темами, оглавлением и схемами",
    )
    parser.add_argument("input", help="Путь к входному .md файлу")
    parser.add_argument("-o", "--output", help="Путь к выходному .pdf файлу")
    parser.add_argument(
        "-t", "--theme", default="light",
        help=f"Тема ({', '.join(BUILTIN_THEMES)}) или путь к JSON-файлу темы",
    )
    parser.add_argument(
        "--engine", choices=["auto", "builtin", "weasyprint"], default="auto",
        help="Движок генерации PDF",
    )
    parser.add_argument("--author", default="md2pdfa", help="Автор в метаданных PDF/A")
    parser.add_argument("--no-toc", action="store_true", help="Не добавлять оглавление")
    parser.add_argument("--html", help="Дополнительно сохранить HTML-версию по указанному пути")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    inp = Path(args.input)
    out = Path(args.output) if args.output else inp.with_suffix(".pdf")
    theme = load_theme(args.theme)
    emit_html = Path(args.html) if args.html else None

    engine, saved = convert_markdown_to_pdfa(
        input_path=inp,
        output_path=out,
        theme=theme,
        engine=args.engine,
        include_toc=not args.no_toc,
        author=args.author,
        emit_html=emit_html,
    )
    print(f"Готово: {saved} (PDF/A-2b, engine={engine}, theme={theme.name})")
    if emit_html:
        print(f"HTML сохранён: {emit_html}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
