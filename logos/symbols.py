"""Symbols: a Lucide icon or an abstract mark, optionally inside a frame.

A SymbolPlan knows how to draw one chosen symbol in a given palette and style:
  * line     - icon in the primary color (framed: outlined frame)
  * duotone  - icon with a soft accent fill (framed: tinted frame)
  * solid    - framed only: filled frame with a light glyph
"""
from dataclasses import dataclass
from random import Random

from logos import icons
from logos.frames import FRAMES, draw_frame, glyph_box
from logos.marks import MARKS
from logos.svg import Scene

STYLES = ("line", "duotone", "solid")


class SymbolError(ValueError):
    """An invalid symbol reference."""


@dataclass(frozen=True)
class SymbolRef:
    """Reference like 'icon:coffee' or 'mark:petals'."""

    kind: str
    key: str

    def __str__(self):
        return f"{self.kind}:{self.key}"


def parse_ref(value):
    """Parse and validate 'kind:key'."""
    kind, _, key = (value or "").partition(":")
    if kind == "icon" and icons.get(key):
        return SymbolRef(kind, key)
    if kind == "mark" and key in MARKS:
        return SymbolRef(kind, key)
    raise SymbolError("unknown symbol")


def validate_frame_style(frame, style):
    """Raise SymbolError for unknown frame or style names."""
    if frame and frame not in FRAMES:
        raise SymbolError("unknown frame")
    if style not in STYLES:
        raise SymbolError("unknown style")


def stroke_units(weight):
    """Icon stroke width (in 24-grid units) that matches a font weight."""
    if weight >= 800:
        return 2.5
    if weight >= 600:
        return 2.15
    return 1.75


class SymbolPlan:
    """A chosen symbol with its look; call ``draw`` to add it to a scene."""

    def __init__(self, ref, frame, style, pal, weight, seed):
        self.ref, self.frame, self.style = ref, frame, style
        self.pal, self.weight, self.seed = pal, weight, seed

    @property
    def is_icon(self):
        """True for Lucide icons (marks bring their own colors)."""
        return self.ref.kind == "icon"

    def draw(self, scene, cx, cy, size, ink=None, opacity=None, bare=False):
        """Draw at (cx, cy) with outer ``size``.

        ``bare`` ignores frame and style and draws the plain icon in ``ink`` (used on
        filled badges); ``opacity`` fades everything (watermark).
        """
        target = Scene() if opacity is not None else scene
        if self.is_icon:
            self._draw_icon(target, cx, cy, size, ink, bare)
        else:
            MARKS[self.ref.key](target, cx, cy, size, self.pal, Random(self.seed), self.style == "line")
        if opacity is not None:
            scene.merge(target, opacity)

    def _draw_icon(self, scene, cx, cy, size, ink, bare):
        pal, icon = self.pal, icons.get(self.ref.key)
        sw = stroke_units(self.weight)
        primary, accent = pal.hex("primary"), pal.hex("accent")
        if bare or not self.frame:
            soft = self.style == "duotone" and not ink
            scene.icon(icon.d, icon.fd, cx, cy, size, ink or primary, sw, fill=accent if soft else None)
            return
        gx, gy, gs = glyph_box(self.frame, cx, cy, size)
        if self.style == "solid":
            draw_frame(scene, self.frame, cx, cy, size, fill=primary)
            scene.icon(icon.d, icon.fd, gx, gy, gs, pal.hex("on_primary"), sw)
        elif self.style == "duotone":
            draw_frame(scene, self.frame, cx, cy, size, fill=primary, opacity=0.13)
            draw_frame(scene, self.frame, cx, cy, size, stroke=primary, sw=0.035 * size)
            scene.icon(icon.d, icon.fd, gx, gy, gs, primary, sw, fill=accent, fill_opacity=0.35)
        else:
            draw_frame(scene, self.frame, cx, cy, size, stroke=primary, sw=0.06 * size)
            scene.icon(icon.d, icon.fd, gx, gy, gs, primary, sw)
