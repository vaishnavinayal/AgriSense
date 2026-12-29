"""
AgriSense - Fertilizer Service Tests
Tests for the rule-based fertilizer recommendation service.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from services.fertilizer_service import get_fertilizer_recommendation


class TestFertilizerRecommendation(unittest.TestCase):
    """Test fertilizer recommendation logic."""

    def test_low_nitrogen_triggers_recommendation(self):
        result = get_fertilizer_recommendation(n=10, p=50, k=50)
        self.assertIn('N', result['deficiencies'])
        self.assertEqual(result['overall_status'], 'deficient')

    def test_low_phosphorus_triggers_recommendation(self):
        result = get_fertilizer_recommendation(n=75, p=10, k=50)
        self.assertIn('P', result['deficiencies'])

    def test_low_potassium_triggers_recommendation(self):
        result = get_fertilizer_recommendation(n=75, p=50, k=10)
        self.assertIn('K', result['deficiencies'])

    def test_adequate_nutrients_no_recommendations(self):
        result = get_fertilizer_recommendation(n=75, p=50, k=50)
        self.assertEqual(len(result['deficiencies']), 0)
        self.assertEqual(result['overall_status'], 'adequate')

    def test_multiple_deficiencies(self):
        result = get_fertilizer_recommendation(n=10, p=10, k=10)
        self.assertGreaterEqual(len(result['deficiencies']), 2)

    def test_high_nutrient_detected(self):
        result = get_fertilizer_recommendation(n=130, p=50, k=50)
        self.assertIn('N', result['excesses'])

    def test_recommendations_have_fertilizers(self):
        result = get_fertilizer_recommendation(n=10, p=50, k=50)
        for rec in result['recommendations']:
            self.assertIn('fertilizers', rec)
            self.assertGreater(len(rec['fertilizers']), 0)

    def test_recommendations_have_explanations(self):
        result = get_fertilizer_recommendation(n=10, p=50, k=50)
        for rec in result['recommendations']:
            self.assertIn('explanation', rec)
            self.assertGreater(len(rec['explanation']), 0)

    def test_crop_context_included(self):
        result = get_fertilizer_recommendation(n=10, p=50, k=50, predicted_crop='rice')
        self.assertIn('rice', result['crop_note'].lower())

    def test_method_note_present(self):
        result = get_fertilizer_recommendation(n=75, p=50, k=50)
        self.assertIn('method_note', result)
        self.assertIn('rule-based', result['method_note'].lower())

    def test_mixed_status(self):
        """Test with one low and one high nutrient."""
        result = get_fertilizer_recommendation(n=10, p=50, k=130)
        self.assertIn('N', result['deficiencies'])
        self.assertIn('K', result['excesses'])
        self.assertEqual(result['overall_status'], 'imbalanced')


if __name__ == '__main__':
    unittest.main()
