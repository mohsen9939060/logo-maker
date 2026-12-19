"""Turn text into SVG path data using HarfBuzz (correct Persian/Sorani joining)."""
from dataclasses import dataclass
from functools import lru_cache

import uharfbuzz as hb
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.teePen import TeePen
from fontTools.pens.transformPen import TransformPen

from logos import text as textlib

EM = 100.0  # all paths are drawn at a font size of 100 units


def _num(value):
    """Compact number formatting (2 decimals, no trailing zeros)."""
    out = f"{value:.2f}".rstrip("0").rstrip(".")
    return "0" if out in ("-0", "") else out


@dataclass(frozen=True)
class TextPath:
    """Outline of a line of text. Baseline is y=0, y grows downwards."""

    d: str
    x0: float
    y0: float
    x1: float
    y1: float
    missing: int  # number of .notdef glyphs (0 means fully supported)

    @property
    def width(self):
        """Ink width."""
        return self.x1 - self.x0

    @property
    def height(self):
        """Ink height."""
        return self.y1 - self.y0


EMPTY = TextPath("", 0.0, 0.0, 0.0, 0.0, 0)


@lru_cache(maxsize=64)
def _face(path):
    return hb.Face(hb.Blob.from_file_path(str(path)))


def _shape_run(font_file, run, weight, tracking, pen_x, language, out_pens, origin=(0.0, 0.0)):
    """Shape one direction run; draw glyphs; return (new_pen_x, missing)."""
    face = _face(str(font_file.path))
    font = hb.Font(face)
    if font_file.is_variable:
        font.set_variations({"wght": font_file.effective_weight(weight)})
    buf = hb.Buffer()
    buf.add_str(run.text)
    arabic = textlib.has_arabic_script(run.text)
    buf.direction = "rtl" if run.rtl else "ltr"
    buf.script = "Arab" if arabic else "Latn"
    buf.language = language if arabic else "en"
    features = {"kern": True}
    if tracking:
        features.update({"liga": False, "clig": False})
    hb.shape(font, buf, features)
    scale = EM / face.upem
    glyphs = list(zip(buf.glyph_infos, buf.glyph_positions))
    missing = 0
    for index, (info, pos) in enumerate(glyphs):
        if info.codepoint == 0:
            missing += 1
        matrix = (scale, 0, 0, -scale, (pen_x + pos.x_offset) * scale + origin[0], -pos.y_offset * scale + origin[1])
        font.draw_glyph_with_pen(info.codepoint, TransformPen(out_pens, matrix))
        advance = pos.x_advance
        if tracking and not run.rtl and index < len(glyphs) - 1:
            advance += tracking * face.upem
        pen_x += advance
    return pen_x, missing


def _draw_line(font_file, line, weight, tracking, pen, origin):
    """Shape one line (all its direction runs) into ``pen``; return the .notdef count."""
    language = textlib.shaping_language(line)
    pen_x, missing = 0, 0
    for run in textlib.visual_runs(line):
        run_tracking = 0.0 if textlib.has_arabic_script(run.text) else tracking
        pen_x, miss = _shape_run(font_file, run, weight, run_tracking, pen_x, language, pen, origin)
        missing += miss
    return missing


LINE_GAP = 25.0  # space between wrapped lines, in units of 1/100 em


@lru_cache(maxsize=2048)
def shape(font_file, text, weight=400, tracking=0.0):
    """Shape ``text`` with ``font_file`` into a TextPath.

    ``tracking`` is extra letter spacing in em; it is only applied to Latin
    runs because spacing would break Arabic-script joining. A newline starts
    a new line; lines are centered on each other.
    """
    lines = [line for line in text.split("\n") if line.strip()]
    if not lines:
        return EMPTY
    svg_pen = SVGPathPen(None, ntos=_num)
    bounds = BoundsPen(None)
    tee = TeePen(svg_pen, bounds)
    missing = 0
    if len(lines) == 1:
        missing = _draw_line(font_file, lines[0], weight, tracking, tee, (0.0, 0.0))
    else:
        parts = [shape(font_file, line, weight, tracking) for line in lines]
        baseline = 0.0
        for index, (line, part) in enumerate(zip(lines, parts)):
            if index:
                baseline = baseline + parts[index - 1].y1 + LINE_GAP - part.y0
            origin = (-(part.x0 + part.x1) / 2, baseline)
            missing += _draw_line(font_file, line, weight, tracking, tee, origin)
    if bounds.bounds is None:
        # Nothing was drawn. Keep the .notdef count so callers can tell "no ink" from "unsupported".
        return TextPath("", 0.0, 0.0, 0.0, 0.0, missing)
    x0, y0, x1, y1 = bounds.bounds
    return TextPath(svg_pen.getCommands(), x0, y0, x1, y1, missing)
