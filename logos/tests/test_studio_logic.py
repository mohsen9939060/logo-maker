"""Tests for locks, similar logos, hybrids, favorites storage and the editor logic."""
from unittest import mock

from django.test import SimpleTestCase, TestCase
from django.http import QueryDict

from logos import editor, favorites, fonts as fontlib, generator, palettes, userfonts
from logos.layouts import REGISTRY
from logos.tests.helpers import CJK, FA, LATIN, FixtureFonts, font_bytes


class LockTests(FixtureFonts, SimpleTestCase):
    """generate(lock=...) keeps pinned attributes."""

    def test_layout_lock(self):
        specs = generator.generate(LATIN, "x", 0, lock={"layout": "frame"})
        self.assertTrue(specs and all(s.layout == "frame" for s in specs))
        self.assertGreaterEqual(len({s.palette for s in specs}), 5)

    def test_family_lock(self):
        specs = generator.generate(LATIN, "x", 0, lock={"family": "teststatic"})
        self.assertTrue(all(s.font.startswith("teststatic/") for s in specs))

    def test_palette_lock(self):
        specs = generator.generate(LATIN, "x", 0, lock={"palette": "zagros"})
        self.assertTrue(all(s.palette == "zagros" for s in specs))

    def test_symbol_lock_varies_the_rest(self):
        specs = generator.generate(LATIN, "x", 0, symbol_mode="only", lock={"symbol": "icon:rocket"})
        self.assertTrue(all(s.symbol == "icon:rocket" for s in specs))
        self.assertGreaterEqual(len({s.layout for s in specs}), 3)
        marks = generator.generate(LATIN, "x", 0, symbol_mode="only", lock={"symbol": "mark:petals"})
        self.assertTrue(all(s.symbol == "mark:petals" and s.frame == "" for s in marks))

    def test_unfitting_layout_lock_is_ignored(self):
        specs = generator.generate("Star", "", 0, lock={"layout": "two_line"})  # needs two words
        self.assertGreater(len({s.layout for s in specs}), 3)

    def test_lock_changes_the_batch(self):
        self.assertNotEqual(generator.generate(LATIN, "", 0), generator.generate(LATIN, "", 0, lock={"layout": "pill"}))

    def test_all_results_are_unique(self):
        specs = generator.generate(LATIN, "x", 0, lock={"layout": "frame", "palette": "zagros"})
        self.assertEqual(len(set(specs)), len(specs))


class SimilarTests(FixtureFonts, SimpleTestCase):
    """generator.similar()"""

    def setUp(self):
        super().setUp()
        self.base = next(s for s in generator.generate(LATIN, "x", 0, symbol_mode="only") if s.frame)

    def test_each_lock_keeps_its_attribute_and_excludes_the_base(self):
        checks = {
            "layout": lambda s: s.layout == self.base.layout,
            "palette": lambda s: s.palette == self.base.palette,
            "font": lambda s: s.font.split("/")[0] == self.base.font.split("/")[0],
            "symbol": lambda s: s.symbol == self.base.symbol,
        }
        for kind, check in checks.items():
            specs = generator.similar(LATIN, "x", self.base, kind)
            self.assertGreaterEqual(len(specs), 20, kind)
            self.assertTrue(all(check(s) for s in specs), kind)
            self.assertNotIn(self.base, specs)

    def test_symbol_lock_without_a_symbol_still_works(self):
        plain = next(s for s in generator.generate(LATIN, "", 0, symbol_mode="none"))
        self.assertTrue(generator.similar(LATIN, "", plain, "symbol"))

    def test_unknown_kind_and_paging(self):
        with self.assertRaises(generator.SpecError):
            generator.similar(LATIN, "", self.base, "bogus")
        self.assertNotEqual(generator.similar(LATIN, "", self.base, "layout", 0), generator.similar(LATIN, "", self.base, "layout", 1))

    def test_custom_palette_base_keeps_its_colors(self):
        custom = generator.spec_from_params({**self.base.to_params(), "palette": "custom", "colors": "f5f0e6-1a1a1a-b5451b-444444-2a9d8f"})
        specs = generator.similar(LATIN, "x", custom, "palette")
        self.assertTrue(specs and all(s.colors == custom.colors for s in specs))


