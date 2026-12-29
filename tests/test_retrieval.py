"""Tests for local embeddings, FAISS semantic search, BM25 keyword search, and hybrid ranking."""
import unittest
import numpy as np

from knowledge_engine.embeddings.embedding_model import encode_texts, get_embedding_info
from knowledge_engine.retrieval.hybrid_search import HybridRetriever


class TestHybridRetrieval(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        from services.knowledge_service import ensure_index_ready
        ensure_index_ready()
        cls.retriever = HybridRetriever()

    def test_local_embedding_model_normalized_384d(self):
        info = get_embedding_info()
        self.assertTrue(info['local_execution'])
        self.assertFalse(info['external_llm_api'])
        vecs = encode_texts(['nitrogen deficiency in wheat', 'tomato late blight management'])
        self.assertEqual(vecs.shape, (2, 384))
        norms = np.linalg.norm(vecs, axis=1)
        np.testing.assert_allclose(norms, [1.0, 1.0], atol=1e-4)

    def test_hybrid_semantic_and_keyword_retrieval(self):
        for mode in ('hybrid', 'semantic', 'keyword'):
            res = self.retriever.retrieve('How can nitrogen deficiency be managed in wheat?', top_k=5, mode=mode)
            self.assertTrue(res['success'])
            self.assertFalse(res['insufficient_evidence'], f"Expected passages for mode={mode}")
            self.assertGreater(len(res['passages']), 0)
            self.assertIn('wheat', res['signals']['crops'])

    def test_exact_acronym_keyword_match_pmfby(self):
        res = self.retriever.retrieve('PMFBY Kharif Rabi premium ceiling percentage', top_k=3, mode='hybrid')
        self.assertTrue(res['success'])
        self.assertFalse(res['insufficient_evidence'])
        doc_ids = [p['doc_id'] for p in res['passages']]
        self.assertIn('agrisense_indian_gov_schemes', doc_ids)

    def test_category_filter_respected(self):
        res = self.retriever.retrieve(
            'crop insurance eligibility and documents',
            top_k=4,
            mode='hybrid',
            filters={'category': 'government_schemes'},
        )
        self.assertTrue(res['success'])
        for p in res['passages']:
            self.assertEqual(p['category'], 'government_schemes')

    def test_unrelated_query_rejected_gracefully(self):
        for mode in ('hybrid', 'semantic', 'keyword'):
            res = self.retriever.retrieve(
                'How do I replace a cracked OLED screen on an iPhone 15 smartphone?',
                top_k=5,
                mode=mode,
            )
            self.assertTrue(res['insufficient_evidence'], f"Out-of-domain query leaked in mode={mode}")
            self.assertEqual(len(res['passages']), 0)

    def test_empty_query_handled(self):
        res = self.retriever.retrieve('   ', top_k=5)
        self.assertFalse(res['success'])
        self.assertTrue(res['insufficient_evidence'])


if __name__ == '__main__':
    unittest.main()
