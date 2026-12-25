"""Favorite logos: toggle, list and look up (the only code that touches the Favorite table)."""
import hashlib
import json

from django.db import IntegrityError, transaction

from logos import generator
from logos.models import Favorite

MAX_FAVORITES = 500


class FavoriteLimitError(Exception):
    """The user already has MAX_FAVORITES favorites."""


def spec_key(name, slogan, spec):
    """Stable identity of one logo design: hash of the text and every spec field."""
    canonical = json.dumps([name, slogan, sorted(spec.to_params().items())], ensure_ascii=False)
    return hashlib.sha1(canonical.encode("utf-8")).hexdigest()


def toggle(name, slogan, spec):
    """Star the logo if it is not starred, un-star it otherwise; return (starred, total)."""
    key = spec_key(name, slogan, spec)
    existing = Favorite.objects.filter(key=key)
    if existing.exists():
        existing.delete()
        return False, Favorite.objects.count()
    if Favorite.objects.count() >= MAX_FAVORITES:
        raise FavoriteLimitError()
    try:
        with transaction.atomic():
            Favorite.objects.create(key=key, name=name, slogan=slogan, params=json.dumps(spec.to_params()))
    except IntegrityError:  # a double click raced us: it is starred now
        pass
    return True, Favorite.objects.count()


def starred_keys(keys):
    """Subset of ``keys`` that are currently favorites."""
    return set(Favorite.objects.filter(key__in=list(keys)).values_list("key", flat=True))


def load_spec(favorite):
    """The LogoSpec of a favorite, or None if it can no longer be built (e.g. a layout was removed)."""
    try:
        return generator.spec_from_params(json.loads(favorite.params))
    except (ValueError, generator.SpecError):
        return None
