"""Lockups with a monogram, a side bar or an underline bar."""
from logos import text as textlib
from logos.frames import glyph_box
from logos.layouts import layout
from logos.layouts.context import (
    E, MONO_KINDS, Context, fit_scale, mono_shape, put_slogan,
)
from logos.svg import Scene


@layout("underline", weights=(500, 600, 700, 800, 900))
def underline(c: Context):
    """Name over a rounded accent bar (full width or short, at the reading start)."""
    s = Scene()
    s.text(c.name, 0, 0, 1, c.pal.hex("ink"))
    full = c.rng.random() < 0.5
    bar_w = c.name.width if full else max(c.name.width * 0.4, 1.2 * E)
    bar_y = c.name.height / 2 + 0.3 * E
    thick = c.rng.choice([0.08, 0.12]) * E
    x = -bar_w / 2 if full else (c.name.width / 2 - bar_w if c.rtl else -c.name.width / 2)
    s.rect(x, bar_y, bar_w, thick, thick / 2, fill=c.pal.hex("accent"))
    if c.has_slogan:
        anchor, ax = ("c", 0) if full else (c.start, -c.sign * c.name.width / 2)
        put_slogan(c, s, ax, bar_y + thick + 0.3 * E, c.name.width * c.rng.uniform(0.6, 0.9), anchor)
    return s


def _monogram(c, s, cx, cy, size):
    """Draw the monogram container and its letter."""
    kind = c.rng.choice(MONO_KINDS)
    filled = c.rng.random() < 0.65
    letter = c.shape(textlib.initial(c.raw_name), 800)
    if filled:
        mono_shape(s, kind, cx, cy, size, fill=c.pal.hex("primary"))
        color = c.pal.hex("on_primary")
    else:
        mono_shape(s, kind, cx, cy, size, stroke=c.pal.hex("primary"), sw=0.07 * E)
        color = c.pal.hex("primary")
    if letter.d:
        gx, gy, gs = glyph_box(kind, cx, cy, size)
        scale = fit_scale(letter, gs * 0.9, gs * 0.84)
        s.text(letter, gx, gy, scale, color)


@layout("monogram_left", weights=(500, 600, 700, 800), max_chars=24)
def monogram_left(c: Context):
    """Monogram container beside the name, mirrored for right-to-left text."""
    s = Scene()
    block_h = c.name.height
    sl_scale = 0
    if c.has_slogan:
        sl_scale = c.slogan_scale(c.name.width * c.rng.uniform(0.7, 1.0))
        block_h += 0.3 * E + c.slogan.height * sl_scale
    size = max(1.5 * E, block_h * 1.2)
    gap = 0.5 * E
    sign = c.sign
    _monogram(c, s, sign * size / 2, 0, size)
    text_x = sign * (size + gap)
    top = -block_h / 2
    s.text(c.name, text_x, top + c.name.height / 2, 1, c.pal.hex("ink"), c.start)
    if c.has_slogan:
        put_slogan(c, s, text_x, top + c.name.height + 0.3 * E, c.name.width * 0.9, c.start)
    return s


@layout("monogram_top", weights=(500, 600, 700, 800), max_chars=24)
def monogram_top(c: Context):
    """Monogram container above a centered name."""
    s = Scene()
    size = 1.7 * E
    _monogram(c, s, 0, -size / 2, size)
    name_y = 0.45 * E + c.name.height / 2
    s.text(c.name, 0, name_y, 1, c.pal.hex("ink"))
    if c.has_slogan:
        put_slogan(c, s, 0, name_y + c.name.height / 2 + 0.3 * E, c.name.width * c.rng.uniform(0.7, 1.0))
    return s


@layout("split_bar", weights=(500, 600, 700, 800))
def split_bar(c: Context):
    """A vertical bar at the reading start, then name and slogan aligned to it."""
    s = Scene()
    block_h = c.name.height
    if c.has_slogan:
        block_h += 0.3 * E + c.slogan.height * c.slogan_scale(c.name.width * 0.85)
    sign, thick = c.sign, c.rng.choice([0.12, 0.18]) * E
    top = -block_h / 2
    bar_h = block_h + 0.3 * E
    bar_x = sign * thick / 2
    s.rect(bar_x - thick / 2, -bar_h / 2, thick, bar_h, thick / 2, fill=c.pal.hex("accent"))
    text_x = sign * (thick + 0.45 * E)
    s.text(c.name, text_x, top + c.name.height / 2, 1, c.pal.hex("ink"), c.start)
    if c.has_slogan:
        put_slogan(c, s, text_x, top + c.name.height + 0.3 * E, c.name.width * 0.85, c.start)
    return s
