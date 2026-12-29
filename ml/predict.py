"""
AgriSense - ML Prediction / Inference Service
Loads saved model artifacts and performs crop prediction.
"""
import os
import sys
import json
import numpy as np
import joblib

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import config


class CropPredictor:
    """Handles crop prediction using the trained ML model."""

    def __init__(self):
        self.model = None
        self.scaler = None
        self.label_encoder = None
        self.metadata = None
        self._loaded = False

    def load(self):
        """Load all saved ML artifacts."""
        if self._loaded:
            return True

        # Verify all files exist
        required_files = {
            'model': config.MODEL_FILE,
            'scaler': config.SCALER_FILE,
            'label_encoder': config.LABEL_ENCODER_FILE,
            'metadata': config.MODEL_METADATA_FILE
        }

        for name, filepath in required_files.items():
            if not os.path.exists(filepath):
                raise FileNotFoundError(
                    f"ML artifact not found: {filepath}. "
                    f"Please run 'python ml/train_model.py' first."
                )

        # Load artifacts
        self.model = joblib.load(config.MODEL_FILE)
        self.scaler = joblib.load(config.SCALER_FILE)
        self.label_encoder = joblib.load(config.LABEL_ENCODER_FILE)

        with open(config.MODEL_METADATA_FILE, 'r') as f:
            self.metadata = json.load(f)

        self._loaded = True
        print(f"ML artifacts loaded: {self.metadata['model_name']} "
              f"(Accuracy: {self.metadata['accuracy']})")
        return True

    def validate_input(self, user_input):
        """
        Validate user input against defined ranges.
        Returns (is_valid, errors) tuple.
        """
        errors = []

        for feature in config.FEATURE_NAMES:
            value = user_input.get(feature)

            if value is None or value == '':
                errors.append(f"{config.INPUT_RANGES[feature]['label']} is required")
                continue

            try:
                value = float(value)
            except (ValueError, TypeError):
                errors.append(
                    f"{config.INPUT_RANGES[feature]['label']} must be a number"
                )
                continue

            ranges = config.INPUT_RANGES[feature]
            if value < ranges['min'] or value > ranges['max']:
                errors.append(
                    f"{ranges['label']} must be between "
                    f"{ranges['min']} and {ranges['max']} {ranges['unit']}"
                )

        return len(errors) == 0, errors

    def predict(self, user_input):
        """
        Make a crop prediction from user input.

        Args:
            user_input: dict with keys matching FEATURE_NAMES

        Returns:
            dict with prediction, confidence, probabilities, and explanation
        """
        if not self._loaded:
            self.load()

        # Validate
        is_valid, errors = self.validate_input(user_input)
        if not is_valid:
            return {'success': False, 'errors': errors}

        # Build feature array in correct order
        features = []
        for feature_name in config.FEATURE_NAMES:
            features.append(float(user_input[feature_name]))
        features_array = np.array([features])

        # Scale using the SAME scaler from training
        features_scaled = self.scaler.transform(features_array)

        # Predict
        prediction_encoded = self.model.predict(features_scaled)[0]
        predicted_crop = self.label_encoder.inverse_transform([prediction_encoded])[0]

        # Get prediction probabilities (confidence)
        confidence = None
        top_predictions = []
        if hasattr(self.model, 'predict_proba'):
            probabilities = self.model.predict_proba(features_scaled)[0]
            confidence = round(float(np.max(probabilities)) * 100, 1)

            # Get top 5 predictions
            top_indices = np.argsort(probabilities)[::-1][:5]
            for idx in top_indices:
                crop_name = self.label_encoder.inverse_transform([idx])[0]
                prob = round(float(probabilities[idx]) * 100, 1)
                if prob > 0.1:  # Only show if meaningful probability
                    top_predictions.append({
                        'crop': crop_name,
                        'probability': prob
                    })

        # Generate explanation
        explanation = self._generate_explanation(
            user_input, predicted_crop, confidence
        )

        return {
            'success': True,
            'predicted_crop': predicted_crop,
            'confidence': confidence,
            'top_predictions': top_predictions,
            'explanation': explanation,
            'model_info': {
                'model_name': self.metadata['model_name'],
                'model_accuracy': self.metadata['accuracy'],
                'model_f1_score': self.metadata['f1_score']
            }
        }

    def _generate_explanation(self, user_input, predicted_crop, confidence):
        """
        Generate a deterministic explanation using actual model/data information.
        NO LLM is used. This is pure Python logic with real data.
        """
        explanation = {
            'summary': '',
            'feature_analysis': [],
            'feature_importance': [],
            'dataset_context': ''
        }

        # 1. Summary
        model_name = self.metadata['model_name']
        explanation['summary'] = (
            f"{model_name} predicted '{predicted_crop.title()}' based on the supplied "
            f"soil and environmental parameters."
        )
        if confidence is not None:
            explanation['summary'] += f" Prediction confidence: {confidence}%."

        # 2. Feature analysis - compare input vs dataset range for predicted crop
        crop_stats = self.metadata.get('dataset_stats', {}).get(predicted_crop, {})

        for feature in config.FEATURE_NAMES:
            input_value = float(user_input[feature])
            feature_info = config.INPUT_RANGES[feature]

            analysis = {
                'feature': feature,
                'label': feature_info['label'],
                'input_value': round(input_value, 2),
                'unit': feature_info['unit']
            }

            if feature in crop_stats:
                stats = crop_stats[feature]
                analysis['dataset_min'] = stats['min']
                analysis['dataset_max'] = stats['max']
                analysis['dataset_mean'] = stats['mean']

                # Determine suitability
                margin = (stats['max'] - stats['min']) * 0.15  # 15% margin
                if stats['min'] - margin <= input_value <= stats['max'] + margin:
                    analysis['status'] = 'Suitable'
                    analysis['status_class'] = 'suitable'
                elif input_value < stats['min'] - margin:
                    analysis['status'] = 'Below typical range'
                    analysis['status_class'] = 'low'
                else:
                    analysis['status'] = 'Above typical range'
                    analysis['status_class'] = 'high'
            else:
                analysis['status'] = 'No reference data'
                analysis['status_class'] = 'unknown'

            explanation['feature_analysis'].append(analysis)

        # 3. Feature importance (from model, if available)
        if self.metadata.get('feature_importance'):
            fi = self.metadata['feature_importance']
            sorted_fi = sorted(fi.items(), key=lambda x: x[1], reverse=True)
            for fname, importance in sorted_fi:
                label = config.INPUT_RANGES.get(fname, {}).get('label', fname)
                explanation['feature_importance'].append({
                    'feature': fname,
                    'label': label,
                    'importance': round(importance * 100, 1)  # As percentage
                })

        # 4. Dataset context
        ds_info = self.metadata.get('dataset_info', {})
        explanation['dataset_context'] = (
            f"This prediction was made by a {model_name} model trained on "
            f"{ds_info.get('total_records', 'N/A')} agricultural data records "
            f"covering {ds_info.get('num_classes', 'N/A')} crop types. "
            f"The model achieved {self.metadata.get('accuracy', 'N/A') * 100:.1f}% "
            f"accuracy on the held-out test set."
        )

        return explanation

    def get_model_info(self):
        """Return model metadata for display."""
        if not self._loaded:
            self.load()
        return self.metadata


# Singleton instance for Flask
_predictor = None

def get_predictor():
    """Get or create the singleton CropPredictor instance."""
    global _predictor
    if _predictor is None:
        _predictor = CropPredictor()
        _predictor.load()
    return _predictor
