"""Every layout must produce a valid, finite, self-contained SVG for every kind of text."""
import re
import xml.etree.ElementTree as ET

from django.test import SimpleTestCase

from logos import generator
from logos.layouts import REGISTRY
from logos.tests.helpers import (
    FA, FA_SLOGAN, LATIN_SLOGAN, SAMPLES, FixtureFonts,
)

FONTS = ("testvazir/TestVazir[wght].ttf", "teststatic/TestStatic-Bold.ttf")
PALETTES = ("porcelain_indigo", "noir_gold", "zagros", "crimson_black")


SYMBOL_COMBOS = (
    ("icon:coffee", "", "line"), ("icon:rocket", "hex", "solid"), ("mark:petals", "", "duotone"),
    ("icon:star", "shield", "duotone"), ("mark:bars", "", "line"), ("icon:book-open", "scallop", "line"),
    ("icon:heart", "arch", "solid"), ("icon:tree-pine", "diamond", "line"),
)


def _spec(layout, font, palette, seed, bg="solid", case="as_is", tracking=0):
    """Spec for any layout; symbol layouts get a rotating symbol/frame/style combination."""
    symbol, frame, style = SYMBOL_COMBOS[seed % len(SYMBOL_COMBOS)] if REGISTRY[layout].needs_symbol else ("", "", "line")
    return generator.LogoSpec(layout, font, 700, palette, bg, seed, case, tracking, symbol, frame, style)


class LayoutRenderTests(FixtureFonts, SimpleTestCase):
    """Brute-force matrix: layouts x texts x slogans x fonts x seeds."""

    def check_svg(self, svg, context):
        root = ET.fromstring(svg)  # must be well-formed XML
        self.assertTrue(root.tag.endswith("svg"), context)
        box = [float(v) for v in root.get("viewBox").split()]
        self.assertEqual(len(box), 4, context)
        self.assertTrue(all(abs(v) < 1e6 for v in box), context)
        self.assertNotRegex(svg.lower(), r"\bnan\b|\binf\b", context)
        self.assertNotIn("<text", svg, context)  # outlines only, never live text
        self.assertNotRegex(svg, r"<script|href=|onload|http://(?!www\.w3\.org)", context)
        self.assertGreater(svg.count("<path"), 0, context)
        ids = re.findall(r'\bid="([^"]+)"', svg)
        self.assertEqual(len(ids), len(set(ids)), context)

    def test_all_layouts_all_texts(self):
        count = 0
        for layout in REGISTRY:
            for label, name in SAMPLES.items():
                for slogan in ("", LATIN_SLOGAN if label in ("latin", "single", "digits", "long_word", "long_two_words") else FA_SLOGAN):
                    for font in FONTS:
                        for index, palette in enumerate(PALETTES):
                            spec = _spec(layout, font, palette, 100 + index, "gradient" if index % 2 else "solid")
                            svg = generator.render_svg(spec, name, slogan)
                            self.check_svg(svg, f"{layout}/{label}/{font}/{palette}")
                            count += 1
        self.assertGreater(count, 2000)

    def test_case_and_tracking_variants(self):
        for layout in REGISTRY:
            for case in ("upper", "lower", "as_is"):
                svg = generator.render_svg(_spec(layout, FONTS[0], PALETTES[0], 1, case=case, tracking=24), "Star Cafe", LATIN_SLOGAN)
                self.check_svg(svg, f"{layout}/{case}")

    def test_symbol_layouts_require_a_symbol(self):
        spec = generator.LogoSpec("symbol_left", FONTS[0], 700, PALETTES[0], "solid", 1)
        with self.assertRaises(generator.SpecError):
            generator.render_svg(spec, "Star", "")

    def test_layouts_are_deterministic(self):
        for layout in REGISTRY:
            spec = _spec(layout, FONTS[0], PALETTES[1], 7)
            self.assertEqual(generator.render_svg(spec, "Star Cafe", "x"), generator.render_svg(spec, "Star Cafe", "x"))

    def test_seed_changes_some_layouts(self):
        variants = {
            generator.render_svg(_spec("monogram_left", FONTS[0], PALETTES[0], seed), "Star Cafe", "") for seed in range(12)
        }
        self.assertGreater(len(variants), 1)

    def test_rtl_layouts_mirror(self):
        """The side bar sits before the text when reading starts left, after it when it starts right."""
        def bar_and_text_x(name):
            svg = generator.render_svg(_spec("split_bar", FONTS[0], PALETTES[0], 3), name, "")
            paths = ET.fromstring(svg).findall(".//{*}g/{*}path")
            bar_x = float(re.findall(r"-?\d+\.?\d*", paths[0].get("d"))[0])
            text_x = float(re.search(r"translate\((-?[\d.]+)", paths[1].get("transform")).group(1))
            return bar_x, text_x

        bar, text_x = bar_and_text_x("Star Cafe")
        self.assertLess(bar, text_x)
        bar, text_x = bar_and_text_x(FA)
        self.assertGreater(bar, text_x)

    def test_tight_canvas_and_no_background(self):
        spec = _spec("wordmark", FONTS[0], PALETTES[0], 1, bg="none")
        svg = generator.render_svg(spec, "Star", "", canvas="tight")
        self.check_svg(svg, "tight")
        self.assertNotIn("<rect", svg)
        self.assertNotIn("lm-bg", svg)
        solid = generator.render_svg(generator.with_background(spec, "solid"), "Star", "", canvas="tight")
        self.assertIn("<rect", solid)

    def test_gradient_background_defines_gradient(self):
        svg = generator.render_svg(_spec("wordmark", FONTS[0], PALETTES[0], 1, bg="gradient"), "Star", "")
        self.assertIn("linearGradient", svg)
        self.assertIn("url(#lm-bg)", svg)

    def test_markup_in_names_is_escaped(self):
        for evil in ('<script>alert(1)</script>', 'A "quote" & <b>', "x</title><svg onload=1>"):
            svg = generator.render_svg(_spec("wordmark", FONTS[0], PALETTES[0], 1), evil, "")
            ET.fromstring(svg)
            self.assertNotIn("<script", svg)
            self.assertNotIn("</title><svg", svg)
