"""Tests for pages, language switching and security headers."""
from django.test import Client, TestCase, override_settings
from django.utils.html import escape

from core import i18n


class HomeTests(TestCase):
    """The home page in every language."""

    def test_home_in_each_language(self):
        for lang, direction in i18n.LANGUAGES.items():
            client = Client()
            client.cookies[i18n.LANGUAGE_COOKIE] = lang
            response = client.get("/")
            self.assertEqual(response.status_code, 200)
            html = response.content.decode()
            self.assertIn(f'lang="{lang}"', html)
            self.assertIn(f'dir="{direction}"', html)
            self.assertEqual(response["Content-Language"], lang)
            self.assertIn(escape(i18n.catalog(lang)["home.title"]), html)

    def test_default_is_persian_without_header(self):
        self.assertIn('lang="fa"', Client().get("/").content.decode())

    def test_accept_language_header(self):
        response = Client().get("/", headers={"Accept-Language": "en-US,en;q=0.9"})
        self.assertIn('dir="ltr"', response.content.decode())

    def test_exactly_five_theme_buttons(self):
        html = Client().get("/").content.decode()
        self.assertEqual(html.count("data-theme-btn="), 5)

    def test_form_has_required_name_field(self):
        html = Client().get("/").content.decode()
        self.assertIn('name="name"', html)
        self.assertIn("required", html)


class SetLanguageTests(TestCase):
    """POST /i18n/set/ behaviour."""

    def test_sets_cookie_and_redirects(self):
        response = self.client.post("/i18n/set/", {"language": "ckb", "next": "/"})
        self.assertEqual(response.status_code, 303)
        self.assertEqual(response["Location"], "/")
        self.assertEqual(response.cookies[i18n.LANGUAGE_COOKIE].value, "ckb")

    def test_invalid_language_ignored(self):
        response = self.client.post("/i18n/set/", {"language": "xx"})
        self.assertNotIn(i18n.LANGUAGE_COOKIE, response.cookies)

    def test_open_redirect_blocked(self):
        for evil in ("https://evil.example/", "//evil.example/", "javascript:alert(1)"):
            response = self.client.post("/i18n/set/", {"language": "en", "next": evil})
            self.assertEqual(response["Location"], "/", evil)

    def test_get_not_allowed(self):
        self.assertEqual(self.client.get("/i18n/set/").status_code, 405)

    def test_csrf_enforced(self):
        client = Client(enforce_csrf_checks=True)
        self.assertEqual(client.post("/i18n/set/", {"language": "en"}).status_code, 403)

    def test_switch_changes_following_page(self):
        self.client.post("/i18n/set/", {"language": "en", "next": "/"})
        self.assertIn('dir="ltr"', self.client.get("/").content.decode())


class ErrorAndHealthTests(TestCase):
    """404 page, health endpoint and headers."""

    def test_404_is_translated(self):
        client = Client()
        client.cookies[i18n.LANGUAGE_COOKIE] = "en"
        response = client.get("/no-such-page/")
        self.assertEqual(response.status_code, 404)
        self.assertIn(escape(i18n.catalog("en")["error.404.title"]), response.content.decode())

    def test_health(self):
        data = self.client.get("/healthz/").json()
        self.assertEqual(data["status"], "ok")

    def test_security_headers(self):
        response = self.client.get("/")
        csp = response["Content-Security-Policy"]
        self.assertIn("script-src 'self'", csp)
        self.assertNotIn("unsafe-inline", csp)
        self.assertEqual(response["X-Content-Type-Options"], "nosniff")
        self.assertEqual(response["X-Frame-Options"], "DENY")

    @override_settings(DEBUG=False)
    def test_500_page_renders(self):
        from core import views
        from django.test import RequestFactory

        request = RequestFactory().get("/")
        request.lang, request.lang_dir = "en", "ltr"
        response = views.server_error(request)
        self.assertEqual(response.status_code, 500)
        self.assertIn(escape(i18n.catalog("en")["error.500.title"]), response.content.decode())
