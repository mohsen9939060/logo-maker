"""Tests for the icon library and the keyword relevance matching."""
import json
import re

from django.test import SimpleTestCase

from logos import icons
from logos.tests.helpers import CKB, FA

NUMBER = re.compile(r"-?(?:\d+\.?\d*|\.\d+)")


class IconDataTests(SimpleTestCase):
    """The committed icon data must be complete and clean."""

    def test_size_and_categories(self):
        self.assertGreaterEqual(len(icons.all_icons()), 200)
        self.assertEqual(len(icons.categories()), 14)
        for category in icons.categories():
            self.assertGreaterEqual(len(icons.in_category(category)), 9, category)

    def test_names_unique_and_paths_valid(self):
        names = [i.name for i in icons.all_icons()]
        self.assertEqual(len(names), len(set(names)))
        for icon in icons.all_icons():
            self.assertTrue(icon.d[0] in "Mm", icon.name)  # a leading relative moveto is valid SVG
            values = [float(v) for v in NUMBER.findall(icon.d)]
            self.assertTrue(all(abs(v) < 200 for v in values), icon.name)  # coordinates and arc angles stay sane
            self.assertTrue(icon.fd == "" or icon.fd[0] in "Mm", icon.name)

    def test_license_file_is_shipped(self):
        license_file = icons.DATA_FILE.with_name("LICENSE-lucide.txt")
        self.assertIn("ISC License", license_file.read_text(encoding="utf-8"))
        raw = json.loads(icons.DATA_FILE.read_text(encoding="utf-8"))
        self.assertEqual(raw["license"], "ISC")

    def test_get(self):
        self.assertEqual(icons.get("coffee").category, "food")
        self.assertIsNone(icons.get("no-such-icon"))

    def test_concepts_only_reference_existing_icons(self):
        concepts = json.loads(icons.DATA_FILE.with_name("concepts.json").read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(concepts), 40)
        known = {i.name for i in icons.all_icons()}
        for concept in concepts:
            self.assertTrue(set(concept["icons"]) <= known, concept["icons"])
            for lang in ("en", "fa", "ckb"):
                self.assertTrue(concept.get(lang), f"{concept['icons'][0]} lacks {lang}")


class RelevanceTests(SimpleTestCase):
    """Brand words in three languages find fitting icons."""

    def test_english(self):
        self.assertEqual(icons.relevant("Star Cafe")[:2], ["coffee", "star"])
        self.assertIn("croissant", icons.relevant("Golden Bakery"))
        self.assertIn("mountain", icons.relevant("Zagros Travel"))

    def test_persian_and_sorani(self):
        self.assertEqual(icons.relevant(FA)[:2], ["coffee", "star"])
        self.assertEqual(icons.relevant(CKB)[:2], ["coffee", "star"])

    def test_zwnj_and_spacing_variants_match(self):
        self.assertIn("coffee", icons.relevant("\u06a9\u0627\u0641\u06cc\u200c\u0634\u0627\u067e"))
        self.assertIn("coffee", icons.relevant("\u06a9\u0627\u0641\u06cc \u0634\u0627\u067e"))

    def test_plural_and_compound_forms(self):
        self.assertIn("flower", icons.relevant("flowers"))
        self.assertIn("book-open", icons.relevant("\u06a9\u062a\u0627\u0628\u0647\u0627"))
        self.assertIn("stethoscope", icons.relevant("\u062f\u0646\u062f\u0627\u0646\u067e\u0632\u0634\u06a9\u06cc"))

    def test_allowed_filter_and_empty_input(self):
        self.assertEqual(icons.relevant("coffee", {"star"}), [])
        self.assertEqual(icons.relevant("", None), [])
        self.assertEqual(icons.relevant("zzzzqx"), [])

    def test_generic_words_do_not_pollute(self):
        self.assertNotIn("apple", icons.relevant("fresh coffee daily"))
