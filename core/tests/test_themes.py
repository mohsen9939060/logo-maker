"""Tests for the 5 themes: structure, completeness and WCAG contrast."""
import re

from django.test import SimpleTestCase

from core import i18n, themes
from core.tests.colors import TOKENS_FILE, contrast, parse_themes

STATIC = TOKENS_FILE.parents[1]
REQUIRED_TOKENS = {
    "bg", "bg-soft", "surface", "surface-2", "line", "text", "dim", "accent",
    "accent-hover", "on-accent", "ok", "warn", "bad", "brand-a", "brand-b",
}
# (foreground, background, minimum ratio)
CONTRAST_PAIRS = [
    ("text", "bg", 7), ("text", "surface", 7), ("dim", "bg", 4.5),
    ("dim", "surface", 4.5), ("dim", "surface-2", 4.5),
    ("on-accent", "accent", 4.5), ("on-accent", "accent-hover", 4.5),
    ("accent", "bg", 4.5), ("accent", "surface", 4.5),
    ("ok", "surface", 4.5), ("warn", "surface", 4.5), ("bad", "surface", 4.5),
]


class ThemeTests(SimpleTestCase):
    """Token file and registry must agree."""

    def test_exactly_five_themes_matching_registry(self):
        self.assertEqual(tuple(parse_themes()), themes.THEMES)
        self.assertEqual(len(themes.THEMES), 5)

    def test_light_dark_split(self):
        css = TOKENS_FILE.read_text(encoding="utf-8")
        schemes = re.findall(r"color-scheme:\s*(light|dark)", css)
        self.assertEqual(sorted(schemes), ["dark", "dark", "light", "light", "light"])

    def test_every_theme_has_all_tokens(self):
        for name, tokens in parse_themes().items():
            self.assertTrue(REQUIRED_TOKENS <= set(tokens), f"{name} lacks tokens")

    def test_contrast(self):
        for name, tokens in parse_themes().items():
            for fg, bg, minimum in CONTRAST_PAIRS:
                ratio = contrast(tokens[fg], tokens[bg])
                self.assertGreaterEqual(ratio, minimum, f"{name}: {fg} on {bg} = {ratio:.2f}")

    def test_theme_names_are_translated(self):
        for lang in i18n.LANGUAGES:
            for name in themes.THEMES:
                self.assertIn(f"theme.{name}", i18n.catalog(lang))

    def test_js_theme_list_matches_registry(self):
        js = (STATIC / "js" / "theme-init.js").read_text(encoding="utf-8")
        listed = re.search(r"var themes = \[(.*?)\]", js).group(1)
        self.assertEqual(tuple(re.findall(r'"(\w+)"', listed)), themes.THEMES)

    def test_defaults_exist(self):
        self.assertIn(themes.DEFAULT_LIGHT_THEME, themes.THEMES)
        self.assertIn(themes.DEFAULT_DARK_THEME, themes.THEMES)
