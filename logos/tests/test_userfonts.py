"""Tests for storing, validating, deleting and switching the user's own fonts."""
import json
from unittest import mock

from django.test import SimpleTestCase

from logos import fonts as fontlib, text, userfonts
from logos.tests.helpers import (
    FA, LATIN, FixtureFonts, converted, digits_only_font, font_bytes, modified_font,
)


def reject(test, name, data, code):
    with test.assertRaises(userfonts.FontUploadError, msg=f"{name} {code}") as ctx:
        userfonts.add_font(name, data)
    test.assertEqual(ctx.exception.code, code, name)


class AddFontTests(FixtureFonts, SimpleTestCase):
    """Valid uploads and what ends up on disk."""

    def test_add_and_catalog_visibility(self):
        slug = userfonts.add_font("My Font.ttf", font_bytes("teststatic/TestStatic-Regular.ttf"), allow_slogan=True, label="My Font")
        self.assertEqual(slug, "my-font")
        catalog = fontlib.get_catalog()
        item = next(f for f in catalog.files.values() if f.is_user)
        self.assertTrue(item.key.startswith("user/my-font/my-font-"))
        self.assertEqual((item.family, item.name, item.origin, item.allow_slogan), ("user-my-font", "My Font", "user", True))
        self.assertTrue(item.supports(text.required_codepoints(LATIN)))
        self.assertTrue(item.supports(text.required_codepoints(FA)))
        self.assertEqual(item.scripts(), (True, True, True))

    def test_original_file_name_never_reaches_the_file_system(self):
        userfonts.add_font("../../../evil/..\\name.ttf", font_bytes(), label="Safe")
        found = sorted(p.relative_to(self.user_dir).as_posix() for p in self.user_dir.rglob("*") if p.is_file())
        self.assertEqual(len(found), 2)
        self.assertTrue(all(p.startswith("safe/") for p in found), found)
        self.assertEqual({p.name for p in self.user_dir.parent.iterdir()}, {"user_fonts"})  # nothing escaped
        meta = json.loads((self.user_dir / "safe" / "meta.json").read_text(encoding="utf-8"))
        original = next(iter(meta["files"].values()))["original_name"]
        self.assertNotIn("/", original)
        self.assertNotIn("\\", original)

    def test_family_label_comes_from_the_font_when_not_given(self):
        self.assertEqual(userfonts.add_font("x.ttf", font_bytes("teststatic/TestStatic-Bold.ttf")), "test-static")

    def test_non_ascii_label_gets_hashed_slug(self):
        slug = userfonts.add_font("x.ttf", font_bytes(), label=FA)
        self.assertRegex(slug, r"^font-[0-9a-f]{6}$")
        self.assertEqual(userfonts.slugify(FA), slug)

    def test_second_file_joins_the_same_family(self):
        userfonts.add_font("a.ttf", font_bytes("teststatic/TestStatic-Regular.ttf"), label="Pair")
        userfonts.add_font("b.ttf", font_bytes("teststatic/TestStatic-Bold.ttf"), label="Pair")
        files = [f for f in fontlib.get_catalog().files.values() if f.family == "user-pair"]
        self.assertEqual(sorted(f.weight for f in files), [400, 700])

    def test_woff_and_woff2_are_converted_to_plain_fonts(self):
        for flavor in ("woff", "woff2"):
            with self.subTest(flavor=flavor):
                slug = userfonts.add_font(f"x.{flavor}", converted(flavor, "teststatic/TestStatic-Regular.ttf"), label=f"From {flavor}")
                stored = next((self.user_dir / slug).glob("*.ttf"))
                self.assertEqual(stored.read_bytes()[:4], b"\x00\x01\x00\x00")
                self.assertTrue(any(f.family == f"user-{slug}" for f in fontlib.get_catalog().files.values()))

    def test_restricted_embedding_flag_is_recorded(self):
        def restrict(font):
            font["OS/2"].fsType = 2

        userfonts.add_font("r.ttf", modified_font(restrict), label="Restricted")
        item = next(f for f in fontlib.get_catalog().files.values() if f.family == "user-restricted")
        self.assertTrue(item.warning)

    def test_no_temp_files_are_left_behind(self):
        userfonts.add_font("a.ttf", font_bytes(), label="Clean")
        self.assertEqual([p for p in self.user_dir.rglob("*") if p.name.endswith(".tmp")], [])


