"""Text cleaning and script analysis for brand names and slogans.

Only pure functions live here: no fonts, no I/O.
"""
import re
import unicodedata
from dataclasses import dataclass

MAX_NAME_LEN = 40
MAX_SLOGAN_LEN = 60

# Arabic-script blocks (Persian, Sorani Kurdish, Arabic).
_ARABIC_RANGES = (
    (0x0600, 0x06FF), (0x0750, 0x077F), (0x08A0, 0x08FF),
    (0xFB50, 0xFDFF), (0xFE70, 0xFEFF),
)
# Letters that only exist in Sorani Kurdish (used to choose the shaping language).
# (written as escapes: rr, ll, o-hat, e-acute, ae)
SORANI_ONLY = frozenset("\u0695\u06b5\u06c6\u06ce\u06d5")
# Invisible joiners and direction marks: harmless, never required in a font cmap.
_INVISIBLE = frozenset("\u200c\u200d\u200e\u200f\u061c\ufeff")
# Common Arabic keyboard variants mapped to their Persian/Kurdish forms.
_NORMALIZE_MAP = {
    "\u064a": "\u06cc",  # Arabic yeh -> Farsi yeh
    "\u0643": "\u06a9",  # Arabic kaf -> Keheh
    "\u0649": "\u06cc",  # alef maksura -> Farsi yeh
    "\u06c0": "\u06d5",  # heh with yeh above -> ae
}
_SPACES = re.compile(r"\s+")


def is_arabic_script(ch):
    """Return True if ``ch`` belongs to an Arabic-script block."""
    code = ord(ch)
    return any(lo <= code <= hi for lo, hi in _ARABIC_RANGES)


def has_arabic_script(text):
    """Return True if any character of ``text`` is Arabic-script."""
    return any(is_arabic_script(ch) for ch in text)


def clean(text, max_len):
    """Normalize user input: NFC, no control chars, single spaces, length-limited."""
    text = unicodedata.normalize("NFC", text or "")
    text = "".join(_NORMALIZE_MAP.get(ch, ch) for ch in text)
    text = "".join(
        ch for ch in text
        if ch in _INVISIBLE or not unicodedata.category(ch).startswith("C")
    )
    return _SPACES.sub(" ", text).strip()[:max_len]


def required_codepoints(text):
    """Code points a font must contain to draw ``text`` without .notdef boxes."""
    return {
        ord(ch) for ch in text
        if ch not in _INVISIBLE and not ch.isspace()
    }


def shaping_language(text):
    """Pick the OpenType language tag for ``text``."""
    return "ckb" if SORANI_ONLY & set(text) else "fa"


def _strong_direction(ch):
    """Return 'rtl', 'ltr' or None (neutral/weak) for one character."""
    bidi = unicodedata.bidirectional(ch)
    if bidi in ("R", "AL"):
        return "rtl"
    if bidi == "L":
        return "ltr"
    return None


def _run_direction(ch):
    """Direction used when splitting runs: digits always read left-to-right, even inside Persian text."""
    if unicodedata.bidirectional(ch) in ("EN", "AN"):
        return "ltr"
    return _strong_direction(ch)


def is_rtl(text):
    """Base direction: first strong character decides (Arabic script wins ties)."""
    for ch in text:
        direction = _strong_direction(ch)
        if direction:
            return direction == "rtl"
    return False


@dataclass(frozen=True)
class Run:
    """A same-direction piece of text in logical order."""

    text: str
    rtl: bool


def split_runs(text):
    """Split ``text`` into direction runs; neutrals join the run they follow."""
    runs, buf, current = [], "", None
    for ch in text:
        direction = _run_direction(ch)
        if direction and current and direction != current:
            runs.append(Run(buf, current == "rtl"))
            buf = ""
        if direction:
            current = direction
        buf += ch
    if buf:
        runs.append(Run(buf, (current or "ltr") == "rtl"))
    return _settle_spaces(runs, is_rtl(text))


def _settle_spaces(runs, paragraph_rtl):
    """Spaces between runs of different direction take the paragraph direction (Unicode rule N2)."""
    runs = list(runs)
    for i in range(len(runs) - 1):
        left, right = runs[i], runs[i + 1]
        spaces = len(left.text) - len(left.text.rstrip())
        if spaces and left.rtl != paragraph_rtl and right.rtl == paragraph_rtl:
            runs[i] = Run(left.text[: len(left.text) - spaces], left.rtl)
            runs[i + 1] = Run(left.text[len(left.text) - spaces:] + right.text, right.rtl)
    return [run for run in runs if run.text]


def visual_runs(text):
    """Runs in left-to-right visual order, honoring the paragraph direction."""
    runs = split_runs(text)
    return list(reversed(runs)) if is_rtl(text) else runs


def words(text):
    """Split into words, keeping order."""
    return text.split(" ") if text else []


def initial(text):
    """First letter or digit of ``text`` (uppercase for cased scripts), for monograms."""
    for ch in text:
        if ch.isalnum():
            return ch.upper()
    return text[:1]


WRAP_AT = 20  # names longer than this (and with 2+ words) are split into two lines


def balanced_split(words):
    """Split words into two lines with the most similar character counts."""
    best, best_diff = 1, 10 ** 9
    for k in range(1, len(words)):
        diff = abs(len(" ".join(words[:k])) - len(" ".join(words[k:])))
        if diff < best_diff:
            best, best_diff = k, diff
    return " ".join(words[:best]), " ".join(words[best:])


def wrap_name(name):
    """Return ``name`` split into two lines (joined by a newline) when it is long."""
    parts = words(name)
    if len(name) <= WRAP_AT or len(parts) < 2:
        return name
    return "\n".join(balanced_split(parts))


def longest_line(name):
    """Length of the longest line of a (possibly wrapped) name."""
    return max((len(line) for line in wrap_name(name).split("\n")), default=0)
