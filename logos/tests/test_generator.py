"""Tests for specs, errors and the batch generator."""
import tempfile

from django.test import SimpleTestCase, override_settings

from logos import fonts as fontlib, generator, text
from logos.layouts import REGISTRY
from logos.tests.helpers import CJK, CKB, FA, LATIN, LATIN_SLOGAN, FixtureFonts


class GenerateTests(FixtureFonts, SimpleTestCase):
    """Batch generation behaviour."""

    def test_returns_full_unique_batch(self):
        specs = generator.generate(LATIN, LATIN_SLOGAN)
        self.assertEqual(len(specs), generator.BATCH_SIZE)
        self.assertEqual(len(set(specs)), len(specs))

    def test_variety(self):
        specs = generator.generate(LATIN, LATIN_SLOGAN)
        self.assertGreaterEqual(len({s.layout for s in specs}), 10)
        self.assertGreaterEqual(len({s.palette for s in specs}), 20)
        self.assertGreaterEqual(len({s.case for s in specs}), 2)
        self.assertGreaterEqual(len({s.weight for s in specs}), 3)

    def test_deterministic_and_paged(self):
        self.assertEqual(generator.generate(LATIN, ""), generator.generate(LATIN, ""))
        self.assertNotEqual(generator.generate(LATIN, "", 0), generator.generate(LATIN, "", 1))

    def test_arabic_script_has_no_case_or_tracking(self):
        for name in (FA, CKB):
            for spec in generator.generate(name, ""):
                self.assertEqual((spec.case, spec.tracking), ("as_is", 0))

    def test_layout_constraints_respected(self):
        for spec in generator.generate("Star", ""):
            self.assertNotEqual(spec.layout, "two_line")  # needs two words
        long_name = "International Coffee Roasters Co"
        for spec in generator.generate(long_name, ""):
            self.assertLessEqual(text.longest_line(long_name), REGISTRY[spec.layout].max_chars)

    def test_long_names_wrap_and_keep_many_layouts(self):
        long_name = "International Coffee Roasters Co"
        specs = generator.generate(long_name, "x")
        self.assertGreaterEqual(len({s.layout for s in specs}), 11)
        svg = generator.render_svg(specs[0], long_name, "x")
        self.assertIn("<svg", svg)

    def test_every_generated_spec_renders(self):
        for name in (LATIN, FA, CKB):
            for spec in generator.generate(name, ""):
                generator.render_svg(spec, name, "")

    def test_no_coverage_error_lists_missing_characters(self):
        with self.assertRaises(generator.NoCoverageError) as ctx:
            generator.generate(CJK)
        self.assertIn(CJK[0], ctx.exception.missing)

    def test_no_fonts_error(self):
        with tempfile.TemporaryDirectory() as empty, override_settings(LOGO_FONT_DIRS=[empty]):
            fontlib.clear_catalog_cache()
            with self.assertRaises(generator.NoFontsError):
                generator.generate(LATIN)


class SpecTests(FixtureFonts, SimpleTestCase):
    """Validation of untrusted specs."""

    GOOD = {"layout": "wordmark", "font": "testvazir/TestVazir[wght].ttf", "weight": "700",
            "palette": "zagros", "bg": "solid", "seed": "5", "case": "upper", "tracking": "12"}

    def test_roundtrip(self):
        spec = generator.spec_from_params(self.GOOD)
        self.assertEqual(generator.spec_from_params(spec.to_params()), spec)

    def test_rejects_bad_values(self):
        bad = [
            {"layout": "nope"}, {"palette": "nope"}, {"bg": "x"}, {"case": "x"},
            {"weight": "5000"}, {"weight": "abc"}, {"tracking": "-1"}, {"tracking": "99"},
            {"seed": "-3"}, {"seed": "1e9"},
        ]
        for change in bad:
            with self.assertRaises(generator.SpecError, msg=str(change)):
                generator.spec_from_params({**self.GOOD, **change})
        with self.assertRaises(generator.SpecError):
            generator.spec_from_params({k: v for k, v in self.GOOD.items() if k != "seed"})

    def test_render_rejects_unknown_font_and_uncovered_text(self):
        spec = generator.spec_from_params(self.GOOD)
        for font in ("nope/x.ttf", "../../../etc/passwd", "/etc/passwd"):
            with self.assertRaises(generator.SpecError):
                generator.render_svg(generator.LogoSpec(**{**spec.__dict__, "font": font}), LATIN, "")
        with self.assertRaises(generator.SpecError):
            generator.render_svg(spec, CJK, "")

    def test_uncovered_slogan_is_dropped_not_fatal(self):
        spec = generator.spec_from_params(self.GOOD)
        self.assertIn("<svg", generator.render_svg(spec, LATIN, CJK))
