"""Container shapes (frames) for symbols and monograms.

``draw_frame`` adds a frame centered at (cx, cy) with outer height ``size``.
``INNER`` tells where and how large the glyph inside should be.
"""
import math

from logos.svg import Scene, _n, polygon_points

FRAMES = ("circle", "squircle", "hex", "leaf", "shield", "arch", "octagon", "diamond", "scallop")

# kind -> (glyph dx, glyph dy, glyph size), all as fractions of the frame size
INNER = {
    "circle": (0, 0, 0.56), "squircle": (0, 0, 0.58), "hex": (0, 0, 0.54), "leaf": (0, 0, 0.56),
    "shield": (0, -0.04, 0.52), "arch": (0, 0.07, 0.5), "octagon": (0, 0, 0.56),
    "diamond": (0, 0, 0.47), "scallop": (0, 0, 0.54),
}


def _scallop_d(cx, cy, size, bumps=16):
    """Circle with a wavy edge (a seal/badge outline)."""
    base = size * 0.45
    pts = [(cx + base * math.cos(2 * math.pi * i / bumps), cy + base * math.sin(2 * math.pi * i / bumps))
           for i in range(bumps)]
    chord = 2 * base * math.sin(math.pi / bumps)
    rb = chord * 0.6
    d = f"M{_n(pts[0][0])} {_n(pts[0][1])}"
    for px, py in pts[1:] + pts[:1]:
        d += f"A{_n(rb)} {_n(rb)} 0 0 1 {_n(px)} {_n(py)}"
    return d + "Z"


def draw_frame(scene: Scene, kind, cx, cy, size, **paint):
    """Add a frame of the given kind to ``scene``."""
    half = size / 2
    if kind == "circle":
        scene.circle(cx, cy, half, **paint)
    elif kind == "hex":
        scene.polygon(polygon_points(cx, cy, half * 1.05, 6, -90), **paint)
    elif kind == "octagon":
        scene.polygon(polygon_points(cx, cy, half * 1.08, 8, -67.5), **paint)
    elif kind == "diamond":
        scene.polygon(polygon_points(cx, cy, half * 1.12, 4, -90), **paint)
    elif kind == "leaf":
        scene.rect(cx - half, cy - half, size, size, (half, size * 0.12, half, size * 0.12), **paint)
    elif kind == "arch":
        w = size * 0.82
        x0, x1, top = cx - w / 2, cx + w / 2, cy - half
        d = (f"M{_n(x0)} {_n(cy + half)}V{_n(top + w / 2)}A{_n(w / 2)} {_n(w / 2)} 0 0 1 {_n(x1)} {_n(top + w / 2)}"
             f"V{_n(cy + half)}Z")
        scene.shape(d, (x0, top, x1, cy + half), **paint)
    elif kind == "shield":
        s, x = size, cx
        d = (f"M{_n(x - .42 * s)} {_n(cy - .4 * s)}L{_n(x)} {_n(cy - .5 * s)}L{_n(x + .42 * s)} {_n(cy - .4 * s)}"
             f"V{_n(cy + .05 * s)}C{_n(x + .42 * s)} {_n(cy + .3 * s)} {_n(x + .15 * s)} {_n(cy + .42 * s)} {_n(x)} {_n(cy + .5 * s)}"
             f"C{_n(x - .15 * s)} {_n(cy + .42 * s)} {_n(x - .42 * s)} {_n(cy + .3 * s)} {_n(x - .42 * s)} {_n(cy + .05 * s)}Z")
        scene.shape(d, (x - .42 * s, cy - .5 * s, x + .42 * s, cy + .5 * s), **paint)
    elif kind == "scallop":
        extent = size * 0.5
        scene.shape(_scallop_d(cx, cy, size), (cx - extent, cy - extent, cx + extent, cy + extent), **paint)
    else:  # squircle (default)
        scene.rect(cx - half, cy - half, size, size, size * 0.3, **paint)


def glyph_box(kind, cx, cy, size):
    """Center and size of the area for the glyph inside a frame."""
    dx, dy, scale = INNER.get(kind, INNER["squircle"])
    return cx + dx * size, cy + dy * size, size * scale
