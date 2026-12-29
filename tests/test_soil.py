"""
AgriSense - Soil Service Tests
Tests for the rule-based soil analysis service.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from services.soil_service import classify_nutrient, interpret_ph, analyze_soil


class TestNutrientClassification(unittest.TestCase):
    """Test nutrient level classification."""

    def test_low_nitrogen(self):
        result = classify_nutrient('N', 30)
        self.assertEqual(result['status'], 'Low')

    def test_medium_nitrogen(self):
        result = classify_nutrient('N', 75)
        self.assertEqual(result['status'], 'Medium')

    def test_high_nitrogen(self):
        result = classify_nutrient('N', 120)
        self.assertEqual(result['status'], 'High')

    def test_low_phosphorus(self):
        result = classify_nutrient('P', 15)
        self.assertEqual(result['status'], 'Low')

    def test_medium_phosphorus(self):
        result = classify_nutrient('P', 50)
        self.assertEqual(result['status'], 'Medium')

    def test_high_phosphorus(self):
        result = classify_nutrient('P', 100)
        self.assertEqual(result['status'], 'High')

    def test_low_potassium(self):
        result = classify_nutrient('K', 15)
        self.assertEqual(result['status'], 'Low')

    def test_medium_potassium(self):
        result = classify_nutrient('K', 50)
        self.assertEqual(result['status'], 'Medium')

    def test_high_potassium(self):
        result = classify_nutrient('K', 100)
        self.assertEqual(result['status'], 'High')

    def test_zero_value(self):
        result = classify_nutrient('N', 0)
        self.assertEqual(result['status'], 'Low')

    def test_boundary_values(self):
        """Test boundary values for nitrogen."""
        result_at_low = classify_nutrient('N', 50)
        self.assertEqual(result_at_low['status'], 'Medium')  # 50 is at the boundary

        result_below_low = classify_nutrient('N', 49)
        self.assertEqual(result_below_low['status'], 'Low')


class TestPhInterpretation(unittest.TestCase):
    """Test pH interpretation."""

    def test_strongly_acidic(self):
        result = interpret_ph(3.5)
        self.assertEqual(result['category'], 'Strongly Acidic')
        self.assertEqual(result['class'], 'critical')

    def test_slightly_acidic(self):
        result = interpret_ph(6.0)
        self.assertEqual(result['category'], 'Slightly Acidic')
        self.assertEqual(result['class'], 'good')

    def test_neutral(self):
        result = interpret_ph(7.0)
        self.assertEqual(result['category'], 'Neutral')
        self.assertEqual(result['class'], 'optimal')

    def test_slightly_alkaline(self):
        result = interpret_ph(8.0)
        self.assertEqual(result['category'], 'Slightly Alkaline')
        self.assertEqual(result['class'], 'good')

    def test_strongly_alkaline(self):
        result = interpret_ph(10.0)
        self.assertEqual(result['category'], 'Strongly Alkaline')
        self.assertEqual(result['class'], 'critical')


class TestSoilAnalysis(unittest.TestCase):
    """Test complete soil analysis."""

    def test_good_soil(self):
        result = analyze_soil(n=75, p=50, k=50, ph=7.0)
        self.assertEqual(result['overall_health'], 'Good')

    def test_poor_soil(self):
        result = analyze_soil(n=10, p=10, k=10, ph=3.5)
        self.assertEqual(result['overall_health'], 'Needs Attention')

    def test_has_recommendations(self):
        result = analyze_soil(n=10, p=10, k=50, ph=7.0)
        self.assertGreater(len(result['recommendations']), 0)

    def test_has_method_note(self):
        result = analyze_soil(n=75, p=50, k=50, ph=7.0)
        self.assertIn('method_note', result)
        self.assertIn('rule-based', result['method_note'].lower())

    def test_all_nutrients_present(self):
        result = analyze_soil(n=50, p=50, k=50, ph=7.0)
        self.assertIn('N', result['nutrients'])
        self.assertIn('P', result['nutrients'])
        self.assertIn('K', result['nutrients'])
        self.assertIn('ph', result)


if __name__ == '__main__':
    unittest.main()
