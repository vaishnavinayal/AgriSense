"""
AgriSense - Soil Analysis Service
Rule-based soil nutrient and pH interpretation.
This is explicitly a RULE-BASED module, NOT an ML model.
"""


# Nutrient classification thresholds (based on Indian agricultural standards)
# Source: Indian Council of Agricultural Research (ICAR) guidelines
NUTRIENT_THRESHOLDS = {
    'N': {
        'low': 50,       # < 50 kg/ha
        'medium': 100,   # 50-100 kg/ha
        # > 100 = high
        'unit': 'kg/ha',
        'label': 'Nitrogen'
    },
    'P': {
        'low': 25,       # < 25 kg/ha
        'medium': 75,    # 25-75 kg/ha
        # > 75 = high
        'unit': 'kg/ha',
        'label': 'Phosphorus'
    },
    'K': {
        'low': 30,       # < 30 kg/ha
        'medium': 80,    # 30-80 kg/ha
        # > 80 = high
        'unit': 'kg/ha',
        'label': 'Potassium'
    }
}

# pH interpretation ranges
PH_RANGES = [
    {'min': 0.0, 'max': 4.5, 'category': 'Strongly Acidic',
     'description': 'Soil is strongly acidic. Most crops will struggle. Liming is recommended.',
     'class': 'critical'},
    {'min': 4.5, 'max': 5.5, 'category': 'Moderately Acidic',
     'description': 'Soil is moderately acidic. Suitable for acid-loving crops like tea, coffee, and blueberries.',
     'class': 'warning'},
    {'min': 5.5, 'max': 6.5, 'category': 'Slightly Acidic',
     'description': 'Soil is slightly acidic. Suitable for most crops including rice, maize, and many vegetables.',
     'class': 'good'},
    {'min': 6.5, 'max': 7.5, 'category': 'Neutral',
     'description': 'Soil pH is neutral. Optimal range for the widest variety of crops.',
     'class': 'optimal'},
    {'min': 7.5, 'max': 8.5, 'category': 'Slightly Alkaline',
     'description': 'Soil is slightly alkaline. Suitable for crops like cotton, wheat, and barley.',
     'class': 'good'},
    {'min': 8.5, 'max': 9.5, 'category': 'Moderately Alkaline',
     'description': 'Soil is moderately alkaline. May cause nutrient deficiencies. Consider adding sulfur or organic matter.',
     'class': 'warning'},
    {'min': 9.5, 'max': 14.0, 'category': 'Strongly Alkaline',
     'description': 'Soil is strongly alkaline. Most crops will have difficulty absorbing nutrients.',
     'class': 'critical'},
]


_STATUS_HI = {'Low': 'कम', 'Medium': 'मध्यम', 'High': 'अधिक', 'Unknown': 'अज्ञात'}
_LABEL_HI = {'N': 'नाइट्रोजन (N)', 'P': 'फॉस्फोरस (P)', 'K': 'पोटैशियम (K)'}
_PH_CATEGORY_HI = {
    'Strongly Acidic': 'अत्यधिक अम्लीय',
    'Moderately Acidic': 'मध्यम अम्लीय',
    'Slightly Acidic': 'हल्का अम्लीय',
    'Neutral': 'उदासीन (न्यूट्रल)',
    'Slightly Alkaline': 'हल्का क्षारीय',
    'Moderately Alkaline': 'मध्यम क्षारीय',
    'Strongly Alkaline': 'अत्यधिक क्षारीय',
    'Out of Range': 'सीमा से बाहर',
}
_HEALTH_HI = {'Good': 'अच्छा', 'Fair': 'सामान्य', 'Needs Attention': 'सुधार की आवश्यकता'}


def classify_nutrient(nutrient, value):
    """
    Classify a nutrient level as Low, Medium, or High.

    Args:
        nutrient: 'N', 'P', or 'K'
        value: numeric value of the nutrient

    Returns:
        dict with classification details
    """
    value = float(value)
    thresholds = NUTRIENT_THRESHOLDS.get(nutrient)

    if thresholds is None:
        return {'status': 'Unknown', 'class': 'unknown',
                'description': f'No thresholds defined for {nutrient}'}

    if value < thresholds['low']:
        status = 'Low'
        status_class = 'low'
        description = (
            f"{thresholds['label']} level is low ({value:.0f} {thresholds['unit']}). "
            f"Below the recommended minimum of {thresholds['low']} {thresholds['unit']}. "
            f"Supplementation is recommended."
        )
    elif value <= thresholds['medium']:
        status = 'Medium'
        status_class = 'medium'
        description = (
            f"{thresholds['label']} level is adequate ({value:.0f} {thresholds['unit']}). "
            f"Within the acceptable range of {thresholds['low']}–{thresholds['medium']} {thresholds['unit']}."
        )
    else:
        status = 'High'
        status_class = 'high'
        description = (
            f"{thresholds['label']} level is high ({value:.0f} {thresholds['unit']}). "
            f"Above {thresholds['medium']} {thresholds['unit']}. "
            f"Excess application should be avoided."
        )

    return {
        'nutrient': nutrient,
        'label': thresholds['label'],
        'label_hi': _LABEL_HI.get(nutrient, thresholds['label']),
        'value': round(value, 1),
        'unit': thresholds['unit'],
        'status': status,
        'status_hi': _STATUS_HI.get(status, status),
        'status_class': status_class,
        'description': description,
        'threshold_low': thresholds['low'],
        'threshold_medium': thresholds['medium']
    }


