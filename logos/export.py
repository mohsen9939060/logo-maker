"""Turn one logo spec into downloadable files (SVG, PNG, PDF, ICO, ZIP)."""
import io
import struct
import zipfile

from logos import generator

PNG_SIZE = 2048
ICO_SIZES = (16, 32, 48, 64, 128, 256)
SOCIAL = {"square-1080": (1080, 1080), "story-1080x1920": (1080, 1920),
          "cover-1500x500": (1500, 500), "share-1200x630": (1200, 630)}
TYPES = {"svg": "image/svg+xml", "png": "image/png", "pdf": "application/pdf",
         "ico": "image/x-icon", "zip": "application/zip"}


class RendererMissing(generator.LogoError):
    """cairosvg or the system libcairo is not available."""


def _cairo():
    # Imported lazily so the app still runs without libcairo.
    try:
        import cairosvg
    except (ImportError, OSError) as exc:
        raise RendererMissing("PNG/PDF export needs cairosvg and libcairo") from exc
    return cairosvg


def _svg(spec, name, slogan, canvas="tight"):
    return generator.render_cached(spec, name, slogan, canvas).encode("utf-8")


def _png(spec, name, slogan, canvas="tight"):
    data = _svg(spec, name, slogan, canvas)
    if canvas != "tight":
        return _cairo().svg2png(bytestring=data, output_width=canvas[0], output_height=canvas[1])
    # Scale so that the longer side is PNG_SIZE pixels.
    w, h = (float(v) for v in data.split(b'viewBox="0 0 ', 1)[1].split(b'"', 1)[0].split())
    return _cairo().svg2png(bytestring=data, scale=PNG_SIZE / max(w, h))


def _ico(spec, name, slogan):
    """ICO container holding one PNG per size."""
    images = [_png(spec, name, slogan, (s, s)) for s in ICO_SIZES]
    offset = 6 + 16 * len(images)
    head = struct.pack("<HHH", 0, 1, len(images))
    for size, data in zip(ICO_SIZES, images):
        head += struct.pack("<BBBBHHII", size % 256, size % 256, 0, 0, 1, 32, len(data), offset)
        offset += len(data)
    return head + b"".join(images)


def _zip(spec, name, slogan):
    clear = generator.with_background(spec, "none")
    filled = spec if spec.bg != "none" else generator.with_background(spec, "solid")
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as archive:
        for label, item in (("logo", filled), ("logo-transparent", clear)):
            archive.writestr(f"{label}.svg", _svg(item, name, slogan))
            archive.writestr(f"{label}.png", _png(item, name, slogan))
            archive.writestr(f"{label}.pdf", _build("pdf", item, name, slogan))
        archive.writestr("favicon.ico", _ico(spec, name, slogan))
        for label, size in SOCIAL.items():
            archive.writestr(f"social/{label}.png", _png(filled, name, slogan, size))
    return out.getvalue()


def _build(fmt, spec, name, slogan):
    if fmt == "svg":
        return _svg(spec, name, slogan)
    if fmt == "png":
        return _png(spec, name, slogan)
    if fmt == "pdf":
        return _cairo().svg2pdf(bytestring=_svg(spec, name, slogan))
    if fmt == "ico":
        return _ico(spec, name, slogan)
    return _zip(spec, name, slogan)


def build(fmt, spec, name, slogan):
    """Return (bytes, content type) for a format listed in TYPES."""
    return _build(fmt, spec, name, slogan), TYPES[fmt]
