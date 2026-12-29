"""
AgriSense - Fertilizer Recommendation Service
Rule-based fertilizer guidance based on nutrient deficiencies.
This is explicitly a RULE-BASED module, NOT an ML model.
"""


# Fertilizer recommendations for nutrient deficiencies
# Organized by nutrient and deficiency/excess status
FERTILIZER_GUIDE = {
    'N': {
        'low': {
            'category': 'Nitrogen Supplementation',
            'fertilizers': [
                {
                    'name': 'Urea',
                    'description': 'Most common nitrogen fertilizer (46% N). '
                                   'Apply in split doses during active growth stages.',
                    'type': 'Chemical'
                },
                {
                    'name': 'Ammonium Sulphate',
                    'description': 'Provides nitrogen (21% N) along with sulphur (24% S). '
                                   'Suitable for sulphur-deficient soils.',
                    'type': 'Chemical'
                },
                {
                    'name': 'Compost / Farmyard Manure',
                    'description': 'Organic source of nitrogen. Improves soil structure '
                                   'and microbial activity. Apply well-decomposed manure.',
                    'type': 'Organic'
                },
                {
                    'name': 'Green Manuring',
                    'description': 'Grow and incorporate leguminous crops (e.g., dhaincha, sunhemp) '
                                   'to naturally fix atmospheric nitrogen in soil.',
                    'type': 'Practice'
                }
            ],
            'explanation': (
                'Nitrogen is essential for vegetative growth, leaf development, and chlorophyll '
                'production. Low nitrogen results in stunted growth, yellowing of older leaves, '
                'and reduced yields.'
            )
        },
        'high': {
            'category': 'Nitrogen Management',
            'fertilizers': [
                {
                    'name': 'Reduce Nitrogen Application',
                    'description': 'Avoid additional nitrogen fertilizers in the current season. '
                                   'Excess nitrogen can cause lodging, delayed maturity, and '
                                   'increased pest susceptibility.',
                    'type': 'Practice'
                }
            ],
            'explanation': (
                'Excess nitrogen can cause excessive vegetative growth at the expense of '
                'fruiting, increase susceptibility to diseases, and contribute to environmental '
                'pollution through nitrate leaching.'
            )
        }
    },
    'P': {
        'low': {
            'category': 'Phosphorus Supplementation',
            'fertilizers': [
                {
                    'name': 'Single Super Phosphate (SSP)',
                    'description': 'Contains 16% P₂O₅ along with calcium and sulphur. '
                                   'Suitable for a wide range of crops.',
                    'type': 'Chemical'
                },
                {
                    'name': 'Diammonium Phosphate (DAP)',
                    'description': 'Contains 46% P₂O₅ and 18% N. Commonly used as a basal '
                                   'fertilizer at the time of sowing.',
                    'type': 'Chemical'
                },
                {
                    'name': 'Bone Meal',
                    'description': 'Organic source of phosphorus. Slow-release, suitable for '
                                   'acid soils. Apply during land preparation.',
                    'type': 'Organic'
                },
                {
                    'name': 'Rock Phosphate',
                    'description': 'Natural mineral phosphate. Most effective in acidic soils '
                                   '(pH < 6.0). Slow-release over multiple seasons.',
                    'type': 'Organic'
                }
            ],
            'explanation': (
                'Phosphorus is critical for root development, flowering, and seed formation. '
                'Deficiency causes poor root growth, delayed maturity, and purplish discoloration '
                'of leaves.'
            )
        },
        'high': {
            'category': 'Phosphorus Management',
            'fertilizers': [
                {
                    'name': 'Reduce Phosphorus Application',
                    'description': 'Avoid phosphatic fertilizers this season. Excess phosphorus '
                                   'can lock up micronutrients like zinc and iron.',
                    'type': 'Practice'
                }
            ],
            'explanation': (
                'Excess phosphorus rarely causes direct toxicity but can interfere with the '
                'uptake of zinc, iron, and other micronutrients. It also contributes to water '
                'body eutrophication.'
            )
        }
    },
    'K': {
        'low': {
            'category': 'Potassium Supplementation',
            'fertilizers': [
                {
                    'name': 'Muriate of Potash (MOP)',
                    'description': 'Most commonly used potassium fertilizer (60% K₂O). '
                                   'Apply as basal or top-dressing.',
                    'type': 'Chemical'
                },
                {
                    'name': 'Sulphate of Potash (SOP)',
                    'description': 'Contains 50% K₂O and 18% S. Preferred for chloride-sensitive '
                                   'crops like tobacco, potato, and fruits.',
                    'type': 'Chemical'
                },
                {
                    'name': 'Wood Ash',
                    'description': 'Traditional organic source of potassium. Also raises soil pH. '
                                   'Apply carefully to avoid over-liming.',
                    'type': 'Organic'
                },
                {
                    'name': 'Banana Stem Compost',
                    'description': 'Rich organic source of potassium. Useful for kitchen gardens '
                                   'and small-scale farming.',
                    'type': 'Organic'
                }
            ],
            'explanation': (
                'Potassium is vital for water regulation, disease resistance, and quality of '
                'fruits and grains. Deficiency causes leaf-edge scorching, weak stems, '
                'and poor fruit quality.'
            )
        },
        'high': {
            'category': 'Potassium Management',
            'fertilizers': [
                {
                    'name': 'Reduce Potassium Application',
                    'description': 'Avoid potassic fertilizers. High potassium can interfere '
                                   'with calcium and magnesium uptake.',
                    'type': 'Practice'
                }
            ],
            'explanation': (
                'Excess potassium can induce calcium and magnesium deficiency by competing for '
                'uptake sites in plant roots. This can affect fruit quality and structural integrity.'
            )
        }
    }
}


