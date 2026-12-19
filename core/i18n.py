"""Minimal JSON-based i18n: no gettext / msgfmt dependency, works offline.

Every UI string lives in core/locales/<code>.json and is addressed by a
dotted key. Missing keys fall back to English, then to the key itself.
"""
import json
import logging
from functools import lru_cache
from pathlib import Path

logger = logging.getLogger(__name__)

LOCALES_DIR = Path(__file__).resolve().parent / "locales"

# language code -> text direction
LANGUAGES = {"fa": "rtl", "ckb": "rtl", "en": "ltr"}
DEFAULT_LANGUAGE = "fa"
FALLBACK_LANGUAGE = "en"
LANGUAGE_COOKIE = "lm_lang"
LANGUAGE_COOKIE_AGE = 60 * 60 * 24 * 365


@lru_cache(maxsize=None)
def catalog(lang):
    """Load and cache the flat key/value catalog of one language."""
    path = LOCALES_DIR / f"{lang}.json"
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def translate(key, lang, **params):
    """Return the translated string for ``key`` with ``{placeholders}`` filled."""
    for code in (lang, FALLBACK_LANGUAGE):
        if code in LANGUAGES and key in catalog(code):
            text = catalog(code)[key]
            break
    else:
        logger.warning("Missing translation key: %s", key)
        return key
    try:
        return text.format_map(params) if params else text
    except (KeyError, IndexError, ValueError):
        logger.warning("Bad placeholders for key %s in %s", key, lang)
        return text


def language_choices(active):
    """Return the language list for the switcher UI."""
    return [
        {
            "code": code,
            "name": catalog(code)["lang.name"],
            "dir": direction,
            "active": code == active,
        }
        for code, direction in LANGUAGES.items()
    ]


def parse_accept_language(header):
    """Return the best supported language from an Accept-Language header."""
    candidates = []
    for part in (header or "").split(","):
        tag, _, quality = part.strip().partition(";q=")
        primary = tag.split("-")[0].lower()
        if not primary:
            continue
        try:
            weight = float(quality) if quality else 1.0
        except ValueError:
            weight = 0.0
        candidates.append((weight, primary))
    for _weight, primary in sorted(candidates, key=lambda c: -c[0]):
        if primary in LANGUAGES:
            return primary
    return None


def resolve_language(cookie_value, accept_header):
    """Pick the language: cookie first, then browser header, then default."""
    if cookie_value in LANGUAGES:
        return cookie_value
    return parse_accept_language(accept_header) or DEFAULT_LANGUAGE