class RejectionTests(FixtureFonts, SimpleTestCase):
    """Everything that must be refused, with the right reason."""

    def test_basic_rejections(self):
        good = font_bytes()
        reject(self, "a.ttf", b"", "empty")
        reject(self, "a.txt", good, "bad_format")
        reject(self, "a", good, "bad_format")
        reject(self, "a.ttf", b"<html>" + b"x" * 100, "bad_format")
        reject(self, "a.ttf", b"ttcf" + b"\x00" * 100, "bad_format")  # collections are not supported
        reject(self, "a.ttf", good[:300], "invalid_font")  # right magic, truncated
        reject(self, "a.ttf", b"\x00\x01\x00\x00" + b"\xff" * 200, "invalid_font")
        reject(self, "a.woff2", b"wOF2" + b"\x00" * 100, "invalid_font")

    def test_italic_and_letterless_fonts(self):
        def make_italic(font):
            font["OS/2"].fsSelection |= 1

        reject(self, "i.ttf", modified_font(make_italic), "italic")
        reject(self, "d.ttf", digits_only_font(), "no_letters")

    def test_size_limits(self):
        with mock.patch.object(userfonts, "MAX_FILE_BYTES", 1000):
            reject(self, "big.ttf", font_bytes(), "too_large")
        with mock.patch.object(userfonts, "MAX_UNPACKED_BYTES", 100):
            reject(self, "bomb.woff2", converted("woff2"), "too_large")

    def test_duplicate_detection(self):
        userfonts.add_font("a.ttf", font_bytes(), label="One")
        reject(self, "copy.ttf", font_bytes(), "duplicate")

    def test_count_and_total_limits(self):
        userfonts.add_font("a.ttf", font_bytes("teststatic/TestStatic-Regular.ttf"), label="A")
        with mock.patch.object(userfonts, "MAX_FILES", 1):
            reject(self, "b.ttf", font_bytes("teststatic/TestStatic-Bold.ttf"), "limit")
        with mock.patch.object(userfonts, "MAX_TOTAL_BYTES", 10):
            reject(self, "c.ttf", font_bytes(), "limit")

    def test_rejected_uploads_leave_nothing_behind(self):
        for name, data in (("a.ttf", b"junk"), ("b.ttf", digits_only_font())):
            with self.assertRaises(userfonts.FontUploadError):
                userfonts.add_font(name, data)
        self.assertEqual(list(self.user_dir.iterdir()) if self.user_dir.exists() else [], [])


class DeleteAndToggleTests(FixtureFonts, SimpleTestCase):
    """Deleting families and switching fonts off."""

    def setUp(self):
        super().setUp()
        self.slug = userfonts.add_font("a.ttf", font_bytes("teststatic/TestStatic-Regular.ttf"), label="Mine")

    def test_delete_removes_files_and_catalog_entry(self):
        self.assertTrue(userfonts.delete_family(self.slug))
        self.assertFalse((self.user_dir / self.slug).exists())
        self.assertFalse(any(f.is_user for f in fontlib.get_catalog().files.values()))

    def test_delete_rejects_unsafe_or_unknown_names(self):
        keep = self.user_dir / self.slug
        for bad in ("", "..", "../x", "a/b", "UPPER", "mine/../mine", ".", "x" * 100, "nope"):
            self.assertFalse(userfonts.delete_family(bad), bad)
        self.assertTrue(keep.is_dir())
        self.assertTrue(self.user_dir.is_dir())

    def test_toggle_hides_family_from_generation_but_not_from_lookup(self):
        catalog = fontlib.get_catalog()
        cp = text.required_codepoints(LATIN)
        self.assertIn("testvazir", catalog.usable_families(cp))
        self.assertTrue(userfonts.set_enabled("testvazir", False))
        catalog = fontlib.get_catalog()
        self.assertNotIn("testvazir", catalog.usable_families(cp))
        self.assertIsNotNone(catalog.get("testvazir/TestVazir[wght].ttf"))  # old logo URLs still render
        self.assertEqual(json.loads(self.state_file.read_text())["disabled"], ["testvazir"])
        self.assertTrue(userfonts.set_enabled("testvazir", True))
        self.assertIn("testvazir", fontlib.get_catalog().usable_families(cp))

    def test_toggle_unknown_family(self):
        self.assertFalse(userfonts.set_enabled("no-such-family", False))
        self.assertFalse(self.state_file.exists())

    def test_delete_forgets_disabled_state(self):
        userfonts.set_enabled(f"user-{self.slug}", False)
        userfonts.delete_family(self.slug)
        self.assertEqual(json.loads(self.state_file.read_text())["disabled"], [])

    def test_enabled_count_and_user_font_helpers(self):
        catalog = fontlib.get_catalog()
        self.assertEqual(catalog.enabled_count(), 4)
        self.assertTrue(catalog.has_user_fonts())
        userfonts.set_enabled(f"user-{self.slug}", False)
        self.assertFalse(fontlib.get_catalog().has_user_fonts())

    def test_corrupt_state_file_means_nothing_disabled(self):
        self.state_file.write_text("{not json", encoding="utf-8")
        self.assertEqual(fontlib.load_disabled(), frozenset())
        self.assertGreater(fontlib.get_catalog().enabled_count(), 0)


class SloganRulesTests(FixtureFonts, SimpleTestCase):
    """User fonts are display-only for slogans unless allowed; there is always a last resort."""

    def test_user_font_is_display_only_by_default(self):
        userfonts.add_font("a.ttf", font_bytes("teststatic/TestStatic-Regular.ttf"), label="Fancy")
        item = next(f for f in fontlib.get_catalog().files.values() if f.is_user)
        self.assertTrue(item.display_only)

    def test_allowed_user_font_may_carry_the_slogan(self):
        userfonts.add_font("a.ttf", font_bytes("teststatic/TestStatic-Regular.ttf"), allow_slogan=True, label="Plain")
        catalog = fontlib.get_catalog()
        chosen = catalog.slogan_font("user-plain", text.required_codepoints(LATIN))
        self.assertEqual(chosen.family, "user-plain")

    def test_last_resort_keeps_the_slogan(self):
        userfonts.add_font("a.ttf", font_bytes("teststatic/TestStatic-Regular.ttf"), label="Fancy")
        catalog = fontlib.get_catalog()  # no SLOGAN_SAFE family exists in the fixtures
        chosen = catalog.slogan_font("user-fancy", text.required_codepoints(LATIN))
        self.assertEqual(chosen.family, "user-fancy")
