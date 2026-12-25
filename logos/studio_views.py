"""Views for editing, similar logos, combining favorites and the favorites list."""
import json
from urllib.parse import urlencode

from django.http import HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.http import require_GET, require_POST

from logos import editor, favorites, fonts as fontlib, generator, text as textlib, tiles


def _home_redirect(params):
    """Back to the home page, keeping the text when there is any."""
    name = textlib.clean(params.get("name"), textlib.MAX_NAME_LEN)
    query = urlencode({"name": name, "slogan": textlib.clean(params.get("slogan"), textlib.MAX_SLOGAN_LEN)}) if name else ""
    return redirect(f"{reverse('home')}?{query}" if query else reverse("home"))


@require_GET
def edit(request):
    """The editor: one big preview plus controls for every part of the logo."""
    try:
        state = editor.parse(request.GET)
    except generator.SpecError:
        return _home_redirect(request.GET)
    catalog = fontlib.get_catalog()
    error = None
    try:
        generator.build_scene(state.spec, state.name, state.slogan)
    except generator.SpecError:
        error = True
    query = tiles.spec_query(state.name, state.slogan, state.spec)
    shuffled = generator.replace_seed(state.spec, (state.spec.seed * 7 + 13) % 10 ** 6)
    tile = tiles.make_tiles([state.spec], state.name, state.slogan, catalog)[0]
    context = {
        "state": state, "error": error, "tile": tile,
        "preview": None if error else f"{reverse('logo_svg')}?{query}",
        "shuffle_url": f"{reverse('edit')}?{tiles.spec_query(state.name, state.slogan, shuffled)}",
        "back_url": f"{reverse('home')}?{urlencode({'name': state.name, 'slogan': state.slogan})}",
        "seed": state.spec.seed,
        **editor.build_options(state, catalog),
    }
    return render(request, "logos/edit.html", context)


@require_GET
def similar(request):
    """Logos like a base design: one attribute stays, the rest varies."""
    try:
        state = editor.parse(request.GET)
    except generator.SpecError:
        return _home_redirect(request.GET)
    kind = request.GET.get("lock", "layout")
    kind = kind if kind in generator.LOCK_KINDS else "layout"
    try:
        page = max(0, min(generator.MAX_PAGE, int(request.GET.get("p", 0))))
    except ValueError:
        page = 0
    catalog = fontlib.get_catalog()
    specs = generator.similar(state.name, state.slogan, state.spec, kind, page)
    base = {"name": state.name, "slogan": state.slogan, **state.spec.to_params()}
    locks = [
        {"kind": k, "label_key": f"similar.lock.{k}", "active": k == kind,
         "url": f"{reverse('similar')}?{urlencode({**base, 'lock': k})}",
         "disabled": k == "symbol" and not state.spec.symbol}
        for k in generator.LOCK_KINDS
    ]
    more = f"{reverse('similar')}?{urlencode({**base, 'lock': kind, 'p': page + 1})}" if page < generator.MAX_PAGE else ""
    return render(request, "logos/similar.html", {
        "state": state, "locks": locks, "more_url": more,
        "original": tiles.make_tiles([state.spec], state.name, state.slogan, catalog)[0],
        "tiles": tiles.make_tiles(specs, state.name, state.slogan, catalog),
        "back_url": f"{reverse('home')}?{urlencode({'name': state.name, 'slogan': state.slogan})}",
    })


def _favorite_tiles(rows, catalog):
    """Tiles for Favorite rows; designs that can no longer be drawn are flagged unavailable."""
    result = []
    for row in rows:
        spec = favorites.load_spec(row)
        available = spec is not None and catalog.get(spec.font) is not None
        if available:
            result.append(tiles.make_tile(spec, row.name, row.slogan, catalog, {row.key}, fav_id=row.id, available=True))
        else:
            result.append({"fav_id": row.id, "available": False, "name": row.name, "slogan": row.slogan})
    return result


@require_GET
def favorites_page(request):
    """The user's starred logos, with a picker for combining two of them."""
    rows = list(favorites.Favorite.objects.all())
    return render(request, "logos/favorites.html", {
        "tiles": _favorite_tiles(rows, fontlib.get_catalog()), "count": len(rows),
    })


@require_POST
def favorite_toggle(request):
    """Star or un-star a logo (JSON in, JSON out; used by the star buttons)."""
    name = textlib.clean(request.POST.get("name"), textlib.MAX_NAME_LEN)
    slogan = textlib.clean(request.POST.get("slogan"), textlib.MAX_SLOGAN_LEN)
    try:
        if not name:
            raise generator.SpecError("name is required")
        spec = generator.spec_from_params(request.POST)
        starred, total = favorites.toggle(name, slogan, spec)
    except generator.SpecError as exc:
        return JsonResponse({"error": str(exc)}, status=400)
    except favorites.FavoriteLimitError:
        return JsonResponse({"error": "limit"}, status=409)
    return JsonResponse({"starred": starred, "count": total})


@require_POST
def favorite_remove(request):
    """Remove a favorite by id (used for designs that can no longer be drawn)."""
    try:
        favorites.Favorite.objects.filter(id=int(request.POST.get("id", ""))).delete()
    except ValueError:
        return HttpResponse("bad id", status=400, content_type="text/plain")
    return redirect(reverse("favorites"))


@require_GET
def combine(request):
    """Hybrids of two favorites."""
    ids = request.GET.getlist("f")
    context = {"error": True}
    try:
        wanted = [int(x) for x in ids]
    except ValueError:
        wanted = []
    if len(wanted) == 2 and wanted[0] != wanted[1]:
        rows = {r.id: r for r in favorites.Favorite.objects.filter(id__in=wanted)}
        if len(rows) == 2:
            first, second = rows[wanted[0]], rows[wanted[1]]
            spec_a, spec_b = favorites.load_spec(first), favorites.load_spec(second)
            catalog = fontlib.get_catalog()
            if spec_a and spec_b and catalog.get(spec_a.font) and catalog.get(spec_b.font):
                mixed = generator.hybrids(spec_a, spec_b, first.name, first.slogan)
                starred = favorites.starred_keys([favorites.spec_key(first.name, first.slogan, h.spec) for h in mixed])
                context = {
                    "error": False,
                    "a": tiles.make_tile(spec_a, first.name, first.slogan, catalog, {first.key}),
                    "b": tiles.make_tile(spec_b, second.name, second.slogan, catalog, {second.key}),
                    "hybrids": [
                        tiles.make_tile(h.spec, first.name, first.slogan, catalog, starred, sources=dict(zip(
                            ("l", "t", "c", "s", "k"), h.sources)))
                        for h in mixed
                    ],
                }
    return render(request, "logos/combine.html", context)
