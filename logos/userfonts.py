"""The user's own fonts: validation, safe storage, deletion and on/off switches.

Uploaded files are never stored under their original name: the folder comes
from a slug of the family name and the file name from a content hash, so a
hostile file name cannot reach the file system. WOFF/WOFF2 files are converted
to plain TTF/OTF because HarfBuzz reads only those.
"""
import hashlib
import io
import json
import os
import re
import shutil
import unicodedata
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import uharfbuzz as hb
from django.conf import settings
from fontTools.ttLib import TTFont

from logos import fonts as fontlib

MAX_FILE_BYTES = 15 * 1024 * 1024
MAX_UNPACKED_BYTES = 40 * 1024 * 1024  # guards against decompression bombs (WOFF2)
MAX_FILES = 100
MAX_TOTAL_BYTES = 200 * 1024 * 1024
MAX_UPLOADS_PER_REQUEST = 20
ALLOWED_SUFFIXES = frozenset({".ttf", ".otf", ".woff", ".woff2"})
# first four bytes -> container kind (TrueType collections 'ttcf' are deliberately not accepted)
MAGIC = {b"\x00\x01\x00\x00": "ttf", b"true": "ttf", b"OTTO": "otf", b"wOFF": "woff", b"wOF2": "woff2"}
ERROR_CODES = (
    "too_large", "bad_format", "invalid_font", "no_letters", "italic",
    "duplicate", "limit", "empty", "too_many",
)
_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,60}$")


class FontUploadError(Exception):
    """An upload was rejected; ``code`` is one of ERROR_CODES."""

    def __init__(self, code):
        super().__init__(code)
        self.code = code


@dataclass(frozen=True)
class Inspected:
    """Facts about a validated font."""

    data: bytes
    ext: str
    label: str
    restricted: bool
    sha256: str


def _root():
    root = Path(settings.USER_FONTS_DIR)
    root.mkdir(parents=True, exist_ok=True)
    return root


def _write_atomic(path, payload: bytes):
    tmp = path.with_name(f".{path.name}.tmp")
    tmp.write_bytes(payload)
    os.replace(tmp, path)


def _detect_kind(name, data):
    if Path(str(name).replace("\\", "/")).suffix.lower() not in ALLOWED_SUFFIXES:
        raise FontUploadError("bad_format")
    kind = MAGIC.get(data[:4])
    if kind is None:
        raise FontUploadError("bad_format")
    return kind


def _unpack(kind, data):
    """Return plain sfnt bytes (converting WOFF/WOFF2)."""
    if kind not in ("woff", "woff2"):
        return data
    try:
        font = TTFont(io.BytesIO(data))
        font.flavor = None
        out = io.BytesIO()
        font.save(out)
    except Exception as exc:  # noqa: BLE001 - any parser failure means "not a valid font"
        raise FontUploadError("invalid_font") from exc
    if out.tell() > MAX_UNPACKED_BYTES:
        raise FontUploadError("too_large")
    return out.getvalue()


def inspect_font(data, kind_hint=None):
    """Validate sfnt bytes and return Inspected, or raise FontUploadError."""
    try:
        font = TTFont(io.BytesIO(data), lazy=True)
        tables = set(font.keys())
        if not {"head", "hhea", "maxp", "cmap"} <= tables or not tables & {"glyf", "CFF ", "CFF2"}:
            raise ValueError("missing tables")
        cmap = font.getBestCmap() or {}
        os2 = font["OS/2"] if "OS/2" in font else None
        label = font["name"].getBestFamilyName() or ""
        restricted = bool(os2 is not None and os2.fsType & 0x2)
        italic = bool(os2 is not None and os2.fsSelection & 1)
        out_kind = "otf" if font.sfntVersion == "OTTO" else "ttf"
    except Exception as exc:  # noqa: BLE001
        raise FontUploadError("invalid_font") from exc
    if italic:
        raise FontUploadError("italic")
    codes = set(cmap)
    if len(codes & fontlib.LATIN) < 20 and len(codes & fontlib.PERSIAN) < 20:
        raise FontUploadError("no_letters")
    try:  # a real shaping smoke test: parses the font with HarfBuzz too
        face = hb.Face(hb.Blob(data))
        if face.upem <= 0:
            raise ValueError("bad upem")
        buf = hb.Buffer()
        buf.add_str("Abc" if len(codes & fontlib.LATIN) >= 20 else "\u0627\u0628\u062a")
        buf.guess_segment_properties()
        hb.shape(hb.Font(face), buf)
    except Exception as exc:  # noqa: BLE001
        raise FontUploadError("invalid_font") from exc
    return Inspected(data, out_kind, label, restricted, hashlib.sha256(data).hexdigest())


