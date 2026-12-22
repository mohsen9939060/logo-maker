"""Tests for the Fonts page: listing, upload, delete, on/off switch and previews."""
import re
import xml.etree.ElementTree as ET

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase

from core import i18n
from logos import fonts as fontlib, generator, userfonts
from logos.tests.helpers import CJK, FA, LATIN, FixtureFonts, digits_only_font, font_bytes


def upload(name="x.ttf", data=None):
    return SimpleUploadedFile(name, data if data is not None else font_bytes("teststatic/TestStatic-Regular.ttf"))


class FontsPageTests(FixtureFonts, TestCase):
    """GET /fonts/"""

    def test_lists_families_with_previews_and_controls(self):
        response = self.client.get("/fonts/")
        html = response.content.decode()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(html.count('class="font-card'), 2)
        self.assertIn('enctype="multipart/form-data"', html)
        self.assertIn('accept=".ttf,.otf,.woff,.woff2"', html)
        self.assertIn("csrfmiddlewaretoken", html)
        self.assertEqual(html.count("/fonts/preview.svg?"), 2)
        self.assertNotIn(">Delete<", html)  # bundled fonts cannot be deleted
        self.assertIn("chip-on", html)

    def test_nav_link_is_on_every_page(self):
        for path in ("/", "/fonts/", "/no-such-page/"):
            self.assertIn('href="/fonts/"', self.client.get(path).content.decode(), path)

    def test_no_raw_keys_in_any_language(self):
        for lang in i18n.LANGUAGES:
            client = Client()
            client.cookies[i18n.LANGUAGE_COOKIE] = lang
            html = client.get("/fonts/?ok=2&err=duplicate:1,invalid_font:1").content.decode()
            self.assertNotRegex(html, r"fonts\.[a-z_.]+|nav\.[a-z]+")

    def test_status_query_is_validated(self):
        html = self.client.get('/fonts/?ok=abc&err=evil:1,too_large:x,bad_format:2,<script>:3').content.decode()
        errors = re.search(r'<ul class="plain">(.*?)</ul>', html, re.S).group(1)
        self.assertEqual(errors.count("<li>"), 1)  # only the valid bad_format:2 entry
        self.assertIn("(2)", errors)
        self.assertNotIn("<script>", html)
        self.assertNotIn("alert-ok", html)  # ok=abc is treated as 0
        self.assertEqual(self.client.get("/fonts/?ok=99999999999").status_code, 200)

    def test_post_not_allowed(self):
        self.assertEqual(self.client.post("/fonts/").status_code, 405)


class PreviewTests(FixtureFonts, TestCase):
    """GET /fonts/preview.svg"""

    KEY = "testvazir/TestVazir[wght].ttf"

    def test_preview_is_valid_svg(self):
        response = self.client.get("/fonts/preview.svg", {"key": self.KEY})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response["Content-Type"].startswith("image/svg+xml"))
        root = ET.fromstring(response.content)
        self.assertIn("0 0 800 140", root.get("viewBox"))
        self.assertNotIn(b"<text", response.content)

    def test_text_that_the_font_cannot_draw_falls_back_to_a_sample(self):
        self.assertEqual(self.client.get("/fonts/preview.svg", {"key": self.KEY, "text": CJK}).status_code, 200)

    def test_custom_text_is_used(self):
        a = self.client.get("/fonts/preview.svg", {"key": self.KEY, "text": "Hello"}).content
        b = self.client.get("/fonts/preview.svg", {"key": self.KEY, "text": "World"}).content
        self.assertNotEqual(a, b)

    def test_unknown_and_unsafe_keys(self):
        for key in ("", "nope/x.ttf", "../../etc/passwd", "/etc/passwd", "user/../../x.ttf"):
            self.assertEqual(self.client.get("/fonts/preview.svg", {"key": key}).status_code, 400, key)


class UploadTests(FixtureFonts, TestCase):
    """POST /fonts/upload/"""

    def test_upload_adds_a_font_and_shows_it_under_my_fonts(self):
        response = self.client.post("/fonts/upload/", {"font": upload(), "allow_slogan": "1"})
        self.assertEqual(response.status_code, 303)
        self.assertEqual(response["Location"], "/fonts/?ok=1")
        html = self.client.get(response["Location"]).content.decode()
        self.assertIn("alert-ok", html)
        self.assertEqual(html.count('class="font-card'), 3)
        self.assertEqual(html.count('action="/fonts/delete/"'), 1)
        self.assertIn('data-confirm="', html)
        item = next(f for f in fontlib.get_catalog().files.values() if f.is_user)
        self.assertTrue(item.allow_slogan)

    def test_mixed_batch_reports_good_and_bad_files(self):
        files = [upload("a.ttf"), upload("b.ttf", b"junk"), upload("c.ttf", digits_only_font()), upload("d.ttf")]
        response = self.client.post("/fonts/upload/", {"font": files})
        self.assertEqual(response["Location"], "/fonts/?ok=1&err=bad_format%3A1%2Cduplicate%3A1%2Cno_letters%3A1")

    def test_no_file_and_too_many_files(self):
        self.assertIn("err=empty%3A1", self.client.post("/fonts/upload/", {})["Location"])
        many = [upload(f"{i}.ttf", b"junk") for i in range(userfonts.MAX_UPLOADS_PER_REQUEST + 3)]
        location = self.client.post("/fonts/upload/", {"font": many})["Location"]
        self.assertIn("too_many%3A1", location)

    def test_oversized_upload_is_rejected(self):
        from unittest import mock

        with mock.patch.object(userfonts, "MAX_FILE_BYTES", 100):
            location = self.client.post("/fonts/upload/", {"font": upload()})["Location"]
        self.assertIn("too_large%3A1", location)

    def test_get_is_not_allowed_and_csrf_is_enforced(self):
        self.assertEqual(self.client.get("/fonts/upload/").status_code, 405)
        strict = Client(enforce_csrf_checks=True)
        self.assertEqual(strict.post("/fonts/upload/", {"font": upload()}).status_code, 403)
        self.assertFalse(any(f.is_user for f in fontlib.get_catalog().files.values()))


