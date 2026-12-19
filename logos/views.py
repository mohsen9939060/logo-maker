"""Views: the generator page and the SVG endpoint used by the logo tiles."""
from urllib.parse import urlencode

from django.http import HttpResponse
from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.http import require_GET

from logos import fonts as fontlib, generator, text as textlib


def _int(value, default, low, high):
    """Parse an int from untrusted input and clamp it."""
    try:
        return max(low, min(high, int(value)))
    except (TypeError, ValueError):
        return default


def _query(name, slogan, **extra):
    return urlencode({"name": name, "slogan": slogan, **extra})


@require_GET
def index(request):
    """Home page: the form plus the grid of generated logos."""
    name = textlib.clean(request.GET.get("name"), textlib.MAX_NAME_LEN)
    slogan = textlib.clean(request.GET.get("slogan"), textlib.MAX_SLOGAN_LEN)
    page = _int(request.GET.get("p"), 0, 0, generator.MAX_PAGE)
    context = {"name": name, "slogan": slogan, "tiles": [], "error": None}
    if name:
        try:
            specs = generator.generate(name, slogan, page)
        except generator.NoFontsError:
            context["error"] = "fonts_missing"
        except generator.NoCoverageError as exc:
            context["error"] = "no_coverage"
            context["missing"] = " ".join(exc.missing[:12])
        else:
            catalog = fontlib.get_catalog()
            base = reverse("logo_svg")
            context["tiles"] = [
                {
                    "src": f"{base}?{_query(name, slogan, **spec.to_params())}",
                    "layout_key": f"layout.{spec.layout}",
                    "font_name": catalog.get(spec.font).name,
                }
                for spec in specs
            ]
            if page < generator.MAX_PAGE:
                context["more_url"] = f"{reverse('home')}?{_query(name, slogan, p=page + 1)}"
    return render(request, "logos/home.html", context)


@require_GET
def logo_svg(request):
    """Return one logo as an SVG image; the spec comes from the query string."""
    name = textlib.clean(request.GET.get("name"), textlib.MAX_NAME_LEN)
    slogan = textlib.clean(request.GET.get("slogan"), textlib.MAX_SLOGAN_LEN)
    if not name:
        return HttpResponse("name is required", status=400, content_type="text/plain")
    try:
        spec = generator.spec_from_params(request.GET)
        svg = generator.render_cached(spec, name, slogan)
    except generator.LogoError as exc:
        return HttpResponse(str(exc), status=400, content_type="text/plain")
    response = HttpResponse(svg, content_type="image/svg+xml; charset=utf-8")
    response["Cache-Control"] = "private, max-age=300"
    return response
