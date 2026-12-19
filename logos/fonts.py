"""Font catalog: scans font folders, reads coverage and weights, picks fonts.

The catalog never opens arbitrary paths: callers refer to fonts by catalog key
(``family/filename``) and unknown keys are rejected.
"""
import logging
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from django.conf import settings
from fontTools.ttLib import TTFont

logger = logging.getLogger(__name__)

FONT_SUFFIXES = {".ttf", ".otf"}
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

    @property
    def is_variable(self):
        """True if the font has a weight axis."""
        return self.wght_range is not None

    def supports(self, codepoints):
        """True if every code point is present in the font."""
        return codepoints <= self.coverage

    def effective_weight(self, wanted):
        """Weight actually used when ``wanted`` is requested."""
        if self.is_variable:
            return max(self.wght_range[0], min(self.wght_range[1], wanted))
        return self.weight


def _read(path, root):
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
        return FontFile(
            key=rel, family=rel.split("/")[0], name=name, path=path,
            weight=weight, wght_range=wght_range, coverage=frozenset(cmap),
        )
    except Exception as exc:  # noqa: BLE001 - one broken file must not break the catalog
        logger.warning("Skipping unreadable font %s: %s", path, exc)
        return None


class Catalog:
    """All usable font files, grouped by family."""

    def __init__(self, directories):
        self.files = {}
        for root in map(Path, directories):
            if not root.is_dir():
                continue
            for path in sorted(root.rglob("*")):
                if path.suffix.lower() in FONT_SUFFIXES and path.is_file():
                    item = _read(path, root)
                    if item:
                        self.files[item.key] = item

    def __len__(self):
        return len(self.files)

    def get(self, key):
        """Return the font with this catalog key, or None."""
        return self.files.get(key)

    def families(self):
        """Mapping family -> list of FontFile."""
        result = {}
        for item in self.files.values():
            result.setdefault(item.family, []).append(item)
        return result

    def pick(self, family, wanted, codepoints):
        """Best file of ``family`` for the wanted weight, or None if it lacks glyphs."""
        usable = [f for f in self.families().get(family, []) if f.supports(codepoints)]
        if not usable:
            return None
        return min(usable, key=lambda f: abs(f.effective_weight(wanted) - wanted))

    def usable_families(self, codepoints, exclude=()):
        """Families with at least one file covering every code point."""
        found = []
        for family, items in sorted(self.families().items()):
            if family not in exclude and any(f.supports(codepoints) for f in items):
                found.append(family)
        return found

    def slogan_font(self, preferred_family, codepoints):
        """Font for a slogan: the name's family if it is safe, else a companion."""
        order = [preferred_family] if preferred_family not in DISPLAY_ONLY else []
        order += [f for f in SLOGAN_SAFE if f != preferred_family]
        for family in order:
            item = self.pick(family, 500, codepoints)
            if item:
                return item
        return None


@lru_cache(maxsize=4)
def _catalog_for(directories):
    return Catalog(directories)


def get_catalog():
    """Return the (cached) catalog for the configured font folders."""
    return _catalog_for(tuple(str(d) for d in settings.LOGO_FONT_DIRS))


def clear_catalog_cache():
    """Forget the cached catalog (call after fonts were added or removed)."""
    _catalog_for.cache_clear()
