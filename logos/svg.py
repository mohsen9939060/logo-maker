"""Tiny SVG scene builder: collects shapes and tracks their bounding box.

Logos are drawn in 'em' units (font size = 100). ``compose`` fits a scene into
a canvas and optionally adds a background.
"""
import math
from xml.sax.saxutils import escape, quoteattr

TILE_W, TILE_H = 800, 600
TILE_INNER_W, TILE_INNER_H = 620, 410
STRIP_W, STRIP_H = 800, 140  # font preview strips
STRIP_INNER_W, STRIP_INNER_H = 720, 84


def _n(value):
    """Compact number formatting."""
    out = f"{value:.2f}".rstrip("0").rstrip(".")
    return "0" if out in ("-0", "") else out


def rrect_d(x, y, w, h, radii):
    """Path of a rectangle with per-corner radii (tl, tr, br, bl)."""
    tl, tr, br, bl = (min(r, w / 2, h / 2) for r in radii)
    return (
        f"M{_n(x + tl)} {_n(y)}H{_n(x + w - tr)}"
        f"A{_n(tr)} {_n(tr)} 0 0 1 {_n(x + w)} {_n(y + tr)}V{_n(y + h - br)}"
        f"A{_n(br)} {_n(br)} 0 0 1 {_n(x + w - br)} {_n(y + h)}H{_n(x + bl)}"
        f"A{_n(bl)} {_n(bl)} 0 0 1 {_n(x)} {_n(y + h - bl)}V{_n(y + tl)}"
        f"A{_n(tl)} {_n(tl)} 0 0 1 {_n(x + tl)} {_n(y)}Z"
    )


def polygon_points(cx, cy, radius, sides, rotation=-90):
    """Vertices of a regular polygon."""
    return [
        (cx + radius * math.cos(math.radians(rotation + i * 360 / sides)),
         cy + radius * math.sin(math.radians(rotation + i * 360 / sides)))
        for i in range(sides)
    ]


class Scene:
    """A list of SVG fragments plus their union bounding box."""

    def __init__(self):
        self.items = []
        self.bbox = None

    def _grow(self, x0, y0, x1, y1):
        if self.bbox is None:
            self.bbox = [x0, y0, x1, y1]
        else:
            b = self.bbox
            self.bbox = [min(b[0], x0), min(b[1], y0), max(b[2], x1), max(b[3], y1)]

    @staticmethod
    def _paint(fill, stroke, sw, opacity=None, cap=None):
        attrs = [f'fill="{fill or "none"}"']
        if stroke:
            attrs.append(f'stroke="{stroke}" stroke-width="{_n(sw)}"')
            attrs.append(f'stroke-linecap="{cap or "butt"}" stroke-linejoin="round"')
        if opacity is not None:
            attrs.append(f'opacity="{_n(opacity)}"')
        return " ".join(attrs)

    def text(self, tp, x, y, scale, fill, anchor="c"):
        """Place a TextPath. (x, y) is its ink anchor: ``anchor`` is c/l/r; y is the ink center."""
        if not tp.d:
            return (x, y, x, y, y)
        cx = {"c": (tp.x0 + tp.x1) / 2, "l": tp.x0, "r": tp.x1}[anchor]
        tx = x - cx * scale
        ty = y - (tp.y0 + tp.y1) / 2 * scale
        self.items.append(
            f'<path transform="translate({_n(tx)} {_n(ty)}) scale({_n(scale)})" '
            f'd="{tp.d}" fill="{fill}"/>'
        )
        box = (tx + tp.x0 * scale, ty + tp.y0 * scale, tx + tp.x1 * scale, ty + tp.y1 * scale)
        self._grow(*box)
        return (*box, ty)  # last value: baseline y

    def shape(self, d, box, fill=None, stroke=None, sw=0, opacity=None, cap=None):
        """Add a raw path with a known bounding box (x0, y0, x1, y1)."""
        self.items.append(f'<path d="{d}" {self._paint(fill, stroke, sw, opacity, cap)}/>')
        half = sw / 2 if stroke else 0
        self._grow(box[0] - half, box[1] - half, box[2] + half, box[3] + half)

    def rect(self, x, y, w, h, radii=(0, 0, 0, 0), **paint):
        """Rectangle with optional per-corner radii."""
        if isinstance(radii, (int, float)):
            radii = (radii,) * 4
        self.shape(rrect_d(x, y, w, h, radii), (x, y, x + w, y + h), **paint)

    def circle(self, cx, cy, r, **paint):
        """Circle."""
        d = f"M{_n(cx - r)} {_n(cy)}a{_n(r)} {_n(r)} 0 1 0 {_n(2 * r)} 0a{_n(r)} {_n(r)} 0 1 0 {_n(-2 * r)} 0Z"
        self.shape(d, (cx - r, cy - r, cx + r, cy + r), **paint)

    def polygon(self, points, **paint):
        """Closed polygon."""
        d = "M" + "L".join(f"{_n(px)} {_n(py)}" for px, py in points) + "Z"
        xs, ys = [p[0] for p in points], [p[1] for p in points]
        self.shape(d, (min(xs), min(ys), max(xs), max(ys)), **paint)

    def line(self, x1, y1, x2, y2, stroke, sw, cap="round", opacity=None):
        """Straight line."""
        d = f"M{_n(x1)} {_n(y1)}L{_n(x2)} {_n(y2)}"
        self.shape(d, (min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2)),
                   stroke=stroke, sw=sw, cap=cap, opacity=opacity)

    def polyline(self, points, stroke, sw, cap="butt"):
        """Open polyline (used for corner brackets)."""
        d = "M" + "L".join(f"{_n(px)} {_n(py)}" for px, py in points)
        xs, ys = [p[0] for p in points], [p[1] for p in points]
        self.shape(d, (min(xs), min(ys), max(xs), max(ys)), stroke=stroke, sw=sw, cap=cap)

    def icon(self, d, fd, cx, cy, size, stroke, sw_units, fill=None, fill_opacity=0.25, opacity=None):
        """Draw a 24-grid line icon scaled to ``size``; optional soft fill of its closed shapes."""
        k = size / 24
        parts = []
        if fill and fd:
            parts.append(f'<path d="{fd}" fill="{fill}" fill-opacity="{_n(fill_opacity)}" stroke="none"/>')
        parts.append(
            f'<path d="{d}" fill="none" stroke="{stroke}" stroke-width="{_n(sw_units)}" '
            'stroke-linecap="round" stroke-linejoin="round"/>'
        )
        extra = f' opacity="{_n(opacity)}"' if opacity is not None else ""
        self.items.append(
            f'<g transform="translate({_n(cx - size / 2)} {_n(cy - size / 2)}) scale({_n(k)})"{extra}>{"".join(parts)}</g>'
        )
        self._grow(cx - size / 2, cy - size / 2, cx + size / 2, cy + size / 2)

    def merge(self, other, opacity=None):
        """Append another scene's items (optionally faded) and grow the bounding box."""
        if not other.items:
            return
        body = "".join(other.items)
        self.items.append(f'<g opacity="{_n(opacity)}">{body}</g>' if opacity is not None else body)
        self._grow(*other.bbox)

    @property
    def width(self):
        """Scene width."""
        return self.bbox[2] - self.bbox[0]

    @property
    def height(self):
        """Scene height."""
        return self.bbox[3] - self.bbox[1]


