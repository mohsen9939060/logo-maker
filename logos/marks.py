"""Abstract generated marks (no icon library needed).

Every mark draws into a ``Scene`` inside a square of side ``size`` centered at
(cx, cy), using only palette colors. ``mono`` draws everything in one color.
"""
import math

from logos.svg import Scene, _n, polygon_points


def _colors(pal, mono):
    primary = pal.hex("primary")
    if mono:
        return primary, primary, primary
    return primary, pal.hex("accent"), pal.hex("secondary")


def _ellipse_d(px, py, rx, ry, angle):
    """Path of an ellipse centered at (px, py) whose major axis points along ``angle`` degrees."""
    rad = math.radians(angle)
    dx, dy = rx * math.cos(rad), rx * math.sin(rad)
    a = f"{_n(rx)} {_n(ry)} {_n(angle)} 1 0"
    return f"M{_n(px - dx)} {_n(py - dy)}A{a} {_n(px + dx)} {_n(py + dy)}A{a} {_n(px - dx)} {_n(py - dy)}Z"


def petals(s: Scene, cx, cy, size, pal, rng, mono):
    """A flower of 5-8 petals."""
    p, a, _ = _colors(pal, mono)
    n = rng.choice([5, 6, 8])
    rx, ry, dist = 0.2 * size, rng.choice([0.085, 0.11]) * size, 0.28 * size
    for i in range(n):
        ang = i * 360 / n - 90
        x, y = cx + dist * math.cos(math.radians(ang)), cy + dist * math.sin(math.radians(ang))
        s.shape(_ellipse_d(x, y, rx, ry, ang), (cx - size / 2, cy - size / 2, cx + size / 2, cy + size / 2),
                fill=a if (i % 2 and n % 2 == 0) else p, opacity=0.92)
    s.circle(cx, cy, 0.07 * size, fill=a)


def orbit(s, cx, cy, size, pal, rng, mono):
    """A ring with a core and one satellite."""
    p, a, _ = _colors(pal, mono)
    s.circle(cx, cy, 0.4 * size, stroke=p, sw=0.06 * size)
    s.circle(cx, cy, 0.17 * size, fill=a)
    ang = math.radians(rng.choice([-50, -35, 40, 140]))
    s.circle(cx + 0.4 * size * math.cos(ang), cy + 0.4 * size * math.sin(ang), 0.075 * size, fill=p)


def venn(s, cx, cy, size, pal, rng, mono):
    """Three overlapping translucent circles."""
    colors = _colors(pal, mono)
    for i, color in enumerate(colors):
        ang = math.radians(-90 + i * 120)
        s.circle(cx + 0.16 * size * math.cos(ang), cy + 0.16 * size * math.sin(ang), 0.27 * size,
                 fill=color, opacity=0.82)


def gem(s, cx, cy, size, pal, rng, mono):
    """Two nested diamonds."""
    p, a, _ = _colors(pal, mono)
    s.polygon(polygon_points(cx, cy, 0.5 * size, 4, -90), fill=p)
    s.polygon(polygon_points(cx, cy + 0.05 * size, 0.27 * size, 4, -90), fill=a)


def peaks(s, cx, cy, size, pal, rng, mono):
    """Two mountains and a sun."""
    p, a, sec = _colors(pal, mono)
    base = cy + 0.32 * size
    s.polygon([(cx - 0.5 * size, base), (cx - 0.1 * size, cy - 0.3 * size), (cx + 0.3 * size, base)], fill=p)
    s.polygon([(cx - 0.05 * size, base), (cx + 0.28 * size, cy - 0.06 * size), (cx + 0.5 * size, base)], fill=a)
    s.circle(cx + 0.3 * size, cy - 0.34 * size, 0.08 * size, fill=sec)


def bars(s, cx, cy, size, pal, rng, mono):
    """Rising rounded bars."""
    p, a, _ = _colors(pal, mono)
    n, w, gap = rng.choice([4, 5]), 0.12 * size, 0.07 * size
    total = n * w + (n - 1) * gap
    base = cy + 0.45 * size
    for i in range(n):
        h = (0.35 + 0.6 * i / (n - 1)) * size * 0.9
        s.rect(cx - total / 2 + i * (w + gap), base - h, w, h, w / 2, fill=a if i == n - 1 else p)


def star(s, cx, cy, size, pal, rng, mono):
    """A star with a smaller one inside."""
    p, a, _ = _colors(pal, mono)
    n, ratio = rng.choice([5, 6, 8]), rng.choice([0.42, 0.5])

    def points(radius):
        return [
            (cx + (radius if i % 2 == 0 else radius * ratio) * math.cos(math.radians(-90 + i * 180 / n)),
             cy + (radius if i % 2 == 0 else radius * ratio) * math.sin(math.radians(-90 + i * 180 / n)))
            for i in range(2 * n)
        ]

    s.polygon(points(0.5 * size), fill=p)
    s.polygon(points(0.24 * size), fill=a)


def honeycomb(s, cx, cy, size, pal, rng, mono):
    """Three joined hexagons."""
    colors = _colors(pal, mono)
    h = 0.255 * size
    w = math.sqrt(3) * h
    centers = [(0, -0.75 * h), (-w / 2, 0.75 * h), (w / 2, 0.75 * h)]
    for (dx, dy), color in zip(centers, colors):
        s.polygon(polygon_points(cx + dx, cy + dy, h * 0.94, 6, -90), fill=color)


def dots(s, cx, cy, size, pal, rng, mono):
    """A 3x3 grid of dots with a highlighted center."""
    p, a, _ = _colors(pal, mono)
    step = 0.3 * size
    for i in range(3):
        for j in range(3):
            center = i == 1 and j == 1
            s.circle(cx + (i - 1) * step, cy + (j - 1) * step, (0.11 if center else 0.07) * size,
                     fill=a if center else p, opacity=1 if center else 0.9)


