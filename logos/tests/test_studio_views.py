"""Tests for the editor, similar, favorites and combine pages."""
import json
import re
from unittest import mock
from urllib.parse import urlencode

from django.test import Client, TestCase

from core import i18n
from logos import favorites, generator, palettes, userfonts
from logos.tests.helpers import FA, LATIN, FixtureFonts, font_bytes


def params(spec, name=LATIN, slogan="x", **extra):
    return {"name": name, "slogan": slogan, **spec.to_params(), **extra}


class StudioBase(FixtureFonts, TestCase):
    """Shared helpers."""

    def setUp(self):
        super().setUp()
        specs = generator.generate(LATIN, "x", 0, symbol_mode="only")
        self.spec = specs[0]
        self.other = next(s for s in specs if s.layout != self.spec.layout and s.palette != self.spec.palette)

    def star(self, spec, name=LATIN, slogan="x"):
        return self.client.post("/favorites/toggle/", params(spec, name, slogan))

    def fav_ids(self):
        return [str(f.id) for f in favorites.Favorite.objects.order_by("id")]


class EditorViewTests(StudioBase):
    """GET /edit/"""

    def get(self, **extra):
        return self.client.get("/edit/", params(self.spec, **extra))

    def test_page_has_preview_and_all_controls(self):
        response = self.get()
        html = response.content.decode()
        self.assertEqual(response.status_code, 200)
        self.assertIn("data-autosubmit", html)
        self.assertIn('class="preview"', html)
        self.assertGreaterEqual(len(re.findall(r'<option value="[^"]*" selected', html)), 8)  # one per select
        for name in ("layout", "family", "weight", "case", "tracking", "bg", "symbol", "frame", "sstyle"):
            self.assertIn(f'name="{name}"', html, name)
        self.assertEqual(html.count('name="palette"'), len(palettes.PALETTES) + 1)
        self.assertEqual(len(re.findall(r'type="color"', html)), 5)
        self.assertIn(f'<option value="{self.spec.layout}" selected', html)
        self.assertIn(f'value="{self.spec.seed}"', html)
        self.assertIn("/logo.svg?", html)

    def test_changes_are_reflected(self):
        html = self.get(family="teststatic", weight="700", layout="frame").content.decode()
        self.assertIn('<option value="teststatic" selected', html)
        self.assertIn('<option value="700" selected', html)
        self.assertIn('<option value="frame" selected', html)
        self.assertIn("font=teststatic%2FTestStatic-Bold.ttf", html)

    def test_color_picker_change_makes_a_custom_palette(self):
        pal = palettes.BY_KEY[self.spec.palette]
        colors = {f"c_{r}": pal.hex(r) for r in palettes.COLOR_ROLES}
        colors["c_primary"] = "#123456"
        html = self.get(**colors).content.decode()
        self.assertRegex(html, r'value="custom" checked')
        self.assertIn("palette=custom", html)
        self.assertIn("123456", html)

    def test_contrast_warning_is_shown(self):
        html = self.get(palette="custom", colors="ffffff-ffffff-eeeeee-dddddd-ffffff", bg="solid").content.decode()
        self.assertEqual(html.count('role="status"'), 4)

    def test_unusable_requests_go_home(self):
        for extra in ({"name": ""}, {"layout": "nope"}, {"palette": "nope"}, {"family": "nope"}):
            response = self.get(**extra)
            self.assertEqual(response.status_code, 302, extra)
            self.assertTrue(response["Location"].startswith("/"))
        self.assertEqual(self.client.get("/edit/").status_code, 302)

    def test_unbuildable_combination_shows_an_alert_instead_of_a_preview(self):
        with mock.patch.object(generator, "build_scene", side_effect=generator.SpecError("x")):
            html = self.get().content.decode()
        self.assertIn('role="alert"', html)
        self.assertNotIn('class="preview"', html)

    def test_arabic_script_disables_case_and_tracking(self):
        spec = generator.generate(FA, "", 0)[0]
        html = self.client.get("/edit/", params(spec, name=FA, slogan="")).content.decode()
        self.assertEqual(len(re.findall(r'name="(?:case|tracking)"[^>]* disabled', html)), 2)

    def test_star_state_and_links(self):
        self.star(self.spec)
        html = self.get().content.decode()
        self.assertIn('aria-pressed="true"', html)
        self.assertIn("/similar/?", html)
        self.assertIn("seed=", html)

    def test_all_languages_without_raw_keys(self):
        for lang in i18n.LANGUAGES:
            client = Client()
            client.cookies[i18n.LANGUAGE_COOKIE] = lang
            html = client.get("/edit/", params(self.spec)).content.decode()
            self.assertNotRegex(html, r"edit\.[a-z_.]+|mark\.[a-z_]+|frame\.[a-z]+|style\.[a-z]+|case\.[a-z_]+|bg\.[a-z]+|color\.[a-z]+")

    def test_every_layout_can_be_opened(self):
        for layout in ("wordmark", "badge_circle", "symbol_stamp", "symbol_behind", "monogram_left"):
            spec = generator.spec_from_params({**self.spec.to_params(), "layout": layout})
            self.assertEqual(self.client.get("/edit/", params(spec)).status_code, 200, layout)