def compose(scene, palette, bg_mode, title, canvas="tile"):
    """Fit ``scene`` into a canvas and return a complete SVG document string.

    bg_mode: 'solid' | 'gradient' | 'none'. canvas: 'tile' (4:3 preview), 'strip' (wide font preview) or
    'tight' (cropped to the logo with a small margin).
    """
    x0, y0, x1, y1 = scene.bbox
    w, h = max(x1 - x0, 1), max(y1 - y0, 1)
    if isinstance(canvas, tuple):  # exact export size, logo centred
        cw, ch = canvas
        s = min(cw * 0.84 / w, ch * 0.84 / h)
        tx = (cw - w * s) / 2 - x0 * s
        ty = (ch - h * s) / 2 - y0 * s
    elif canvas in ("tile", "strip"):
        cw, ch = (TILE_W, TILE_H) if canvas == "tile" else (STRIP_W, STRIP_H)
        inner_w, inner_h = (TILE_INNER_W, TILE_INNER_H) if canvas == "tile" else (STRIP_INNER_W, STRIP_INNER_H)
        s = min(inner_w / w, inner_h / h)
        tx = (cw - w * s) / 2 - x0 * s
        ty = (ch - h * s) / 2 - y0 * s
    else:
        margin = max(w, h) * 0.06
        s = 1.0
        cw, ch = w + 2 * margin, h + 2 * margin
        tx, ty = margin - x0, margin - y0
    defs, bg = "", ""
    if bg_mode == "gradient":
        defs = (
            '<defs><linearGradient id="lm-bg" x1="0" y1="0" x2="1" y2="1">'
            f'<stop offset="0" stop-color="{palette.hex("bg")}"/>'
            f'<stop offset="1" stop-color="{palette.hex("bg2")}"/></linearGradient></defs>'
        )
        bg = f'<rect width="{_n(cw)}" height="{_n(ch)}" fill="url(#lm-bg)"/>'
    elif bg_mode == "solid":
        bg = f'<rect width="{_n(cw)}" height="{_n(ch)}" fill="{palette.hex("bg")}"/>'
    body = "".join(scene.items)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {_n(cw)} {_n(ch)}" '
        f'width="{_n(cw)}" height="{_n(ch)}" role="img" aria-label={quoteattr(title)}>'
        f"<title>{escape(title)}</title>{defs}{bg}"
        f'<g transform="translate({_n(tx)} {_n(ty)}) scale({_n(s)})">{body}</g></svg>'
    )