class HybridTests(FixtureFonts, SimpleTestCase):
    """generator.hybrids()"""

    def parents(self):
        specs = generator.generate(LATIN, "x", 0, symbol_mode="only")
        a = specs[0]
        b = next(s for s in specs if s.layout != a.layout and s.palette != a.palette and s.font != a.font)
        return a, b

    def test_hybrids_mix_the_parents(self):
        a, b = self.parents()
        mixed = generator.hybrids(a, b, LATIN, "x")
        self.assertGreaterEqual(len(mixed), 12)
        self.assertLessEqual(len(mixed), 30)
        self.assertNotIn(a, [m.spec for m in mixed])
        self.assertNotIn(b, [m.spec for m in mixed])
        self.assertEqual(len({m.spec for m in mixed}), len(mixed))
        for item in mixed:
            layout_src, type_src, colors_src = (a if x == "A" else b for x in item.sources[:3])
            self.assertEqual((item.spec.layout, item.spec.seed), (layout_src.layout, layout_src.seed))
            self.assertEqual((item.spec.font, item.spec.weight), (type_src.font, type_src.weight))
            self.assertEqual((item.spec.palette, item.spec.bg), (colors_src.palette, colors_src.bg))
            generator.render_svg(item.spec, LATIN, "x")

    def test_text_only_parents_give_fewer_but_valid_hybrids(self):
        plain = generator.generate(LATIN, "", 0, symbol_mode="none")
        a = plain[0]
        b = next(s for s in plain if s.layout != a.layout and s.palette != a.palette)
        mixed = generator.hybrids(a, b, LATIN, "")
        self.assertTrue(0 < len(mixed) <= 8)
        self.assertTrue(all(not m.spec.symbol for m in mixed))

    def test_symbol_layout_borrows_a_symbol_from_the_other_parent(self):
        symbolic = next(s for s in generator.generate(LATIN, "", 0, symbol_mode="only"))
        plain = next(s for s in generator.generate(LATIN, "", 0, symbol_mode="none"))
        mixed = generator.hybrids(plain, symbolic, LATIN, "")
        with_symbol_layout = [m for m in mixed if REGISTRY[m.spec.layout].needs_symbol]
        self.assertTrue(with_symbol_layout)
        self.assertTrue(all(m.spec.symbol == symbolic.symbol for m in with_symbol_layout))

    def test_icon_only_layouts_never_get_marks_or_frames(self):
        a, b = self.parents()
        for item in generator.hybrids(a, b, LATIN, "x"):
            if item.spec.layout in generator.ICON_ONLY_LAYOUTS:
                self.assertTrue(item.spec.symbol.startswith("icon:"))
                self.assertEqual(item.spec.frame, "")

    def test_arabic_text_never_gets_case_or_tracking(self):
        specs = generator.generate(FA, "", 0, symbol_mode="only")
        for item in generator.hybrids(specs[0], specs[5], FA, ""):
            self.assertEqual((item.spec.case, item.spec.tracking), ("as_is", 0))

    def test_deterministic(self):
        a, b = self.parents()
        self.assertEqual(generator.hybrids(a, b, LATIN, "x"), generator.hybrids(a, b, LATIN, "x"))


