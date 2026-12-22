"""Shared test helpers: fixture fonts and sample texts (written as escapes)."""
import io
import tempfile
from pathlib import Path

from django.test import override_settings
from fontTools import subset
from fontTools.ttLib import TTFont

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
    """Mixin: fixture fonts as bundled fonts, plus an empty temporary user-fonts folder and state file."""

    def setUp(self):
        super().setUp()
        self._tmp = tempfile.TemporaryDirectory()
        self.user_dir = Path(self._tmp.name) / "user_fonts"
        self.state_file = Path(self._tmp.name) / "fonts_state.json"
        self._override = override_settings(
            LOGO_FONT_DIRS=[FIXTURE_FONTS], USER_FONTS_DIR=self.user_dir, FONTS_STATE_FILE=self.state_file,
        )
        self._override.enable()
        fontlib.clear_catalog_cache()
        self.addCleanup(self._cleanup)

    def _cleanup(self):
        self._override.disable()
        self._tmp.cleanup()
        fontlib.clear_catalog_cache()


def font_bytes(rel="testvazir/TestVazir[wght].ttf"):
    """Bytes of a fixture font."""
    return (FIXTURE_FONTS / rel).read_bytes()


def modified_font(modify, rel="teststatic/TestStatic-Regular.ttf"):
    """Fixture font bytes after ``modify(TTFont)`` ran (to build special test fonts)."""
    font = TTFont(io.BytesIO(font_bytes(rel)))
    modify(font)
    out = io.BytesIO()
    font.save(out)
    return out.getvalue()


def converted(flavor, rel="teststatic/TestStatic-Regular.ttf"):
    """Fixture font re-packed as 'woff' or 'woff2'."""
    def set_flavor(font):
        font.flavor = flavor

    return modified_font(set_flavor, rel)


def digits_only_font():
    """A valid font that has no letters (only digits and punctuation)."""
    def subset_digits(font):
        options = subset.Options()
        options.notdef_outline = True
        subsetter = subset.Subsetter(options)
        subsetter.populate(unicodes=list(range(0x30, 0x3A)) + [0x20, 0x2E])
        subsetter.subset(font)

    return modified_font(subset_digits)