def interpret_ph(ph_value):
    """
    Interpret soil pH value.

    Args:
        ph_value: numeric pH value (0-14)

    Returns:
        dict with pH interpretation
    """
    ph_value = float(ph_value)

    for range_info in PH_RANGES:
        if range_info['min'] <= ph_value < range_info['max']:
            cat = range_info['category']
            return {
                'value': round(ph_value, 2),
                'category': cat,
                'category_hi': _PH_CATEGORY_HI.get(cat, cat),
                'description': range_info['description'],
                'class': range_info['class'],
                'range': f"{range_info['min']}–{range_info['max']}"
            }

    # Fallback for edge cases
    return {
        'value': round(ph_value, 2),
        'category': 'Out of Range',
        'category_hi': _PH_CATEGORY_HI['Out of Range'],
        'description': 'pH value is outside the normal range (0-14).',
        'class': 'critical',
        'range': 'N/A'
    }


def analyze_soil(n, p, k, ph):
    """
    Complete soil analysis.

    Args:
        n: Nitrogen value
        p: Phosphorus value
        k: Potassium value
        ph: pH value

    Returns:
        dict with complete soil analysis results
    """
    analysis = {
        'nutrients': {
            'N': classify_nutrient('N', n),
            'P': classify_nutrient('P', p),
            'K': classify_nutrient('K', k),
        },
        'ph': interpret_ph(ph),
        'overall_health': '',
        'recommendations': []
    }

    # Calculate overall health
    nutrient_statuses = [
        analysis['nutrients']['N']['status'],
        analysis['nutrients']['P']['status'],
        analysis['nutrients']['K']['status']
    ]

    low_count = nutrient_statuses.count('Low')
    high_count = nutrient_statuses.count('High')
    ph_class = analysis['ph']['class']

    if low_count == 0 and ph_class in ('optimal', 'good'):
        analysis['overall_health'] = 'Good'
        analysis['overall_class'] = 'good'
    elif low_count >= 2 or ph_class == 'critical':
        analysis['overall_health'] = 'Needs Attention'
        analysis['overall_class'] = 'critical'
    else:
        analysis['overall_health'] = 'Fair'
        analysis['overall_class'] = 'fair'

    # Generate recommendations
    for nutrient_key in ['N', 'P', 'K']:
        nutrient = analysis['nutrients'][nutrient_key]
        if nutrient['status'] == 'Low':
            analysis['recommendations'].append(
                f"Consider supplementing {nutrient['label']} — "
                f"current level ({nutrient['value']} {nutrient['unit']}) "
                f"is below the recommended minimum."
            )
        elif nutrient['status'] == 'High':
            analysis['recommendations'].append(
                f"Reduce {nutrient['label']} application — "
                f"current level ({nutrient['value']} {nutrient['unit']}) "
                f"is above the typical range."
            )

    if ph_class in ('critical', 'warning'):
        ph_info = analysis['ph']
        if ph_info['value'] < 6.5:
            analysis['recommendations'].append(
                f"Soil pH is {ph_info['category'].lower()} ({ph_info['value']}). "
                f"Consider applying agricultural lime to raise pH."
            )
        else:
            analysis['recommendations'].append(
                f"Soil pH is {ph_info['category'].lower()} ({ph_info['value']}). "
                f"Consider adding sulfur or organic matter to lower pH."
            )

    if not analysis['recommendations']:
        analysis['recommendations'].append(
            "Soil parameters are within acceptable ranges. "
            "Continue current management practices."
        )

    # Add Hindi equivalents alongside English
    analysis['overall_health_hi'] = _HEALTH_HI.get(analysis['overall_health'], analysis['overall_health'])
    recs_hi = []
    for nutrient_key in ['N', 'P', 'K']:
        nut = analysis['nutrients'][nutrient_key]
        if nut['status'] == 'Low':
            recs_hi.append(f"{nut['label_hi']} की पूर्ति करें — वर्तमान स्तर ({nut['value']} {nut['unit']}) अनुशंसित न्यूनतम सीमा से कम है।")
        elif nut['status'] == 'High':
            recs_hi.append(f"{nut['label_hi']} का प्रयोग घटाएं — वर्तमान स्तर ({nut['value']} {nut['unit']}) सामान्य सीमा से अधिक है।")
    if ph_class in ('critical', 'warning'):
        ph_info = analysis['ph']
        if ph_info['value'] < 6.5:
            recs_hi.append(f"मिट्टी का pH {ph_info['category_hi']} ({ph_info['value']}) है। pH बढ़ाने के लिए कृषि चूना (लाइम) प्रयोग करने पर विचार करें।")
        else:
            recs_hi.append(f"मिट्टी का pH {ph_info['category_hi']} ({ph_info['value']}) है। pH कम करने के लिए गंधक (सल्फर) या जैविक खाद मिलाएं।")
    if not recs_hi:
        recs_hi.append("मिट्टी के मापदंड स्वीकार्य सीमा के भीतर हैं। वर्तमान प्रबंधन पद्धतियां जारी रखें।")
    analysis['recommendations_hi'] = recs_hi

    # Add method note
    analysis['method_note'] = (
        "This analysis uses rule-based interpretation of soil nutrient levels "
        "and pH values based on standard agricultural guidelines. "
        "For precise recommendations, consult a local agricultural extension office."
    )
    analysis['method_note_hi'] = (
        "यह विश्लेषण मानक कृषि दिशानिर्देशों के आधार पर मिट्टी के पोषक तत्वों और pH की नियम-आधारित व्याख्या करता है। "
        "सटीक अनुशंसा के लिए निकटतम कृषि विस्तार कार्यालय से संपर्क करें।"
    )

    return analysis