class FavoritesServiceTests(FixtureFonts, TestCase):
    """logos.favorites"""

    def setUp(self):
        super().setUp()
        self.spec = generator.generate(LATIN, "", 0)[0]

    def test_toggle_on_off(self):
        self.assertEqual(favorites.toggle(LATIN, "", self.spec), (True, 1))
        self.assertEqual(favorites.toggle(LATIN, "", self.spec), (False, 0))

    def test_key_depends_on_text_and_spec(self):
        other = generator.replace_seed(self.spec, self.spec.seed + 1)
        keys = {favorites.spec_key(LATIN, "", self.spec), favorites.spec_key(LATIN, "x", self.spec),
                favorites.spec_key("Other", "", self.spec), favorites.spec_key(LATIN, "", other)}
        self.assertEqual(len(keys), 4)
        self.assertEqual(favorites.spec_key(LATIN, "", self.spec), favorites.spec_key(LATIN, "", self.spec))

    def test_starred_keys(self):
        favorites.toggle(LATIN, "", self.spec)
        key = favorites.spec_key(LATIN, "", self.spec)
        self.assertEqual(favorites.starred_keys([key, "nope"]), {key})

    def test_limit(self):
        with mock.patch.object(favorites, "MAX_FAVORITES", 1):
            favorites.toggle(LATIN, "", self.spec)
            with self.assertRaises(favorites.FavoriteLimitError):
                favorites.toggle(LATIN, "x", self.spec)

    def test_load_spec_round_trip_and_stale_rows(self):
        favorites.toggle(LATIN, "", self.spec)
        row = favorites.Favorite.objects.get()
        self.assertEqual(favorites.load_spec(row), self.spec)
        row.params = '{"layout": "gone"}'
        self.assertIsNone(favorites.load_spec(row))
        row.params = "not json"
        self.assertIsNone(favorites.load_spec(row))


