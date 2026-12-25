"""Logo specs, rendering and the diverse batch generator."""
import itertools
import random
from collections import OrderedDict
from dataclasses import dataclass, replace

from logos import fonts as fontlib, icons, palettes, shaping, svg, symbols, text as textlib
from logos.frames import FRAMES
from logos.marks import MARKS
from logos.layouts import REGISTRY
from logos.layouts.context import Context

BATCH_SIZE = 48
MAX_PAGE = 20
BG_MODES = ("solid", "gradient", "none")
SYMBOL_MODES = ("mix", "only", "none")
FONT_SOURCES = ("all", "mine")
ABSTRACT = "abstract"
MIN_NAME_PX, MIN_SLOGAN_PX = 30.0, 12.0  # quality gate, measured on the 800x600 tile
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


class NoUserFontsError(LogoError):
    """"Only my fonts" was requested but the user has no enabled fonts of their own."""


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
    symbol: str = ""  # "icon:<name>" or "mark:<key>", only for symbol layouts
    frame: str = ""  # frame kind around an icon ("" = none)
    sstyle: str = "line"  # line | duotone | solid
    colors: str = ""  # custom palette: "bg-ink-primary-secondary-accent" (six hex digits each)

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
            symbol=params.get("symbol", ""), frame=params.get("frame", ""), sstyle=params.get("sstyle", "line"),
            colors=params.get("colors", ""),
        )
    except (KeyError, ValueError) as exc:
        raise SpecError("missing or malformed parameter") from exc
    if spec.layout not in REGISTRY:
        raise SpecError("unknown layout or palette")
    if spec.palette == palettes.CUSTOM_KEY:
        try:
            palettes.parse_colors(spec.colors)
        except ValueError as exc:
            raise SpecError("invalid custom colors") from exc
    elif spec.palette not in palettes.BY_KEY or spec.colors:
        raise SpecError("unknown layout or palette")
    if spec.bg not in BG_MODES or spec.case not in CASES:
        raise SpecError("unknown background or case")
    if not (100 <= spec.weight <= 900 and 0 <= spec.tracking <= 60 and 0 <= spec.seed < 10 ** 9):
        raise SpecError("parameter out of range")
    try:
        if spec.symbol:
            symbols.parse_ref(spec.symbol)
        symbols.validate_frame_style(spec.frame, spec.sstyle)
    except symbols.SymbolError as exc:
        raise SpecError(str(exc)) from exc
    if REGISTRY[spec.layout].needs_symbol and not spec.symbol:
        raise SpecError("this layout needs a symbol")
    return spec


def _apply_case(value, case):
    return {"upper": value.upper(), "lower": value.lower()}.get(case, value)


def _tracked(text_value, case, tracking):
    """Tracking only applies to Latin text."""
    return 0.0 if textlib.has_arabic_script(text_value) else tracking / 100


def build_scene(spec, name, slogan=""):
    """Run the layout of ``spec``; return (scene, palette, context)."""
    catalog = fontlib.get_catalog()
    font = catalog.get(spec.font)
    if font is None:
        raise SpecError("unknown font")
    name_t = _apply_case(name, spec.case)
    if not font.supports(textlib.required_codepoints(name_t)):
        raise SpecError("font does not cover the text")
    pal = palettes.resolve(spec.palette, spec.colors)
    tracking = _tracked(name_t, spec.case, spec.tracking)
    drawn_name = textlib.wrap_name(name_t)
    name_path = shaping.shape(font, drawn_name, spec.weight, tracking)

    slogan_path = shaping.EMPTY
    if slogan:
        slogan_t = slogan.upper() if spec.case == "upper" else slogan
        sfont = catalog.slogan_font(font.family, textlib.required_codepoints(slogan_t))
        if sfont is not None:
            s_tracking = 0.0 if textlib.has_arabic_script(slogan_t) else (0.16 if spec.case == "upper" else 0.04)
            slogan_path = shaping.shape(sfont, slogan_t, 500, s_tracking)

    plan = None
    if spec.symbol:
        plan = symbols.SymbolPlan(symbols.parse_ref(spec.symbol), spec.frame, spec.sstyle, pal, spec.weight, spec.seed)
    info = REGISTRY[spec.layout]
    if info.needs_symbol and plan is None:
        raise SpecError("this layout needs a symbol")
    ctx = Context(
        name=name_path, slogan=slogan_path, pal=pal, rng=random.Random(spec.seed),
        rtl=textlib.is_rtl(name), raw_name=name_t,
        shape=lambda value, weight=None: shaping.shape(font, value, weight or spec.weight, tracking),
        words=textlib.words(name_t), wrapped="\n" in drawn_name, symbol=plan,
    )
    return info.func(ctx), pal, ctx