def waves(s, cx, cy, size, pal, rng, mono):
    """Three stacked waves."""
    p, a, _ = _colors(pal, mono)
    w = 0.9 * size
    for i, color in enumerate((p, a, p)):
        y = cy + (i - 1) * 0.24 * size
        d = f"M{_n(cx - w / 2)} {_n(y)}Q{_n(cx - w / 4)} {_n(y - 0.17 * size)} {_n(cx)} {_n(y)}T{_n(cx + w / 2)} {_n(y)}"
        s.shape(d, (cx - w / 2, y - 0.1 * size, cx + w / 2, y + 0.1 * size), stroke=color, sw=0.07 * size, cap="round")


def sunrise(s, cx, cy, size, pal, rng, mono):
    """A half sun over a horizon with rays."""
    p, a, _ = _colors(pal, mono)
    y0 = cy + 0.22 * size
    s.line(cx - 0.48 * size, y0, cx + 0.48 * size, y0, p, 0.06 * size)
    s.shape(f"M{_n(cx - 0.3 * size)} {_n(y0)}A{_n(0.3 * size)} {_n(0.3 * size)} 0 0 1 {_n(cx + 0.3 * size)} {_n(y0)}Z",
            (cx - 0.3 * size, y0 - 0.3 * size, cx + 0.3 * size, y0), fill=a)
    for i in range(5):
        ang = math.radians(-180 + 22.5 + i * 33.75)
        s.line(cx + 0.38 * size * math.cos(ang), y0 + 0.38 * size * math.sin(ang),
               cx + 0.5 * size * math.cos(ang), y0 + 0.5 * size * math.sin(ang), p, 0.055 * size)


def _rot(points, deg, origin):
    rad = math.radians(deg)
    ox, oy = origin
    return [(ox + (x - ox) * math.cos(rad) - (y - oy) * math.sin(rad),
             oy + (x - ox) * math.sin(rad) + (y - oy) * math.cos(rad)) for x, y in points]


def leaves(s, cx, cy, size, pal, rng, mono):
    """Two leaves growing from one point."""
    p, a, _ = _colors(pal, mono)
    base = (cx, cy + 0.42 * size)
    k = size
    local = [(0, 0), (0.24 * k, -0.12 * k), (0.24 * k, -0.36 * k), (0, -0.7 * k),
             (-0.24 * k, -0.36 * k), (-0.24 * k, -0.12 * k)]
    for deg, color in ((-32, p), (32, a)):
        pts = _rot([(base[0] + x, base[1] + y) for x, y in local], deg, base)
        d = (f"M{_n(pts[0][0])} {_n(pts[0][1])}C{_n(pts[1][0])} {_n(pts[1][1])} {_n(pts[2][0])} {_n(pts[2][1])} "
             f"{_n(pts[3][0])} {_n(pts[3][1])}C{_n(pts[4][0])} {_n(pts[4][1])} {_n(pts[5][0])} {_n(pts[5][1])} "
             f"{_n(pts[0][0])} {_n(pts[0][1])}Z")
        s.shape(d, (cx - size / 2, cy - size / 2, cx + size / 2, cy + size / 2), fill=color, opacity=0.95)


def chevrons(s, cx, cy, size, pal, rng, mono):
    """Three stacked chevrons."""
    p, a, _ = _colors(pal, mono)
    for i, color in enumerate((p, p, a)):
        y = cy + (i - 1) * 0.25 * size
        s.polyline([(cx - 0.34 * size, y + 0.1 * size), (cx, y - 0.1 * size), (cx + 0.34 * size, y + 0.1 * size)],
                   color, 0.1 * size, "round")


def quarters(s, cx, cy, size, pal, rng, mono):
    """Four quarter-round tiles."""
    p, a, _ = _colors(pal, mono)
    q, g = 0.46 * size, 0.04 * size
    tiles = [(1, 1, (q, 0, 0, 0), p), (0, 1, (0, q, 0, 0), a), (1, 0, (0, 0, 0, q), a), (0, 0, (0, 0, q, 0), p)]
    for ix, iy, radii, color in tiles:
        x = cx - q - g / 2 if ix else cx + g / 2
        y = cy - q - g / 2 if iy else cy + g / 2
        s.rect(x, y, q, q, radii, fill=color)


def plus_dots(s, cx, cy, size, pal, rng, mono):
    """A plus made of five dots."""
    p, a, _ = _colors(pal, mono)
    r = 0.13 * size
    for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0)):
        s.circle(cx + dx * 0.28 * size, cy + dy * 0.28 * size, r, fill=p)
    s.circle(cx, cy, r, fill=a)


def ripple(s, cx, cy, size, pal, rng, mono):
    """Concentric open arcs around a dot."""
    p, a, _ = _colors(pal, mono)
    start = rng.choice([-45, 45, 135, 225])
    for radius in (0.18, 0.31, 0.44):
        r = radius * size
        a0, a1 = math.radians(start), math.radians(start + 270)
        d = (f"M{_n(cx + r * math.cos(a0))} {_n(cy + r * math.sin(a0))}"
             f"A{_n(r)} {_n(r)} 0 1 1 {_n(cx + r * math.cos(a1))} {_n(cy + r * math.sin(a1))}")
        s.shape(d, (cx - r, cy - r, cx + r, cy + r), stroke=p, sw=0.06 * size, cap="round")
    s.circle(cx, cy, 0.06 * size, fill=a)


MARKS = {f.__name__: f for f in (
    petals, orbit, venn, gem, peaks, bars, star, honeycomb, dots, waves, sunrise, leaves,
    chevrons, quarters, plus_dots, ripple,
)}
