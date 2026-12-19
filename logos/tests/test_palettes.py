"""Tests for the logo palettes."""
import re

from django.test import SimpleTestCase

from logos.palettes import BY_KEY, PALETTES, contrast, to_hex


class PaletteTests(SimpleTestCase):
    """Every palette must be readable on its own background."""

    def test_enough_unique_palettes_with_light_and_dark(self):
        self.assertGreaterEqual(len(PALETTES), 24)
        self.assertEqual(len(BY_KEY), len(PALETTES))
        self.assertTrue(any(p.dark for p in PALETTES))
        self.assertTrue(any(not p.dark for p in PALETTES))

    def test_text_contrast(self):
        for p in PALETTES:
            for role in ("ink", "secondary"):
                for bg in (p.bg, p.bg2):
                    self.assertGreaterEqual(contrast(getattr(p, role), bg), 4.5, f"{p.key} {role}")

    def test_shape_contrast(self):
        for p in PALETTES:
            for role in ("primary", "accent"):
                for bg in (p.bg, p.bg2):
                    self.assertGreaterEqual(contrast(getattr(p, role), bg), 3.0, f"{p.key} {role}")
            self.assertGreaterEqual(contrast(p.on_primary, p.primary), 4.5, p.key)

    def test_hex_format(self):
        self.assertEqual(to_hex((0, 0, 100)), "#ffffff")
        self.assertEqual(to_hex((0, 0, 0)), "#000000")
        for p in PALETTES:
            for role in ("bg", "bg2", "ink", "primary", "secondary", "accent", "on_primary"):
                self.assertRegex(p.hex(role), r"^#[0-9a-f]{6}$")
