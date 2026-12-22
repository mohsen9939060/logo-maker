"""Tests for the generator page and the SVG endpoint."""
import re
import tempfile
import xml.etree.ElementTree as ET
from urllib.parse import parse_qs, urlparse

from django.test import Client, TestCase, override_settings

from core import i18n
from logos import fonts as fontlib, generator
from logos.tests.helpers import CJK, CKB, FA, LATIN, FixtureFonts


class IndexTests(FixtureFonts, TestCase):
    """GET /"""

    def get(self, **params):
        return self.client.get("/", params)

    def test_empty_state_without_name(self):
        html = self.get().content.decode()
        self.assertNotIn("<img", html)
        self.assertIn("data-loading", html)  # skeleton markup exists (hidden)

    def test_grid_with_name(self):
        response = self.get(name=LATIN, slogan="Fresh")
        html = response.content.decode()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(html.count('class="logo-tile"'), generator.BATCH_SIZE)
        self.assertEqual(html.count("<img"), generator.BATCH_SIZE)
        self.assertIn('value="Star Cafe"', html)

    def test_form_values_are_escaped(self):
        html = self.get(name='"><b>x</b>', slogan="<i>").content.decode()
        self.assertNotIn("<b>x</b>", html)
        self.assertNotIn('value=""><b>', html)

    def test_paging(self):
        first = self.get(name=LATIN).content.decode()
        self.assertIn("p=1", first)
        second = self.get(name=LATIN, p=1).content.decode()
        self.assertNotEqual(re.findall(r'src="([^"]+)"', first), re.findall(r'src="([^"]+)"', second))
        last = self.get(name=LATIN, p=999).content.decode()
        self.assertNotIn("p=21", last)
        self.assertNotIn('class="more"', last)

    def test_bad_page_value(self):
        self.assertEqual(self.get(name=LATIN, p="abc").status_code, 200)

    def test_each_language_has_no_raw_keys(self):
        for lang in i18n.LANGUAGES:
            client = Client()
            client.cookies[i18n.LANGUAGE_COOKIE] = lang
            html = client.get("/", {"name": LATIN}).content.decode()
            self.assertNotRegex(html, r"layout\.[a-z_]+|results\.\w+|error\.\w+\.\w+")

    def test_persian_and_sorani_names(self):
        for name in (FA, CKB):
            self.assertEqual(self.get(name=name).content.decode().count("<img"), generator.BATCH_SIZE)

    def test_no_coverage_alert(self):
        html = self.get(name=CJK).content.decode()
        self.assertIn('role="alert"', html)
        self.assertIn(CJK[0], html)
        self.assertNotIn("<img", html)

    def test_tile_url_works(self):
        src = re.search(r'<img src="([^"]+)"', self.get(name=FA, slogan="x").content.decode()).group(1)
        response = self.client.get(src.replace("&amp;", "&"))
        self.assertEqual(response.status_code, 200)
        ET.fromstring(response.content)

    def test_symbol_controls_render_and_keep_selection(self):
        html = self.get(name=LATIN, symbols="only", category="food").content.decode()
        self.assertRegex(html, r'<option value="only" selected>')
        self.assertRegex(html, r'<option value="food" selected>')
        self.assertEqual(html.count('<select class="input"'), 3)
        self.assertIn("symbols=only", html)  # carried into the "more" link
        self.assertIn("category=food", html)

    def test_text_only_mode_has_no_symbols_in_tiles(self):
        html = self.get(name=LATIN, symbols="none").content.decode()
        self.assertNotIn("icon%3A", html)
        self.assertNotIn("mark%3A", html)

    def test_symbol_only_mode_shows_symbol_names(self):
        html = self.get(name=LATIN, symbols="only", category="food").content.decode()
        self.assertIn("icon%3A", html)
        self.assertRegex(html, r"tile-meta[^<]*<span>[^<]*</span><span dir=\"ltr\">[^<]+ \u00b7 [a-z0-9-]+</span>")

    def test_invalid_symbol_options_are_ignored(self):
        html = self.get(name=LATIN, symbols="bogus", category="nope").content.decode()
        self.assertRegex(html, r'<option value="mix" selected>')
        self.assertRegex(html, r'<option value="" selected>')
        self.assertEqual(html.count('class="logo-tile"'), generator.BATCH_SIZE)

    def test_every_category_option_is_translated(self):
        for lang in i18n.LANGUAGES:
            client = Client()
            client.cookies[i18n.LANGUAGE_COOKIE] = lang
            html = client.get("/", {"name": LATIN}).content.decode()
            self.assertNotRegex(html, r"category\.[a-z]+|symbols\.[a-z]+")
            self.assertEqual(html.count("<option"), 3 + 16 + 2)

    def test_missing_fonts_alert(self):
        with tempfile.TemporaryDirectory() as empty, override_settings(LOGO_FONT_DIRS=[empty]):
            fontlib.clear_catalog_cache()
            html = self.get(name=LATIN).content.decode()
        self.assertIn('role="alert"', html)
        self.assertIn("fonts", html)


class LogoSvgTests(FixtureFonts, TestCase):
    """GET /logo.svg"""

    PARAMS = {"name": LATIN, "layout": "wordmark", "font": "testvazir/TestVazir[wght].ttf",
              "weight": "700", "palette": "zagros", "bg": "solid", "seed": "3"}

    def test_ok(self):
        response = self.client.get("/logo.svg", self.PARAMS)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response["Content-Type"].startswith("image/svg+xml"))
        self.assertIn("max-age", response["Cache-Control"])
        ET.fromstring(response.content)

    def test_rejects_invalid_requests(self):
        cases = [
            {"name": ""}, {"layout": "nope"}, {"font": "nope/x.ttf"}, {"font": "../../../etc/passwd"},
            {"weight": "x"}, {"palette": "nope"}, {"name": CJK},
        ]
        for change in cases:
            response = self.client.get("/logo.svg", {**self.PARAMS, **change})
            self.assertEqual(response.status_code, 400, str(change))
            self.assertTrue(response["Content-Type"].startswith("text/plain"))

    def test_only_get(self):
        self.assertEqual(self.client.post("/logo.svg", self.PARAMS).status_code, 405)

    def test_security_headers_present(self):
        response = self.client.get("/logo.svg", self.PARAMS)
        self.assertEqual(response["X-Content-Type-Options"], "nosniff")
        self.assertIn("default-src 'self'", response["Content-Security-Policy"])
