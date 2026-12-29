"""
AgriSense - Crop Recommendation Service
Orchestrates ML prediction + soil analysis + fertilizer guidance.
"""
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from ml.predict import get_predictor
from services.soil_service import analyze_soil
from services.fertilizer_service import get_fertilizer_recommendation


def get_crop_recommendation(user_input):
    """
    Complete crop recommendation pipeline:
    1. ML crop prediction with confidence
    2. Soil analysis (rule-based)
    3. Fertilizer guidance (rule-based)

    Args:
        user_input: dict with N, P, K, temperature, humidity, ph, rainfall

    Returns:
        dict with complete recommendation results
    """
    # 1. ML Prediction
    predictor = get_predictor()
    prediction_result = predictor.predict(user_input)

    if not prediction_result['success']:
        return prediction_result

    # 2. Soil Analysis (Rule-based)
    soil_analysis = analyze_soil(
        n=user_input['N'],
        p=user_input['P'],
        k=user_input['K'],
        ph=user_input['ph']
    )

    # 3. Fertilizer Guidance (Rule-based)
    fertilizer_result = get_fertilizer_recommendation(
        n=user_input['N'],
        p=user_input['P'],
        k=user_input['K'],
        predicted_crop=prediction_result['predicted_crop']
    )

    # Combine results
    return {
        'success': True,
        'prediction': {
            'crop': prediction_result['predicted_crop'],
            'confidence': prediction_result['confidence'],
            'top_predictions': prediction_result['top_predictions'],
            'explanation': prediction_result['explanation'],
            'model_info': prediction_result['model_info']
        },
        'soil_analysis': soil_analysis,
        'fertilizer_guidance': fertilizer_result,
        'input_values': {k: float(v) for k, v in user_input.items()}
    }


# Sample inputs for testing (derived from actual dataset distributions)
SAMPLE_INPUTS = [
    {
        'name': 'Sample 1 — Typical Rice Conditions',
        'N': 80, 'P': 48, 'K': 40, 'temperature': 24.5,
        'humidity': 82.0, 'ph': 6.5, 'rainfall': 230.0
    },
    {
        'name': 'Sample 2 — Typical Wheat/Maize Conditions',
        'N': 70, 'P': 50, 'K': 45, 'temperature': 22.0,
        'humidity': 65.0, 'ph': 6.8, 'rainfall': 75.0
    },
    {
        'name': 'Sample 3 — Typical Cotton Conditions',
        'N': 120, 'P': 35, 'K': 20, 'temperature': 28.0,
        'humidity': 78.0, 'ph': 7.0, 'rainfall': 85.0
    },
    {
        'name': 'Sample 4 — Typical Apple Conditions',
        'N': 20, 'P': 130, 'K': 200, 'temperature': 22.0,
        'humidity': 92.0, 'ph': 6.0, 'rainfall': 110.0
    },
    {
        'name': 'Sample 5 — Typical Coffee Conditions',
        'N': 100, 'P': 20, 'K': 30, 'temperature': 27.0,
        'humidity': 58.0, 'ph': 6.7, 'rainfall': 155.0
    }
]