def render_svg(spec, name, slogan="", canvas="tile"):
    """Draw one logo as an SVG document string."""
    scene, pal, _ctx = build_scene(spec, name, slogan)
    return svg.compose(scene, pal, spec.bg, name, canvas)


def passes_quality(scene, ctx):
    """True if the logo would look good: readable name/slogan, sane proportions."""
    w, h = scene.width, scene.height
    if w <= 0 or h <= 0 or w / h > 5.5 or h / w > 2.2:
        return False
    scale = min(svg.TILE_INNER_W / w, svg.TILE_INNER_H / h)
    if ctx.name.height * ctx.name_scale * scale < MIN_NAME_PX:
        return False
    if ctx.has_slogan and ctx.slogan.height * ctx.slogan_scale_used * scale < MIN_SLOGAN_PX:
        return False
    return True


class _SvgCache:
    """Small LRU of rendered SVG strings, filled by generate() and reused by /logo.svg."""

    def __init__(self, size=1024):
        self.size, self.items = size, OrderedDict()

    def get(self, key):
        if key in self.items:
            self.items.move_to_end(key)
            return self.items[key]
        return None

    def put(self, key, value):
        self.items[key] = value
        self.items.move_to_end(key)
        while len(self.items) > self.size:
            self.items.popitem(last=False)


_SVG_CACHE = _SvgCache()


def render_cached(spec, name, slogan, canvas="tile"):
    """Memoized render_svg (specs are hashable)."""
    key = (spec, name, slogan, canvas)
    svg_text = _SVG_CACHE.get(key)
    if svg_text is None:
        svg_text = render_svg(spec, name, slogan, canvas)
        _SVG_CACHE.put(key, svg_text)
    return svg_text


def _cycle(items, rng):
    """Endless shuffled cycle: every item is used before any repeats."""
    pool = []
    while True:
        if not pool:
            pool = list(items)
            rng.shuffle(pool)
        yield pool.pop()


ICON_ONLY_LAYOUTS = frozenset({"symbol_stamp", "symbol_behind"})  # need a plain icon, no abstract mark


def _layout_fits(name, key):
    """True if the name satisfies the layout's word/length constraints."""
    info = REGISTRY[key]
    return len(textlib.words(name)) >= info.min_words and textlib.longest_line(name) <= info.max_chars


def _eligible_layouts(name, symbol_mode, has_icons=True):
    """Layout keys allowed for this name and symbol mode (symbol layouts weigh double in 'mix')."""
    words = len(textlib.words(name))
    width = textlib.longest_line(name)
    keys = [
        key for key, info in sorted(REGISTRY.items())
        if words >= info.min_words and width <= info.max_chars
    ]
    plain = [k for k in keys if not REGISTRY[k].needs_symbol]
    symbolic = [k for k in keys if REGISTRY[k].needs_symbol and (has_icons or k not in ICON_ONLY_LAYOUTS)]
    if symbol_mode == "none":
        return plain
    if symbol_mode == "only":
        return symbolic
    return plain + symbolic * 2


def _symbol_pools(category):
    """Return (icon names, mark keys) allowed for a category filter ('' = all)."""
    if category == ABSTRACT:
        return [], list(MARKS)
    if category:
        return [i.name for i in icons.in_category(category)], []
    return [i.name for i in icons.all_icons()], list(MARKS)


def _related_icons(name, slogan, allowed):
    """Icons matching the brand name first, then ones matching the slogan."""
    if not allowed:
        return []
    from_name = icons.relevant(name, allowed)
    from_slogan = [n for n in icons.relevant(slogan, allowed) if n not in from_name]
    return (from_name + from_slogan)[:6]


def valid_category(category):
    """True for '' (all), 'abstract' or an icon category."""
    return category in ("", ABSTRACT) or category in icons.categories()


