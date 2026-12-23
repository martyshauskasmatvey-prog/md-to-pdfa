import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from md2pdfa.cli import main
from md2pdfa.parser import parse_markdown
from md2pdfa.themes import load_theme


class TestMd2Pdfa(unittest.TestCase):
    def test_parser_extracts_toc_links_tables_diagrams(self):
        sample = (ROOT / "examples" / "sample.md").read_text(encoding="utf-8")
        doc = parse_markdown(sample)
        self.assertEqual(doc.title, "Спецификация API сервиса")
        self.assertTrue(len(doc.toc) >= 4)
        self.assertTrue(any("iso.org" in url for _, url in doc.links))
        kinds = {b.kind for b in doc.blocks}
        self.assertTrue({"heading", "paragraph", "quote", "diagram", "table", "code", "list"} <= kinds)

    def test_custom_json_theme(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "custom.json"
            p.write_text(json.dumps({"name": "ocean", "accent": "#0ea5e9"}), encoding="utf-8")
            theme = load_theme(str(p))
            self.assertEqual(theme.name, "ocean")
            self.assertIn("#0ea5e9", theme.to_css())

    def test_cli_generates_pdfa_and_html(self):
        with tempfile.TemporaryDirectory() as tmp:
            pdf_out = Path(tmp) / "out.pdf"
            html_out = Path(tmp) / "out.html"
            code = main([
                str(ROOT / "examples" / "sample.md"),
                "-o", str(pdf_out),
                "--html", str(html_out),
                "-t", "academic",
                "--author", "QA Bot",
            ])
            self.assertEqual(code, 0)
            pdf_bytes = pdf_out.read_bytes()
            self.assertTrue(pdf_bytes.startswith(b"%PDF-1.7"))
            self.assertIn(b"<pdfaid:part>2</pdfaid:part>", pdf_bytes)
            self.assertIn(b"<pdfaid:conformance>B</pdfaid:conformance>", pdf_bytes)
            self.assertIn(b"%%EOF", pdf_bytes)

            html_text = html_out.read_text(encoding="utf-8")
            self.assertIn('class="toc"', html_text)
            self.assertIn('class="diagram"', html_text)
            self.assertIn("https://www.iso.org/standard/50655.html", html_text)


if __name__ == "__main__":
    unittest.main()