# Crop-specific nutrient characteristics & guidance (Rule-based, ICAR / agronomic references)
CROP_SPECIFIC_GUIDANCE = {
    'rice': {
        'nutrient_profile': 'High Nitrogen demand; moderate Phosphorus & Potassium.',
        'guidance': [
            'Apply nitrogen (Urea) in 3 split doses: basal at transplanting, active tillering, and panicle initiation.',
            'For submerged paddy soils, prefer ammoniacal/urea N over nitrate forms to minimize leaching/denitrification loss.',
            'Apply Zinc Sulphate if Zn deficiency (Khaira disease) is observed in rice soils.'
        ],
        'precautions': 'Avoid heavy single-dose nitrogen top-dressing before heavy rain to prevent runoff and lodging.'
    },
    'maize': {
        'nutrient_profile': 'Heavy Nitrogen feeder; sensitive to Phosphorus and Zinc early in growth.',
        'guidance': [
            'Apply basal P and K along with 1/3 N at sowing; split remaining N at knee-high and tasseling stages.',
            'Ensure good P availability in early stages for strong root establishment.'
        ],
        'precautions': 'Avoid placing high rates of Urea in direct contact with maize seeds during sowing.'
    },
    'cotton': {
        'nutrient_profile': 'Balanced N-P-K with higher Potassium demand during boll development.',
        'guidance': [
            'Split Nitrogen application across sowing, squaring, and flowering stages.',
            'Adequate Potassium supports fiber strength, boll weight, and drought tolerance.'
        ],
        'precautions': 'Excessive Nitrogen delays boll maturity and increases sucking pest susceptibility.'
    },
    'potato': {
        'nutrient_profile': 'High Potassium and Phosphorus requirement for tuber bulking.',
        'guidance': [
            'Prefer Sulphate of Potash (SOP) over Muriate of Potash (MOP) where tuber quality/starch content is a priority, as potato is moderately chloride-sensitive.',
            'Ensure well-decomposed Farmyard Manure (FYM) during ridge preparation.'
        ],
        'precautions': 'Excess Nitrogen late in season delays tuberization and promotes excessive haulm growth.'
    },
    'tomato': {
        'nutrient_profile': 'Balanced NPK with critical Calcium & Potassium needs during fruiting.',
        'guidance': [
            'Maintain steady moisture and Calcium alongside NPK to help prevent blossom-end rot.',
            'Increase Potassium proportion from flowering through fruit set for better fruit quality.'
        ],
        'precautions': 'Excess Nitrogen during flowering can cause flower drop and lush foliage susceptible to blight.'
    },
    'coffee': {
        'nutrient_profile': 'High Nitrogen and Potassium demand; prefers slightly acidic soil (pH 5.5-6.5).',
        'guidance': [
            'Apply fertilizers in 2-3 splits aligned with pre-blossom, post-blossom, and post-monsoon stages.',
            'Supplement with organic mulch/compost to conserve moisture and maintain soil acidity.'
        ],
        'precautions': 'Avoid over-liming coffee soils unless pH drops below 5.0.'
    },
    'apple': {
        'nutrient_profile': 'Moderate Nitrogen; high Potassium and Calcium requirement for fruit firmness.',
        'guidance': [
            'Apply P, K, and FYM during winter dormancy; split Nitrogen before bud-break and after fruit set.',
            'Prefer SOP over MOP for quality fruit development.'
        ],
        'precautions': 'Excess Nitrogen reduces fruit color, storage life, and increases winter injury risk.'
    },
    'banana': {
        'nutrient_profile': 'Very high Potassium and Nitrogen demand throughout vegetative and bunch stages.',
        'guidance': [
            'Apply Potassium in multiple splits through shooting stage to support bunch weight.',
            'Incorporate organic manure/compost around the mat to sustain soil moisture and microbial activity.'
        ],
        'precautions': 'Avoid waterlogging after fertilizer application to prevent root rot.'
    },
    'chickpea': {
        'nutrient_profile': 'Legume crop: fixes atmospheric Nitrogen; needs starter N and adequate Phosphorus.',
        'guidance': [
            'Use Rhizobium + PSB (Phosphate Solubilizing Bacteria) biofertilizer seed treatment to reduce synthetic N need.',
            'Focus on Phosphorus (SSP/DAP) and Sulphur for nodulation and pod filling.'
        ],
        'precautions': 'Heavy Nitrogen doses suppress natural root nodule nitrogen fixation.'
    },
    'lentil': {
        'nutrient_profile': 'Legume crop: fixes Nitrogen biologically; responds well to Phosphorus and Sulphur.',
        'guidance': [
            'Treat seeds with Rhizobium culture before sowing; apply starter N and recommended P.',
            'Single Super Phosphate (SSP) helps supply both Phosphorus and Sulphur.'
        ],
        'precautions': 'Avoid excess Nitrogen which promotes excessive vegetative growth over pod set.'
    },
    'mungbean': {
        'nutrient_profile': 'Short-duration legume: low synthetic N need, responsive to Phosphorus.',
        'guidance': [
            'Seed inoculation with Rhizobium improves biological N fixation.',
            'Ensure basal Phosphorus availability for early root nodulation.'
        ],
        'precautions': 'Avoid late Nitrogen top-dressing during pod maturation.'
    },
    'blackgram': {
        'nutrient_profile': 'Legume crop: relies on Rhizobial N fixation; needs adequate Phosphorus.',
        'guidance': [
            'Inoculate seed with Rhizobium biofertilizer and apply basal Phosphorus.',
            'Maintain neutral soil pH (6.5-7.5) for optimal nodulation.'
        ],
        'precautions': 'Acidic soil (pH < 5.5) inhibits Rhizobium survival and nodulation.'
    },
    'pigeonpeas': {
        'nutrient_profile': 'Deep-rooted legume: low starter N, responds to Phosphorus and Sulphur.',
        'guidance': [
            'Combine organic compost/FYM with Rhizobium seed treatment and basal P.',
            'Sulphur-containing P sources like SSP aid protein synthesis.'
        ],
        'precautions': 'Avoid waterlogging as pigeonpea roots are sensitive to poor drainage.'
    },
    'kidneybeans': {
        'nutrient_profile': 'Moderate N, P, K; less efficient N-fixer than other legumes so needs starter N.',
        'guidance': [
            'Apply starter Nitrogen and adequate Phosphorus at sowing.',
            'Maintain well-drained soil with near-neutral pH.'
        ],
        'precautions': 'Sensitive to salinity and high chloride levels.'
    },
    'mothbeans': {
        'nutrient_profile': 'Arid legume: low fertilizer requirement; primarily needs starter P.',
        'guidance': [
            'Apply modest basal Phosphorus and organic manure.',
            'Rhizobium inoculation improves yield in sandy soils.'
        ],
        'precautions': 'Avoid over-fertilization in rainfed arid conditions as excess salt harms seedlings.'
    }
}


