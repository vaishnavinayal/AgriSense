"""
AgriSense - Government Scheme Service
Provides scheme information and eligibility matching using verified government data.
NO LLM APIs. All matching is deterministic rule-based logic.
"""
import os
import json

import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import config

_schemes_data = None
_schemes_mtime = None


def _load_schemes():
    global _schemes_data, _schemes_mtime
    try:
        mtime = os.path.getmtime(config.SCHEMES_FILE)
        if _schemes_data is not None and _schemes_mtime == mtime:
            return _schemes_data
        with open(config.SCHEMES_FILE, 'r', encoding='utf-8') as f:
            _schemes_data = json.load(f)
            _schemes_mtime = mtime
    except Exception:
        _schemes_data = {"schemes": [], "disclaimer": "Scheme data unavailable."}
    return _schemes_data


def get_all_schemes():
    """Return all schemes with metadata."""
    data = _load_schemes()
    return {
        'success': True,
        'schemes': data.get('schemes', []),
        'disclaimer': data.get('disclaimer', ''),
        'last_updated': data.get('last_updated', 'Unknown'),
        'source': 'Verified government sources'
    }


def get_scheme(scheme_id):
    """Get a single scheme by ID."""
    data = _load_schemes()
    for s in data.get('schemes', []):
        if s.get('id') == scheme_id:
            return {'success': True, 'scheme': s}
    return {'success': False, 'error': 'Scheme not found'}


def search_schemes(query):
    """Search schemes by keyword in name, purpose, or benefits."""
    data = _load_schemes()
    query_lower = query.lower().strip()
    results = []
    for s in data.get('schemes', []):
        searchable = ' '.join([
            s.get('name', ''), s.get('purpose', ''),
            s.get('name_hi', ''), s.get('purpose_hi', ''),
            ' '.join(s.get('benefits', [])),
            s.get('ministry', '')
        ]).lower()
        if query_lower in searchable:
            results.append(s)
    return {'success': True, 'schemes': results, 'query': query}


