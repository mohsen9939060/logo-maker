"""Shared input and helpers for layouts."""
import math
from dataclasses import dataclass, field
from random import Random

from logos import svg, text as textlib
from logos.frames import FRAMES, draw_frame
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
    symbol: object = None  # SymbolPlan for layouts that show a symbol
    name_scale: float = 1.0  # effective scale of the name (layouts may enlarge/shrink it)
    slogan_scale_used: float = 0.0  # effective scale of the slogan, set by put_slogan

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
    """Draw a monogram container (any frame kind) centered at (cx, cy)."""
    draw_frame(scene, kind, cx, cy, size, **paint)


MONO_KINDS = FRAMES


def fit_scale(tp, max_w, max_h):
    """Scale that fits ``tp`` inside a box."""
    return min(max_w / max(tp.width, 1), max_h / max(tp.height, 1))


def put_slogan(c, scene, x, y_top, target_width, anchor="c", color=None):
    """Place the slogan with its ink top at ``y_top``; return its bottom y."""
    scale = c.slogan_scale(target_width)
    c.slogan_scale_used = scale
    cy = y_top + c.slogan.height * scale / 2
    scene.text(c.slogan, x, cy, scale, color or c.pal.hex("secondary"), anchor)
    return y_top + c.slogan.height * scale
