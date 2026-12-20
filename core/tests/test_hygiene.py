"""Project rules: no hard-coded strings, no stray colors, English comments."""
import re
from pathlib import Path

from django.test import SimpleTestCase

ROOT = Path(__file__).resolve().parents[2]
ARABIC_SCRIPT = re.compile("[\u0600-\u06ff\u0750-\u077f\ufb50-\ufdff\ufe70-\ufeff]")
COLOR_LITERAL = re.compile(r"#[0-9a-fA-F]{3,8}\b|\brgba?\(|\bhsla?\(")


def _files(folder, suffixes):
    """Source files under ``folder``; test folders may contain sample text."""
    base = ROOT / folder
    return [
        p for p in base.rglob("*")
        if p.suffix in suffixes and p.is_file() and "tests" not in p.parts
    ]


class HygieneTests(SimpleTestCase):
    """Static checks over the source tree."""

    def test_no_arabic_script_in_code_or_templates(self):
        offenders = []
        for folder, suffixes in (
            ("core", {".py", ".html"}),
            ("logos", {".py", ".html"}),
            ("config", {".py"}),
            ("templates", {".html"}),
            ("static/js", {".js"}),
            ("static/css", {".css"}),
        ):
            for path in _files(folder, suffixes):
                if ARABIC_SCRIPT.search(path.read_text(encoding="utf-8")):
                    offenders.append(str(path.relative_to(ROOT)))
        self.assertEqual(offenders, [], "hard-coded Persian/Kurdish text found")

    def test_colors_only_in_tokens_file(self):
        for name in ("base.css", "components.css"):
            text = (ROOT / "static" / "css" / name).read_text(encoding="utf-8")
            self.assertIsNone(COLOR_LITERAL.search(text), f"color literal in {name}")

    def test_no_inline_scripts_or_styles_in_templates(self):
        for path in _files("templates", {".html"}):
            text = path.read_text(encoding="utf-8")
            self.assertNotRegex(text, r"<script(?![^>]*\bsrc=)", str(path))
            self.assertNotRegex(text, r"<style|\sstyle=|\sonclick=|\sonsubmit=", str(path))

    def test_secrets_not_in_repo(self):
        gitignore = (ROOT / ".gitignore").read_text(encoding="utf-8")
        for needle in ("/data/", ".venv/", ".env"):
            self.assertIn(needle, gitignore)
        # an unanchored "data/" would also hide logos/data (the icon library)
        self.assertNotIn("\ndata/\n", "\n" + gitignore)
