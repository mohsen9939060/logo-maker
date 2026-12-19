"""Tests for the font catalog."""
import shutil
import tempfile
from pathlib import Path

from django.test import SimpleTestCase

from logos import text
from logos.fonts import Catalog
from logos.tests.helpers import CJK, CKB, FA, FIXTURE_FONTS, LATIN


class CatalogTests(SimpleTestCase):
    """Scanning, coverage and picking."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.catalog = Catalog([FIXTURE_FONTS])

    def test_scan_finds_files_and_families(self):
        self.assertEqual(len(self.catalog), 3)
        self.assertEqual(set(self.catalog.families()), {"testvazir", "teststatic"})

    def test_variable_and_static_facts(self):
        variable = self.catalog.get("testvazir/TestVazir[wght].ttf")
        self.assertTrue(variable.is_variable)
        self.assertEqual(variable.wght_range, (100, 900))
        self.assertEqual(variable.effective_weight(50), 100)
        self.assertEqual(variable.effective_weight(950), 900)
        static = self.catalog.get("teststatic/TestStatic-Bold.ttf")
        self.assertFalse(static.is_variable)
        self.assertEqual(static.effective_weight(100), 700)

    def test_unknown_key(self):
        self.assertIsNone(self.catalog.get("nope/x.ttf"))
        self.assertIsNone(self.catalog.get("../../etc/passwd"))

    def test_coverage_for_scripts(self):
        for sample in (LATIN, FA, CKB):
            families = self.catalog.usable_families(text.required_codepoints(sample))
            self.assertEqual(families, ["teststatic", "testvazir"], sample)
        self.assertEqual(self.catalog.usable_families(text.required_codepoints(CJK)), [])

    def test_pick_nearest_static_weight(self):
        cp = text.required_codepoints(LATIN)
        self.assertEqual(self.catalog.pick("teststatic", 600, cp).weight, 700)
        self.assertEqual(self.catalog.pick("teststatic", 300, cp).weight, 400)
        self.assertIsNone(self.catalog.pick("teststatic", 400, text.required_codepoints(CJK)))
        self.assertIsNone(self.catalog.pick("missing", 400, cp))

    def test_broken_font_file_is_skipped(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "bad").mkdir()
            (Path(tmp) / "bad" / "broken.ttf").write_bytes(b"not a font")
            with self.assertLogs("logos.fonts", level="WARNING"):
                self.assertEqual(len(Catalog([tmp])), 0)

    def test_missing_directory_is_ignored(self):
        self.assertEqual(len(Catalog(["/no/such/dir"])), 0)

    def test_slogan_font_uses_safe_companion_for_display_families(self):
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copytree(FIXTURE_FONTS / "testvazir", Path(tmp) / "vazirmatn")
            shutil.copytree(FIXTURE_FONTS / "teststatic", Path(tmp) / "lalezar")
            catalog = Catalog([tmp])
            cp = text.required_codepoints(LATIN)
            self.assertEqual(catalog.slogan_font("lalezar", cp).family, "vazirmatn")
            self.assertEqual(catalog.slogan_font("vazirmatn", cp).family, "vazirmatn")
            self.assertIsNone(catalog.slogan_font("vazirmatn", text.required_codepoints(CJK)))
