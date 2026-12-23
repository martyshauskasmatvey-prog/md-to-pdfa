"""Встроенные темы оформления и загрузка кастомных JSON-тем."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Theme:
    name: str
    bg: str
    text: str
    heading: str
    accent: str
    muted: str
    code_bg: str
    border: str
    font_family: str = "system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif"
    mono_font: str = "ui-monospace, 'Cascadia Code', Consolas, monospace"

    def pdf_rgb(self, hex_color: str) -> tuple[float, float, float]:
        h = hex_color.lstrip("#")
        if len(h) != 6:
            return (0.1, 0.1, 0.1)
        return (int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0)

    def to_css(self) -> str:
        return f"""
        :root {{
          --bg: {self.bg}; --text: {self.text}; --heading: {self.heading};
          --accent: {self.accent}; --muted: {self.muted};
          --code-bg: {self.code_bg}; --border: {self.border};
        }}
        * {{ box-sizing: border-box; }}
        body {{
          margin: 0 auto; max-width: 820px; padding: 40px 28px;
          background: var(--bg); color: var(--text);
          font-family: {self.font_family}; line-height: 1.65;
        }}
        h1, h2, h3, h4 {{ color: var(--heading); line-height: 1.3; margin-top: 1.5em; }}
        h1 {{ border-bottom: 2px solid var(--border); padding-bottom: 8px; }}
        h2 {{ border-bottom: 1px solid var(--border); padding-bottom: 4px; }}
        a {{ color: var(--accent); text-decoration: none; }}
        a:hover {{ text-decoration: underline; }}
        code {{
          background: var(--code-bg); padding: 2px 5px; border-radius: 4px;
          font-family: {self.mono_font}; font-size: 0.9em;
        }}
        pre {{
          background: var(--code-bg); padding: 14px 16px; border-radius: 8px;
          border: 1px solid var(--border); overflow-x: auto;
        }}
        pre code {{ background: none; padding: 0; }}
        blockquote {{
          margin: 1em 0; padding: 8px 16px; border-left: 4px solid var(--accent);
          color: var(--muted); background: var(--code-bg);
        }}
        table {{ border-collapse: collapse; width: 100%; margin: 1em 0; }}
        th, td {{ border: 1px solid var(--border); padding: 8px 10px; text-align: left; }}
        th {{ background: var(--code-bg); color: var(--heading); }}
        .toc {{
          background: var(--code-bg); border: 1px solid var(--border);
          border-radius: 8px; padding: 12px 18px; margin: 1.2em 0;
        }}
        .toc ul {{ margin: 6px 0; padding-left: 20px; }}
        .diagram {{
          background: var(--code-bg); border: 1px dashed var(--accent);
          border-radius: 8px; padding: 12px 16px; margin: 1em 0;
        }}
        .diagram-label {{
          font-size: 0.75rem; text-transform: uppercase; letter-spacing: .08em;
          color: var(--accent); margin-bottom: 6px; font-weight: 700;
        }}
        @media print {{
          body {{ max-width: none; padding: 0; }}
        }}
        """


BUILTIN_THEMES: dict[str, Theme] = {
    "light": Theme(
        name="light", bg="#ffffff", text="#1f2937", heading="#0f172a",
        accent="#2563eb", muted="#64748b", code_bg="#f1f5f9", border="#cbd5e1",
    ),
    "dark": Theme(
        name="dark", bg="#0f172a", text="#e2e8f0", heading="#f8fafc",
        accent="#38bdf8", muted="#94a3b8", code_bg="#1e293b", border="#334155",
    ),
    "academic": Theme(
        name="academic", bg="#fffef9", text="#1c1917", heading="#292524",
        accent="#9a3412", muted="#57534e", code_bg="#f5f5f4", border="#d6d3d1",
        font_family="Georgia, 'Times New Roman', serif",
    ),
}


def load_theme(name_or_path: str = "light") -> Theme:
    if name_or_path in BUILTIN_THEMES:
        return BUILTIN_THEMES[name_or_path]
    path = Path(name_or_path)
    if path.exists():
        data = json.loads(path.read_text(encoding="utf-8"))
        base = BUILTIN_THEMES["light"]
        return Theme(
            name=data.get("name", path.stem),
            bg=data.get("bg", base.bg),
            text=data.get("text", base.text),
            heading=data.get("heading", base.heading),
            accent=data.get("accent", base.accent),
            muted=data.get("muted", base.muted),
            code_bg=data.get("code_bg", base.code_bg),
            border=data.get("border", base.border),
            font_family=data.get("font_family", base.font_family),
            mono_font=data.get("mono_font", base.mono_font),
        )
    available = ", ".join(BUILTIN_THEMES)
    raise ValueError(f"Неизвестная тема '{name_or_path}'. Доступны: {available} или путь к JSON.")
