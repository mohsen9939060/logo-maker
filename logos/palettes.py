"""Curated logo palettes. Colors are written as HSL and exported as hex for SVG.

Rules (verified by tests): ink/secondary text >= 4.5:1 on the background(s),
primary/accent shapes >= 3:1, on_primary text >= 4.5:1 on primary.
"""
import re
from dataclasses import dataclass


def hsl_to_rgb(h, s, l):
    """HSL (deg, %, %) to RGB floats 0..1."""
    s, l = s / 100, l / 100
    c = (1 - abs(2 * l - 1)) * s
    x = c * (1 - abs((h / 60) % 2 - 1))
    m = l - c / 2
    r, g, b = [(c, x, 0), (x, c, 0), (0, c, x), (0, x, c), (x, 0, c), (c, 0, x)][int(h // 60) % 6]
    return r + m, g + m, b + m


def to_hex(hsl):
    """Return '#rrggbb' for an (h, s, l) tuple."""
    return "#" + "".join(f"{round(v * 255):02x}" for v in hsl_to_rgb(*hsl))


def luminance(hsl):
    """WCAG relative luminance of an HSL color."""
    def lin(v):
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4

    r, g, b = (lin(v) for v in hsl_to_rgb(*hsl))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    """WCAG contrast ratio between two HSL tuples."""
    la, lb = luminance(a), luminance(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


@dataclass(frozen=True)
class Palette:
    """One logo color set (HSL tuples) with hex accessors."""

    key: str
    bg: tuple
    bg2: tuple
    ink: tuple
    primary: tuple
    secondary: tuple
    accent: tuple
    on_primary: tuple

    @property
    def dark(self):
        """True for dark backgrounds."""
        return self.bg[2] < 50

    def hex(self, role):
        """Hex string of a role: bg, bg2, ink, primary, secondary, accent, on_primary."""
        return to_hex(getattr(self, role))


def _p(key, *colors):
    return Palette(key, *colors)


# key, bg, bg2, ink, primary, secondary, accent, on_primary
PALETTES = (
    _p("porcelain_indigo", (220, 40, 97), (230, 50, 92), (232, 50, 16), (243, 70, 46), (232, 20, 34), (292, 65, 48), (0, 0, 100)),
    _p("ivory_gold", (44, 55, 96), (40, 50, 90), (30, 40, 14), (36, 80, 34), (30, 20, 30), (12, 70, 44), (44, 55, 96)),
    _p("sand_terracotta", (34, 50, 94), (28, 55, 88), (18, 45, 14), (16, 75, 38), (20, 25, 28), (168, 50, 30), (36, 60, 97)),
    _p("mint_fresh", (150, 45, 96), (165, 50, 90), (170, 55, 10), (168, 80, 25), (170, 25, 24), (28, 90, 40), (150, 40, 98)),
    _p("sky_blue", (205, 70, 96), (215, 75, 90), (215, 60, 14), (210, 85, 38), (215, 30, 28), (22, 95, 44), (0, 0, 100)),
    _p("blush_rose", (350, 70, 96), (10, 75, 91), (340, 50, 14), (340, 70, 40), (340, 25, 28), (24, 85, 40), (0, 0, 100)),
    _p("lavender", (265, 60, 97), (280, 60, 92), (265, 45, 16), (265, 55, 42), (265, 22, 30), (320, 70, 44), (0, 0, 100)),
    _p("lemon_navy", (54, 90, 92), (48, 92, 85), (225, 60, 14), (225, 70, 30), (225, 35, 24), (8, 80, 42), (54, 90, 95)),
    _p("peach_plum", (22, 90, 94), (12, 85, 88), (310, 45, 14), (310, 50, 32), (310, 25, 24), (8, 80, 40), (22, 90, 95)),
    _p("paper_mono", (0, 0, 97), (0, 0, 90), (0, 0, 10), (0, 0, 16), (0, 0, 28), (8, 75, 44), (0, 0, 98)),
    _p("olive_cream", (60, 40, 94), (70, 35, 86), (80, 40, 12), (82, 45, 24), (80, 22, 22), (28, 75, 38), (60, 40, 95)),
    _p("coral_teal", (18, 100, 97), (8, 95, 92), (190, 70, 12), (188, 85, 24), (190, 35, 22), (8, 85, 46), (18, 100, 97)),
    _p("zagros", (48, 60, 95), (40, 55, 88), (150, 70, 12), (150, 85, 22), (150, 30, 20), (2, 80, 42), (48, 60, 96)),
    _p("sage_clay", (100, 22, 94), (90, 25, 88), (110, 30, 12), (115, 30, 28), (110, 18, 24), (20, 60, 40), (100, 22, 95)),
    _p("arctic", (195, 60, 96), (200, 70, 91), (205, 70, 13), (200, 90, 32), (205, 35, 24), (260, 60, 48), (0, 0, 100)),
    _p("ruby_cream", (36, 45, 96), (30, 50, 90), (350, 55, 12), (352, 75, 34), (350, 28, 24), (36, 80, 36), (36, 45, 97)),
    _p("midnight_neon", (235, 45, 9), (250, 50, 15), (210, 40, 95), (160, 90, 52), (225, 25, 76), (320, 95, 66), (235, 45, 9)),
    _p("noir_gold", (30, 12, 8), (36, 18, 14), (42, 35, 92), (42, 75, 56), (38, 22, 74), (42, 90, 62), (30, 12, 8)),
    _p("forest_lime", (150, 40, 8), (160, 45, 14), (100, 35, 92), (90, 70, 55), (120, 20, 74), (52, 90, 60), (150, 40, 8)),
    _p("royal_violet", (262, 45, 11), (280, 50, 18), (270, 40, 95), (280, 80, 70), (265, 25, 78), (40, 95, 62), (262, 45, 10)),
    _p("burgundy_rose", (345, 50, 11), (355, 55, 18), (350, 40, 94), (350, 80, 70), (350, 25, 78), (36, 85, 62), (345, 50, 10)),
    _p("ocean_deep", (205, 70, 10), (215, 70, 17), (195, 40, 94), (190, 85, 56), (205, 25, 76), (42, 95, 62), (205, 70, 9)),
    _p("graphite_orange", (220, 10, 12), (220, 12, 19), (30, 20, 95), (24, 95, 58), (220, 10, 76), (48, 95, 58), (220, 10, 10)),
    _p("espresso_cream", (20, 35, 10), (25, 35, 16), (36, 45, 92), (30, 60, 60), (30, 25, 74), (14, 70, 60), (20, 35, 9)),
    _p("teal_night", (180, 60, 9), (190, 60, 15), (170, 40, 94), (165, 70, 52), (180, 25, 76), (30, 90, 62), (180, 60, 8)),
    _p("plum_pink", (300, 40, 10), (315, 45, 17), (320, 40, 95), (325, 85, 68), (310, 25, 78), (170, 70, 58), (300, 40, 9)),
    _p("slate_sky", (215, 18, 14), (220, 20, 20), (210, 30, 94), (205, 75, 64), (215, 18, 74), (30, 85, 64), (215, 18, 10)),
    _p("crimson_black", (0, 0, 7), (355, 30, 13), (0, 0, 96), (355, 80, 48), (0, 0, 76), (45, 90, 58), (0, 0, 98)),
)

BY_KEY = {p.key: p for p in PALETTES}


# ---------------------------------------------------------------- custom palettes
CUSTOM_KEY = "custom"
COLOR_ROLES = ("bg", "ink", "primary", "secondary", "accent")
_HEX6 = re.compile(r"^[0-9a-f]{6}$")


def rgb_to_hsl(r, g, b):
    """RGB floats 0..1 to (h degrees, s percent, l percent)."""
    hi, lo = max(r, g, b), min(r, g, b)
    light = (hi + lo) / 2
    if hi == lo:
        return 0.0, 0.0, light * 100
    delta = hi - lo
    sat = delta / (1 - abs(2 * light - 1))
    if hi == r:
        hue = ((g - b) / delta) % 6
    elif hi == g:
        hue = (b - r) / delta + 2
    else:
        hue = (r - g) / delta + 4
    return hue * 60, sat * 100, light * 100


def from_hex(value):
    """'#rrggbb' or 'rrggbb' to an (h, s, l) tuple; raises ValueError for anything else."""
    value = (value or "").strip().lstrip("#").lower()
    if not _HEX6.match(value):
        raise ValueError("not a 6-digit hex color")
    return rgb_to_hsl(*(int(value[i:i + 2], 16) / 255 for i in (0, 2, 4)))


def parse_colors(colors):
    """'bg-ink-primary-secondary-accent' (six hex digits each) to {role: hsl}."""
    parts = (colors or "").lower().split("-")
    if len(parts) != len(COLOR_ROLES):
        raise ValueError("expected five colors")
    return {role: from_hex(part) for role, part in zip(COLOR_ROLES, parts)}


def colors_string(palette):
    """The 'bg-ink-primary-secondary-accent' form of a palette's colors."""
    return "-".join(palette.hex(role).lstrip("#") for role in COLOR_ROLES)


def custom(colors):
    """Palette built from five user colors; the text color on filled shapes is chosen automatically."""
    c = parse_colors(colors)
    on_primary = max(((0, 0, 100), (0, 0, 8)), key=lambda option: contrast(option, c["primary"]))
    return Palette(CUSTOM_KEY, c["bg"], c["bg"], c["ink"], c["primary"], c["secondary"], c["accent"], on_primary)


def resolve(key, colors=""):
    """The Palette for a spec: a curated one by key, or the custom one from ``colors``."""
    return custom(colors) if key == CUSTOM_KEY else BY_KEY[key]


def contrast_warnings(palette):
    """Names of readability problems (text on background, shapes on background)."""
    problems = []
    if contrast(palette.ink, palette.bg) < 4.5:
        problems.append("ink")
    if contrast(palette.secondary, palette.bg) < 4.5:
        problems.append("secondary")
    if contrast(palette.primary, palette.bg) < 3:
        problems.append("primary")
    if contrast(palette.accent, palette.bg) < 3:
        problems.append("accent")
    return problems
