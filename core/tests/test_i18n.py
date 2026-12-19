"""Tests for the JSON i18n layer."""
import json
import re

from django.test import SimpleTestCase

from core import i18n

PLACEHOLDER = re.compile(r"\{(\w+)\}")


def _raw(lang):
    return json.loads((i18n.LOCALES_DIR / f"{lang}.json").read_text(encoding="utf-8"))


class CatalogTests(SimpleTestCase):
    """All languages must stay in sync."""

    def test_same_keys_in_all_languages(self):
        reference = set(_raw("en"))
        for lang in i18n.LANGUAGES:
            self.assertEqual(set(_raw(lang)), reference, f"key mismatch in {lang}")

    def test_no_empty_values(self):
        for lang in i18n.LANGUAGES:
            for key, value in _raw(lang).items():
                self.assertTrue(value.strip(), f"empty value: {lang}:{key}")

    def test_same_placeholders_everywhere(self):
        reference = _raw("en")
        for lang in i18n.LANGUAGES:
            for key, value in _raw(lang).items():
                self.assertEqual(
                    set(PLACEHOLDER.findall(value)),
                    set(PLACEHOLDER.findall(reference[key])),
                    f"placeholder mismatch: {lang}:{key}",
                )

    def test_directions(self):
        self.assertEqual(i18n.LANGUAGES, {"fa": "rtl", "ckb": "rtl", "en": "ltr"})


class TranslateTests(SimpleTestCase):
    """translate() behaviour including fallbacks."""

    def test_basic_and_placeholder(self):
        self.assertEqual(i18n.translate("lang.name", "en"), "English")
        self.assertEqual(i18n.translate("footer.version", "en", version="1.2.3"), "Version 1.2.3")

    def test_unknown_key_returns_key(self):
        with self.assertLogs("core.i18n", level="WARNING"):
            self.assertEqual(i18n.translate("no.such.key", "fa"), "no.such.key")

    def test_unknown_language_falls_back_to_english(self):
        self.assertEqual(i18n.translate("lang.name", "xx"), "English")

    def test_no_params_returns_raw_text(self):
        self.assertIn("{version}", i18n.translate("footer.version", "en"))

    def test_wrong_placeholder_name_does_not_crash(self):
        with self.assertLogs("core.i18n", level="WARNING"):
            self.assertIn("{version}", i18n.translate("footer.version", "en", other=1))


class ResolveLanguageTests(SimpleTestCase):
    """Cookie, Accept-Language and default handling."""

    def test_cookie_wins(self):
        self.assertEqual(i18n.resolve_language("ckb", "en-US,en;q=0.9"), "ckb")

    def test_invalid_cookie_uses_header(self):
        self.assertEqual(i18n.resolve_language("zz", "en-US,en;q=0.9"), "en")

    def test_header_quality_order(self):
        self.assertEqual(i18n.resolve_language(None, "de;q=0.9,fa-IR;q=0.8,en;q=0.5"), "fa")
        self.assertEqual(i18n.resolve_language(None, "fa;q=0.2,en;q=0.9"), "en")

    def test_garbage_header_gives_default(self):
        self.assertEqual(i18n.resolve_language(None, ";q=x,,"), i18n.DEFAULT_LANGUAGE)
        self.assertEqual(i18n.resolve_language(None, None), i18n.DEFAULT_LANGUAGE)
