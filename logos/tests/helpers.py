"""Shared test helpers: fixture fonts and sample texts (written as escapes)."""
from pathlib import Path

from django.test import override_settings

from logos import fonts as fontlib

FIXTURE_FONTS = Path(__file__).resolve().parent / "fixtures" / "fonts"

LATIN = "Star Cafe"
LATIN_SLOGAN = "Fresh coffee daily"
# Persian: "cafe setareh" / slogan "taste of a good moment"
FA = "\u06a9\u0627\u0641\u0647 \u0633\u062a\u0627\u0631\u0647"
FA_SLOGAN = "\u0637\u0639\u0645 \u06cc\u06a9 \u0644\u062d\u0638\u0647 \u062e\u0648\u0628"
# Sorani Kurdish with the special letters: e-acute, ae, r-bar, o-hat, l-bar
CKB = "\u06a9\u0627\u0641\u06ce\u06cc \u0626\u06d5\u0633\u062a\u06ce\u0631\u06d5\u06cc \u0695\u06c6\u06b5"
MIXED = FA + " Star 24"
CJK = "\u4e2d\u6587"

SAMPLES = {
    "latin": LATIN, "persian": FA, "sorani": CKB, "mixed": MIXED,
    "single": "A", "digits": "2026", "long_word": "W" * 38,
    "long_two_words": "International Coffee Roasters Co",
}


class FixtureFonts:
    """Mixin: point the engine at the small fixture fonts for one test class."""

    def setUp(self):
        super().setUp()
        self._override = override_settings(LOGO_FONT_DIRS=[FIXTURE_FONTS])
        self._override.enable()
        fontlib.clear_catalog_cache()
        self.addCleanup(self._cleanup)

    def _cleanup(self):
        self._override.disable()
        fontlib.clear_catalog_cache()
