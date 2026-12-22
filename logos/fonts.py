"""Font catalog: scans font folders, reads coverage and weights, picks fonts.

Two kinds of folders are scanned:
  * bundled fonts (assets/fonts, downloaded by scripts/fetch_fonts.py)
  * the user's own fonts (data/user_fonts, managed on the Fonts page)

The catalog never opens arbitrary paths: callers refer to fonts by catalog key
(``family/filename`` or ``user/<slug>/<filename>``) and unknown keys are rejected.
"""
import json
import logging
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from django.conf import settings
from fontTools.ttLib import TTFont

logger = logging.getLogger(__name__)

FONT_SUFFIXES = {".ttf", ".otf"}
META_FILE = "meta.json"
USER_PREFIX = "user"
# Families that read well at small sizes: used for slogans (in this order).
SLOGAN_SAFE = (
    "vazirmatn", "ibmplexsansarabic", "notosansarabic", "mada", "cairo",
    "rubik", "montserrat", "poppins",
)
# Display families: only for names, never for slogans.
DISPLAY_ONLY = frozenset({
    "lalezar", "rakkas", "arefruqaa", "reemkufi", "notonastaliqurdu",
    "bebasneue", "harmattan", "baloobhaijaan2", "changa",
})

# Code points used to describe what a font can write (written as escapes).
LATIN = frozenset(ord(c) for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz")
PERSIAN = frozenset(ord(c) for c in (
    "\u0627\u0628\u067e\u062a\u062b\u062c\u0686\u062d\u062e\u062f\u0630\u0631\u0632\u0698\u0633\u0634"
    "\u0635\u0636\u0637\u0638\u0639\u063a\u0641\u0642\u06a9\u06af\u0644\u0645\u0646\u0648\u0647\u06cc"
))
SORANI = PERSIAN | frozenset(ord(c) for c in "\u0695\u06b5\u06c6\u06ce\u06d5")


@dataclass(frozen=True)
class FontFile:
    """One font file with the facts the engine needs."""

    key: str
    family: str
    name: str
    path: Path
    weight: int
    wght_range: tuple = None  # (min, max) for variable fonts, else None
    coverage: frozenset = field(default_factory=frozenset, repr=False)
    origin: str = "bundled"  # "bundled" or "user"
    allow_slogan: bool = False  # user fonts: may also be used for slogans
    warning: bool = False  # user fonts: restricted-embedding flag in the font

    @property
    def is_variable(self):
        """True if the font has a weight axis."""
        return self.wght_range is not None

    @property
    def is_user(self):
        """True for fonts added by the user."""
        return self.origin == "user"

    @property
    def display_only(self):
        """True if this font must not be used for slogans."""
        return not self.allow_slogan if self.is_user else self.family in DISPLAY_ONLY

    def supports(self, codepoints):
        """True if every code point is present in the font."""
        return codepoints <= self.coverage

    def scripts(self):
        """Which scripts the font can fully write: (latin, persian, sorani)."""
        return (LATIN <= self.coverage, PERSIAN <= self.coverage, SORANI <= self.coverage)

    def effective_weight(self, wanted):
        """Weight actually used when ``wanted`` is requested."""
        if self.is_variable:
            return max(self.wght_range[0], min(self.wght_range[1], wanted))
        return self.weight


def _read_meta(folder):
    """Read a user family's meta.json (empty dict if missing or broken)."""
    try:
        return json.loads((folder / META_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _read(path, root, origin="bundled", meta=None):
    """Build a FontFile from a font file, or None if it must be skipped."""
    try:
        font = TTFont(path, lazy=True, fontNumber=0)
        cmap = font.getBestCmap() or {}
        os2 = font["OS/2"] if "OS/2" in font else None
        if os2 is not None and os2.fsSelection & 1:  # italic
            return None
        wght_range = None
        if "fvar" in font:
            for axis in font["fvar"].axes:
                if axis.axisTag == "wght":
                    wght_range = (int(axis.minValue), int(axis.maxValue))
        name = font["name"].getBestFamilyName() or path.stem
        weight = int(os2.usWeightClass) if os2 is not None else 400
        rel = path.relative_to(root).as_posix()
        extra = {}
        if origin == "user":
            meta = meta or {}
            name = meta.get("label") or name
            extra = {
                "origin": "user", "allow_slogan": bool(meta.get("allow_slogan")),
                "warning": bool(meta.get("files", {}).get(path.name, {}).get("warning")),
            }
        return FontFile(
            key=f"{USER_PREFIX}/{rel}" if origin == "user" else rel,
            family=f"user-{rel.split('/')[0]}" if origin == "user" else rel.split("/")[0],
            name=name, path=path, weight=weight, wght_range=wght_range,
            coverage=frozenset(cmap), **extra,
        )
    except Exception as exc:  # noqa: BLE001 - one broken file must not break the catalog
        logger.warning("Skipping unreadable font %s: %s", path, exc)
        return None


class Catalog:
    """All usable font files, grouped by family."""

    def __init__(self, directories, user_dirs=(), disabled=frozenset()):
        self.files = {}
        self.disabled = frozenset(disabled)
        for root in directories:
            self._scan(Path(root), "bundled")
        for root in user_dirs:
            self._scan(Path(root), "user")

    def _scan(self, root, origin):
        if not root.is_dir():
            return
        metas = {}
        for path in sorted(root.rglob("*")):
            if path.suffix.lower() not in FONT_SUFFIXES or not path.is_file():
                continue
            meta = None
            if origin == "user":
                folder = path.relative_to(root).parts[0]
                meta = metas.setdefault(folder, _read_meta(root / folder))
            item = _read(path, root, origin, meta)
            if item:
                self.files[item.key] = item

    def __len__(self):
        return len(self.files)

    def get(self, key):
        """Return the font with this catalog key, or None (disabled fonts are still returned)."""
        return self.files.get(key)

    def families(self):
        """Mapping family -> list of FontFile (disabled families included)."""
        result = {}
        for item in self.files.values():
            result.setdefault(item.family, []).append(item)
        return result

    def is_enabled(self, family):
        """False if the user turned this family off."""
        return family not in self.disabled

    def enabled_count(self):
        """Number of font files whose family is enabled."""
        return sum(1 for item in self.files.values() if self.is_enabled(item.family))

    def has_user_fonts(self):
        """True if the user added at least one enabled font."""
        return any(f.is_user and self.is_enabled(f.family) for f in self.files.values())

    def pick(self, family, wanted, codepoints):
        """Best file of ``family`` for the wanted weight, or None if it lacks glyphs."""
        usable = [f for f in self.families().get(family, []) if f.supports(codepoints)]
        if not usable:
            return None
        return min(usable, key=lambda f: abs(f.effective_weight(wanted) - wanted))

    def usable_families(self, codepoints, exclude=(), origin=None):
        """Enabled families with at least one file covering every code point."""
        found = []
        for family, items in sorted(self.families().items()):
            if family in exclude or not self.is_enabled(family):
                continue
            if origin and items[0].origin != origin:
                continue
            if any(f.supports(codepoints) for f in items):
                found.append(family)
        return found

    def covered_codepoints(self, origin=None):
        """Union of the code points of all enabled fonts (optionally of one origin)."""
        covered = set()
        for item in self.files.values():
            if self.is_enabled(item.family) and (not origin or item.origin == origin):
                covered |= item.coverage
        return covered

    def slogan_font(self, preferred_family, codepoints):
        """Font for a slogan: the name's family if allowed, else a safe companion, else the name font."""
        own = self.families().get(preferred_family, [])
        order = [] if (not own or own[0].display_only) else [preferred_family]
        order += [f for f in SLOGAN_SAFE if f != preferred_family]
        for family in order:
            if not self.is_enabled(family):
                continue
            item = self.pick(family, 500, codepoints)
            if item:
                return item
        return self.pick(preferred_family, 500, codepoints)  # last resort: better than no slogan


def load_disabled():
    """Names of families the user turned off (from data/fonts_state.json)."""
    try:
        state = json.loads(Path(settings.FONTS_STATE_FILE).read_text(encoding="utf-8"))
        return frozenset(str(x) for x in state.get("disabled", []))
    except (OSError, ValueError, AttributeError):
        return frozenset()


@lru_cache(maxsize=8)
def _catalog_for(directories, user_dirs, disabled):
    return Catalog(directories, user_dirs, disabled)


def get_catalog():
    """Return the (cached) catalog for the configured font folders."""
    return _catalog_for(
        tuple(str(d) for d in settings.LOGO_FONT_DIRS),
        (str(settings.USER_FONTS_DIR),),
        load_disabled(),
    )


def clear_catalog_cache():
    """Forget the cached catalog (call after fonts were added, removed or toggled)."""
    _catalog_for.cache_clear()
