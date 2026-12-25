"""Tests for specs, errors and the batch generator."""
import tempfile

from django.test import SimpleTestCase, override_settings

from logos import fonts as fontlib, generator, icons, marks, text, userfonts
from logos.layouts import REGISTRY
from logos.tests.helpers import CJK, CKB, FA, LATIN, LATIN_SLOGAN, FixtureFonts, font_bytes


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


class SymbolGenerationTests(FixtureFonts, SimpleTestCase):
    """Symbol modes, categories, relevance and the quality gate."""

    def specs(self, name=LATIN, slogan="", **kw):
        return generator.generate(name, slogan, 0, **kw)

    def test_mix_has_both_kinds(self):
        specs = self.specs(LATIN, LATIN_SLOGAN)
        symbolic = [s for s in specs if s.symbol]
        self.assertGreaterEqual(len(symbolic), 12)
        self.assertGreaterEqual(len(specs) - len(symbolic), 12)
        self.assertTrue(all(REGISTRY[s.layout].needs_symbol == bool(s.symbol) for s in specs))

    def test_only_and_none_modes(self):
        only = self.specs(symbol_mode="only")
        self.assertEqual(len(only), generator.BATCH_SIZE)
        self.assertTrue(all(REGISTRY[s.layout].needs_symbol and s.symbol for s in only))
        none = self.specs(symbol_mode="none")
        self.assertTrue(all(not s.symbol and not REGISTRY[s.layout].needs_symbol for s in none))

    def test_unknown_mode_behaves_like_mix(self):
        self.assertEqual(self.specs(symbol_mode="bogus"), self.specs(symbol_mode="mix"))

    def test_category_filter(self):
        food = {i.name for i in icons.in_category("food")}
        for spec in self.specs(symbol_mode="only", category="food"):
            self.assertTrue(spec.symbol.startswith("icon:"))
            self.assertIn(spec.symbol.partition(":")[2], food)

    def test_abstract_category_uses_marks_only(self):
        specs = self.specs(symbol_mode="only", category="abstract")
        self.assertTrue(all(s.symbol.startswith("mark:") for s in specs))
        self.assertTrue(all(s.symbol.partition(":")[2] in marks.MARKS for s in specs))
        self.assertTrue(all(s.layout not in generator.ICON_ONLY_LAYOUTS for s in specs))

    def test_valid_category(self):
        for good in ("", "abstract", "food", "tech"):
            self.assertTrue(generator.valid_category(good))
        self.assertFalse(generator.valid_category("nope"))

    def test_related_icons_are_favoured(self):
        symbols = [s.symbol for s in self.specs("Star Cafe", "", symbol_mode="only")]
        self.assertGreaterEqual(symbols.count("icon:coffee") + symbols.count("icon:star"), 12)

    def test_persian_name_finds_related_icons(self):
        symbols = [s.symbol for s in self.specs(FA, "", symbol_mode="only")]
        related = {"icon:coffee", "icon:star", "icon:cup-soda"}
        self.assertGreaterEqual(sum(1 for x in symbols if x in related), 15)
        self.assertIn("icon:coffee", symbols)

    def test_all_returned_specs_pass_the_quality_gate_and_render(self):
        for name in (LATIN, FA, CKB, "International Coffee Roasters Co"):
            for spec in self.specs(name, "x"):
                scene, _pal, ctx = generator.build_scene(spec, name, "x")
                self.assertTrue(generator.passes_quality(scene, ctx), (name, spec))
                generator.render_svg(spec, name, "x")

    def test_quality_gate_rejects_bad_proportions(self):
        class FakeScene:
            width, height = 5000.0, 100.0

        class FakeCtx:
            name = type("N", (), {"height": 90.0})()
            name_scale, has_slogan, slogan_scale_used = 1.0, False, 0.0

        self.assertFalse(generator.passes_quality(FakeScene(), FakeCtx()))

    def test_icon_only_layouts_never_get_marks(self):
        for spec in self.specs(symbol_mode="only"):
            if spec.layout in generator.ICON_ONLY_LAYOUTS:
                self.assertTrue(spec.symbol.startswith("icon:"))
                self.assertEqual(spec.frame, "")

    def test_deterministic_with_symbol_options(self):
        self.assertEqual(self.specs(symbol_mode="only", category="tech"), self.specs(symbol_mode="only", category="tech"))
        self.assertNotEqual(self.specs(symbol_mode="only", category="tech"), self.specs(symbol_mode="only", category="food"))

    def test_spec_roundtrip_and_old_urls(self):
        spec = next(s for s in self.specs(symbol_mode="only") if s.frame)
        self.assertEqual(generator.spec_from_params(spec.to_params()), spec)
        old = {"layout": "wordmark", "font": "testvazir/TestVazir[wght].ttf", "weight": "700",
               "palette": "zagros", "bg": "solid", "seed": "5"}
        self.assertEqual(generator.spec_from_params(old).symbol, "")

    def test_spec_rejects_bad_symbols(self):
        base = {"layout": "symbol_left", "font": "testvazir/TestVazir[wght].ttf", "weight": "700",
                "palette": "zagros", "bg": "solid", "seed": "5", "symbol": "icon:coffee"}
        generator.spec_from_params(base)
        for change in ({"symbol": "icon:nope"}, {"symbol": ""}, {"frame": "blob"}, {"sstyle": "fancy"}, {"symbol": "x"}):
            with self.assertRaises(generator.SpecError, msg=str(change)):
                generator.spec_from_params({**base, **change})

    def test_render_cache_is_primed_by_generate(self):
        specs = self.specs(LATIN, "", symbol_mode="mix")
        key = (specs[0], LATIN, "", "tile")
        self.assertIsNotNone(generator._SVG_CACHE.get(key))
        self.assertEqual(generator.render_cached(specs[0], LATIN, ""), generator._SVG_CACHE.get(key))

    def test_cache_evicts_oldest(self):
        cache = generator._SvgCache(size=2)
        cache.put("a", 1)
        cache.put("b", 2)
        cache.get("a")
        cache.put("c", 3)
        self.assertIsNone(cache.get("b"))
        self.assertEqual((cache.get("a"), cache.get("c")), (1, 3))


