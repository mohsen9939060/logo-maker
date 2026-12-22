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


class CatalogOriginTests(SimpleTestCase):
    """User folders are scanned with their own key prefix and metadata."""

    def test_user_dir_layout(self):
        import json
        import shutil

        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "my-family"
            folder.mkdir()
            shutil.copy(FIXTURE_FONTS / "teststatic" / "TestStatic-Bold.ttf", folder / "my-family-abc.ttf")
            (folder / "meta.json").write_text(json.dumps({"label": "Nice Name", "allow_slogan": True,
                                                          "files": {"my-family-abc.ttf": {"warning": True}}}))
            catalog = Catalog([FIXTURE_FONTS], user_dirs=[tmp], disabled={"teststatic"})
        item = catalog.get("user/my-family/my-family-abc.ttf")
        self.assertEqual((item.family, item.name, item.origin, item.allow_slogan, item.warning),
                         ("user-my-family", "Nice Name", "user", True, True))
        self.assertFalse(item.display_only)
        self.assertEqual(catalog.get("teststatic/TestStatic-Bold.ttf").origin, "bundled")
        self.assertFalse(catalog.is_enabled("teststatic"))
        cp = text.required_codepoints(LATIN)
        self.assertEqual(catalog.usable_families(cp, origin="user"), ["user-my-family"])
        self.assertNotIn("teststatic", catalog.usable_families(cp))
        self.assertEqual(catalog.enabled_count(), 2)

    def test_broken_meta_is_ignored(self):
        import shutil

        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "fam"
            folder.mkdir()
            shutil.copy(FIXTURE_FONTS / "teststatic" / "TestStatic-Bold.ttf", folder / "f.ttf")
            (folder / "meta.json").write_text("{broken")
            item = next(iter(Catalog([], user_dirs=[tmp]).files.values()))
        self.assertTrue(item.display_only)
        self.assertEqual(item.name, "Test Static")

    def test_script_flags(self):
        item = Catalog([FIXTURE_FONTS]).get("teststatic/TestStatic-Regular.ttf")
        self.assertEqual(item.scripts(), (True, True, True))