class SimilarViewTests(StudioBase):
    """GET /similar/"""

    def test_page(self):
        response = self.client.get("/similar/", params(self.spec, lock="palette"))
        html = response.content.decode()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(re.findall(r'class="tab[ "]', html)), 4)
        self.assertIn('aria-current="page"', html)
        self.assertGreaterEqual(html.count('class="logo-tile"'), 20)
        self.assertIn(f"palette={self.spec.palette}", html)
        self.assertIn("p=1", html)

    def test_symbol_tab_is_disabled_without_a_symbol(self):
        plain = generator.generate(LATIN, "", 0, symbol_mode="none")[0]
        html = self.client.get("/similar/", params(plain)).content.decode()
        self.assertEqual(html.count("is-disabled"), 1)

    def test_bad_lock_and_page_fall_back(self):
        response = self.client.get("/similar/", params(self.spec, lock="bogus", p="abc"))
        self.assertEqual(response.status_code, 200)

    def test_invalid_spec_goes_home(self):
        self.assertEqual(self.client.get("/similar/", params(self.spec, layout="nope")).status_code, 302)

    def test_languages(self):
        for lang in i18n.LANGUAGES:
            client = Client()
            client.cookies[i18n.LANGUAGE_COOKIE] = lang
            html = client.get("/similar/", params(self.spec)).content.decode()
            self.assertNotRegex(html, r"similar\.[a-z_.]+|tile\.[a-z]+")


