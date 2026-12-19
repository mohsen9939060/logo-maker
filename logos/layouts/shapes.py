"""Layouts built around a container shape: pill, badge, frame, banner, corners."""
import math

from logos.layouts import layout
from logos.layouts.context import E, Context, put_slogan
from logos.svg import Scene


@layout("pill", weights=(600, 700, 800), max_chars=26)
def pill(c: Context):
    """Name inside a rounded capsule (filled or outlined)."""
    s = Scene()
    w, h = c.name.width + 1.6 * E, max(c.name.height + 1.0 * E, 1.6 * E)
    if c.rng.random() < 0.6:
        s.rect(-w / 2, -h / 2, w, h, h / 2, fill=c.pal.hex("primary"))
        s.text(c.name, 0, 0, 1, c.pal.hex("on_primary"))
    else:
        s.rect(-w / 2, -h / 2, w, h, h / 2, stroke=c.pal.hex("primary"), sw=0.07 * E)
        s.text(c.name, 0, 0, 1, c.pal.hex("ink"))
    if c.has_slogan:
        put_slogan(c, s, 0, h / 2 + 0.35 * E, w * c.rng.uniform(0.65, 0.9))
    return s


@layout("badge_circle", weights=(600, 700, 800), max_chars=12)
def badge_circle(c: Context):
    """Name in the middle of a round badge with an inner ring."""
    s = Scene()
    radius = max(math.hypot(c.name.width / 2, c.name.height / 2) + 0.6 * E, 1.0 * E)
    if c.rng.random() < 0.55:
        s.circle(0, 0, radius, fill=c.pal.hex("primary"))
        s.circle(0, 0, radius - 0.16 * E, stroke=c.pal.hex("on_primary"), sw=0.03 * E, opacity=0.7)
        s.text(c.name, 0, 0, 1, c.pal.hex("on_primary"))
    else:
        s.circle(0, 0, radius, stroke=c.pal.hex("primary"), sw=0.07 * E)
        s.circle(0, 0, radius - 0.17 * E, stroke=c.pal.hex("accent"), sw=0.025 * E)
        s.text(c.name, 0, 0, 1, c.pal.hex("ink"))
    if c.has_slogan:
        put_slogan(c, s, 0, radius + 0.35 * E, radius * c.rng.uniform(1.3, 1.8))
    return s


@layout("frame", weights=(400, 500, 600, 700), max_chars=28)
def frame(c: Context):
    """Name and slogan inside a rectangular (optionally double) frame."""
    s = Scene()
    content_h = c.name.height
    slogan_scale = 0
    if c.has_slogan:
        slogan_scale = c.slogan_scale(c.name.width * c.rng.uniform(0.6, 0.9))
        content_h += 0.35 * E + c.slogan.height * slogan_scale
    w = max(c.name.width, c.slogan.width * slogan_scale) + 1.5 * E
    h = content_h + 1.1 * E
    top = -content_h / 2
    radius = c.rng.choice([0, 0, 0.3 * E])
    s.rect(-w / 2, -h / 2, w, h, radius, stroke=c.pal.hex("primary"), sw=0.06 * E)
    if c.rng.random() < 0.5:
        s.rect(-w / 2 + 0.2 * E, -h / 2 + 0.2 * E, w - 0.4 * E, h - 0.4 * E,
               max(radius - 0.12 * E, 0), stroke=c.pal.hex("accent"), sw=0.025 * E)
    s.text(c.name, 0, top + c.name.height / 2, 1, c.pal.hex("ink"))
    if c.has_slogan:
        put_slogan(c, s, 0, top + c.name.height + 0.35 * E, c.name.width * 0.9)
    return s


@layout("banner", weights=(600, 700, 800, 900), max_chars=26)
def banner(c: Context):
    """Name on a slanted tag with a thin accent bar underneath."""
    s = Scene()
    w, h = c.name.width + 1.8 * E, max(c.name.height + 1.0 * E, 1.6 * E)
    skew = h * 0.2
    pts = [(-w / 2 + skew, -h / 2), (w / 2 + skew, -h / 2), (w / 2 - skew, h / 2), (-w / 2 - skew, h / 2)]
    s.polygon(pts, fill=c.pal.hex("primary"))
    s.text(c.name, 0, 0, 1, c.pal.hex("on_primary"))
    bar_y = h / 2 + 0.16 * E
    s.rect(-w / 2 - skew, bar_y, w * 0.55, 0.08 * E, 0.04 * E, fill=c.pal.hex("accent"))
    if c.has_slogan:
        put_slogan(c, s, 0, bar_y + 0.4 * E, w * c.rng.uniform(0.6, 0.85))
    return s


@layout("corners", weights=(400, 500, 600, 700, 800), max_chars=28)
def corners(c: Context):
    """Name with four accent corner brackets."""
    s = Scene()
    block_h = c.name.height
    if c.has_slogan:
        block_h += 0.35 * E + c.slogan.height * c.slogan_scale(c.name.width * 0.8)
    w, h = c.name.width + 1.8 * E, block_h + 1.3 * E
    top = -block_h / 2
    s.text(c.name, 0, top + c.name.height / 2, 1, c.pal.hex("ink"))
    if c.has_slogan:
        put_slogan(c, s, 0, top + c.name.height + 0.35 * E, c.name.width * 0.8)
    arm, thick = min(0.7 * E, w / 3), c.rng.choice([0.05, 0.07]) * E
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * w / 2, sy * h / 2
            s.polyline([(x - sx * arm, y), (x, y), (x, y - sy * arm)], c.pal.hex("accent"), thick, "square")
    return s
