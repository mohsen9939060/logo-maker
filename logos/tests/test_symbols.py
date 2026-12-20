"""Tests for frames, abstract marks and symbol drawing."""
import math
import random
import re

from django.test import SimpleTestCase

from logos import frames, icons, marks, palettes
from logos.svg import Scene, compose
from logos.symbols import STYLES, SymbolError, SymbolPlan, SymbolRef, parse_ref, stroke_units, validate_frame_style

PAL = palettes.BY_KEY["zagros"]


def _check(test, scene):
    test.assertIsNotNone(scene.bbox)
    test.assertTrue(all(math.isfinite(v) for v in scene.bbox))
    svg = compose(scene, PAL, "solid", "x")
    test.assertNotRegex(svg.lower(), r"\bnan\b|\binf\b")


class FrameTests(SimpleTestCase):
    """Every frame draws a finite shape of about the requested size."""

    def test_all_frames(self):
        self.assertEqual(len(frames.FRAMES), 9)
        for kind in frames.FRAMES:
            scene = Scene()
            frames.draw_frame(scene, kind, 10, 20, 100, fill="#000000")
            _check(self, scene)
            self.assertGreater(scene.height, 80, kind)
            self.assertLess(scene.width, 130, kind)
            gx, gy, gs = frames.glyph_box(kind, 10, 20, 100)
            self.assertTrue(0.3 < gs / 100 < 0.7, kind)

    def test_unknown_kind_falls_back(self):
        scene = Scene()
        frames.draw_frame(scene, "unknown", 0, 0, 50, fill="#000000")
        _check(self, scene)


class MarkTests(SimpleTestCase):
    """Abstract marks."""

    def test_all_marks_draw(self):
        self.assertGreaterEqual(len(marks.MARKS), 14)
        for key, func in marks.MARKS.items():
            for mono in (False, True):
                for seed in range(4):
                    scene = Scene()
                    func(scene, 0, 0, 100, PAL, random.Random(seed), mono)
                    _check(self, scene)
                    self.assertTrue(40 < scene.width < 130 and 40 < scene.height < 130, f"{key} {scene.width}")

    def test_mono_uses_only_primary(self):
        for key, func in marks.MARKS.items():
            scene = Scene()
            func(scene, 0, 0, 100, PAL, random.Random(1), True)
            used = set(re.findall(r'(?:fill|stroke)="(#[0-9a-f]{6})"', "".join(scene.items)))
            self.assertEqual(used, {PAL.hex("primary")}, key)

    def test_seed_changes_some_marks(self):
        outputs = set()
        for seed in range(8):
            scene = Scene()
            marks.petals(scene, 0, 0, 100, PAL, random.Random(seed), False)
            outputs.add("".join(scene.items))
        self.assertGreater(len(outputs), 1)


class SymbolTests(SimpleTestCase):
    """SymbolPlan across all icons, styles and frames."""

    def plan(self, ref, frame="", style="line", weight=700, seed=1):
        return SymbolPlan(parse_ref(ref), frame, style, PAL, weight, seed)

    def test_parse_ref(self):
        self.assertEqual(str(parse_ref("icon:coffee")), "icon:coffee")
        self.assertEqual(parse_ref("mark:petals"), SymbolRef("mark", "petals"))
        for bad in ("", "icon:", "icon:nope", "mark:nope", "emoji:x", "coffee", "icon:../x"):
            with self.assertRaises(SymbolError, msg=bad):
                parse_ref(bad)

    def test_validate_frame_style(self):
        validate_frame_style("", "line")
        validate_frame_style("hex", "solid")
        for frame, style in (("blob", "line"), ("", "fancy")):
            with self.assertRaises(SymbolError):
                validate_frame_style(frame, style)

    def test_every_icon_draws_in_every_style(self):
        for icon in icons.all_icons():
            for style in STYLES:
                for frame in ("", "circle", "shield"):
                    scene = Scene()
                    self.plan(f"icon:{icon.name}", frame, style).draw(scene, 0, 0, 100)
                    _check(self, scene)

    def test_bare_ignores_frame_and_uses_ink(self):
        scene = Scene()
        self.plan("icon:coffee", "hex", "solid").draw(scene, 0, 0, 100, ink="#123456", bare=True)
        svg = "".join(scene.items)
        self.assertIn("#123456", svg)
        self.assertNotIn(PAL.hex("primary"), svg)
        self.assertEqual(len(scene.items), 1)  # icon only, no frame

    def test_opacity_wraps_in_group(self):
        scene = Scene()
        self.plan("mark:orbit").draw(scene, 0, 0, 100, opacity=0.2)
        self.assertEqual(len(scene.items), 1)
        self.assertTrue(scene.items[0].startswith('<g opacity="0.2">'))

    def test_framed_solid_uses_light_glyph(self):
        scene = Scene()
        self.plan("icon:coffee", "circle", "solid").draw(scene, 0, 0, 100)
        self.assertIn(PAL.hex("on_primary"), "".join(scene.items))

    def test_duotone_adds_soft_fill_only_when_closed_shapes_exist(self):
        with_shapes = next(i for i in icons.all_icons() if i.fd)
        without = next(i for i in icons.all_icons() if not i.fd)
        scene = Scene()
        self.plan(f"icon:{with_shapes.name}", "", "duotone").draw(scene, 0, 0, 100)
        self.assertIn("fill-opacity", "".join(scene.items))
        scene = Scene()
        self.plan(f"icon:{without.name}", "", "duotone").draw(scene, 0, 0, 100)
        self.assertNotIn("fill-opacity", "".join(scene.items))

    def test_stroke_units_grow_with_weight(self):
        self.assertLess(stroke_units(400), stroke_units(700))
        self.assertLess(stroke_units(700), stroke_units(900))