def check_eligibility(scheme_id, user_info):
    """
    Check eligibility for a scheme based on user-provided information.
    Returns transparent, deterministic results.

    Args:
        scheme_id: str
        user_info: dict with keys like land_holding_hectares, age, is_farmer, state

    Returns:
        dict with eligibility assessment and reasons
    """
    data = _load_schemes()
    scheme = None
    for s in data.get('schemes', []):
        if s.get('id') == scheme_id:
            scheme = s
            break

    if not scheme:
        return {'success': False, 'error': 'Scheme not found'}

    rules = scheme.get('eligibility_rules', {})
    met_criteria = []
    met_criteria_hi = []
    unmet_criteria = []
    unmet_criteria_hi = []
    checks_performed = []

    # Check: is_farmer
    if rules.get('is_farmer') is True:
        checks_performed.append('Farmer status')
        if user_info.get('is_farmer'):
            met_criteria.append('You indicated you are a farmer')
            met_criteria_hi.append('आपने बताया है कि आप एक किसान हैं')
        else:
            unmet_criteria.append('This scheme requires the applicant to be a farmer')
            unmet_criteria_hi.append('इस योजना के लिए आवेदक का किसान होना आवश्यक है')

    # Check: has_land
    if rules.get('has_land') is True:
        checks_performed.append('Land holding')
        land = user_info.get('land_holding_hectares')
        if land is not None and land > 0:
            met_criteria.append(f'You have agricultural land ({land} hectares)')
            met_criteria_hi.append(f'आपके पास कृषि भूमि ({land} हेक्टेयर) है')
        elif land is not None and land == 0:
            unmet_criteria.append('This scheme requires cultivable land holding')
            unmet_criteria_hi.append('इस योजना के लिए कृषि योग्य भूमि होना आवश्यक है')

    # Check: max_land_hectares
    if rules.get('max_land_hectares') is not None:
        max_land = rules['max_land_hectares']
        checks_performed.append(f'Maximum land holding ({max_land} hectares)')
        land = user_info.get('land_holding_hectares')
        if land is not None:
            if land <= max_land:
                met_criteria.append(f'Your land holding ({land} ha) is within the limit ({max_land} ha)')
                met_criteria_hi.append(f'आपकी भूमि ({land} हेक्टेयर) अधिकतम सीमा ({max_land} हेक्टेयर) के भीतर है')
            else:
                unmet_criteria.append(f'Your land holding ({land} ha) exceeds the maximum limit of {max_land} hectares')
                unmet_criteria_hi.append(f'आपकी भूमि ({land} हेक्टेयर) अधिकतम सीमा ({max_land} हेक्टेयर) से अधिक है')

    # Check: age range
    age = user_info.get('age')
    if rules.get('min_age') is not None and age is not None:
        checks_performed.append(f'Minimum age ({rules["min_age"]} years)')
        if age >= rules['min_age']:
            met_criteria.append(f'Your age ({age}) meets the minimum age requirement ({rules["min_age"]})')
            met_criteria_hi.append(f'आपकी आयु ({age} वर्ष) न्यूनतम आयु सीमा ({rules["min_age"]} वर्ष) पूरी करती है')
        else:
            unmet_criteria.append(f'You must be at least {rules["min_age"]} years old (you entered {age})')
            unmet_criteria_hi.append(f'न्यूनतम आयु {rules["min_age"]} वर्ष होनी चाहिए (आपने {age} दर्ज किया)')

    if rules.get('max_age') is not None and age is not None:
        checks_performed.append(f'Maximum age ({rules["max_age"]} years)')
        if age <= rules['max_age']:
            met_criteria.append(f'Your age ({age}) is within the maximum age limit ({rules["max_age"]})')
            met_criteria_hi.append(f'आपकी आयु ({age} वर्ष) अधिकतम आयु सीमा ({rules["max_age"]} वर्ष) के भीतर है')
        else:
            unmet_criteria.append(f'You must be at most {rules["max_age"]} years old (you entered {age})')
            unmet_criteria_hi.append(f'अधिकतम आयु {rules["max_age"]} वर्ष होनी चाहिए (आपने {age} दर्ज किया)')

    # Determine overall result
    if unmet_criteria:
        overall = 'may_not_eligible'
        summary = 'Based on the information you provided, you may not meet all the listed eligibility criteria for this scheme.'
        summary_hi = 'आपके द्वारा दी गई जानकारी के आधार पर, आप इस योजना के सभी सूचीबद्ध मानदंडों को पूरा नहीं कर सकते हैं।'
    elif met_criteria:
        overall = 'potentially_eligible'
        summary = 'Based on the information you provided, you may meet the listed eligibility conditions for this scheme.'
        summary_hi = 'आपके द्वारा दी गई जानकारी के आधार पर, आप इस योजना की सूचीबद्ध पात्रता शर्तों को पूरा कर सकते हैं।'
    else:
        overall = 'insufficient_info'
        summary = 'Not enough information provided to assess eligibility. Please fill in more details.'
        summary_hi = 'पात्रता जांच के लिए पर्याप्त जानकारी नहीं दी गई है। कृपया अधिक विवरण भरें।'

    return {
        'success': True,
        'scheme_id': scheme_id,
        'scheme_name': scheme.get('name', ''),
        'scheme_name_hi': scheme.get('name_hi', scheme.get('name', '')),
        'overall': overall,
        'summary': summary,
        'summary_hi': summary_hi,
        'met_criteria': met_criteria,
        'met_criteria_hi': met_criteria_hi,
        'unmet_criteria': unmet_criteria,
        'unmet_criteria_hi': unmet_criteria_hi,
        'checks_performed': checks_performed,
        'note': 'This is an indicative assessment only. Government eligibility criteria may change. '
                'Always verify with the official scheme website or your nearest government agriculture office.',
        'official_url': scheme.get('official_url', ''),
        'source': f'Verified government sources (last verified: {scheme.get("last_verified_date", "Unknown")})'
    }


def check_all_schemes_eligibility(user_info):
    """
    Check eligibility across all schemes (or a specific scheme if scheme_id is provided).
    """
    # Normalize user_info types
    normalized = dict(user_info)
    if 'is_farmer' in normalized and isinstance(normalized['is_farmer'], str):
        normalized['is_farmer'] = normalized['is_farmer'].lower() in ('true', '1', 'yes')
    for num_key in ('land_holding_hectares', 'age'):
        if num_key in normalized and normalized[num_key] not in (None, ''):
            try:
                normalized[num_key] = float(normalized[num_key])
            except (ValueError, TypeError):
                normalized[num_key] = None
        elif num_key in normalized and normalized[num_key] == '':
            normalized[num_key] = None

    scheme_id = normalized.get('scheme_id')
    if scheme_id:
        res = check_eligibility(scheme_id, normalized)
        return {'single': res, 'assessments': [res] if res.get('success') else []}

    data = _load_schemes()
    assessments = []
    for s in data.get('schemes', []):
        res = check_eligibility(s.get('id'), normalized)
        if res.get('success'):
            assessments.append(res)
    return {
        'assessments': assessments,
        'disclaimer': data.get('disclaimer', 'Indicative check only. Verify with official portals.')
    }
