"""Helpers to parse tokens.css and compute WCAG contrast ratios."""
import re
from pathlib import Path

TOKENS_FILE = Path(__file__).resolve().parents[2] / "static" / "css" / "tokens.css"
_BLOCK = re.compile(r'\[data-theme="([a-z]+)"\]\s*\{(.*?)\n\}', re.S)
_HSL = re.compile(
    r"--([a-z0-9-]+):\s*hsl\(\s*(\d+),\s*(\d+)%,\s*(\d+)%\s*\)\s*;"
)


def parse_themes():
    """Return {theme: {token: (h, s, l)}} for opaque hsl() tokens."""
    css = TOKENS_FILE.read_text(encoding="utf-8")
    themes = {}
    for name, body in _BLOCK.findall(css):
        themes[name] = {
            token: (int(h), int(s), int(l)) for token, h, s, l in _HSL.findall(body)
        }
    return themes


def _to_rgb(h, s, l):
    """Convert HSL (degrees, percent, percent) to RGB floats in 0..1."""
    s, l = s / 100, l / 100
    c = (1 - abs(2 * l - 1)) * s
    x = c * (1 - abs((h / 60) % 2 - 1))
    m = l - c / 2
    sector = int(h // 60) % 6
    r, g, b = [(c, x, 0), (x, c, 0), (0, c, x), (0, x, c), (x, 0, c), (c, 0, x)][sector]
    return r + m, g + m, b + m


def _luminance(hsl):
    """Relative luminance per WCAG 2.x."""
    def channel(v):
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4

    r, g, b = (channel(v) for v in _to_rgb(*hsl))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(hsl_a, hsl_b):
    """Return the WCAG contrast ratio between two HSL colors."""
    la, lb = _luminance(hsl_a), _luminance(hsl_b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)
