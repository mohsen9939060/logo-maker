"""Tests for text cleaning and script analysis."""
from django.test import SimpleTestCase

from logos import text
from logos.tests.helpers import CKB, FA, LATIN, MIXED


class CleanTests(SimpleTestCase):
    """clean() must make untrusted input safe and tidy."""

    def test_collapses_spaces_and_strips(self):
        self.assertEqual(text.clean("  Star \t  Cafe \n", 40), "Star Cafe")

    def test_removes_control_characters(self):
        self.assertEqual(text.clean("Sta\x00r\x07", 40), "Star")

    def test_keeps_zero_width_non_joiner(self):
        value = "\u0645\u06cc\u200c\u062e\u0648\u0627\u0647\u0645"
        self.assertIn("\u200c", text.clean(value, 40))

    def test_arabic_variants_become_persian(self):
        self.assertEqual(text.clean("\u064a\u0643", 10), "\u06cc\u06a9")

    def test_length_limit_and_none(self):
        self.assertEqual(len(text.clean("x" * 100, 40)), 40)
        self.assertEqual(text.clean(None, 40), "")


class DirectionTests(SimpleTestCase):
    """Direction and run splitting."""

    def test_is_rtl(self):
        self.assertFalse(text.is_rtl(LATIN))
        self.assertTrue(text.is_rtl(FA))
        self.assertTrue(text.is_rtl(CKB))
        self.assertTrue(text.is_rtl(MIXED))
        self.assertFalse(text.is_rtl("2026"))

    def test_split_runs_mixed(self):
        runs = text.split_runs(MIXED)
        self.assertEqual([r.rtl for r in runs], [True, False])
        self.assertEqual("".join(r.text for r in runs), MIXED)

    def test_digits_are_their_own_left_to_right_run(self):
        persian_digits = "\u06f1\u06f2\u06f3"
        runs = text.split_runs(FA + " " + persian_digits)
        self.assertEqual([(r.text, r.rtl) for r in runs], [(FA + " ", True), (persian_digits, False)])
        visual = text.visual_runs(FA + " " + persian_digits)
        self.assertEqual(visual[0].text, persian_digits)  # the number sits at the end of reading: leftmost
        number_first = text.visual_runs("24 " + FA)
        self.assertEqual([r.rtl for r in number_first], [True, False])  # Persian left, number right

    def test_space_between_a_number_and_persian_text_goes_to_the_paragraph_direction(self):
        digits = "\u06f1\u06f2"
        runs = text.split_runs(digits + " " + FA)
        self.assertEqual([(r.text, r.rtl) for r in runs], [(digits, False), (" " + FA, True)])
        # in a left-to-right paragraph the space stays with the left-to-right text
        latin = text.split_runs("Star " + FA)
        self.assertEqual([(r.text, r.rtl) for r in latin], [("Star ", False), (FA, True)])

    def test_digits_do_not_change_paragraph_direction(self):
        self.assertTrue(text.is_rtl("24 " + FA))
        self.assertFalse(text.is_rtl("24"))

    def test_visual_order_reversed_for_rtl_paragraph(self):
        visual = text.visual_runs(MIXED)
        self.assertEqual([r.rtl for r in visual], [False, True])
        self.assertEqual(text.visual_runs(LATIN)[0].text, LATIN)


class HelpersTests(SimpleTestCase):
    """Small helpers."""

    def test_required_codepoints_ignore_space_and_joiners(self):
        self.assertEqual(text.required_codepoints("a \u200cb"), {ord("a"), ord("b")})

    def test_shaping_language(self):
        self.assertEqual(text.shaping_language(CKB), "ckb")
        self.assertEqual(text.shaping_language(FA), "fa")

    def test_initial(self):
        self.assertEqual(text.initial("star"), "S")
        self.assertEqual(text.initial("  -7up"), "7")
        self.assertEqual(text.initial(FA), FA[0])

    def test_words(self):
        self.assertEqual(text.words("a b"), ["a", "b"])
        self.assertEqual(text.words(""), [])


class WrapTests(SimpleTestCase):
    """Long names are split into two balanced lines."""

    def test_short_or_single_word_names_are_not_wrapped(self):
        self.assertEqual(text.wrap_name("Star Cafe"), "Star Cafe")
        self.assertEqual(text.wrap_name("W" * 38), "W" * 38)

    def test_long_names_are_balanced(self):
        wrapped = text.wrap_name("International Coffee Roasters Co")
        self.assertEqual(wrapped, "International\nCoffee Roasters Co")
        first, second = wrapped.split("\n")
        self.assertLess(abs(len(first) - len(second)), 10)

    def test_longest_line(self):
        self.assertEqual(text.longest_line("Star Cafe"), 9)
        self.assertLess(text.longest_line("International Coffee Roasters Co"), 32)
