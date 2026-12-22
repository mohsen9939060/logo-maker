"""Font preview strips (SVG outlines, so no web fonts are needed)."""
from logos import palettes, shaping, svg, text as textlib
from logos.svg import Scene

# Tried in order after the sample for the interface language.
FALLBACK_SAMPLES = ("Star Cafe 123", "\u06a9\u0627\u0641\u0647 \u0633\u062a\u0627\u0631\u0647", "Abc", "\u06a9\u0627\u0641\u0647")
PREVIEW_PALETTE = palettes.BY_KEY["paper_mono"]
PREVIEW_WEIGHT = 500


def pick_sample(font_file, preferred):
    """First sample text the font can fully write (preferred language first), or ''."""
    for sample in (preferred, *FALLBACK_SAMPLES):
        if sample and font_file.supports(textlib.required_codepoints(sample)):
            return sample
    return ""


def render_preview(font_file, sample):
    """SVG strip showing ``sample`` set in ``font_file``; None if it cannot be drawn."""
    path = shaping.shape(font_file, sample, PREVIEW_WEIGHT, 0.0)
    if not path.d or path.missing:
        return None
    scene = Scene()
    scene.text(path, 0, 0, 1, PREVIEW_PALETTE.hex("ink"))
    return svg.compose(scene, PREVIEW_PALETTE, "solid", font_file.name, "strip")
