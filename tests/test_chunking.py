"""Tests for heading-aware overlapping chunker and duplicate suppression."""
import unittest
from knowledge_engine.ingestion.chunker import chunk_document_pages


class TestChunkingPipeline(unittest.TestCase):

    def test_chunk_overlap_and_page_provenance(self):
        p1_para1 = "## Soil Nitrogen\n" + " ".join(["Nitrogen encourages vigorous wheat leaf growth and tillering."] * 35)
        p1_para2 = " ".join(["Split urea doses reduce nitrate leaching during early monsoon showers."] * 35)
        p2_para1 = "## Acidic Soils\n" + " ".join(["Agricultural limestone neutralizes excess soil acidity below pH 6.0."] * 35)

        cleaned_pages = [
            (1, f"{p1_para1}\n\n{p1_para2}"),
            (2, p2_para1),
        ]
        chunks = chunk_document_pages('test_doc', cleaned_pages, target_words=280, max_words=400, overlap_words=45)
        self.assertGreaterEqual(len(chunks), 2)
        for ch in chunks:
            self.assertLessEqual(ch.word_count, 420)
            self.assertGreaterEqual(ch.page_start, 1)
            self.assertLessEqual(ch.page_end, 2)
            self.assertTrue(ch.section_heading)

    def test_duplicate_passage_suppression(self):
        repeated_block = " ".join(["Early blight caused by Alternaria solani shows concentric target rings on tomato leaves."] * 15)
        cleaned_pages = [(1, repeated_block), (2, repeated_block)]
        chunks = chunk_document_pages('dup_doc', cleaned_pages, target_words=100, max_words=200, overlap_words=0)
        hashes = [c.chunk_hash for c in chunks]
        self.assertEqual(len(hashes), len(set(hashes)))


if __name__ == '__main__':
    unittest.main()
