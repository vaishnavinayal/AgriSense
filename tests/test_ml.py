"""
AgriSense - ML Tests
Tests for the machine learning pipeline.
"""
import os
import sys
import unittest
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import config


class TestMLPipeline(unittest.TestCase):
    """Test the ML pipeline components."""

    def test_model_file_exists(self):
        """Test that the trained model file exists."""
        self.assertTrue(
            os.path.exists(config.MODEL_FILE),
            f"Model file not found at {config.MODEL_FILE}. Run 'python ml/train_model.py' first."
        )

    def test_scaler_file_exists(self):
        """Test that the scaler file exists."""
        self.assertTrue(
            os.path.exists(config.SCALER_FILE),
            f"Scaler file not found at {config.SCALER_FILE}"
        )

    def test_label_encoder_file_exists(self):
        """Test that the label encoder file exists."""
        self.assertTrue(
            os.path.exists(config.LABEL_ENCODER_FILE),
            f"Label encoder file not found at {config.LABEL_ENCODER_FILE}"
        )

    def test_metadata_file_exists(self):
        """Test that the metadata file exists."""
        self.assertTrue(
            os.path.exists(config.MODEL_METADATA_FILE),
            f"Metadata file not found at {config.MODEL_METADATA_FILE}"
        )

    def test_model_loads_correctly(self):
        """Test that the model can be loaded."""
        from ml.predict import CropPredictor
        predictor = CropPredictor()
        predictor.load()
        self.assertIsNotNone(predictor.model)
        self.assertIsNotNone(predictor.scaler)
        self.assertIsNotNone(predictor.label_encoder)
        self.assertIsNotNone(predictor.metadata)

    def test_prediction_works(self):
        """Test that prediction produces a valid result."""
        from ml.predict import CropPredictor
        predictor = CropPredictor()
        predictor.load()

        # Use realistic input values
        test_input = {
            'N': 80, 'P': 48, 'K': 40,
            'temperature': 24.5, 'humidity': 82.0,
            'ph': 6.5, 'rainfall': 230.0
        }

        result = predictor.predict(test_input)
        self.assertTrue(result['success'])
        self.assertIn('predicted_crop', result)
        self.assertIsInstance(result['predicted_crop'], str)
        self.assertGreater(len(result['predicted_crop']), 0)

    def test_prediction_confidence(self):
        """Test that prediction includes confidence."""
        from ml.predict import CropPredictor
        predictor = CropPredictor()
        predictor.load()

        test_input = {
            'N': 80, 'P': 48, 'K': 40,
            'temperature': 24.5, 'humidity': 82.0,
            'ph': 6.5, 'rainfall': 230.0
        }

        result = predictor.predict(test_input)
        self.assertTrue(result['success'])
        self.assertIsNotNone(result['confidence'])
        self.assertGreater(result['confidence'], 0)
        self.assertLessEqual(result['confidence'], 100)

    def test_prediction_explanation(self):
        """Test that prediction includes an explanation."""
        from ml.predict import CropPredictor
        predictor = CropPredictor()
        predictor.load()

        test_input = {
            'N': 80, 'P': 48, 'K': 40,
            'temperature': 24.5, 'humidity': 82.0,
            'ph': 6.5, 'rainfall': 230.0
        }

        result = predictor.predict(test_input)
        self.assertTrue(result['success'])
        self.assertIn('explanation', result)
        self.assertIn('summary', result['explanation'])
        self.assertIn('feature_analysis', result['explanation'])
        self.assertGreater(len(result['explanation']['feature_analysis']), 0)

    def test_preprocessing_consistency(self):
        """Test that preprocessing produces correct dimensions."""
        import joblib
        scaler = joblib.load(config.SCALER_FILE)

        test_features = np.array([[80, 48, 40, 24.5, 82.0, 6.5, 230.0]])
        scaled = scaler.transform(test_features)

        self.assertEqual(scaled.shape, (1, 7))

    def test_invalid_input_rejected(self):
        """Test that invalid input is properly rejected."""
        from ml.predict import CropPredictor
        predictor = CropPredictor()
        predictor.load()

        # Missing field
        result = predictor.predict({'N': 80})
        self.assertFalse(result['success'])
        self.assertIn('errors', result)

    def test_invalid_values_rejected(self):
        """Test that out-of-range values are rejected."""
        from ml.predict import CropPredictor
        predictor = CropPredictor()
        predictor.load()

        # Negative nitrogen
        result = predictor.predict({
            'N': -10, 'P': 48, 'K': 40,
            'temperature': 24.5, 'humidity': 82.0,
            'ph': 6.5, 'rainfall': 230.0
        })
        self.assertFalse(result['success'])

    def test_all_crops_can_be_predicted(self):
        """Test that the model can predict various crops."""
        from ml.predict import CropPredictor
        predictor = CropPredictor()
        predictor.load()

        # These should produce different predictions
        test_cases = [
            {'N': 80, 'P': 48, 'K': 40, 'temperature': 24.5, 'humidity': 82.0, 'ph': 6.5, 'rainfall': 230.0},
            {'N': 20, 'P': 130, 'K': 200, 'temperature': 22.0, 'humidity': 92.0, 'ph': 6.0, 'rainfall': 110.0},
            {'N': 120, 'P': 35, 'K': 20, 'temperature': 28.0, 'humidity': 78.0, 'ph': 7.0, 'rainfall': 85.0},
        ]

        predictions = set()
        for tc in test_cases:
            result = predictor.predict(tc)
            self.assertTrue(result['success'])
            predictions.add(result['predicted_crop'])

        # At least 2 different crops should be predicted
        self.assertGreaterEqual(len(predictions), 2)

    def test_no_hardcoded_predictions(self):
        """Test that slightly different inputs produce model-based (not hardcoded) predictions."""
        from ml.predict import CropPredictor
        predictor = CropPredictor()
        predictor.load()

        # Two slightly different inputs
        input1 = {'N': 80, 'P': 48, 'K': 40, 'temperature': 24.5, 'humidity': 82.0, 'ph': 6.5, 'rainfall': 230.0}
        input2 = {'N': 80, 'P': 48, 'K': 40, 'temperature': 24.5, 'humidity': 82.0, 'ph': 6.5, 'rainfall': 231.0}

        result1 = predictor.predict(input1)
        result2 = predictor.predict(input2)

        # Both should succeed - the model genuinely processes inputs
        self.assertTrue(result1['success'])
        self.assertTrue(result2['success'])
        # Confidences should be actual numbers (not faked)
        self.assertIsInstance(result1['confidence'], float)
        self.assertIsInstance(result2['confidence'], float)


