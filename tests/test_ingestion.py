"""Tests for PDF extraction, scanned PDF detection, text cleaning, and metadata handling."""
import os
import tempfile
import unittest
import pymupdf

from knowledge_engine.ingestion.pdf_extractor import extract_document, extract_pdf
from knowledge_engine.ingestion.text_cleaner import clean_page_text, is_heading_line
from knowledge_engine.ingestion.metadata import normalize_category, compute_text_sha256


class TestIngestionAndCleaning(unittest.TestCase):

    def test_text_pdf_extraction_and_page_numbers(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            pdf_path = os.path.join(tmpdir, 'sample_agri.pdf')
            doc = pymupdf.open()
            p1 = doc.new_page()
            p1.insert_text((72, 72), "1. Nitrogen Management in Wheat\nApply split urea at crown root initiation stage for higher grain yield and tillering.", fontsize=11)
            p2 = doc.new_page()
            p2.insert_text((72, 72), "2. Irrigation Schedule\nProvide first critical irrigation 21 days after sowing on sandy loam soils.", fontsize=11)
            doc.save(pdf_path)
            doc.close()

            res = extract_pdf(pdf_path)
            self.assertTrue(res.success)
            self.assertFalse(res.needs_ocr)
            self.assertEqual(res.total_pages, 2)
            self.assertIn('Nitrogen Management', res.pages[0].text)
            self.assertEqual(res.pages[1].page_number, 2)

    def test_scanned_pdf_flagged_for_ocr(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            pdf_path = os.path.join(tmpdir, 'scanned_blank.pdf')
            doc = pymupdf.open()
            doc.new_page()  # No extractable text
            doc.save(pdf_path)
            doc.close()

            res = extract_pdf(pdf_path)
            self.assertFalse(res.success)
            self.assertTrue(res.needs_ocr)
            self.assertIn('OCR', res.error)

    def test_corrupted_pdf_handled_gracefully(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            bad_pdf = os.path.join(tmpdir, 'corrupt.pdf')
            with open(bad_pdf, 'wb') as f:
                f.write(b'not a valid pdf binary payload')
            res = extract_document(bad_pdf)
            self.assertFalse(res.success)
            self.assertIsNotNone(res.error)

    def test_text_cleaning_dehyphenation_and_boilerplate(self):
        raw = "Page 1 of 5\n\nIntegrated nutri-\nents management prevents soil degra-\ndation.\n\n- 2 -\n"
        cleaned = clean_page_text(raw)
        self.assertNotIn('Page 1 of 5', cleaned)
        self.assertNotIn('- 2 -', cleaned)
        self.assertIn('nutrients', cleaned)
        self.assertIn('degradation', cleaned)

    def test_heading_detection_and_category_normalization(self):
        self.assertTrue(is_heading_line('1. Soil pH Correction'))
        self.assertTrue(is_heading_line('## Tomato Late Blight'))
        self.assertEqual(normalize_category('government schemes'), 'government_schemes')
        self.assertEqual(normalize_category('uttarakhand'), 'regional_uttarakhand')
        self.assertEqual(compute_text_sha256('Hello   World'), compute_text_sha256('hello world'))


if __name__ == '__main__':
    unittest.main()
