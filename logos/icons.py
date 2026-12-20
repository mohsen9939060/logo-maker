"""Curated Lucide icon set (ISC license, see logos/data/LICENSE-lucide.txt)."""
import json
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

DATA_FILE = Path(__file__).resolve().parent / "data" / "icons.json"


@dataclass(frozen=True)
class Icon:
    """One 24x24 stroke icon: all strokes in ``d``, its closed shapes in ``fd``."""

    name: str
    category: str
    d: str
    fd: str
    tags: tuple


@lru_cache(maxsize=1)
def _load():
    raw = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    return {
        item["name"]: Icon(item["name"], item["category"], item["d"], item["fd"], tuple(item["tags"]))
        for item in raw["icons"]
    }


def all_icons():
    """All icons, in catalog order."""
    return tuple(_load().values())


def get(name):
    """Icon by name, or None."""
    return _load().get(name)


def categories():
    """Category keys in catalog order."""
    return tuple(dict.fromkeys(icon.category for icon in all_icons()))


def in_category(category):
    """Icons of one category."""
    return tuple(icon for icon in all_icons() if icon.category == category)


# ---------------------------------------------------------------- relevance
_CONCEPTS_FILE = DATA_FILE.with_name("concepts.json")
_TOKEN = None


def _squash(word):
    """Lowercase and drop spaces and ZWNJ so spaced and joined spellings compare equal."""
    return word.replace("\u200c", "").replace(" ", "").lower()


def _variants(token):
    """The token plus simple singular/suffix-stripped forms (English s, Persian plural/ezafe)."""
    out = {token}
    for suffix in ("\u0647\u0627\u06cc", "\u0647\u0627", "s", "\u06cc", "\u06d5"):  # plural/suffix forms
        if token.endswith(suffix) and len(token) - len(suffix) >= 2:
            out.add(token[: -len(suffix)])
    return out


@lru_cache(maxsize=1)
def _index():
    """word -> {icon name: score}, from concepts.json, icon names and Lucide tags."""
    index = {}

    def add(word, name, score):
        bucket = index.setdefault(_squash(word), {})
        bucket[name] = max(bucket.get(name, 0), score)

    for concept in json.loads(_CONCEPTS_FILE.read_text(encoding="utf-8")):
        for lang in ("en", "fa", "ckb"):
            for word in concept.get(lang, []):
                for position, name in enumerate(concept["icons"]):
                    add(word, name, 5 - min(position, 2))
    for icon in all_icons():
        for part in icon.name.split("-"):
            add(part, icon.name, 4)
        for tag in icon.tags:
            add(tag, icon.name, 1)
    return index


def relevant(text, allowed=None, ratio=0.5):
    """Icon names related to the words of ``text``, best first.

    ``allowed`` (a set of names) restricts the result, e.g. to one category;
    only icons scoring at least ``ratio`` of the best match are returned.
    """
    words = [_squash(w) for w in re.findall(r"[^\W_]+(?:\u200c[^\W_]+)*", text or "")]
    candidates = words + [a + b for a, b in zip(words, words[1:])]
    scores = {}
    index = _index()
    for token in candidates:
        for variant in _variants(token):
            for name, score in index.get(variant, {}).items():
                scores[name] = scores.get(name, 0) + score
    # compound words: a known word at the start of a longer token (two words written as one)
    for token in words:
        for key, bucket in index.items():
            min_len = 3 if any("\u0600" <= ch <= "\u06ff" for ch in key) else 4
            if len(key) >= min_len and len(token) > len(key) and token.startswith(key):
                for name, score in bucket.items():
                    scores[name] = scores.get(name, 0) + max(score - 2, 1)
    order = {icon.name: i for i, icon in enumerate(all_icons())}
    ranked = sorted(scores, key=lambda n: (-scores[n], order[n]))
    ranked = [n for n in ranked if allowed is None or n in allowed]
    return [n for n in ranked if ranked and scores[n] >= ratio * scores[ranked[0]]]
