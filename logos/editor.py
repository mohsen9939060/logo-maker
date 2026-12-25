"""Editor logic: validate query parameters into a spec and prepare the option lists of the form."""
from dataclasses import dataclass

from logos import fonts as fontlib, generator, icons, palettes, text as textlib
from logos.frames import FRAMES
from logos.layouts import REGISTRY
from logos.marks import MARKS
from logos.symbols import STYLES

SPEC_FIELDS = (
    "layout", "font", "weight", "palette", "bg", "seed", "case", "tracking", "symbol", "frame", "sstyle", "colors",
)
TRACKINGS = (0, 4, 8, 12, 16, 20, 24, 32, 40)
CASES = ("as_is", "upper", "lower")


@dataclass
class EditorState:
    """A validated spec together with the (cleaned) text it is drawn for."""

    name: str
    slogan: str
    spec: generator.LogoSpec
    palette: palettes.Palette


def _int(value, default):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def default_symbol(name, slogan):
    """A fitting first symbol: the best related icon, else an abstract mark."""
    related = icons.relevant(f"{name} {slogan}")
    return f"icon:{related[0]}" if related else "mark:petals"


def parse(params):
    """Build an EditorState from query/form parameters; raises SpecError when unusable."""
    name = textlib.clean(params.get("name"), textlib.MAX_NAME_LEN)
    slogan = textlib.clean(params.get("slogan"), textlib.MAX_SLOGAN_LEN)
    if not name:
        raise generator.SpecError("name is required")
    data = {key: params[key] for key in SPEC_FIELDS if key in params}
    data.setdefault("bg", "solid")
    data.setdefault("seed", "1")
    if textlib.has_arabic_script(name):
        data["case"], data["tracking"] = "as_is", "0"
    catalog = fontlib.get_catalog()
    if params.get("family"):  # the editor picks a family + weight; map it to a catalog file
        codes = textlib.required_codepoints(generator._apply_case(name, data.get("case", "as_is")))
        wanted = _int(params.get("weight"), _int(data.get("weight"), 400))
        font = catalog.pick(params["family"], wanted, codes)
        if font is None:
            raise generator.SpecError("font does not cover the text")
        data["font"], data["weight"] = font.key, str(font.effective_weight(wanted))
    try:
        current = palettes.resolve(data.get("palette", ""), data.get("colors", ""))
    except (KeyError, ValueError) as exc:
        raise generator.SpecError("unknown palette") from exc
    submitted = [params.get(f"c_{role}") for role in palettes.COLOR_ROLES]
    if all(submitted):  # color pickers: any change away from the palette makes it custom
        try:
            parsed = [palettes.to_hex(palettes.from_hex(value)) for value in submitted]
        except ValueError as exc:
            raise generator.SpecError("invalid color") from exc
        if data.get("palette") == palettes.CUSTOM_KEY or parsed != [current.hex(r) for r in palettes.COLOR_ROLES]:
            data["palette"], data["colors"] = palettes.CUSTOM_KEY, "-".join(value.lstrip("#") for value in parsed)
    layout = data.get("layout")
    if layout in REGISTRY and REGISTRY[layout].needs_symbol and not data.get("symbol"):
        data["symbol"] = default_symbol(name, slogan)
    spec = generator.spec_from_params(data)
    return EditorState(name, slogan, spec, palettes.resolve(spec.palette, spec.colors))


def _option(value, selected, **extra):
    return {"value": value, "selected": selected, **extra}


def build_options(state, catalog):
    """Everything the editor template needs to draw its controls."""
    spec, name = state.spec, state.name
    arabic = textlib.has_arabic_script(name)
    codes = textlib.required_codepoints(generator._apply_case(name, spec.case))
    current_font = catalog.get(spec.font)
    current_family = current_font.family if current_font else ""

    layouts = []
    for key in sorted(REGISTRY, key=lambda k: (REGISTRY[k].needs_symbol, k)):
        fits = generator._layout_fits(name, key)
        layouts.append(_option(key, key == spec.layout, label_key=f"layout.{key}",
                               group="symbol" if REGISTRY[key].needs_symbol else "text",
                               disabled=not fits and key != spec.layout))

    families = catalog.usable_families(codes)
    if current_family and current_family not in families:
        families.append(current_family)
    family_options = []
    for family in families:
        files = catalog.families()[family]
        family_options.append(_option(family, family == current_family, label=files[0].name, user=files[0].is_user))

    files = catalog.families().get(current_family, [])
    variable = next((f for f in files if f.is_variable), None)
    if variable:
        weights = [w for w in range(100, 901, 100) if variable.wght_range[0] <= w <= variable.wght_range[1]]
    else:
        weights = sorted({f.weight for f in files})
    weight_options = [_option(w, w == spec.weight) for w in weights or [spec.weight]]

    trackings = sorted(set(TRACKINGS) | {spec.tracking})
    pal_options = [
        _option(p.key, p.key == spec.palette, label=p.key.replace("_", " "),
                bg=p.hex("bg"), primary=p.hex("primary"), accent=p.hex("accent"), gradient=p.bg2 != p.bg)
        for p in palettes.PALETTES
    ]
    pal = state.palette
    pal_options.append(_option(palettes.CUSTOM_KEY, spec.palette == palettes.CUSTOM_KEY, label_key="edit.palette.custom",
                               bg=pal.hex("bg"), primary=pal.hex("primary"), accent=pal.hex("accent"), gradient=False))
    gradient_ok = spec.palette != palettes.CUSTOM_KEY and pal.bg2 != pal.bg

    symbol_groups = [
        {"label_key": "edit.symbol.none", "options": [_option("", not spec.symbol, label_key="edit.symbol.none")]},
        {"label_key": "category.abstract", "options": [
            _option(f"mark:{k}", spec.symbol == f"mark:{k}", label_key=f"mark.{k}") for k in MARKS]},
    ]
    for category in icons.categories():
        symbol_groups.append({"label_key": f"category.{category}", "options": [
            _option(f"icon:{i.name}", spec.symbol == f"icon:{i.name}", label=i.name) for i in icons.in_category(category)]})

    return {
        "layouts": layouts, "families": family_options, "weights": weight_options,
        "cases": [_option(c, c == spec.case, label_key=f"case.{c}") for c in CASES],
        "trackings": [_option(t, t == spec.tracking) for t in trackings],
        "palettes": pal_options,
        "backgrounds": [
            _option(b, b == spec.bg, label_key=f"bg.{b}", disabled=(b == "gradient" and not gradient_ok and spec.bg != b))
            for b in generator.BG_MODES],
        "symbol_groups": symbol_groups,
        "frames": [_option("", not spec.frame, label_key="edit.frame.none")] + [
            _option(f, f == spec.frame, label_key=f"frame.{f}") for f in FRAMES],
        "styles": [_option(s, s == spec.sstyle, label_key=f"style.{s}") for s in STYLES],
        "colors": [{"role": r, "label_key": f"color.{r}", "name": f"c_{r}", "value": pal.hex(r)} for r in palettes.COLOR_ROLES],
        "warnings": [f"edit.warn.{role}" for role in palettes.contrast_warnings(pal)],
        "arabic": arabic,
        "needs_symbol": REGISTRY[spec.layout].needs_symbol,
    }
