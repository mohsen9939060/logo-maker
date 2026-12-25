"""Views: the generator page and the SVG endpoint used by the logo tiles."""
from urllib.parse import urlencode

from django.http import HttpResponse
from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.http import require_GET

from logos import fonts as fontlib, generator, export, icons, text as textlib, tiles


def _int(value, default, low, high):
    """Parse an int from untrusted input and clamp it."""
    try:
        return max(low, min(high, int(value)))
    except (TypeError, ValueError):
        return default


def _query(name, slogan, **extra):
    return urlencode({"name": name, "slogan": slogan, **extra})


def _options(values, selected, label_prefix):
    """<option> data: value, translation key and selected flag."""
    return [{"value": v, "label_key": f"{label_prefix}.{v or 'all'}", "selected": v == selected} for v in values]


@require_GET
def index(request):
    """Home page: the form plus the grid of generated logos."""
    name = textlib.clean(request.GET.get("name"), textlib.MAX_NAME_LEN)
    slogan = textlib.clean(request.GET.get("slogan"), textlib.MAX_SLOGAN_LEN)
    page = _int(request.GET.get("p"), 0, 0, generator.MAX_PAGE)
    mode = request.GET.get("symbols", "mix")
    mode = mode if mode in generator.SYMBOL_MODES else "mix"
    category = request.GET.get("category", "")
    category = category if generator.valid_category(category) else ""
    source = request.GET.get("fonts", "all")
    source = source if source in generator.FONT_SOURCES else "all"
    context = {
        "name": name, "slogan": slogan, "tiles": [], "error": None,
        "font_sources": _options(generator.FONT_SOURCES, source, "fonts.source"),
        "symbol_modes": _options(generator.SYMBOL_MODES, mode, "symbols"),
        "categories": _options(("", *icons.categories(), generator.ABSTRACT), category, "category"),
    }
    if name:
        try:
            specs = generator.generate(
                name, slogan, page, symbol_mode=mode, category=category, fonts_source=source
            )
        except generator.NoFontsError:
            context["error"] = "fonts_missing"
        except generator.NoUserFontsError:
            context["error"] = "no_user_fonts"
        except generator.NoCoverageError as exc:
            context["error"] = "no_coverage"
            context["missing"] = " ".join(exc.missing[:12])
        else:
            context["tiles"] = tiles.make_tiles(specs, name, slogan, fontlib.get_catalog())
            if page < generator.MAX_PAGE:
                context["more_url"] = (
                    f"{reverse('home')}?{_query(name, slogan, symbols=mode, category=category, fonts=source, p=page + 1)}"
                )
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


@require_GET
def export_logo(request):
    """Download one logo; ``fmt`` picks the file type."""
    name = textlib.clean(request.GET.get("name"), textlib.MAX_NAME_LEN)
    slogan = textlib.clean(request.GET.get("slogan"), textlib.MAX_SLOGAN_LEN)
    fmt = request.GET.get("fmt", "")
    if not name or fmt not in export.TYPES:
        return HttpResponse("name and a valid fmt are required", status=400, content_type="text/plain")
    try:
        spec = generator.spec_from_params(request.GET)
        data, content_type = export.build(fmt, spec, name, slogan)
    except export.RendererMissing as exc:
        return HttpResponse(str(exc), status=503, content_type="text/plain")
    except generator.LogoError as exc:
        return HttpResponse(str(exc), status=400, content_type="text/plain")
    response = HttpResponse(data, content_type=content_type)
    response["Content-Disposition"] = f'attachment; filename="logo.{fmt}"'
    return response
