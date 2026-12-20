"""Text-only layouts: wordmark, stacked, rules, dot accent, two-line."""
from logos.layouts import layout
from logos.layouts.context import E, Context, balanced_split, put_slogan
from logos.svg import Scene


@layout("wordmark", weights=(400, 500, 600, 700, 800, 900))
def wordmark(c: Context):
    """Name with the slogan tucked right underneath."""
    s = Scene()
    s.text(c.name, 0, 0, 1, c.name_color())
    if c.has_slogan:
        put_slogan(c, s, 0, c.name.height / 2 + 0.3 * E, c.name.width * c.rng.uniform(0.7, 1.0))
    return s


@layout("stacked", weights=(500, 600, 700, 800))
def stacked(c: Context):
    """Name, a thin accent rule, then the slogan."""
    s = Scene()
    s.text(c.name, 0, 0, 1, c.name_color())
    bottom = c.name.height / 2
    if c.has_slogan:
        rule_y = bottom + 0.3 * E
        rule_w = max(c.name.width * c.rng.uniform(0.25, 0.5), 0.9 * E)
        s.line(-rule_w / 2, rule_y, rule_w / 2, rule_y, c.pal.hex("accent"), 0.05 * E)
        put_slogan(c, s, 0, rule_y + 0.3 * E, c.name.width * c.rng.uniform(0.6, 0.95))
    else:
        rule_y = bottom + 0.35 * E
        s.line(-0.45 * E, rule_y, 0.45 * E, rule_y, c.pal.hex("accent"), 0.07 * E)
    return s


@layout("rules", weights=(400, 500, 600, 700))
def rules(c: Context):
    """Name flanked by two accent lines."""
    s = Scene()
    s.text(c.name, 0, 0, 1, c.pal.hex("ink"))
    half = c.name.width / 2 + 0.5 * E
    length = max(0.9 * E, min(c.name.width * 0.4, 1.8 * E))
    thickness = c.rng.choice([0.04, 0.06]) * E
    for side in (-1, 1):
        s.line(side * half, 0, side * (half + length), 0, c.pal.hex("accent"), thickness)
        if c.rng.random() < 0.5:
            s.circle(side * (half + length + 0.14 * E), 0, 0.07 * E, fill=c.pal.hex("accent"))
    if c.has_slogan:
        put_slogan(c, s, 0, c.name.height / 2 + 0.35 * E, c.name.width * c.rng.uniform(0.7, 1.0))
    return s


@layout("dot_accent", weights=(500, 600, 700, 800, 900), max_chars=22)
def dot_accent(c: Context):
    """Name followed by an accent-colored dot, like a full stop."""
    if c.wrapped:
        return wordmark(c)  # the dot belongs to the baseline of a single line
    s = Scene()
    baseline = s.text(c.name, 0, 0, 1, c.pal.hex("ink"))[4]
    radius = c.rng.choice([0.1, 0.13]) * E
    reach = c.name.width / 2 + 0.2 * E + radius
    end_x = -reach if c.rtl else reach
    s.circle(end_x, baseline - radius, radius, fill=c.pal.hex("accent"))
    if c.has_slogan:
        put_slogan(c, s, 0, c.name.height / 2 + 0.3 * E, c.name.width * c.rng.uniform(0.7, 1.0))
    return s


@layout("two_line", min_words=2, max_chars=44, weights=(500, 700, 800, 900))
def two_line(c: Context):
    """Two words stacked and justified to the same width, with weight contrast."""
    first, second = balanced_split(c.words)
    heavy, light = c.shape(first, 900), c.shape(second, c.rng.choice([300, 400, 500]))
    if not heavy.d or not light.d:
        return wordmark(c)
    width = max(heavy.width, light.width)
    s1 = min(width / heavy.width, 1.7)
    s2 = min(width / light.width, 1.7)
    c.name_scale = min(heavy.height * s1, light.height * s2) / max(c.name.height, 1)
    gap = 0.22 * E
    total = heavy.height * s1 + gap + light.height * s2
    top = -total / 2
    s = Scene()
    s.text(heavy, 0, top + heavy.height * s1 / 2, s1, c.pal.hex("ink"))
    second_color = c.pal.hex(c.rng.choice(["primary", "primary", "accent"]))
    s.text(light, 0, top + heavy.height * s1 + gap + light.height * s2 / 2, s2, second_color)
    if c.has_slogan:
        put_slogan(c, s, 0, total / 2 + 0.3 * E, width * c.rng.uniform(0.7, 1.0))
    return s
