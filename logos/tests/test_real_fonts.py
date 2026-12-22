"""Integration test over the real downloaded fonts (skipped when they are absent)."""
import tempfile
import unittest
from pathlib import Path
import xml.etree.ElementTree as ET

from django.conf import settings
from django.test import SimpleTestCase, override_settings

from logos import fonts as fontlib, generator, shaping, text
from logos.tests.helpers import CKB, FA, LATIN, LATIN_SLOGAN, MIXED

REAL = settings.BASE_DIR / "assets" / "fonts"
HAVE_FONTS = REAL.is_dir() and len(list(REAL.rglob("*.ttf"))) >= 20


@unittest.skipUnless(HAVE_FONTS, "real fonts not downloaded: run ./scripts/run.sh fonts")
class RealFontsTests(SimpleTestCase):
    """Every font that claims to cover a text must draw it without .notdef boxes."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self._override = override_settings(
            LOGO_FONT_DIRS=[REAL], USER_FONTS_DIR=Path(self._tmp.name) / "u", FONTS_STATE_FILE=Path(self._tmp.name) / "s.json",
        )
        self._override.enable()
        fontlib.clear_catalog_cache()
        self.addCleanup(self._override.disable)
        self.addCleanup(fontlib.clear_catalog_cache)

    def test_claimed_coverage_draws_cleanly(self):
        catalog = fontlib.get_catalog()
        bad = []
        for name in (LATIN, FA, CKB, MIXED):
            cp = text.required_codepoints(name)
            for item in catalog.files.values():
                if item.supports(cp):
                    result = shaping.shape(item, name, 400)
                    if result.missing or not result.d:
                        bad.append((item.key, name))
        self.assertEqual(bad, [])

    def test_symbolic_batches_render_with_real_fonts(self):
        for name, slogan in ((LATIN, LATIN_SLOGAN), (FA, ""), (CKB, "")):
            for spec in generator.generate(name, slogan, 0, symbol_mode="only"):
                ET.fromstring(generator.render_svg(spec, name, slogan))

    def test_real_batches_render(self):
        for name, slogan in ((LATIN, LATIN_SLOGAN), (FA, ""), (CKB, ""), (MIXED, "")):
            for page in (0, 1):
                for spec in generator.generate(name, slogan, page):
                    ET.fromstring(generator.render_svg(spec, name, slogan))