def _clean_label(label):
    label = "".join(ch for ch in unicodedata.normalize("NFC", label or "") if ch.isprintable())
    return " ".join(label.split())[:60]


def slugify(label):
    """ASCII folder name for a family label ('font-<hash>' when nothing ASCII remains)."""
    ascii_text = unicodedata.normalize("NFKD", label).encode("ascii", "ignore").decode().lower()
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_text).strip("-")[:40]
    return slug or "font-" + hashlib.sha1(label.encode("utf-8")).hexdigest()[:6]


def _safe_original_name(name):
    base = Path(str(name).replace("\\", "/")).name
    return "".join(ch for ch in base if ch.isprintable())[:80]


def _all_metas():
    """{slug: meta dict} for every user family folder."""
    root = _root()
    return {d.name: fontlib._read_meta(d) for d in sorted(root.iterdir()) if d.is_dir()}


def add_font(name, data, allow_slogan=False, label=None):
    """Validate and store one uploaded font; return the family slug."""
    if not data:
        raise FontUploadError("empty")
    if len(data) > MAX_FILE_BYTES:
        raise FontUploadError("too_large")
    info = inspect_font(_unpack(_detect_kind(name, data), data))
    metas = _all_metas()
    known = {meta_file["sha256"] for m in metas.values() for meta_file in m.get("files", {}).values()}
    if info.sha256 in known:
        raise FontUploadError("duplicate")
    count = sum(len(m.get("files", {})) for m in metas.values())
    total = sum(f.get("size", 0) for m in metas.values() for f in m.get("files", {}).values())
    if count >= MAX_FILES or total + len(info.data) > MAX_TOTAL_BYTES:
        raise FontUploadError("limit")

    family_label = _clean_label(label) or _clean_label(info.label) or "Font"
    slug = slugify(family_label)
    folder = _root() / slug
    folder.mkdir(exist_ok=True)
    filename = f"{slug}-{info.sha256[:10]}.{info.ext}"
    _write_atomic(folder / filename, info.data)
    meta = fontlib._read_meta(folder)
    meta.setdefault("files", {})[filename] = {
        "sha256": info.sha256, "size": len(info.data), "warning": info.restricted,
        "original_name": _safe_original_name(name),
        "added": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    meta["label"] = meta.get("label") or family_label
    meta["allow_slogan"] = bool(allow_slogan)
    _write_atomic(folder / fontlib.META_FILE, json.dumps(meta, ensure_ascii=False, indent=1).encode("utf-8"))
    fontlib.clear_catalog_cache()
    return slug


def delete_family(slug):
    """Delete a user family folder; return True if something was removed."""
    if not _SLUG_RE.match(slug or ""):
        return False
    root = _root().resolve()
    folder = (root / slug).resolve()
    if folder.parent != root or not folder.is_dir():
        return False
    shutil.rmtree(folder)
    _set_disabled(f"user-{slug}", False)
    fontlib.clear_catalog_cache()
    return True


def _set_disabled(family, disabled):
    current = set(fontlib.load_disabled())
    current.discard(family)
    if disabled:
        current.add(family)
    path = Path(settings.FONTS_STATE_FILE)
    path.parent.mkdir(parents=True, exist_ok=True)
    _write_atomic(path, json.dumps({"disabled": sorted(current)}, indent=1).encode("utf-8"))


def set_enabled(family, enabled):
    """Turn a (bundled or user) family on or off; return False for unknown families."""
    if family not in fontlib.get_catalog().families():
        return False
    _set_disabled(family, not enabled)
    fontlib.clear_catalog_cache()
    return True