class FavoritesViewTests(StudioBase):
    """Star toggling, the favorites page and removal."""

    def test_toggle_json(self):
        first = self.star(self.spec)
        self.assertEqual((first.status_code, first.json()), (200, {"starred": True, "count": 1}))
        second = self.star(self.spec)
        self.assertEqual(second.json(), {"starred": False, "count": 0})

    def test_toggle_rejects_bad_input(self):
        self.assertEqual(self.client.post("/favorites/toggle/", {}).status_code, 400)
        self.assertEqual(self.client.post("/favorites/toggle/", params(self.spec, layout="nope")).status_code, 400)
        self.assertEqual(self.client.post("/favorites/toggle/", params(self.spec, name="")).status_code, 400)
        self.assertEqual(self.client.get("/favorites/toggle/").status_code, 405)

    def test_limit_returns_conflict(self):
        with mock.patch.object(favorites, "MAX_FAVORITES", 0):
            self.assertEqual(self.star(self.spec).status_code, 409)

    def test_csrf_is_enforced(self):
        strict = Client(enforce_csrf_checks=True)
        self.assertEqual(strict.post("/favorites/toggle/", params(self.spec)).status_code, 403)
        self.assertEqual(strict.post("/favorites/remove/", {"id": "1"}).status_code, 403)
        self.assertEqual(favorites.Favorite.objects.count(), 0)

    def test_page_empty_and_filled(self):
        empty = self.client.get("/favorites/").content.decode()
        self.assertIn('class="state"', empty)
        self.assertNotIn("data-combine", empty)
        self.star(self.spec)
        self.star(self.other)
        html = self.client.get("/favorites/").content.decode()
        self.assertEqual(html.count('class="logo-tile"'), 2)
        self.assertEqual(html.count("data-pick"), 2)
        self.assertIn("data-combine-button", html)
        self.assertIn('action="/combine/"', html)
        self.assertEqual(html.count('aria-pressed="true"'), 2)

    def test_home_tiles_show_starred_state_and_actions(self):
        self.star(self.spec)
        html = self.client.get("/", {"name": LATIN, "slogan": "x", "symbols": "only"}).content.decode()
        self.assertEqual(html.count("data-star"), generator.BATCH_SIZE)
        self.assertEqual(html.count('aria-pressed="true"'), 1)
        self.assertEqual(html.count("/edit/?"), generator.BATCH_SIZE)
        self.assertEqual(html.count("/similar/?"), generator.BATCH_SIZE)

    def test_stale_favorite_is_flagged_and_removable(self):
        self.star(self.spec)
        row = favorites.Favorite.objects.get()
        row.params = json.dumps({**self.spec.to_params(), "layout": "gone"})
        row.save()
        html = self.client.get("/favorites/").content.decode()
        self.assertIn("is-missing", html)
        self.assertIn('action="/favorites/remove/"', html)
        self.assertEqual(self.client.post("/favorites/remove/", {"id": row.id}).status_code, 302)
        self.assertEqual(favorites.Favorite.objects.count(), 0)

    def test_favorite_with_removed_font_is_flagged(self):
        slug = userfonts.add_font("m.ttf", font_bytes("teststatic/TestStatic-Regular.ttf"), label="Mine")
        spec = generator.generate(LATIN, "x", 0, fonts_source="mine")[0]
        self.star(spec)
        userfonts.delete_family(slug)
        self.assertIn("is-missing", self.client.get("/favorites/").content.decode())

    def test_remove_validates_id(self):
        self.assertEqual(self.client.post("/favorites/remove/", {"id": "abc"}).status_code, 400)
        self.assertEqual(self.client.post("/favorites/remove/", {"id": "999"}).status_code, 302)  # unknown id: nothing to do
        self.assertEqual(self.client.get("/favorites/remove/").status_code, 405)

    def test_nav_link_and_languages(self):
        self.assertIn('href="/favorites/"', self.client.get("/").content.decode())
        self.star(self.spec)
        for lang in i18n.LANGUAGES:
            client = Client()
            client.cookies[i18n.LANGUAGE_COOKIE] = lang
            self.assertNotRegex(client.get("/favorites/").content.decode(), r"favorites\.[a-z_.]+|tile\.[a-z]+|nav\.[a-z]+")


class CombineViewTests(StudioBase):
    """GET /combine/"""

    def setUp(self):
        super().setUp()
        self.star(self.spec)
        self.star(self.other)
        self.ids = self.fav_ids()

    def test_two_favorites_give_hybrids(self):
        response = self.client.get("/combine/?" + urlencode([("f", i) for i in self.ids]))
        html = response.content.decode()
        self.assertEqual(response.status_code, 200)
        self.assertNotIn('role="alert"', html)
        self.assertGreaterEqual(html.count('class="logo-tile"'), 2 + 12)
        self.assertGreaterEqual(html.count("parts"), 12)
        self.assertRegex(html, r"[AB] · [^<]*[AB] · ")

    def test_wrong_selections_show_an_error(self):
        cases = ["", "f=" + self.ids[0], f"f={self.ids[0]}&f={self.ids[0]}", "f=abc&f=def", "f=9999&f=9998",
                 f"f={self.ids[0]}&f=9999", "f=1&f=2&f=3"]
        for query in cases:
            response = self.client.get("/combine/?" + query)
            self.assertEqual(response.status_code, 200, query)
            self.assertIn('role="alert"', response.content.decode(), query)

    def test_stale_parent_shows_an_error(self):
        row = favorites.Favorite.objects.get(id=self.ids[0])
        row.params = "{}"
        row.save()
        html = self.client.get("/combine/?" + urlencode([("f", i) for i in self.ids])).content.decode()
        self.assertIn('role="alert"', html)

    def test_languages(self):
        for lang in i18n.LANGUAGES:
            client = Client()
            client.cookies[i18n.LANGUAGE_COOKIE] = lang
            html = client.get("/combine/?" + urlencode([("f", i) for i in self.ids])).content.decode()
            self.assertNotRegex(html, r"combine\.[a-z_.]+|tile\.[a-z]+")

    def test_hybrid_tiles_can_be_starred(self):
        html = self.client.get("/combine/?" + urlencode([("f", i) for i in self.ids])).content.decode()
        self.assertGreaterEqual(html.count("data-star"), 14)
