"""Tests for preview sample selection and rendering."""
import xml.etree.ElementTree as ET

from django.test import SimpleTestCase

from logos import previews
from logos.fonts import Catalog
from logos.tests.helpers import CJK, FIXTURE_FONTS, LATIN


class PreviewTests(SimpleTestCase):
    """pick_sample() and render_preview()."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.font = Catalog([FIXTURE_FONTS]).get("testvazir/TestVazir[wght].ttf")

    def test_preferred_sample_wins_when_drawable(self):
        self.assertEqual(previews.pick_sample(self.font, LATIN), LATIN)

    def test_falls_back_when_not_drawable(self):
        self.assertEqual(previews.pick_sample(self.font, CJK), previews.FALLBACK_SAMPLES[0])

    def test_render_returns_svg_with_font_name_as_title(self):
        svg = previews.render_preview(self.font, LATIN)
        self.assertEqual(ET.fromstring(svg).find("{*}title").text, "Test Vazir")

    def test_render_refuses_undrawable_text(self):
        self.assertIsNone(previews.render_preview(self.font, CJK))
