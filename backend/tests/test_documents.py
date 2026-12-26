"""Regression of the Pillow-free document pipeline, including real QR decoding."""
import importlib.util
import io
import unittest
from pathlib import Path

import png
import pypdfium2 as pdfium
import zxingcpp
from pypdf import PdfReader
from app.documents import pdf_document, qr_image

FONT_DIR = Path(__file__).resolve().parents[2] / "assets" / "fonts"
URL = "https://synthetic.example/verify/#code=00000000-0000-4000-8000-000000000001"
ROW = dict(issuer="Каспий Дарыны", kind="diploma", recipient="Сынақ Оқушы",
           purpose="Математика олимпиадасы", achievement="І орын",
           number="DEMO-001", issued_on="2026-12-26")


class DocumentTests(unittest.TestCase):
    def test_qr_and_pdf(self):
        # Test-only independent decoder, no Pillow needed for either image.
        width, height, rows, meta = png.Reader(bytes=qr_image(URL)).asDirect()
        self.assertEqual(meta["planes"], 1)
        pixels = bytes(255 if v else 0 for row in rows for v in row)
        barcode = zxingcpp.read_barcode(memoryview(pixels).cast("B", (height, width)))
        self.assertIsNotNone(barcode)
        self.assertEqual(barcode.text, URL)

        result = pdf_document(ROW, URL, FONT_DIR)
        page = PdfReader(io.BytesIO(result)).pages[0]
        for text in (ROW["issuer"], "ДИПЛОМ", ROW["recipient"], ROW["purpose"],
                     ROW["achievement"], "№ " + ROW["number"], ROW["issued_on"]):
            self.assertIn(text, page.extract_text())
        self.assertFalse(page.images, "QR must remain vector, not an embedded raster")
        with pdfium.PdfDocument(result) as document:
            pdf_page = document[0]
            try:
                bitmap = pdf_page.render(scale=200 / 72, force_bitmap_format=pdfium.raw.FPDFBitmap_Gray)
                try:
                    data = memoryview(bitmap.buffer).cast("B")
                    pixels = b"".join(bytes(data[i * bitmap.stride:i * bitmap.stride + bitmap.width])
                                      for i in range(bitmap.height))
                    barcode = zxingcpp.read_barcode(memoryview(pixels).cast("B", (bitmap.height, bitmap.width)))
                    self.assertIsNotNone(barcode)
                    self.assertEqual(barcode.text, URL)
                finally:
                    bitmap.close()
            finally:
                pdf_page.close()

    def test_pdf_text_is_data_and_bounds_are_enforced(self):
        # Delimiter-looking text cannot inject PDF operators.
        row = dict(ROW, recipient="Демо <(Name)> / BT ET", kind="certificate")
        content = PdfReader(io.BytesIO(pdf_document(row, URL, FONT_DIR))).pages[0].extract_text()
        self.assertIn(row["recipient"], content)
        self.assertIn("СЕРТИФИКАТ", content)
        with self.assertRaises(ValueError):
            pdf_document(dict(ROW, recipient="\U0001f600"), URL, FONT_DIR)
        with self.assertRaises(ValueError):
            pdf_document(dict(ROW, purpose="W" * 300), URL, FONT_DIR)

    def test_runtime_has_no_pillow_or_reportlab(self):
        # Run in the clean CI virtual environment; neither is a runtime dependency.
        self.assertIsNone(importlib.util.find_spec("PIL"))
        self.assertIsNone(importlib.util.find_spec("reportlab"))