def _pick_symbol(rng, layout, icon_cycle, mark_cycle, related, fixed=""):
    """Choose (symbol ref, frame, style) for one symbolic logo.

    Icons related to the brand words are preferred (70%); abstract marks fill in.
    """
    icon_only = layout in ICON_ONLY_LAYOUTS
    if fixed:  # the user locked the symbol: keep it, vary only frame and style
        if fixed.startswith("mark:"):
            return fixed, "", rng.choice(["duotone", "duotone", "line"])
        frame = "" if icon_only else rng.choice([""] * 3 + list(FRAMES))
        style = rng.choice(["solid", "line", "duotone"]) if frame else rng.choice(["line", "duotone"])
        return fixed, frame, style
    use_mark = mark_cycle is not None and not icon_only and (icon_cycle is None or rng.random() < 0.3)
    if use_mark:
        return f"mark:{next(mark_cycle)}", "", rng.choice(["duotone", "duotone", "duotone", "line"])
    name = rng.choice(related) if related and rng.random() < 0.7 else next(icon_cycle)
    if icon_only:
        return f"icon:{name}", "", rng.choice(["line", "duotone"])
    frame = rng.choice([""] * 3 + list(FRAMES))
    style = rng.choice(["solid", "solid", "line", "duotone"]) if frame else rng.choice(["line", "duotone"])
    if style == "duotone" and not frame and not icons.get(name).fd:
        style = "line"  # no closed shapes to tint: duotone would equal line
    return f"icon:{name}", frame, style


def generate(name, slogan="", page=0, count=BATCH_SIZE, symbol_mode="mix", category="", fonts_source="all", lock=None):
    """Return ``count`` varied LogoSpecs for ``name``; deterministic for equal arguments.

    ``lock`` pins attributes (keys: layout, family, palette, colors, symbol); the rest still varies.
    """
    lock = lock or {}
    catalog = fontlib.get_catalog()
    if not catalog.enabled_count():
        raise NoFontsError()
    origin = "user" if fonts_source == "mine" else None
    if origin and not catalog.has_user_fonts():
        raise NoUserFontsError()
    name_cp = textlib.required_codepoints(name)
    families = catalog.usable_families(name_cp, origin=origin)
    if not families:
        raise NoCoverageError(sorted(chr(c) for c in name_cp - catalog.covered_codepoints(origin)))
    symbol_mode = symbol_mode if symbol_mode in SYMBOL_MODES else "mix"
    rng = random.Random(f"{name}|{slogan}|{page}|{symbol_mode}|{category}|{origin}|{sorted(lock.items())}")
    arabic = textlib.has_arabic_script(name)
    icon_names, mark_keys = _symbol_pools(category)
    layout_cycle = _cycle(_eligible_layouts(name, symbol_mode, bool(icon_names)), rng)
    if lock.get("layout") in REGISTRY and _layout_fits(name, lock["layout"]):
        layout_cycle = itertools.repeat(lock["layout"])
    family_cycle = _cycle(families, rng)
    if lock.get("family") in families:
        family_cycle = itertools.repeat(lock["family"])
    palette_cycle = _cycle([p.key for p in palettes.PALETTES], rng)
    custom_colors = lock.get("colors", "") if lock.get("palette") == palettes.CUSTOM_KEY else ""
    if lock.get("palette") in palettes.BY_KEY or custom_colors:
        palette_cycle = itertools.repeat(lock["palette"])
    soft_variety = not lock.get("layout") and not lock.get("family")
    related = _related_icons(name, slogan, set(icon_names))
    icon_cycle = _cycle(icon_names, rng) if icon_names else None
    mark_cycle = _cycle(mark_keys, rng) if mark_keys else None
    specs, seen, done = [], set(), set()
    attempts = 0
    while len(specs) < count and attempts < count * 25:
        attempts += 1
        key, family, pal = next(layout_cycle), next(family_cycle), next(palette_cycle)
        info = REGISTRY[key]
        case = "as_is" if arabic else rng.choice(["upper", "upper", "as_is", "lower"])
        cp = textlib.required_codepoints(_apply_case(name, case))
        wanted = rng.choice(info.weights)
        font = catalog.pick(family, wanted, cp)
        if font is None or (soft_variety and (key, font.family) in seen and attempts < count * 12):
            continue
        tracking = 0 if arabic else (rng.choice([8, 12, 18, 24]) if case == "upper" else rng.choice([0, 2, 4]))
        has_gradient = pal != palettes.CUSTOM_KEY and palettes.BY_KEY[pal].bg2 != palettes.BY_KEY[pal].bg
        bg = "gradient" if has_gradient and rng.random() < 0.4 else "solid"
        symbol, frame, sstyle = ("", "", "line")
        if info.needs_symbol:
            symbol, frame, sstyle = _pick_symbol(rng, key, icon_cycle, mark_cycle, related, lock.get("symbol", ""))
        spec = LogoSpec(
            layout=key, font=font.key, weight=font.effective_weight(wanted), palette=pal,
            bg=bg, seed=rng.randrange(10 ** 6), case=case, tracking=tracking,
            symbol=symbol, frame=frame, sstyle=sstyle, colors=custom_colors if pal == palettes.CUSTOM_KEY else "",
        )
        if spec in done:
            continue
        try:
            scene, _pal, ctx = build_scene(spec, name, slogan)
        except SpecError:
            continue
        if not passes_quality(scene, ctx):
            continue
        _SVG_CACHE.put((spec, name, slogan, "tile"), svg.compose(scene, _pal, spec.bg, name, "tile"))
        seen.add((key, font.family))
        done.add(spec)
        specs.append(spec)
    return specs


