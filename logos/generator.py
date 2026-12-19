"""Logo specs, rendering and the diverse batch generator."""
import random
from dataclasses import dataclass, replace
from functools import lru_cache

from logos import fonts as fontlib, palettes, shaping, svg, text as textlib
from logos.layouts import REGISTRY
from logos.layouts.context import Context

BATCH_SIZE = 48
MAX_PAGE = 20
BG_MODES = ("solid", "gradient", "none")
CASES = ("as_is", "upper", "lower")


class LogoError(Exception):
    """Base class for engine errors shown to the user."""


class NoFontsError(LogoError):
    """No font files were found (the fonts were not downloaded yet)."""


class NoCoverageError(LogoError):
    """No installed font contains all characters of the text."""

    def __init__(self, missing):
        super().__init__("no font covers all characters")
        self.missing = missing


class SpecError(LogoError):
    """A logo spec (from a URL) is invalid."""


@dataclass(frozen=True)
class LogoSpec:
    """Everything needed to redraw one logo (besides the text itself)."""

    layout: str
    font: str  # catalog key
    weight: int
    palette: str
    bg: str
    seed: int
    case: str = "as_is"
    tracking: int = 0  # hundredths of an em, Latin only

    def to_params(self):
        """Flat string dict for URLs."""
        return {k: str(v) for k, v in self.__dict__.items()}


def spec_from_params(params):
    """Validate untrusted URL parameters and build a LogoSpec."""
    try:
        spec = LogoSpec(
            layout=params["layout"], font=params["font"], weight=int(params["weight"]),
            palette=params["palette"], bg=params.get("bg", "solid"), seed=int(params["seed"]),
            case=params.get("case", "as_is"), tracking=int(params.get("tracking", 0)),
        )
    except (KeyError, ValueError) as exc:
        raise SpecError("missing or malformed parameter") from exc
    if spec.layout not in REGISTRY or spec.palette not in palettes.BY_KEY:
        raise SpecError("unknown layout or palette")
    if spec.bg not in BG_MODES or spec.case not in CASES:
        raise SpecError("unknown background or case")
    if not (100 <= spec.weight <= 900 and 0 <= spec.tracking <= 60 and 0 <= spec.seed < 10 ** 9):
        raise SpecError("parameter out of range")
    return spec


def _apply_case(value, case):
    return {"upper": value.upper(), "lower": value.lower()}.get(case, value)


def _tracked(text_value, case, tracking):
    """Tracking only applies to Latin text."""
    return 0.0 if textlib.has_arabic_script(text_value) else tracking / 100


def render_svg(spec, name, slogan="", canvas="tile"):
    """Draw one logo as an SVG document string."""
    catalog = fontlib.get_catalog()
    font = catalog.get(spec.font)
    if font is None:
        raise SpecError("unknown font")
    name_t = _apply_case(name, spec.case)
    if not font.supports(textlib.required_codepoints(name_t)):
        raise SpecError("font does not cover the text")
    pal = palettes.BY_KEY[spec.palette]
    tracking = _tracked(name_t, spec.case, spec.tracking)
    name_path = shaping.shape(font, textlib.wrap_name(name_t), spec.weight, tracking)

    slogan_path = shaping.EMPTY
    if slogan:
        slogan_t = slogan.upper() if spec.case == "upper" else slogan
        sfont = catalog.slogan_font(font.family, textlib.required_codepoints(slogan_t))
        if sfont is not None:
            s_tracking = 0.0 if textlib.has_arabic_script(slogan_t) else (0.16 if spec.case == "upper" else 0.04)
            slogan_path = shaping.shape(sfont, slogan_t, 500, s_tracking)

    drawn_name = textlib.wrap_name(name_t)
    ctx = Context(
        name=name_path, slogan=slogan_path, pal=pal, rng=random.Random(spec.seed),
        rtl=textlib.is_rtl(name), raw_name=name_t,
        shape=lambda value, weight=None: shaping.shape(font, value, weight or spec.weight, tracking),
        words=textlib.words(name_t), wrapped="\n" in drawn_name,
    )
    scene = REGISTRY[spec.layout].func(ctx)
    return svg.compose(scene, pal, spec.bg, name, canvas)


@lru_cache(maxsize=512)
def render_cached(spec, name, slogan, canvas="tile"):
    """Memoized render_svg (specs are hashable)."""
    return render_svg(spec, name, slogan, canvas)


def _cycle(items, rng):
    """Endless shuffled cycle: every item is used before any repeats."""
    pool = []
    while True:
        if not pool:
            pool = list(items)
            rng.shuffle(pool)
        yield pool.pop()


def _eligible_layouts(name):
    words = len(textlib.words(name))
    width = textlib.longest_line(name)
    return [
        key for key, info in sorted(REGISTRY.items())
        if words >= info.min_words and width <= info.max_chars
    ]


def generate(name, slogan="", page=0, count=BATCH_SIZE):
    """Return ``count`` varied LogoSpecs for ``name``; deterministic per (name, slogan, page)."""
    catalog = fontlib.get_catalog()
    if not len(catalog):
        raise NoFontsError()
    name_cp = textlib.required_codepoints(name)
    families = catalog.usable_families(name_cp)
    if not families:
        covered = set().union(*(f.coverage for f in catalog.files.values()))
        raise NoCoverageError(sorted(chr(c) for c in name_cp - covered))
    rng = random.Random(f"{name}|{slogan}|{page}")
    arabic = textlib.has_arabic_script(name)
    layout_cycle = _cycle(_eligible_layouts(name), rng)
    family_cycle = _cycle(families, rng)
    palette_cycle = _cycle([p.key for p in palettes.PALETTES], rng)
    specs, seen = [], set()
    attempts = 0
    while len(specs) < count and attempts < count * 12:
        attempts += 1
        key, family, pal = next(layout_cycle), next(family_cycle), next(palette_cycle)
        info = REGISTRY[key]
        case = "as_is" if arabic else rng.choice(["upper", "upper", "as_is", "lower"])
        cp = textlib.required_codepoints(_apply_case(name, case))
        wanted = rng.choice(info.weights)
        font = catalog.pick(family, wanted, cp)
        if font is None or (key, font.family) in seen and attempts < count * 6:
            continue
        seen.add((key, font.family))
        tracking = 0 if arabic else (rng.choice([8, 12, 18, 24]) if case == "upper" else rng.choice([0, 2, 4]))
        has_gradient = palettes.BY_KEY[pal].bg2 != palettes.BY_KEY[pal].bg
        bg = "gradient" if has_gradient and rng.random() < 0.4 else "solid"
        specs.append(LogoSpec(
            layout=key, font=font.key, weight=font.effective_weight(wanted), palette=pal,
            bg=bg, seed=rng.randrange(10 ** 6), case=case, tracking=tracking,
        ))
    return specs


def with_background(spec, bg):
    """Copy of ``spec`` with another background mode."""
    return replace(spec, bg=bg)
