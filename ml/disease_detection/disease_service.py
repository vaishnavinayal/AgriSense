"""
AgriSense Disease Analysis Service
===================================
High-level wrapper that combines CNN disease prediction with
the curated disease knowledge base for comprehensive results.
"""
import os
import sys
import json
from datetime import datetime

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))
import config
from ml.disease_detection.predict_disease import get_disease_predictor


def _load_knowledge_base():
    """Load disease knowledge from JSON file."""
    path = config.DISEASE_KNOWLEDGE_FILE
    if not os.path.exists(path):
        return {}
    try:
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            return data.get('diseases', data) if isinstance(data, dict) else {}
    except Exception:
        return {}


def _find_disease_info(knowledge, predicted_class):
    """Find matching disease info across exact or normalized class naming."""
    if not knowledge or not predicted_class:
        return None
    if predicted_class in knowledge:
        return knowledge[predicted_class]
    norm = predicted_class.lower().replace('___', '_').replace('__', '_').replace(' ', '_')
    for k, v in knowledge.items():
        k_norm = k.lower().replace('___', '_').replace('__', '_').replace(' ', '_')
        if k_norm == norm or norm in k_norm or k_norm in norm:
            return v
    return None


# Cache the knowledge base
_knowledge_base = None

def get_knowledge_base():
    global _knowledge_base
    if _knowledge_base is None:
        _knowledge_base = _load_knowledge_base()
    return _knowledge_base


def analyze_disease_image(image_path):
    """
    Analyze a leaf image for disease detection.

    Combines:
    1. CNN model prediction (Deep Learning)
    2. Curated disease knowledge base (Expert knowledge)

    Args:
        image_path: Path to the uploaded leaf image

    Returns:
        dict with comprehensive disease analysis results
    """
    predictor = get_disease_predictor()

    # Check model availability
    if not predictor.is_available:
        return {
            'success': False,
            'error': predictor.load_error or 'Disease detection model is not available',
            'model_available': False,
        }

    # Run prediction
    prediction = predictor.predict(image_path)
    if prediction.get('error'):
        return {
            'success': False,
            'error': prediction['error'],
            'model_available': True,
        }

    # Look up disease knowledge
    knowledge = get_knowledge_base()
    predicted_class = prediction['predicted_class']
    disease_info = _find_disease_info(knowledge, predicted_class)

    # Build comprehensive result
    result = {
        'success': True,
        'model_available': True,
        'timestamp': datetime.now().isoformat(),
        'prediction': {
            'class': predicted_class,
            'confidence': prediction['confidence_pct'],
            'confidence_raw': prediction['confidence'],
            'is_healthy': prediction['is_healthy'],
            'is_uncertain': prediction['is_uncertain'],
            'crop_type': prediction['crop_type'],
            'disease_name': prediction['disease_name'],
            'top_predictions': prediction['top_predictions'],
            'gradcam_filename': prediction.get('gradcam_filename'),
            'source': prediction['source'],
            'model_type': prediction['model_type'],
        },
    }

    # Add disease knowledge if available
    if disease_info:
        causes_val = disease_info.get('causes', '')
        causes_hi_val = disease_info.get('causes_hi', '')
        result['disease_info'] = {
            'display_name': disease_info.get('display_name') or disease_info.get('disease_name', predicted_class),
            'display_name_hi': disease_info.get('disease_name_hi', ''),
            'crop': disease_info.get('crop', prediction['crop_type']),
            'crop_hi': disease_info.get('crop_hi', ''),
            'scientific_name': disease_info.get('scientific_name', ''),
            'description': disease_info.get('description', ''),
            'description_hi': disease_info.get('description_hi', ''),
            'symptoms': disease_info.get('symptoms', []),
            'symptoms_hi': disease_info.get('symptoms_hi', []),
            'causes': [causes_val] if isinstance(causes_val, str) and causes_val else causes_val,
            'causes_hi': [causes_hi_val] if isinstance(causes_hi_val, str) and causes_hi_val else causes_hi_val,
            'management': disease_info.get('management', []),
            'management_hi': disease_info.get('management_hi', []),
            'prevention': disease_info.get('prevention', []),
            'prevention_hi': disease_info.get('prevention_hi', []),
            'favorable_conditions': disease_info.get('favorable_conditions', ''),
            'source': 'Curated Agricultural Knowledge Base',
        }
    else:
        result['disease_info'] = {
            'display_name': prediction['disease_name'],
            'crop': prediction['crop_type'],
            'description': 'Detailed information not available in the knowledge base.',
            'symptoms': [],
            'management': [],
            'source': 'N/A',
        }

    # Add warnings and disclaimers (bilingual EN + HI)
    warnings = []
    warnings_hi = []
    if prediction['is_uncertain']:
        warnings.append(
            f"Low confidence ({prediction['confidence_pct']:.1f}%). "
            "The model is not confident in this prediction. "
            "The image may not contain a recognizable plant leaf, "
            "or the disease may not be in the model's training set."
        )
        warnings_hi.append(
            f"कम विश्वास स्तर ({prediction['confidence_pct']:.1f}%)। "
            "मॉडल इस पहचान को लेकर सुनिश्चित नहीं है। "
            "संभव है कि तस्वीर में स्पष्ट पत्ता न हो या यह रोग प्रशिक्षण सेट में शामिल न हो।"
        )

    if not prediction['is_healthy']:
        warnings.append(
            "This is a preliminary AI-based assessment. "
            "Please consult a local agricultural expert or plant pathologist "
            "for confirmation before taking any treatment action."
        )
        warnings_hi.append(
            "यह एक प्रारंभिक एआई-आधारित आकलन है। "
            "किसी भी उपचार से पहले पुष्टि के लिए स्थानीय कृषि विशेषज्ञ या पादप रोगविज्ञानी से परामर्श करें।"
        )

    result['warnings'] = warnings
    result['warnings_hi'] = warnings_hi
    result['disclaimer'] = (
        "AgriSense disease detection uses a deep learning model trained on the "
        "PlantVillage dataset. Results are for informational purposes only and "
        "should not replace professional agricultural advice. The model can only "
        "identify diseases from its training set (select Tomato and Potato classes)."
    )
    result['disclaimer_hi'] = (
        "एग्रीसेंस रोग पहचान PlantVillage डेटासेट पर प्रशिक्षित डीप लर्निंग मॉडल का उपयोग करती है। "
        "परिणाम केवल जानकारी के लिए हैं और पेशेवर कृषि सलाह का स्थान नहीं लेते। "
        "मॉडल केवल अपने प्रशिक्षण सेट (चयनित टमाटर और आलू वर्गों) के रोगों की पहचान कर सकता है।"
    )

    return result


def get_disease_model_info():
    """Get disease detection model information."""
    predictor = get_disease_predictor()
    return predictor.get_model_info()


def get_supported_crops():
    """Get list of crops supported by the disease detection model."""
    predictor = get_disease_predictor()
    if not predictor.is_available:
        return []

    crops = set()
    for name in predictor.class_names:
        crop = name.split('_')[0]
        crops.add(crop)
    return sorted(list(crops))
