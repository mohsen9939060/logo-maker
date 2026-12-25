"""Tests for user-defined colors (palette helpers and their use in specs)."""
import random
import xml.etree.ElementTree as ET

from django.test import SimpleTestCase

from logos import generator, palettes
from logos.layouts import REGISTRY
from logos.tests.helpers import FA, LATIN, FixtureFonts

COLORS = "f5f0e6-1a1a1a-b5451b-444444-2a9d8f"


class PaletteHelperTests(SimpleTestCase):
    """Hex parsing and custom palette construction."""

    def test_hex_round_trip_is_exact(self):
        rng = random.Random(7)
        for _ in range(500):
            value = "%06x" % rng.randrange(1 << 24)
            self.assertEqual(palettes.to_hex(palettes.from_hex(value)), "#" + value)

    def test_from_hex_accepts_hash_and_case(self):
        self.assertEqual(palettes.from_hex("#FFFFFF"), palettes.from_hex("ffffff"))

    def test_invalid_hex_is_rejected(self):
        for bad in ("", "fff", "gggggg", "#12345", "1234567", None):
            with self.assertRaises(ValueError, msg=str(bad)):
                palettes.from_hex(bad)

    def test_parse_colors_needs_five_valid_parts(self):
        self.assertEqual(set(palettes.parse_colors(COLORS)), set(palettes.COLOR_ROLES))
        for bad in ("", "f5f0e6", COLORS + "-aaaaaa", "zzzzzz-" + COLORS[7:]):
            with self.assertRaises(ValueError, msg=bad):
                palettes.parse_colors(bad)

    def test_custom_palette_colors_and_readable_on_primary(self):
        pal = palettes.custom(COLORS)
        self.assertEqual((pal.hex("bg"), pal.hex("primary"), pal.hex("accent")), ("#f5f0e6", "#b5451b", "#2a9d8f"))
        self.assertGreaterEqual(palettes.contrast(pal.on_primary, pal.primary), 4.5)
        self.assertEqual(palettes.colors_string(pal), COLORS)
        light = palettes.custom("ffffff-000000-ffff00-111111-eeeeee")
        self.assertEqual(light.on_primary, (0, 0, 8))  # dark text on a bright primary

    def test_resolve(self):
        self.assertIs(palettes.resolve("zagros"), palettes.BY_KEY["zagros"])
        self.assertEqual(palettes.resolve("custom", COLORS).key, "custom")
        with self.assertRaises(KeyError):
            palettes.resolve("nope")

    def test_contrast_warnings(self):
        self.assertEqual(palettes.contrast_warnings(palettes.BY_KEY["zagros"]), [])
        self.assertEqual(
            palettes.contrast_warnings(palettes.custom("ffffff-ffffff-eeeeee-dddddd-ffffff")),
            ["ink", "secondary", "primary", "accent"],
        )


class CustomSpecTests(FixtureFonts, SimpleTestCase):
    """Custom colors inside LogoSpec."""

    BASE = {"layout": "wordmark", "font": "testvazir/TestVazir[wght].ttf", "weight": "700", "bg": "solid", "seed": "3"}

    def test_valid_and_invalid_custom_specs(self):
        spec = generator.spec_from_params({**self.BASE, "palette": "custom", "colors": COLORS})
        self.assertEqual(generator.spec_from_params(spec.to_params()), spec)
        for params in (
            {"palette": "custom"}, {"palette": "custom", "colors": "nope"},
            {"palette": "zagros", "colors": COLORS},  # colors only belong to the custom palette
            {"palette": "custom", "colors": "gggggg-1a1a1a-b5451b-444444-2a9d8f"},
        ):
            with self.assertRaises(generator.SpecError, msg=str(params)):
                generator.spec_from_params({**self.BASE, **params})

    def test_every_layout_renders_with_custom_colors(self):
        for layout, info in REGISTRY.items():
            extra = {"symbol": "icon:coffee", "frame": "hex", "sstyle": "solid"} if info.needs_symbol else {}
            for name in (LATIN, FA):
                spec = generator.spec_from_params({**self.BASE, "layout": layout, "palette": "custom", "colors": COLORS, **extra})
                svg = generator.render_svg(spec, name, "x")
                ET.fromstring(svg)
                self.assertIn("#f5f0e6", svg)  # the exact background color
                others = ("#1a1a1a", "#b5451b", "#444444", "#2a9d8f")
                self.assertTrue(any(color in svg for color in others), (layout, name))  # and the user's other colors

    def test_custom_colors_appear_exactly_in_the_svg(self):
        spec = generator.spec_from_params({**self.BASE, "palette": "custom", "colors": "102030-405060-708090-a0b0c0-d0e0f0"})
        svg = generator.render_svg(spec, LATIN, "")
        for color in ("#102030", "#405060"):
            self.assertIn(color, svg)

    def test_generate_with_locked_custom_palette(self):
        lock = {"palette": "custom", "colors": COLORS}
        specs = generator.generate(LATIN, "x", 0, lock=lock)
        self.assertTrue(specs)
        self.assertTrue(all((s.palette, s.colors) == ("custom", COLORS) for s in specs))
        self.assertTrue(all(s.bg == "solid" for s in specs))  # a custom palette has no gradient
