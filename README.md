# md-to-pdfa — конвертер Markdown в PDF/A-2b

[![CI](https://github.com/martyshauskasmatvey-prog/md-to-pdfa/actions/workflows/ci.yml/badge.svg)](.github/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![PDF/A](https://img.shields.io/badge/Standard-PDF%2FA--2b-dc2626)
![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)

CLI-утилита для конвертации технической Markdown-документации в **PDF/A-2b** с оглавлением,
ссылками, блоками диаграмм (`mermaid`, `plantuml`, `dot`) и кастомными темами.

**Работает из коробки без сторонних зависимостей** (встроенный PDF/A-2b генератор).
При установленном `weasyprint` автоматически использует его для полного Unicode/CSS-рендеринга.

## Возможности

- Парсинг заголовков, списков, таблиц, цитат, кода, ссылок и диаграмм.
- Автоматическое оглавление (TOC) с якорными ссылками.
- 3 встроенные темы (`light`, `dark`, `academic`) + загрузка пользовательских JSON-тем.
- Встроенные XMP-метаданные `pdfaid:part=2`, `pdfaid:conformance=B`.
- Одновременный экспорт HTML-версии (`--html`).

## Установка и использование

```bash
pip install -e .
# (опционально для кириллицы/CSS в PDF) pip install -e ".[weasyprint]"

md2pdfa examples/sample.md -o docs.pdf -t academic --author "Matvey" --html docs.html
```

Кастомная тема (`theme.json`):

```json
{
  "name": "corporate",
  "accent": "#0f766e",
  "heading": "#134e4a",
  "code_bg": "#f0fdfa"
}
```

```bash
md2pdfa examples/sample.md -t theme.json -o out.pdf
```

## Тесты

```bash
python -m unittest discover -s tests -v
```

## Roadmap

- [ ] Поддержка встроенного рендера Mermaid в SVG (локально через `mmdc`).
- [ ] Нумерация страниц, колонтитулы и встраивание шрифтов DejaVu/Noto для кириллицы в builtin-движке.
- [ ] Проверка готовых файлов через `veraPDF` в CI.

## Лицензия

[MIT](LICENSE).
