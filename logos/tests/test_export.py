import io
import zipfile

from django.test import TestCase
from django.urls import reverse

from logos import export, generator
from logos.tests.helpers import FA, FixtureFonts


class ExportTests(FixtureFonts, TestCase):
    def get(self, fmt, **extra):
        spec = generator.generate(FA, "", 0)[0]
        params = {"name": FA, "layout": spec.layout, "font": spec.font, "weight": spec.weight,
                  "palette": spec.palette, "bg": spec.bg, "seed": spec.seed, "case": spec.case,
                  "tracking": spec.tracking, "symbol": spec.symbol, "frame": spec.frame,
                  "sstyle": spec.sstyle, "fmt": fmt, **extra}
        return self.client.get(reverse("export"), params)

    def test_every_format(self):
        magic = {"svg": b"<svg", "png": b"\x89PNG", "pdf": b"%PDF", "ico": b"\0\0\1\0", "zip": b"PK"}
        for fmt, start in magic.items():
            response = self.get(fmt)
            self.assertEqual(response.status_code, 200, fmt)
            self.assertTrue(response.content.startswith(start), fmt)
            self.assertIn("attachment", response["Content-Disposition"])

    def test_zip_contents(self):
        names = zipfile.ZipFile(io.BytesIO(self.get("zip").content)).namelist()
        self.assertEqual(len(names), 7 + len(export.SOCIAL))

    def test_bad_format(self):
        self.assertEqual(self.get("exe").status_code, 400)