class FontSourceTests(FixtureFonts, SimpleTestCase):
    """The fonts source option and turned-off fonts."""

    def add_mine(self):
        return userfonts.add_font("m.ttf", font_bytes("teststatic/TestStatic-Regular.ttf"), label="Mine")

    def test_mine_uses_only_user_fonts(self):
        self.add_mine()
        specs = generator.generate(LATIN, "x", 0, fonts_source="mine")
        self.assertEqual(len(specs), generator.BATCH_SIZE)
        self.assertTrue(all(s.font.startswith("user/") for s in specs))

    def test_all_uses_both_sources(self):
        self.add_mine()
        origins = {s.font.startswith("user/") for s in generator.generate(LATIN, "x", 0)}
        self.assertEqual(origins, {True, False})

    def test_sources_give_different_batches(self):
        self.add_mine()
        self.assertNotEqual(generator.generate(LATIN, "", 0, fonts_source="mine"), generator.generate(LATIN, "", 0, fonts_source="all"))

    def test_mine_without_user_fonts_raises(self):
        with self.assertRaises(generator.NoUserFontsError):
            generator.generate(LATIN, "", 0, fonts_source="mine")

    def test_mine_with_uncovered_text_reports_missing_characters(self):
        self.add_mine()
        with self.assertRaises(generator.NoCoverageError) as ctx:
            generator.generate(CJK, "", 0, fonts_source="mine")
        self.assertIn(CJK[0], ctx.exception.missing)

    def test_turned_off_family_is_never_generated(self):
        userfonts.set_enabled("testvazir", False)
        self.assertTrue(all("testvazir" not in s.font for s in generator.generate(LATIN, "x")))

    def test_everything_off_raises_no_fonts(self):
        for family in ("testvazir", "teststatic"):
            userfonts.set_enabled(family, False)
        with self.assertRaises(generator.NoFontsError):
            generator.generate(LATIN)

    def test_old_logo_urls_still_render_after_a_font_is_turned_off(self):
        spec = generator.generate(LATIN, "x")[0]
        userfonts.set_enabled(spec.font.split("/")[0], False)
        self.assertIn("<svg", generator.render_svg(spec, LATIN, "x"))

    def test_user_font_with_slogan_renders(self):
        self.add_mine()
        spec = generator.generate(LATIN, "Fresh", 0, fonts_source="mine")[0]
        self.assertIn("<svg", generator.render_svg(spec, LATIN, "Fresh"))
