"""Tests for LLM-free deterministic evidence extraction, citation builder, and refusal safety."""
import unittest

from knowledge_engine import config
from knowledge_engine.retrieval.hybrid_search import HybridRetriever
from knowledge_engine.answering.response_builder import build_rag_response


class TestAnsweringPipeline(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        from services.knowledge_service import ensure_index_ready
        ensure_index_ready()
        cls.retriever = HybridRetriever()

    def test_grounded_response_with_citations_and_no_llm(self):
        ret = self.retriever.retrieve('How should acidic agricultural soil be managed?', top_k=4, mode='hybrid')
        ans = build_rag_response(ret)
        self.assertTrue(ans['success'])
        self.assertFalse(ans['insufficient_evidence'])
        self.assertFalse(ans['llm_used'])
        self.assertGreater(len(ans['sources']), 0)
        self.assertGreater(len(ans['passages']), 0)
        for src in ans['sources']:
            self.assertTrue(src['title'])
            self.assertTrue(src['organization'])
            self.assertTrue(src['pages'])
            self.assertIn(src['source_type'], config.SOURCE_TYPES)

    def test_insufficient_evidence_returns_exact_refusal_message(self):
        ret = self.retriever.retrieve('What is the escape velocity of Jupiter and Bitcoin futures margin formula?', top_k=5)
        ans = build_rag_response(ret)
        self.assertTrue(ans['insufficient_evidence'])
        self.assertEqual(ans['answer_text'], config.INSUFFICIENT_EVIDENCE_MESSAGE)
        self.assertEqual(ans['sources'], [])
        self.assertEqual(ans['passages'], [])

    def test_source_distinction_between_official_fao_and_curated(self):
        ret = self.retriever.retrieve('Save and Grow sustainable cereal production wheat rice maize', top_k=5)
        ans = build_rag_response(ret)
        types = [s['source_type'] for s in ans['sources']]
        self.assertIn('international_guideline', types)


if __name__ == '__main__':
    unittest.main()