LOCK_KINDS = ("layout", "palette", "font", "symbol")


def similar(name, slogan, base, kind, page=0, count=BATCH_SIZE):
    """Logos like ``base`` that keep one attribute (``kind``) and vary the rest."""
    if kind not in LOCK_KINDS:
        raise SpecError("unknown lock")
    catalog = fontlib.get_catalog()
    lock, mode = {}, "mix"
    if kind == "layout":
        lock["layout"] = base.layout
        mode = "only" if REGISTRY[base.layout].needs_symbol else "mix"
    elif kind == "palette":
        lock["palette"], lock["colors"] = base.palette, base.colors
    elif kind == "font":
        font = catalog.get(base.font)
        if font is not None:
            lock["family"] = font.family
    elif kind == "symbol" and base.symbol:
        lock["symbol"], mode = base.symbol, "only"
    return [spec for spec in generate(name, slogan, page, count, symbol_mode=mode, lock=lock) if spec != base]


GROUPS = ("layout", "type", "colors", "symbol", "look")
_GROUP_FIELDS = {
    "layout": ("layout", "seed"), "type": ("font", "weight", "case", "tracking"),
    "colors": ("palette", "colors", "bg"), "symbol": ("symbol",), "look": ("frame", "sstyle"),
}


@dataclass(frozen=True)
class Hybrid:
    """A spec built from two parents; ``sources`` maps each group to 'A' or 'B'."""

    spec: LogoSpec
    sources: tuple


def hybrids(a, b, name, slogan=""):
    """Mix two specs group by group (layout, type, colors, symbol, look): up to 30 new logos, text from A."""
    catalog = fontlib.get_catalog()
    arabic = textlib.has_arabic_script(name)
    result, seen = [], {a, b}
    for mask in range(1, 2 ** len(GROUPS) - 1):
        fields, sources = {}, []
        for index, group in enumerate(GROUPS):
            parent = b if mask >> index & 1 else a
            sources.append("B" if mask >> index & 1 else "A")
            fields.update({f: getattr(parent, f) for f in _GROUP_FIELDS[group]})
        info = REGISTRY[fields["layout"]]
        if info.needs_symbol and not fields["symbol"]:
            donor = a if a.symbol else b
            if not donor.symbol:
                continue
            fields.update(symbol=donor.symbol, frame=donor.frame, sstyle=donor.sstyle)
        if not info.needs_symbol:
            fields.update(symbol="", frame="", sstyle="line")
        elif fields["symbol"].startswith("mark:"):
            fields["frame"] = ""
            if fields["layout"] in ICON_ONLY_LAYOUTS:
                continue
        elif fields["layout"] in ICON_ONLY_LAYOUTS:
            fields["frame"] = ""
        if arabic:
            fields.update(case="as_is", tracking=0)
        font = catalog.get(fields["font"])
        if font is None or not font.supports(textlib.required_codepoints(_apply_case(name, fields["case"]))):
            continue
        if fields["palette"] != palettes.CUSTOM_KEY:
            fields["colors"] = ""
        spec = LogoSpec(**fields)
        if spec in seen:
            continue
        try:
            scene, _pal, ctx = build_scene(spec, name, slogan)
        except SpecError:
            continue
        if not passes_quality(scene, ctx):
            continue
        seen.add(spec)
        result.append(Hybrid(spec, tuple(sources)))
    return result


def replace_seed(spec, seed):
    """Copy of ``spec`` with another layout seed (changes the small random details)."""
    return replace(spec, seed=seed)


def with_background(spec, bg):
    """Copy of ``spec`` with another background mode."""
    return replace(spec, bg=bg)
