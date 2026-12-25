"""Builds the data of one logo tile (image URL, action links, labels) for every grid page."""
from urllib.parse import urlencode

from django.urls import reverse

from logos import favorites


def spec_query(name, slogan, spec):
    """Query string that identifies a logo: text plus every spec field."""
    return urlencode({"name": name, "slogan": slogan, **spec.to_params()})


def make_tile(spec, name, slogan, catalog, starred_set=frozenset(), **extra):
    """One tile dict; ``extra`` adds page-specific fields (labels, favorite id, ...)."""
    query = spec_query(name, slogan, spec)
    font = catalog.get(spec.font)
    key = favorites.spec_key(name, slogan, spec)
    tile = {
        "src": f"{reverse('logo_svg')}?{query}",
        "query": query,
        "edit_url": f"{reverse('edit')}?{query}",
        "similar_url": f"{reverse('similar')}?{query}&lock=layout",
        "layout_key": f"layout.{spec.layout}",
        "font_name": font.name if font else "",
        "symbol": spec.symbol.partition(":")[2],
        "key": key,
        "starred": key in starred_set,
        "name": name,
        "slogan": slogan,
    }
    tile.update(extra)
    return tile


def make_tiles(specs, name, slogan, catalog):
    """Tiles for a list of specs sharing one text (one query for the star state)."""
    keys = [favorites.spec_key(name, slogan, spec) for spec in specs]
    starred = favorites.starred_keys(keys)
    return [make_tile(spec, name, slogan, catalog, starred) for spec in specs]