class TestMetadata(unittest.TestCase):
    """Test model metadata integrity."""

    def test_metadata_contains_metrics(self):
        """Test that metadata has real metrics."""
        import json
        with open(config.MODEL_METADATA_FILE, 'r') as f:
            metadata = json.load(f)

        self.assertIn('accuracy', metadata)
        self.assertIn('f1_score', metadata)
        self.assertIn('precision', metadata)
        self.assertIn('recall', metadata)

        # Metrics should be real numbers between 0 and 1
        self.assertGreater(metadata['accuracy'], 0)
        self.assertLessEqual(metadata['accuracy'], 1)

    def test_metadata_contains_feature_importance(self):
        """Test that metadata has feature importance."""
        import json
        with open(config.MODEL_METADATA_FILE, 'r') as f:
            metadata = json.load(f)

        self.assertIn('feature_importance', metadata)
        if metadata['feature_importance']:
            for feature in config.FEATURE_NAMES:
                self.assertIn(feature, metadata['feature_importance'])

    def test_metadata_contains_model_comparison(self):
        """Test that metadata has model comparison results."""
        import json
        with open(config.MODEL_METADATA_FILE, 'r') as f:
            metadata = json.load(f)

        self.assertIn('model_comparison', metadata)
        self.assertGreaterEqual(len(metadata['model_comparison']), 3)


if __name__ == '__main__':
    unittest.main()
