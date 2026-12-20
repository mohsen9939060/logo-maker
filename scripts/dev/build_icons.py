#!/usr/bin/env python3
"""Developer tool: build logos/data/icons.json from the Lucide icon set (ISC license).

Usage:
    npm pack lucide-static && tar xzf lucide-static-*.tgz
    python3 scripts/dev/build_icons.py package

The generated JSON is committed, so end users never need this script or npm.
"""
import json
import sys
from pathlib import Path

CATALOG = {
    "food": "coffee croissant cake-slice cookie pizza sandwich soup salad apple cherry grape citrus carrot wheat ice-cream-cone beer wine martini cup-soda utensils chef-hat egg-fried fish drumstick donut banana hamburger popcorn candy bean".split(),
    "business": "briefcase building store handshake trending-up chart-column chart-pie coins wallet banknote shopping-bag shopping-cart package truck award target scale gavel presentation megaphone badge-check landmark".split(),
    "tech": "cpu code-xml terminal globe wifi cloud database server smartphone laptop monitor rocket zap bot circuit-board shield-check lock key satellite plug binary layers box atom microchip".split(),
    "health": "heart-pulse stethoscope pill syringe activity hospital brain leaf flower-2 baby hand-heart heart thermometer eye ear bandage droplet droplets sparkles".split(),
    "nature": "tree-pine tree-deciduous trees flower sprout clover mountain mountain-snow sun moon cloud-sun cloud-rain snowflake flame wind umbrella rainbow feather shell tree-palm earth sunrise sunset star".split(),
    "animals": "cat dog rabbit squirrel turtle bird panda snail worm rat bug origami".split(),
    "travel": "plane ship sailboat car bus train-front map map-pin compass tent backpack luggage camera anchor navigation route binoculars ticket hotel".split(),
    "creative": "palette brush pen-tool pencil film clapperboard image mic wand-sparkles scissors shapes aperture book-open drama sticker".split(),
    "education": "graduation-cap book library school ruler microscope flask-conical lightbulb languages notebook-pen puzzle telescope".split(),
    "home": "house sofa bed lamp armchair bath key-round door-open hammer wrench paintbrush fence shower-head refrigerator lamp-desk warehouse hard-hat".split(),
    "fashion": "shirt glasses watch gem crown handbag footprints ribbon venetian-mask".split(),
    "sport": "volleyball goal timer flag swords basketball football baseball boxing-glove dumbbell kayak medal person-running person-swimming table-tennis whistle trophy".split(),
    "music": "piano drum guitar headphones mic-vocal tv gamepad-2 dice-5 party-popper radio".split(),
    "symbols": "hexagon shield infinity circle-dot bookmark bell gift hourglass orbit send mail phone users".split(),
}


def num(value):
    """Format a number compactly."""
    return f"{float(value):.2f}".rstrip("0").rstrip(".")


def element_to_path(tag, a):
    """Convert one SVG element to (path data, is_closed)."""
    if tag == "path":
        d = a["d"]
        return d, d.strip().lower().endswith("z")
    if tag == "circle":
        cx, cy, r = float(a["cx"]), float(a["cy"]), float(a["r"])
        return f"M{num(cx - r)} {num(cy)}a{num(r)} {num(r)} 0 1 0 {num(2 * r)} 0a{num(r)} {num(r)} 0 1 0 {num(-2 * r)} 0Z", True
    if tag == "ellipse":
        cx, cy, rx, ry = (float(a[k]) for k in ("cx", "cy", "rx", "ry"))
        return f"M{num(cx - rx)} {num(cy)}a{num(rx)} {num(ry)} 0 1 0 {num(2 * rx)} 0a{num(rx)} {num(ry)} 0 1 0 {num(-2 * rx)} 0Z", True
    if tag == "rect":
        x, y, w, h = (float(a[k]) for k in ("x", "y", "width", "height"))
        r = min(float(a.get("rx", a.get("ry", 0))), w / 2, h / 2)
        if r:
            return (f"M{num(x + r)} {num(y)}H{num(x + w - r)}a{num(r)} {num(r)} 0 0 1 {num(r)} {num(r)}V{num(y + h - r)}"
                    f"a{num(r)} {num(r)} 0 0 1 {num(-r)} {num(r)}H{num(x + r)}a{num(r)} {num(r)} 0 0 1 {num(-r)} {num(-r)}"
                    f"V{num(y + r)}a{num(r)} {num(r)} 0 0 1 {num(r)} {num(-r)}Z"), True
        return f"M{num(x)} {num(y)}H{num(x + w)}V{num(y + h)}H{num(x)}Z", True
    if tag == "line":
        return f"M{num(a['x1'])} {num(a['y1'])}L{num(a['x2'])} {num(a['y2'])}", False
    if tag in ("polyline", "polygon"):
        pts = a["points"].replace(",", " ").split()
        pairs = [f"{num(pts[i])} {num(pts[i + 1])}" for i in range(0, len(pts), 2)]
        return "M" + "L".join(pairs) + ("Z" if tag == "polygon" else ""), tag == "polygon"
    raise ValueError(f"unsupported element {tag}")


def main(package):
    nodes = json.loads((Path(package) / "icon-nodes.json").read_text(encoding="utf-8"))
    tags = json.loads((Path(package) / "tags.json").read_text(encoding="utf-8"))
    version = json.loads((Path(package) / "package.json").read_text(encoding="utf-8"))["version"]
    icons, seen = [], set()
    for category, names in CATALOG.items():
        for name in names:
            if name in seen:
                raise SystemExit(f"duplicate icon {name}")
            if name not in nodes:
                raise SystemExit(f"unknown icon {name}")
            seen.add(name)
            parts = [element_to_path(tag, attrs) for tag, attrs in nodes[name]]
            closed = [d for d, is_closed in parts if is_closed]
            icons.append({
                "name": name, "category": category,
                "d": "".join(d for d, _ in parts),
                "fd": "".join(closed),
                "tags": tags.get(name, [])[:6],
            })
    out = Path(__file__).resolve().parents[2] / "logos" / "data" / "icons.json"
    out.write_text(json.dumps({"source": f"lucide-static {version}", "license": "ISC", "icons": icons},
                              ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{len(icons)} icons in {len(CATALOG)} categories -> {out} ({out.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "package")