def get_fertilizer_recommendation(n, p, k, predicted_crop=None, ph=None):
    """
    Generate rule-based fertilizer recommendations based on N, P, K levels,
    optional soil pH, and optional selected/predicted crop.

    Args:
        n: Nitrogen level (kg/ha)
        p: Phosphorus level (kg/ha)
        k: Potassium level (kg/ha)
        predicted_crop: Optional - predicted or user-selected crop name
        ph: Optional - soil pH value (0-14)

    Returns:
        dict with fertilizer recommendations, soil improvement notes, and precautions
    """
    from services.soil_service import classify_nutrient, interpret_ph

    n = float(n)
    p = float(p)
    k = float(k)

    # Classify each nutrient
    n_status = classify_nutrient('N', n)
    p_status = classify_nutrient('P', p)
    k_status = classify_nutrient('K', k)

    recommendations = []
    deficiencies = []
    excesses = []

    # Check each nutrient
    for nutrient_key, status in [('N', n_status), ('P', p_status), ('K', k_status)]:
        if status['status'] == 'Low':
            deficiencies.append(nutrient_key)
            guide = FERTILIZER_GUIDE[nutrient_key]['low']
            recommendations.append({
                'nutrient': nutrient_key,
                'label': status['label'],
                'status': 'Deficient',
                'status_class': 'deficient',
                'current_value': status['value'],
                'unit': status['unit'],
                'category': guide['category'],
                'fertilizers': guide['fertilizers'],
                'explanation': guide['explanation']
            })
        elif status['status'] == 'High':
            excesses.append(nutrient_key)
            guide = FERTILIZER_GUIDE[nutrient_key]['high']
            recommendations.append({
                'nutrient': nutrient_key,
                'label': status['label'],
                'status': 'Excess',
                'status_class': 'excess',
                'current_value': status['value'],
                'unit': status['unit'],
                'category': guide['category'],
                'fertilizers': guide['fertilizers'],
                'explanation': guide['explanation']
            })

    # Generate summary
    if not deficiencies and not excesses:
        summary = (
            "All major nutrients (N, P, K) are within adequate ranges. "
            "No specific fertilizer supplementation is recommended at this time. "
            "Continue balanced nutrient management practices."
        )
        overall_status = 'adequate'
    elif deficiencies and excesses:
        summary = (
            f"Nutrient imbalance detected: "
            f"{', '.join(deficiencies)} {'is' if len(deficiencies)==1 else 'are'} deficient, "
            f"while {', '.join(excesses)} {'is' if len(excesses)==1 else 'are'} in excess. "
            f"Targeted fertilizer application is recommended."
        )
        overall_status = 'imbalanced'
    elif deficiencies:
        summary = (
            f"{', '.join(deficiencies)} {'is' if len(deficiencies)==1 else 'are'} below "
            f"recommended levels. Appropriate supplementation is advised."
        )
        overall_status = 'deficient'
    else:
        summary = (
            f"{', '.join(excesses)} {'is' if len(excesses)==1 else 'are'} above "
            f"recommended levels. Reduce application of corresponding fertilizers."
        )
        overall_status = 'excess'

    # Soil pH & improvement suggestions
    soil_improvements = [
        'Incorporate well-decomposed Farmyard Manure (FYM) or compost to improve soil organic carbon and water-holding capacity.',
        'Adopt soil test-based nutrient management every 2 years (e.g., via Soil Health Card laboratories).'
    ]
    precautions = [
        'Do not apply chemical fertilizers immediately before heavy rainfall to avoid nutrient runoff and leaching.',
        'Avoid direct seed contact with concentrated urea or potassic fertilizers during sowing.',
        'These general rule-based recommendations do not replace laboratory soil testing for exact per-hectare dosages.'
    ]

    ph_info = None
    if ph is not None:
        try:
            ph_val = float(ph)
            ph_info = interpret_ph(ph_val)
            if ph_val < 5.5:
                soil_improvements.insert(0, f"Soil is {ph_info['category'].lower()} (pH {ph_val:.1f}). Phosphorus fixation and aluminum toxicity risk increase; consider agricultural liming after lab soil-lime requirement testing.")
                precautions.append('In acidic soils, Rock Phosphate or lime-amended practices perform better than soluble P alone.')
            elif ph_val > 8.0:
                soil_improvements.insert(0, f"Soil is {ph_info['category'].lower()} (pH {ph_val:.1f}). Micronutrients (Fe, Zn, Mn) and Phosphorus become less available; consider organic matter, gypsum (for sodic soils), or elemental sulphur after testing.")
                precautions.append('In alkaline soils, avoid ammonium volatilization by incorporating Urea into moist soil rather than surface broadcasting.')
        except (ValueError, TypeError):
            pass

    # Add crop-specific guidance if crop is provided
    crop_note = ''
    crop_guidance = None
    if predicted_crop:
        crop_key = str(predicted_crop).strip().lower()
        crop_specific = CROP_SPECIFIC_GUIDANCE.get(crop_key)
        if crop_specific:
            crop_guidance = {
                'crop': crop_key.title(),
                'nutrient_profile': crop_specific['nutrient_profile'],
                'guidance': crop_specific['guidance'],
                'precautions': crop_specific['precautions'],
                'source': 'Rule-based Crop Agronomy Guidelines (ICAR / University Extension Principles)'
            }
            crop_note = (
                f"Crop-specific guidance for {predicted_crop.title()}: {crop_specific['nutrient_profile']} "
                f"Actual dosages vary with variety, irrigation, soil texture, and lab soil test results."
            )
            precautions.append(f"{predicted_crop.title()} precaution: {crop_specific['precautions']}")
        else:
            crop_note = (
                f"These recommendations are general guidelines. Specific fertilizer requirements "
                f"for {predicted_crop.title()} may vary based on growth stage, soil type, "
                f"and local conditions."
            )

    _FERT_EXPLANATION_HI = {
        ('N', 'Low'): 'नाइट्रोजन वानस्पतिक वृद्धि, पत्तियों के विकास और क्लोरोफिल निर्माण के लिए आवश्यक है। इसकी कमी से वृद्धि रुकती है और पुरानी पत्तियां पीली पड़ती हैं।',
        ('N', 'High'): 'अधिक नाइट्रोजन से अत्यधिक वानस्पतिक वृद्धि, फसल गिरने (लॉजिंग) और कीट-रोग संवेदनशीलता बढ़ सकती है।',
        ('P', 'Low'): 'फॉस्फोरस जड़ विकास, फूल और बीज निर्माण के लिए महत्वपूर्ण है। कमी से जड़ें कमजोर रहती हैं और पत्तियां बैंगनी दिख सकती हैं।',
        ('P', 'High'): 'अधिक फॉस्फोरस जिंक और आयरन जैसे सूक्ष्म पोषक तत्वों के अवशोषण को बाधित कर सकता है।',
        ('K', 'Low'): 'पोटैशियम जल नियंत्रण, रोग प्रतिरोधक क्षमता और फल/दाने की गुणवत्ता के लिए आवश्यक है। कमी से पत्तियों के किनारे झुलसते हैं।',
        ('K', 'High'): 'अधिक पोटैशियम जड़ों में कैल्शियम और मैग्नीशियम के अवशोषण में बाधा डाल सकता है।',
    }
    _STATUS_HI_MAP = {'Deficient': 'कमी', 'Excess': 'अधिकता', 'adequate': 'संतुलित', 'deficient': 'कमी', 'excess': 'अधिकता', 'imbalanced': 'असंतुलित'}
    _CROP_HI_NAMES = {
        'rice': 'धान (चावल)', 'maize': 'मक्का', 'cotton': 'कपास', 'potato': 'आलू', 'tomato': 'टमाटर',
        'coffee': 'कॉफी', 'apple': 'सेब', 'banana': 'केला', 'chickpea': 'चना', 'lentil': 'मसूर',
        'mungbean': 'मूंग', 'blackgram': 'उड़द', 'pigeonpeas': 'अरहर (तूर)', 'kidneybeans': 'राजमा', 'mothbeans': 'मोठ'
    }

    for rec in recommendations:
        rec['status_hi'] = _STATUS_HI_MAP.get(rec['status'], rec['status'])
        rec['explanation_hi'] = _FERT_EXPLANATION_HI.get((rec['nutrient'], 'Low' if rec['status'] == 'Deficient' else 'High'), rec['explanation'])

    if not deficiencies and not excesses:
        summary_hi = "सभी मुख्य पोषक तत्व (N, P, K) पर्याप्त सीमा में हैं। अभी किसी अतिरिक्त उर्वरक की आवश्यकता नहीं है।"
    elif deficiencies and excesses:
        summary_hi = f"पोषक असंतुलन पाया गया: {', '.join(deficiencies)} की कमी है जबकि {', '.join(excesses)} अधिक मात्रा में है। लक्षित उर्वरक प्रबंधन की सलाह दी जाती है।"
    elif deficiencies:
        summary_hi = f"{', '.join(deficiencies)} अनुशंसित स्तर से कम है। उपयुक्त उर्वरक/जैविक पूरकता की सलाह दी जाती है।"
    else:
        summary_hi = f"{', '.join(excesses)} अनुशंसित स्तर से अधिक है। संबंधित उर्वरकों का प्रयोग कम करें।"

    soil_improvements_hi = [
        'मिट्टी में जैविक कार्बन और जल धारण क्षमता बढ़ाने के लिए अच्छी तरह सड़ी गोबर खाद (FYM) या कम्पोस्ट मिलाएं।',
        'हर 2 वर्ष में मिट्टी परीक्षण (जैसे मृदा स्वास्थ्य कार्ड प्रयोगशाला) के आधार पर पोषक प्रबंधन करें।'
    ]
    precautions_hi = [
        'भारी बारिश से ठीक पहले रासायनिक उर्वरक न डालें ताकि पोषक तत्व बहकर नष्ट न हों।',
        'बुवाई के समय यूरिया या पोटाश उर्वरक को बीज के सीधे संपर्क में न आने दें।',
        'ये सामान्य नियम-आधारित सुझाव प्रति हेक्टेयर सटीक मात्रा के लिए प्रयोगशाला मिट्टी परीक्षण का विकल्प नहीं हैं।'
    ]
    if crop_guidance:
        c_hi = _CROP_HI_NAMES.get(crop_guidance['crop'].lower(), crop_guidance['crop'])
        crop_guidance['crop_hi'] = c_hi
        crop_guidance['source_hi'] = 'नियम-आधारित फसल कृषि विज्ञान दिशानिर्देश (ICAR मानक)'
        crop_note_hi = f"{c_hi} के लिए फसल-विशिष्ट मार्गदर्शन लागू किया गया है। सटीक मात्रा किस्म, सिंचाई और मिट्टी परीक्षण पर निर्भर करती है।"
    else:
        crop_note_hi = "ये सामान्य कृषि दिशानिर्देश हैं। फसल की अवस्था और स्थानीय परिस्थितियों के अनुसार आवश्यकता भिन्न हो सकती है।"

    return {
        'summary': summary,
        'summary_hi': summary_hi,
        'overall_status': overall_status,
        'overall_status_hi': _STATUS_HI_MAP.get(overall_status, overall_status),
        'recommendations': recommendations,
        'deficiencies': deficiencies,
        'excesses': excesses,
        'crop_note': crop_note,
        'crop_note_hi': crop_note_hi,
        'crop_guidance': crop_guidance,
        'soil_improvements': soil_improvements,
        'soil_improvements_hi': soil_improvements_hi,
        'precautions': precautions,
        'precautions_hi': precautions_hi,
        'ph_context': ph_info,
        'nutrient_status': {
            'N': n_status,
            'P': p_status,
            'K': k_status
        },
        'method_note': (
            "This is a rule-based fertilizer guidance system using standard agricultural "
            "nutrient thresholds (ICAR guidelines) — NOT a machine learning model. "
            "For precise fertilizer dosage (kg/ha), consult a certified soil testing "
            "laboratory and local agricultural extension services."
        ),
        'method_note_hi': (
            "यह मानक कृषि पोषक सीमाओं (ICAR दिशानिर्देश) का उपयोग करने वाली नियम-आधारित प्रणाली है — यह एमएल मॉडल नहीं है। "
            "सटीक उर्वरक मात्रा (किग्रा/हेक्टेयर) के लिए प्रमाणित मिट्टी परीक्षण प्रयोगशाला से परामर्श लें।"
        )
    }
