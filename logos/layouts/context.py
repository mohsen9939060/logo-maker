"""Shared input and helpers for layouts."""
import math
from dataclasses import dataclass, field
from random import Random

from logos import svg, text as textlib
from logos.text import balanced_split
from logos.palettes import Palette
from logos.shaping import TextPath

E = 100.0  # one em, the unit all layouts think in


@dataclass
class Context:
    """Everything a layout needs to build a scene."""

    name: TextPath
    slogan: TextPath
    pal: Palette
    rng: Random
    rtl: bool
    shape: callable  # shape(text, weight=None) -> TextPath, same font as the name
    raw_name: str
    words: list = field(default_factory=list)
    wrapped: bool = False  # the name is drawn on two lines

    @property
    def has_slogan(self):
        """True if a slogan outline exists."""
        return bool(self.slogan.d)

    @property
    def start(self):
        """Anchor letter of the reading-start side: 'l' for LTR, 'r' for RTL."""
        return "r" if self.rtl else "l"

    @property
    def sign(self):
        """+1 when the reading start is on the left, -1 when on the right."""
        return -1 if self.rtl else 1

    def name_color(self):
        """Large-text color: ink most of the time, sometimes the primary color."""
        return self.rng.choice([self.pal.hex("ink"), self.pal.hex("ink"), self.pal.hex("primary")])

    def slogan_scale(self, target_width, base=1.0):
        """Scale for the slogan so its width approaches ``target_width`` (clamped)."""
        raw = target_width / max(self.slogan.width, 1)
        return max(0.16 * base, min(0.36 * base, raw))


def mono_shape(scene, kind, cx, cy, size, **paint):
    """Draw a monogram container (circle, squircle, hexagon or leaf) centered at (cx, cy)."""
    half = size / 2
    if kind == "circle":
        scene.circle(cx, cy, half, **paint)
    elif kind == "hex":
        scene.polygon(svg.polygon_points(cx, cy, half * 1.05, 6, -90), **paint)
    elif kind == "leaf":
        scene.rect(cx - half, cy - half, size, size, (half, size * 0.12, half, size * 0.12), **paint)
    else:  # squircle
        scene.rect(cx - half, cy - half, size, size, size * 0.3, **paint)


MONO_KINDS = ("circle", "squircle", "hex", "leaf")


def fit_scale(tp, max_w, max_h):
    """Scale that fits ``tp`` inside a box."""
    return min(max_w / max(tp.width, 1), max_h / max(tp.height, 1))


def put_slogan(c, scene, x, y_top, target_width, anchor="c", color=None):
    """Place the slogan with its ink top at ``y_top``; return its bottom y."""
    scale = c.slogan_scale(target_width)
    cy = y_top + c.slogan.height * scale / 2
    scene.text(c.slogan, x, cy, scale, color or c.pal.hex("secondary"), anchor)
    return y_top + c.slogan.height * scale
