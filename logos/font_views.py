"""Views of the Fonts page: list, upload, delete, on/off switch and preview strips."""
from collections import Counter
from urllib.parse import urlencode

from django.http import HttpResponse
from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.http import require_GET, require_POST

from core import i18n
from logos import fonts as fontlib, previews, text as textlib, userfonts


def _redirect(**params):
    response = HttpResponse(status=303)
    query = f"?{urlencode(params)}" if params else ""
    response["Location"] = reverse("fonts") + query
    return response


def _weights_label(files):
    """Weight facts: ('variable', (min, max)) or ('static', [weights])."""
    variable = next((f for f in files if f.is_variable), None)
    if variable:
        return "variable", variable.wght_range
    return "static", sorted({f.weight for f in files})


def _family_row(family, files, catalog, lang):
    first = files[0]
    preview_file = min(files, key=lambda f: abs(f.effective_weight(500) - 500))
    kind, weights = _weights_label(files)
    latin, persian, sorani = (any(flags) for flags in zip(*[f.scripts() for f in files]))
    sample = previews.pick_sample(preview_file, i18n.translate("fonts.sample", lang))
    return {
        "family": family, "name": first.name, "is_user": first.is_user,
        "enabled": catalog.is_enabled(family), "files": len(files),
        "weights_kind": kind, "weights": weights,
        "weights_text": ", ".join(str(w) for w in weights) if kind == "static" else "",
        "scripts": (("latin", latin), ("persian", persian), ("sorani", sorani)),
        "slogan_ok": first.is_user and first.allow_slogan,
        "warning": any(f.warning for f in files),
        "preview": f"{reverse('font_preview')}?{urlencode({'key': preview_file.key, 'text': sample})}",
    }


def _parse_status(params):
    """Success count and error list from the redirect query (values are validated)."""
    try:
        ok = max(0, min(999, int(params.get("ok", 0))))
    except ValueError:
        ok = 0
    errors = []
    for item in params.get("err", "").split(","):
        code, _, number = item.partition(":")
        if code in userfonts.ERROR_CODES and number.isdigit():
            errors.append({"key": f"fonts.error.{code}", "count": min(int(number), 999)})
    return ok, errors


@require_GET
def fonts_page(request):
    """List all fonts with previews, plus the upload form."""
    catalog = fontlib.get_catalog()
    rows = [_family_row(f, files, catalog, request.lang) for f, files in sorted(catalog.families().items())]
    ok, errors = _parse_status(request.GET)
    return render(request, "logos/fonts.html", {
        "mine": [r for r in rows if r["is_user"]],
        "bundled": [r for r in rows if not r["is_user"]],
        "ok_count": ok, "errors": errors,
        "max_mb": userfonts.MAX_FILE_BYTES // (1024 * 1024),
    })


@require_POST
def fonts_upload(request):
    """Add one or more uploaded fonts, then redirect with a summary."""
    files = request.FILES.getlist("font")
    errors, added = Counter(), 0
    if not files:
        errors["empty"] += 1
    if len(files) > userfonts.MAX_UPLOADS_PER_REQUEST:
        errors["too_many"] += 1
        files = files[: userfonts.MAX_UPLOADS_PER_REQUEST]
    allow_slogan = request.POST.get("allow_slogan") == "1"
    for upload in files:
        if upload.size > userfonts.MAX_FILE_BYTES:
            errors["too_large"] += 1
            continue
        try:
            userfonts.add_font(upload.name, upload.read(userfonts.MAX_FILE_BYTES + 1), allow_slogan)
        except userfonts.FontUploadError as exc:
            errors[exc.code] += 1
        else:
            added += 1
    params = {"ok": added}
    if errors:
        params["err"] = ",".join(f"{code}:{n}" for code, n in sorted(errors.items()))
    return _redirect(**params)


@require_POST
def fonts_delete(request):
    """Delete one of the user's own font families."""
    family = request.POST.get("family", "")
    if not family.startswith("user-") or not userfonts.delete_family(family[len("user-"):]):
        return HttpResponse("unknown font", status=400, content_type="text/plain")
    return _redirect()


@require_POST
def fonts_toggle(request):
    """Turn a font family on or off for logo generation."""
    enabled = request.POST.get("enabled") == "1"
    if not userfonts.set_enabled(request.POST.get("family", ""), enabled):
        return HttpResponse("unknown font", status=400, content_type="text/plain")
    return _redirect()


@require_GET
def font_preview(request):
    """A preview strip (SVG) for one catalog font."""
    font = fontlib.get_catalog().get(request.GET.get("key", ""))
    if font is None:
        return HttpResponse("unknown font", status=400, content_type="text/plain")
    wanted = textlib.clean(request.GET.get("text"), 30)
    sample = previews.pick_sample(font, wanted)
    svg_text = previews.render_preview(font, sample) if sample else None
    if svg_text is None:
        return HttpResponse("cannot draw sample", status=400, content_type="text/plain")
    response = HttpResponse(svg_text, content_type="image/svg+xml; charset=utf-8")
    response["Cache-Control"] = "private, max-age=300"
    return response
