"""Tests for text-to-path shaping."""
import math

import uharfbuzz as hb
from django.test import SimpleTestCase

from logos import shaping
from logos.fonts import Catalog
from logos.tests.helpers import CJK, CKB, FA, FIXTURE_FONTS, LATIN


class ShapingTests(SimpleTestCase):
    """Outlines must be correct, finite and script-aware."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.font = Catalog([FIXTURE_FONTS]).get("testvazir/TestVazir[wght].ttf")

    def shape(self, value, weight=400, tracking=0.0):
        return shaping.shape(self.font, value, weight, tracking)

    def test_latin(self):
        tp = self.shape(LATIN)
        self.assertEqual(tp.missing, 0)
        self.assertTrue(tp.d.startswith("M"))
        self.assertGreater(tp.width, 100)
        self.assertLess(tp.y0, 0)  # ink rises above the baseline

    def test_persian_and_sorani_have_no_missing_glyphs(self):
        self.assertEqual(self.shape(FA).missing, 0)
        self.assertEqual(self.shape(CKB).missing, 0)

    def test_unsupported_text_is_reported(self):
        self.assertGreaterEqual(self.shape(CJK).missing, 1)

    def test_contextual_forms_are_used(self):
        """Joined letters must use initial/medial/final glyphs, not isolated ones."""
        face = shaping._face(str(self.font.path))
        font = hb.Font(face)

        def glyphs(value):
            buf = hb.Buffer()
            buf.add_str(value)
            buf.direction, buf.script, buf.language = "rtl", "Arab", "fa"
            hb.shape(font, buf)
            return [info.codepoint for info in buf.glyph_infos]

        isolated = glyphs("\u0628")[0]
        joined = glyphs("\u0628\u0628\u0628")
        self.assertNotIn(isolated, joined)

    def test_tracking_widens_latin_only(self):
        self.assertGreater(self.shape(LATIN, 400, 0.2).width, self.shape(LATIN).width)
        self.assertEqual(self.shape(FA, 400, 0.2).width, self.shape(FA).width)

    def test_variable_weight_changes_outline(self):
        self.assertGreater(self.shape(LATIN, 900).width, self.shape(LATIN, 100).width)

    def test_empty_and_space(self):
        self.assertIs(self.shape(""), shaping.EMPTY)
        self.assertIs(self.shape("   "), shaping.EMPTY)

    def test_numbers_are_finite(self):
        tp = self.shape(FA + " " + LATIN)
        for value in (tp.x0, tp.y0, tp.x1, tp.y1):
            self.assertTrue(math.isfinite(value))
        self.assertNotIn("nan", tp.d.lower())

    def test_two_lines_are_centered_and_taller(self):
        one = self.shape("Star")
        two = self.shape("Star\nCafe")
        self.assertGreater(two.height, one.height * 1.8)
        self.assertAlmostEqual((two.x0 + two.x1) / 2, 0, delta=3)
        self.assertEqual(two.missing, 0)

    def test_blank_lines_are_ignored(self):
        self.assertEqual(self.shape("Star\n\n").d, self.shape("Star").d)

    def test_persian_digits_keep_reading_order(self):
        """A number inside Persian text is drawn left-to-right: 123, never 321."""
        digits = "\u06f1\u06f2\u06f3"
        alone = self.shape(digits)
        inside = self.shape(FA + " " + digits)
        reversed_digits = self.shape(digits[::-1])
        self.assertNotEqual(alone.d, reversed_digits.d)
        self.assertTrue(alone.d.split("M")[1][:20] in inside.d)  # the first digit's outline starts the number run