class EditorLogicTests(FixtureFonts, SimpleTestCase):
    """logos.editor"""

    def setUp(self):
        super().setUp()
        self.spec = generator.generate(LATIN, "x", 0, symbol_mode="only")[0]
        self.base = {"name": LATIN, "slogan": "x", **self.spec.to_params()}

    def q(self, **changes):
        return QueryDict.fromkeys([], "") if False else _query({**self.base, **changes})

    def test_round_trip(self):
        state = editor.parse(self.q())
        self.assertEqual(state.spec, self.spec)

    def test_family_and_weight_map_to_a_font_file(self):
        state = editor.parse(self.q(family="teststatic", weight="700", font=""))
        self.assertEqual(state.spec.font, "teststatic/TestStatic-Bold.ttf")
        self.assertEqual(state.spec.weight, 700)
        state = editor.parse(self.q(family="testvazir", weight="300"))
        self.assertEqual((state.spec.font, state.spec.weight), ("testvazir/TestVazir[wght].ttf", 300))

    def test_unknown_family_is_an_error(self):
        with self.assertRaises(generator.SpecError):
            editor.parse(self.q(family="nope"))

    def test_changing_a_color_switches_to_custom(self):
        pal = palettes.BY_KEY[self.spec.palette]
        colors = {f"c_{r}": pal.hex(r) for r in palettes.COLOR_ROLES}
        same = editor.parse(self.q(**colors))
        self.assertEqual(same.spec.palette, self.spec.palette)  # unchanged colors keep the palette
        changed = editor.parse(self.q(**{**colors, "c_primary": "#123456"}))
        self.assertEqual(changed.spec.palette, "custom")
        self.assertIn("123456", changed.spec.colors)
        self.assertEqual(changed.palette.hex("primary"), "#123456")
        again = editor.parse(_query({**self.base, "palette": "custom", "colors": changed.spec.colors,
                                     **{f"c_{r}": changed.palette.hex(r) for r in palettes.COLOR_ROLES}}))
        self.assertEqual(again.spec.colors, changed.spec.colors)

    def test_invalid_color_is_an_error(self):
        pal = palettes.BY_KEY[self.spec.palette]
        colors = {f"c_{r}": pal.hex(r) for r in palettes.COLOR_ROLES}
        with self.assertRaises(generator.SpecError):
            editor.parse(self.q(**{**colors, "c_bg": "red"}))

    def test_name_required_and_text_cleaned(self):
        with self.assertRaises(generator.SpecError):
            editor.parse(self.q(name="   "))
        self.assertEqual(editor.parse(self.q(name="  Star   Cafe ")).name, "Star Cafe")

    def test_symbol_layout_without_symbol_gets_a_related_default(self):
        state = editor.parse(self.q(layout="symbol_left", symbol="", name="Star Cafe", slogan=""))
        self.assertEqual(state.spec.symbol, "icon:coffee")
        state = editor.parse(self.q(layout="symbol_left", symbol="", name="Zzz", slogan=""))
        self.assertEqual(state.spec.symbol, "mark:petals")

    def test_arabic_script_forces_plain_case(self):
        state = editor.parse(self.q(name=FA, family="testvazir", case="upper", tracking="24"))
        self.assertEqual((state.spec.case, state.spec.tracking), ("as_is", 0))

    def test_options(self):
        state = editor.parse(self.q())
        options = editor.build_options(state, fontlib.get_catalog())
        self.assertEqual(sum(o["selected"] for o in options["layouts"]), 1)
        self.assertEqual(len(options["layouts"]), len(REGISTRY))
        self.assertEqual(len(options["palettes"]), len(palettes.PALETTES) + 1)
        self.assertEqual(len(options["frames"]), 10)
        groups = options["symbol_groups"]
        self.assertEqual(len(groups), 2 + 14)
        self.assertEqual(sum(len(g["options"]) for g in groups[2:]), 244)
        self.assertEqual(sum(o["selected"] for g in groups for o in g["options"]), 1)
        self.assertEqual([c["role"] for c in options["colors"]], list(palettes.COLOR_ROLES))
        self.assertFalse(options["arabic"])
        self.assertEqual(options["warnings"], [])

    def test_unfitting_layouts_are_disabled_but_current_stays_enabled(self):
        state = editor.parse(self.q(name="Star", layout="wordmark", symbol=""))
        options = editor.build_options(state, fontlib.get_catalog())
        two_line = next(o for o in options["layouts"] if o["value"] == "two_line")
        self.assertTrue(two_line["disabled"])
        current = next(o for o in options["layouts"] if o["selected"])
        self.assertFalse(current["disabled"])

    def test_weights_variable_vs_static_and_warnings(self):
        variable = editor.build_options(editor.parse(self.q(family="testvazir")), fontlib.get_catalog())
        self.assertEqual([o["value"] for o in variable["weights"]], list(range(100, 901, 100)))
        static = editor.build_options(editor.parse(self.q(family="teststatic", weight="400")), fontlib.get_catalog())
        self.assertEqual([o["value"] for o in static["weights"]], [400, 700])
        weak = editor.parse(self.q(palette="custom", colors="ffffff-ffffff-eeeeee-dddddd-ffffff", bg="solid"))
        warnings = editor.build_options(weak, fontlib.get_catalog())["warnings"]
        self.assertEqual(warnings, ["edit.warn.ink", "edit.warn.secondary", "edit.warn.primary", "edit.warn.accent"])
        gradient = next(o for o in editor.build_options(weak, fontlib.get_catalog())["backgrounds"] if o["value"] == "gradient")
        self.assertTrue(gradient["disabled"])

    def test_disabled_current_family_is_still_listed(self):
        state = editor.parse(self.q(family="teststatic"))
        userfonts.set_enabled("teststatic", False)
        options = editor.build_options(state, fontlib.get_catalog())
        self.assertIn("teststatic", [o["value"] for o in options["families"]])

    def test_user_fonts_are_offered(self):
        userfonts.add_font("m.ttf", font_bytes("teststatic/TestStatic-Regular.ttf"), label="Mine")
        options = editor.build_options(editor.parse(self.q()), fontlib.get_catalog())
        self.assertTrue(any(o["user"] for o in options["families"]))


def _query(mapping):
    """A QueryDict from a plain dict (like a real GET request)."""
    query = QueryDict(mutable=True)
    for key, value in mapping.items():
        query[key] = value
    return query