class DeleteToggleTests(FixtureFonts, TestCase):
    """POST /fonts/delete/ and /fonts/toggle/"""

    def setUp(self):
        super().setUp()
        self.client.post("/fonts/upload/", {"font": upload()})
        self.family = next(f.family for f in fontlib.get_catalog().files.values() if f.is_user)

    def test_delete_own_font(self):
        response = self.client.post("/fonts/delete/", {"family": self.family})
        self.assertEqual(response.status_code, 303)
        self.assertFalse(any(f.is_user for f in fontlib.get_catalog().files.values()))

    def test_delete_refuses_bundled_and_unknown_fonts(self):
        for family in ("testvazir", "teststatic", "", "user-", "user-..", "user-nope", "../x"):
            self.assertEqual(self.client.post("/fonts/delete/", {"family": family}).status_code, 400, family)
        self.assertEqual(len(fontlib.get_catalog()), 4)

    def test_delete_and_toggle_need_post_and_csrf(self):
        self.assertEqual(self.client.get("/fonts/delete/").status_code, 405)
        self.assertEqual(self.client.get("/fonts/toggle/").status_code, 405)
        strict = Client(enforce_csrf_checks=True)
        self.assertEqual(strict.post("/fonts/delete/", {"family": self.family}).status_code, 403)
        self.assertEqual(strict.post("/fonts/toggle/", {"family": "testvazir", "enabled": "0"}).status_code, 403)

    def test_toggle_off_and_on(self):
        self.assertEqual(self.client.post("/fonts/toggle/", {"family": "testvazir", "enabled": "0"}).status_code, 303)
        html = self.client.get("/fonts/").content.decode()
        self.assertIn("is-off", html)
        self.assertEqual(html.count('name="enabled" value="1"'), 1)
        self.client.post("/fonts/toggle/", {"family": "testvazir", "enabled": "1"})
        self.assertNotIn("is-off", self.client.get("/fonts/").content.decode())

    def test_toggle_unknown_family(self):
        self.assertEqual(self.client.post("/fonts/toggle/", {"family": "nope", "enabled": "0"}).status_code, 400)


class GenerationIntegrationTests(FixtureFonts, TestCase):
    """The home page and generator honour the Fonts page settings."""

    def home(self, **params):
        return self.client.get("/", {"name": LATIN, **params}).content.decode()

    def test_only_my_fonts_mode(self):
        self.client.post("/fonts/upload/", {"font": upload()})
        html = self.home(fonts="mine")
        self.assertEqual(html.count("<img"), generator.BATCH_SIZE)
        fonts_used = set(re.findall(r"font=([^&]+)&", html))
        self.assertTrue(fonts_used and all(f.startswith("user%2F") for f in fonts_used), fonts_used)

    def test_all_fonts_mode_mixes_sources(self):
        self.client.post("/fonts/upload/", {"font": upload()})
        fonts_used = set(re.findall(r"font=([^&]+)&", self.home(fonts="all")))
        self.assertTrue(any(f.startswith("user%2F") for f in fonts_used))
        self.assertTrue(any(not f.startswith("user%2F") for f in fonts_used))

    def test_only_my_fonts_without_any_shows_alert_with_link(self):
        html = self.home(fonts="mine")
        self.assertIn('role="alert"', html)
        self.assertIn('href="/fonts/"', html)
        self.assertNotIn("<img", html)

    def test_font_selection_is_kept_and_carried_to_more_link(self):
        self.client.post("/fonts/upload/", {"font": upload()})
        html = self.home(fonts="mine")
        self.assertRegex(html, r'<option value="mine" selected>')
        self.assertIn("fonts=mine", html)

    def test_invalid_font_source_falls_back_to_all(self):
        self.assertRegex(self.home(fonts="bogus"), r'<option value="all" selected>')

    def test_turned_off_fonts_are_not_used(self):
        self.client.post("/fonts/toggle/", {"family": "testvazir", "enabled": "0"})
        html = self.home()
        self.assertNotIn("TestVazir", html)
        self.assertIn("TestStatic", html)

    def test_everything_turned_off_shows_missing_fonts_alert(self):
        for family in ("testvazir", "teststatic"):
            self.client.post("/fonts/toggle/", {"family": family, "enabled": "0"})
        html = self.home()
        self.assertIn('role="alert"', html)
        self.assertIn('href="/fonts/"', html)

    def test_persian_name_with_uploaded_font(self):
        self.client.post("/fonts/upload/", {"font": upload()})
        html = self.client.get("/", {"name": FA, "fonts": "mine"}).content.decode()
        self.assertEqual(html.count("<img"), generator.BATCH_SIZE)

    def test_uncovered_text_with_only_my_fonts(self):
        self.client.post("/fonts/upload/", {"font": upload()})
        html = self.home(fonts="mine", name=CJK)
        self.assertIn('role="alert"', html)
