"""Layouts that combine a symbol (icon or abstract mark) with the name."""
from logos.layouts import layout
from logos.layouts.context import E, Context, put_slogan
from logos.svg import Scene


def _block(c: Context, slogan_width_factor=1.0):
    """Height of the name (+ slogan) block and the slogan scale used."""
    height, scale = c.name.height, 0.0
    if c.has_slogan:
        scale = c.slogan_scale(c.name.width * slogan_width_factor)
        height += 0.3 * E + c.slogan.height * scale
    return height, scale


@layout("symbol_left", needs_symbol=True, weights=(500, 600, 700, 800), max_chars=28)
def symbol_left(c: Context):
    """Symbol beside the name; mirrored for right-to-left text."""
    s = Scene()
    block_h, _ = _block(c, c.rng.uniform(0.7, 1.0))
    size = max(1.7 * E, block_h * 1.25)
    sign, top = c.sign, -block_h / 2
    c.symbol.draw(s, sign * size / 2, 0, size)
    text_x = sign * (size + 0.5 * E)
    s.text(c.name, text_x, top + c.name.height / 2, 1, c.pal.hex("ink"), c.start)
    if c.has_slogan:
        put_slogan(c, s, text_x, top + c.name.height + 0.3 * E, c.name.width * 0.9, c.start)
    return s


@layout("symbol_top", needs_symbol=True, weights=(500, 600, 700, 800), max_chars=28)
def symbol_top(c: Context):
    """Symbol above a centered name."""
    s = Scene()
    size = max(1.7 * E, min(c.name.width * 0.3, 2.8 * E))
    gap = 0.5 * E
    slogan_h = 0.3 * E + c.slogan.height * c.slogan_scale(c.name.width * 0.85) if c.has_slogan else 0
    top = -(size + gap + c.name.height + slogan_h) / 2
    c.symbol.draw(s, 0, top + size / 2, size)
    name_y = top + size + gap + c.name.height / 2
    s.text(c.name, 0, name_y, 1, c.pal.hex("ink"))
    if c.has_slogan:
        put_slogan(c, s, 0, name_y + c.name.height / 2 + 0.3 * E, c.name.width * 0.85)
    return s


@layout("symbol_divider", needs_symbol=True, weights=(400, 500, 600, 700), max_chars=30)
def symbol_divider(c: Context):
    """Symbol, a thin divider line, then name and slogan."""
    s = Scene()
    block_h, _ = _block(c, 0.9)
    size = max(1.5 * E, block_h * 1.1)
    sign, top = c.sign, -block_h / 2
    c.symbol.draw(s, sign * size / 2, 0, size)
    line_x = sign * (size + 0.4 * E)
    s.line(line_x, -block_h * 0.62, line_x, block_h * 0.62, c.pal.hex("accent"), 0.035 * E)
    text_x = sign * (size + 0.8 * E)
    s.text(c.name, text_x, top + c.name.height / 2, 1, c.pal.hex("ink"), c.start)
    if c.has_slogan:
        put_slogan(c, s, text_x, top + c.name.height + 0.3 * E, c.name.width * 0.9, c.start)
    return s


@layout("symbol_emblem", needs_symbol=True, weights=(500, 600, 700, 800), max_chars=24)
def symbol_emblem(c: Context):
    """A large symbol inside a thin ring, name below."""
    s = Scene()
    size = max(2.3 * E, min(c.name.width * 0.42, 3.2 * E))
    ring_r = size / 2 + 0.3 * E
    slogan_h = 0.3 * E + c.slogan.height * c.slogan_scale(c.name.width * 0.8) if c.has_slogan else 0
    top = -(2 * ring_r + 0.45 * E + c.name.height + slogan_h) / 2
    cy = top + ring_r
    if not c.symbol.frame or not c.symbol.is_icon:
        s.circle(0, cy, ring_r, stroke=c.pal.hex("accent"), sw=0.03 * E)  # a frame already encloses the glyph
    c.symbol.draw(s, 0, cy, size)
    name_y = top + 2 * ring_r + 0.45 * E + c.name.height / 2
    s.text(c.name, 0, name_y, 1, c.pal.hex("ink"))
    if c.has_slogan:
        put_slogan(c, s, 0, name_y + c.name.height / 2 + 0.3 * E, c.name.width * 0.8)
    return s


def _fit_in_circle(name, radius, center_y, cap=1.7, margin=0.3 * E):
    """Largest name scale (<= cap) whose box stays inside a circle of ``radius``."""
    scale = cap
    while scale > 0.3:
        half_h, half_w = name.height * scale / 2, name.width * scale / 2
        reach = (radius ** 2 - (abs(center_y) + half_h) ** 2)
        if reach > 0 and half_w <= reach ** 0.5 - margin:
            return scale
        scale -= 0.05
    return scale


@layout("symbol_stamp", needs_symbol=True, weights=(600, 700, 800), max_chars=16)
def symbol_stamp(c: Context):
    """A round seal: symbol in the upper half, name in the lower half."""
    s = Scene()
    radius = max(1.9 * E, c.name.width / 1.5)
    name_y = 0.46 * radius
    name_scale = _fit_in_circle(c.name, radius, name_y)
    filled = c.symbol.is_icon and c.rng.random() < 0.6
    if filled:
        s.circle(0, 0, radius, fill=c.pal.hex("primary"))
        s.circle(0, 0, radius - 0.17 * E, stroke=c.pal.hex("on_primary"), sw=0.03 * E, opacity=0.7)
        ink, symbol_ink = c.pal.hex("on_primary"), c.pal.hex("on_primary")
    else:
        s.circle(0, 0, radius, stroke=c.pal.hex("primary"), sw=0.07 * E)
        s.circle(0, 0, radius - 0.17 * E, stroke=c.pal.hex("accent"), sw=0.025 * E)
        ink, symbol_ink = c.pal.hex("ink"), None
    symbol_size = min(0.85 * radius, 2 * (name_y - c.name.height * name_scale / 2 - 0.1 * E))
    c.symbol.draw(s, 0, -0.3 * radius, max(symbol_size, 0.6 * radius), ink=symbol_ink, bare=True)
    c.name_scale = name_scale
    s.text(c.name, 0, name_y, name_scale, ink)
    if c.has_slogan:
        put_slogan(c, s, 0, radius + 0.35 * E, radius * c.rng.uniform(1.4, 1.9))
    return s


@layout("symbol_behind", needs_symbol=True, weights=(600, 700, 800, 900), max_chars=20)
def symbol_behind(c: Context):
    """A large faded symbol behind the name."""
    s = Scene()
    size = max(c.name.width * 0.5, 2.6 * E)
    c.symbol.draw(s, 0, 0, size, ink=c.pal.hex("primary"), opacity=0.1, bare=True)
    s.text(c.name, 0, 0, 1, c.pal.hex("ink"))
    if c.has_slogan:
        put_slogan(c, s, 0, max(c.name.height / 2, size / 2) + 0.2 * E, c.name.width * c.rng.uniform(0.7, 1.0))
    return s
