"""
AgriSense API Routes
REST API endpoints for predictions, soil analysis, fertilizer guidance,
fields, operations, activities, disease detection, weather, mandi prices,
government schemes, integrated analysis, PDF reports, translations, and locations.
"""
import os
import io
import uuid
from flask import Blueprint, request, jsonify, send_file
from werkzeug.utils import secure_filename
from services.crop_service import get_crop_recommendation, SAMPLE_INPUTS
from services.soil_service import analyze_soil
from services.fertilizer_service import get_fertilizer_recommendation
from ml.predict import get_predictor
from database import database
import config

api_bp = Blueprint('api', __name__)


# ============================================================
# EXISTING ENDPOINTS (preserved)
# ============================================================

@api_bp.route('/predict', methods=['POST'])
def predict():
    """Run crop recommendation prediction."""
    try:
        data = request.get_json(silent=True) or request.form
        if not data:
            return jsonify({'success': False, 'errors': ['No input data provided']}), 400

        errors = []
        user_input = {}
        key_map = {
            'N': ['N', 'nitrogen'], 'P': ['P', 'phosphorus'], 'K': ['K', 'potassium'],
            'temperature': ['temperature', 'temp'], 'humidity': ['humidity', 'hum'],
            'ph': ['ph', 'pH'], 'rainfall': ['rainfall', 'rain']
        }
        for feature in config.FEATURE_NAMES:
            value = None
            for key in key_map.get(feature, [feature]):
                if key in data:
                    value = data[key]
                    break
            if value is None:
                errors.append(f'Missing required field: {feature}')
                continue
            try:
                value = float(value)
            except (ValueError, TypeError):
                errors.append(f'Invalid value for {feature}: must be a number')
                continue
            rng = config.INPUT_RANGES[feature]
            mn, mx = rng['min'], rng['max']
            if value < mn or value > mx:
                errors.append(f'{feature} must be between {mn} and {mx}')
                continue
            user_input[feature] = value

        if errors:
            return jsonify({'success': False, 'errors': errors}), 400

        result = get_crop_recommendation(user_input)
        record_id = database.save_analysis(user_input, result)
        result['record_id'] = record_id
        result['success'] = True
        return jsonify(result)

    except Exception as e:
        return jsonify({'success': False, 'errors': [str(e)]}), 500


@api_bp.route('/predict/simulate', methods=['POST'])
def predict_simulate():
    """
    Lightweight live What-If simulator endpoint for interactive parameter sliders.
    Does NOT persist to SQLite history so slider adjustments stay fast and clean.
    """
    try:
        data = request.get_json(silent=True) or request.form
        if not data:
            return jsonify({'success': False, 'errors': ['No input data provided']}), 400

        user_input = {}
        for feature in config.FEATURE_NAMES:
            if feature not in data:
                return jsonify({'success': False, 'errors': [f'Missing: {feature}']}), 400
            val = float(data[feature])
            rng = config.INPUT_RANGES[feature]
            val = max(rng['min'], min(rng['max'], val))
            user_input[feature] = val

        predictor = get_predictor()
        pred = predictor.predict(user_input)
        if not pred.get('success'):
            return jsonify(pred), 400

        return jsonify({
            'success': True,
            'predicted_crop': pred['predicted_crop'],
            'confidence': pred['confidence'],
            'top_predictions': pred['top_predictions'],
            'feature_analysis': pred.get('explanation', {}).get('feature_analysis', []),
            'input_values': user_input,
            'source': 'Live Random Forest Simulation (predict_proba)'
        })
    except Exception as e:
        return jsonify({'success': False, 'errors': [str(e)]}), 500


@api_bp.route('/soil-analysis', methods=['POST'])
def soil_analysis_api():
    """Run rule-based soil analysis."""
    try:
        data = request.get_json(silent=True) or request.form
        if not data:
            return jsonify({'success': False, 'errors': ['No input data provided']}), 400
        n = float(data.get('N', data.get('nitrogen', 0)))
        p = float(data.get('P', data.get('phosphorus', 0)))
        k = float(data.get('K', data.get('potassium', 0)))
        ph = float(data.get('ph', data.get('pH', 7.0)))
        analysis = analyze_soil(n, p, k, ph)
        return jsonify({'success': True, 'analysis': analysis})
    except Exception as e:
        return jsonify({'success': False, 'errors': [str(e)]}), 500


@api_bp.route('/fertilizer', methods=['POST'])
def fertilizer_api():
    """Get rule-based fertilizer recommendation."""
    try:
        data = request.get_json(silent=True) or request.form
        if not data:
            return jsonify({'success': False, 'errors': ['No input data provided']}), 400
        n = float(data.get('N', data.get('nitrogen', 0)))
        p = float(data.get('P', data.get('phosphorus', 0)))
        k = float(data.get('K', data.get('potassium', 0)))
        ph = data.get('ph', data.get('pH', None))
        crop = data.get('crop', None)
        rec = get_fertilizer_recommendation(n, p, k, predicted_crop=crop, ph=ph)
        return jsonify({'success': True, 'recommendation': rec})
    except Exception as e:
        return jsonify({'success': False, 'errors': [str(e)]}), 500


@api_bp.route('/history', methods=['GET'])
def history_api():
    """Get analysis history."""
    limit = request.args.get('limit', 20, type=int)
    analyses = database.get_analysis_history(limit=limit)
    return jsonify({'success': True, 'analyses': analyses})


@api_bp.route('/stats', methods=['GET'])
def stats_api():
    """Get dashboard statistics."""
    s = database.get_analysis_stats()
    return jsonify({'success': True, 'stats': s})


# ============================================================
# FIELDS API (preserved)
# ============================================================

@api_bp.route('/fields', methods=['POST'])
def create_field():
    """Create a new field."""
    try:
        data = request.get_json(silent=True) or request.form
        if not data or not data.get('name', '').strip():
            return jsonify({'success': False, 'errors': ['Field name is required']}), 400
        fid = database.create_field(
            name=data['name'].strip(),
            area=data.get('area', '').strip() or None,
            current_crop=data.get('current_crop', '').strip() or None,
            season=data.get('season', '').strip() or None,
            notes=data.get('notes', '').strip() or None,
        )
        return jsonify({'success': True, 'field': database.get_field(fid)}), 201
    except Exception as e:
        return jsonify({'success': False, 'errors': [str(e)]}), 500


@api_bp.route('/fields', methods=['GET'])
def list_fields():
    """List all fields."""
    return jsonify({'success': True, 'fields': database.get_fields()})


@api_bp.route('/fields/<int:field_id>', methods=['GET'])
def get_field_detail(field_id):
    """Get field with related operations and activities."""
    field = database.get_field(field_id)
    if not field:
        return jsonify({'success': False, 'errors': ['Field not found']}), 404
    operations = database.get_operations(field_id=field_id)
    activities = database.get_field_activities(field_id, limit=30)
    return jsonify({
        'success': True, 'field': field,
        'operations': operations, 'activities': activities
    })


@api_bp.route('/fields/<int:field_id>', methods=['PUT'])
def update_field(field_id):
    """Update a field."""
    try:
        field = database.get_field(field_id)
        if not field:
            return jsonify({'success': False, 'errors': ['Field not found']}), 404
        data = request.get_json(silent=True) or request.form
        if not data:
            return jsonify({'success': False, 'errors': ['No data']}), 400
        database.update_field(field_id, **data)
        database.add_field_activity(field_id, 'field_updated', 'Field information updated')
        return jsonify({'success': True, 'field': database.get_field(field_id)})
    except Exception as e:
        return jsonify({'success': False, 'errors': [str(e)]}), 500


@api_bp.route('/fields/<int:field_id>', methods=['DELETE'])
def delete_field_route(field_id):
    """Delete a field."""
    field = database.get_field(field_id)
    if not field:
        return jsonify({'success': False, 'errors': ['Field not found']}), 404
    database.delete_field(field_id)
    return jsonify({'success': True, 'message': 'Field deleted'})


@api_bp.route('/fields/<int:field_id>/analyze', methods=['POST'])
def analyze_field(field_id):
    """Run crop recommendation for a specific field and log the activity."""
    try:
        field = database.get_field(field_id)
        if not field:
            return jsonify({'success': False, 'errors': ['Field not found']}), 404

        data = request.get_json(silent=True) or request.form
        if not data:
            return jsonify({'success': False, 'errors': ['No input data']}), 400

        errors = []
        user_input = {}
        key_map = {
            'N': ['N', 'nitrogen'], 'P': ['P', 'phosphorus'], 'K': ['K', 'potassium'],
            'temperature': ['temperature'], 'humidity': ['humidity'],
            'ph': ['ph'], 'rainfall': ['rainfall']
        }
        for feature in config.FEATURE_NAMES:
            value = None
            for key in key_map.get(feature, [feature]):
                if key in data:
                    value = data[key]
                    break
            if value is None:
                errors.append(f'Missing: {feature}'); continue
            try:
                value = float(value)
            except (ValueError, TypeError):
                errors.append(f'Invalid: {feature}'); continue
            rng = config.INPUT_RANGES[feature]
            mn, mx = rng['min'], rng['max']
            if value < mn or value > mx:
                errors.append(f'{feature} out of range [{mn}-{mx}]'); continue
            user_input[feature] = value

        if errors:
            return jsonify({'success': False, 'errors': errors}), 400

        result = get_crop_recommendation(user_input)
        record_id = database.save_analysis(user_input, result)

        database.add_field_activity(
            field_id, 'crop_recommendation',
            f'Crop recommendation: {result["prediction"]["crop"].title()} '
            f'({result["prediction"]["confidence"]:.1f}% confidence)',
            metadata={
                'record_id': record_id,
                'predicted_crop': result['prediction']['crop'],
                'confidence': result['prediction']['confidence'],
            }
        )

        result['record_id'] = record_id
        result['success'] = True
        return jsonify(result)
    except Exception as e:
        return jsonify({'success': False, 'errors': [str(e)]}), 500


# ============================================================
# OPERATIONS API (preserved)
# ============================================================

@api_bp.route('/operations', methods=['POST'])
def create_operation():
    """Create a new farm operation."""
    try:
        data = request.get_json(silent=True) or request.form
        if not data:
            return jsonify({'success': False, 'errors': ['No data']}), 400

        title = (data.get('title') or '').strip()
        op_type = data.get('operation_type', '')
        if not title:
            return jsonify({'success': False, 'errors': ['Title is required']}), 400
        if op_type not in database.OPERATION_TYPES:
            return jsonify({'success': False,
                            'errors': [f'Invalid type. Must be one of: {", ".join(database.OPERATION_TYPES)}']}), 400

        field_id = data.get('field_id')
        if field_id:
            field_id = int(field_id)
            if not database.get_field(field_id):
                return jsonify({'success': False, 'errors': ['Field not found']}), 400
        else:
            field_id = None

        status = data.get('status', 'Planned')
        if status not in database.OPERATION_STATUSES:
            status = 'Planned'
        priority = data.get('priority', 'Medium')
        if priority not in database.OPERATION_PRIORITIES:
            priority = 'Medium'

        op_id = database.create_operation(
            field_id=field_id, operation_type=op_type, title=title,
            planned_date=data.get('planned_date') or None,
            status=status, priority=priority,
            notes=(data.get('notes') or '').strip() or None
        )
        return jsonify({'success': True, 'operation': database.get_operation(op_id)}), 201
    except Exception as e:
        return jsonify({'success': False, 'errors': [str(e)]}), 500


@api_bp.route('/operations', methods=['GET'])
def list_operations():
    """List operations with optional filters."""
    database.check_overdue_operations()
    fid = request.args.get('field_id', type=int)
    status = request.args.get('status')
    op_type = request.args.get('type')
    limit = request.args.get('limit', 200, type=int)
    ops = database.get_operations(field_id=fid, status=status, operation_type=op_type, limit=limit)
    stats = database.get_operation_stats()
    return jsonify({'success': True, 'operations': ops, 'stats': stats})


@api_bp.route('/operations/<int:op_id>', methods=['GET'])
def get_operation_detail(op_id):
    """Get a single operation."""
    op = database.get_operation(op_id)
    if not op:
        return jsonify({'success': False, 'errors': ['Not found']}), 404
    return jsonify({'success': True, 'operation': op})


@api_bp.route('/operations/<int:op_id>', methods=['PUT'])
def update_operation_route(op_id):
    """Update an operation."""
    try:
        op = database.get_operation(op_id)
        if not op:
            return jsonify({'success': False, 'errors': ['Not found']}), 404
        data = request.get_json(silent=True) or request.form
        if not data:
            return jsonify({'success': False, 'errors': ['No data']}), 400
        if 'status' in data and data['status'] not in database.OPERATION_STATUSES:
            return jsonify({'success': False, 'errors': ['Invalid status']}), 400
        if 'priority' in data and data['priority'] not in database.OPERATION_PRIORITIES:
            return jsonify({'success': False, 'errors': ['Invalid priority']}), 400
        if 'operation_type' in data and data['operation_type'] not in database.OPERATION_TYPES:
            return jsonify({'success': False, 'errors': ['Invalid type']}), 400
        if 'field_id' in data and data['field_id']:
            if not database.get_field(int(data['field_id'])):
                return jsonify({'success': False, 'errors': ['Field not found']}), 400
        database.update_operation(op_id, **data)
        return jsonify({'success': True, 'operation': database.get_operation(op_id)})
    except Exception as e:
        return jsonify({'success': False, 'errors': [str(e)]}), 500


@api_bp.route('/operations/<int:op_id>', methods=['DELETE'])
def delete_operation_route(op_id):
    """Delete an operation."""
    op = database.get_operation(op_id)
    if not op:
        return jsonify({'success': False, 'errors': ['Not found']}), 404
    database.delete_operation(op_id)
    return jsonify({'success': True, 'message': 'Operation deleted'})


# ============================================================
# ACTIVITIES API (preserved)
# ============================================================

@api_bp.route('/activities', methods=['GET'])
def list_activities():
    """Get recent activities across all fields."""
    limit = request.args.get('limit', 10, type=int)
    return jsonify({'success': True, 'activities': database.get_recent_activities(limit=limit)})


# ============================================================
# DISEASE DETECTION API — Phase 3
# ============================================================

def _allowed_image(filename):
    """Check if file has an allowed image extension."""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in config.ALLOWED_IMAGE_EXTENSIONS


@api_bp.route('/disease/predict', methods=['POST'])
def disease_predict():
    """Predict plant disease from uploaded leaf image."""
    try:
        if 'image' not in request.files:
            return jsonify({'success': False, 'errors': ['No image file provided']}), 400

        file = request.files['image']
        if file.filename == '':
            return jsonify({'success': False, 'errors': ['No file selected']}), 400

        if not _allowed_image(file.filename):
            return jsonify({'success': False, 'errors': [
                f'Invalid file type. Allowed: {", ".join(sorted(config.ALLOWED_IMAGE_EXTENSIONS))}'
            ]}), 400

        # Save uploaded file safely
        filename = secure_filename(file.filename)
        if not filename:
            filename = 'leaf_upload.jpg'
        unique_name = f"{uuid.uuid4().hex[:8]}_{filename}"
        os.makedirs(config.UPLOAD_DIR, exist_ok=True)
        filepath = os.path.join(config.UPLOAD_DIR, unique_name)
        file.save(filepath)

        # Verify valid image content
        try:
            from PIL import Image
            with Image.open(filepath) as img:
                img.verify()
        except Exception:
            try:
                os.remove(filepath)
            except OSError:
                pass
            return jsonify({'success': False, 'errors': ['Uploaded file is not a valid image']}), 400

        # Run disease analysis
        from ml.disease_detection.disease_service import analyze_disease_image
        result = analyze_disease_image(filepath)

        if result.get('success'):
            pred = result.get('prediction', {})
            database.save_disease_analysis(
                image_filename=unique_name,
                predicted_class=pred.get('class', ''),
                confidence=pred.get('confidence', 0),
                is_healthy=pred.get('is_healthy', False),
                is_uncertain=pred.get('is_uncertain', False),
                crop_type=pred.get('crop_type', ''),
                disease_info=result.get('disease_info'),
            )
            result['image_url'] = f'/static/uploads/diseases/{unique_name}'
            gcam = pred.get('gradcam_filename')
            if gcam:
                result['gradcam_url'] = f'/static/uploads/diseases/{gcam}'

        return jsonify(result)

    except Exception as e:
        return jsonify({'success': False, 'errors': [str(e)]}), 500


@api_bp.route('/disease/history', methods=['GET'])
def disease_history():
    """Get disease analysis history."""
    limit = request.args.get('limit', 20, type=int)
    history = database.get_disease_history(limit=limit)
    return jsonify({'success': True, 'analyses': history})


# ============================================================
# WEATHER API — Phase 3
# ============================================================

@api_bp.route('/weather', methods=['POST', 'GET'])
def weather_api():
    """Get weather data for a location."""
    try:
        if request.method == 'GET':
            data = request.args
        else:
            data = request.get_json(silent=True) or request.form

        if not data:
            return jsonify({'success': False, 'errors': ['No data provided']}), 400

        lat = data.get('latitude')
        lon = data.get('longitude')
        state = data.get('state', '')
        district = data.get('district', '')

        # If state/district provided, resolve to coordinates
        if (not lat or not lon) and state:
            from services.location_service import get_location_coords, get_districts
            if not district:
                dists = get_districts(state)
                if dists:
                    district = dists[0]
            coords = get_location_coords(state, district)
            if coords:
                lat, lon = coords['latitude'], coords['longitude']
            else:
                return jsonify({'success': False,
                                'errors': ['Could not resolve location coordinates']}), 400

        if lat is None or lon is None or lat == '' or lon == '':
            return jsonify({'success': False, 'errors': ['Latitude and longitude or state/district required']}), 400

        lat, lon = float(lat), float(lon)

        from services.weather_service import get_weather
        weather = get_weather(lat, lon)

        if weather.get('error'):
            return jsonify({'success': False, 'errors': [weather['error']]}), 502

        weather['success'] = True
        weather['location'] = {'state': state, 'district': district, 'lat': lat, 'lon': lon}
        return jsonify(weather)

    except Exception as e:
        return jsonify({'success': False, 'errors': [str(e)]}), 500


# ============================================================
# MANDI PRICES API — Phase 4
# ============================================================

@api_bp.route('/mandi/states', methods=['GET'])
def mandi_states():
    """Get available states for mandi data."""
    try:
        from services.mandi_service import get_states
        return jsonify({'success': True, 'states': get_states()})
    except Exception as e:
        return jsonify({'success': False, 'errors': [str(e)]}), 500


@api_bp.route('/mandi/districts', methods=['GET'])
def mandi_districts():
    """Get districts for a state."""
    try:
        state = request.args.get('state', '')
        if not state:
            return jsonify({'success': False, 'errors': ['State is required']}), 400
        from services.mandi_service import get_districts
        return jsonify({'success': True, 'districts': get_districts(state)})
    except Exception as e:
        return jsonify({'success': False, 'errors': [str(e)]}), 500


@api_bp.route('/mandi/commodities', methods=['GET'])
def mandi_commodities():
    """Get available commodities."""
    try:
        from services.mandi_service import get_commodities
        return jsonify({'success': True, 'commodities': get_commodities()})
    except Exception as e:
        return jsonify({'success': False, 'errors': [str(e)]}), 500


@api_bp.route('/mandi/prices', methods=['GET'])
def mandi_prices():
    """Search mandi prices."""
    try:
        state = request.args.get('state', '') or None
        district = request.args.get('district', '') or None
        commodity = request.args.get('commodity', '') or None
        limit = request.args.get('limit', 100, type=int)

        from services.mandi_service import get_mandi_prices
        result = get_mandi_prices(state=state, district=district, commodity=commodity, limit=limit)
        return jsonify(result)
    except Exception as e:
        return jsonify({'success': False, 'errors': [str(e)]}), 500


@api_bp.route('/mandi/trends', methods=['GET'])
def mandi_trends():
    """Get price trends for a commodity."""
    try:
        commodity = request.args.get('commodity', '') or None
        state = request.args.get('state', '') or None
        days = request.args.get('days', 90, type=int)
        if not commodity:
            return jsonify({'success': False, 'errors': ['Commodity is required']}), 400
        from services.mandi_service import get_price_trend
        return jsonify(get_price_trend(state=state, commodity=commodity, days=days))
    except Exception as e:
        return jsonify({'success': False, 'errors': [str(e)]}), 500


# ============================================================
# GOVERNMENT SCHEMES API — Phase 4
# ============================================================

@api_bp.route('/schemes', methods=['GET'])
def list_schemes():
    """Get all government schemes or search by keyword."""
    try:
        query = request.args.get('q', '').strip()
        from services.scheme_service import search_schemes, get_all_schemes
        if query:
            return jsonify(search_schemes(query))
        return jsonify(get_all_schemes())
    except Exception as e:
        return jsonify({'success': False, 'errors': [str(e)]}), 500


@api_bp.route('/schemes/<scheme_id>', methods=['GET'])
def get_scheme_detail(scheme_id):
    """Get a single scheme by ID."""
    try:
        from services.scheme_service import get_scheme
        res = get_scheme(scheme_id)
        if not res.get('success'):
            return jsonify({'success': False, 'errors': ['Scheme not found']}), 404
        return jsonify(res)
    except Exception as e:
        return jsonify({'success': False, 'errors': [str(e)]}), 500


@api_bp.route('/schemes/check-eligibility', methods=['POST'])
def check_eligibility_route():
    """Check eligibility for government schemes."""
    try:
        data = request.get_json(silent=True) or request.form
        if not data:
            return jsonify({'success': False, 'errors': ['No data provided']}), 400

        from services.scheme_service import check_all_schemes_eligibility
        result = check_all_schemes_eligibility(dict(data))
        return jsonify({'success': True, **result})
    except Exception as e:
        return jsonify({'success': False, 'errors': [str(e)]}), 500


# ============================================================
# INTEGRATED ANALYSIS API — Phase 3
# ============================================================

@api_bp.route('/integrated-analysis', methods=['POST'])
def integrated_analysis():
    """Run integrated crop health analysis combining all modules."""
    try:
        data = request.get_json(silent=True) or request.form
        if not data:
            return jsonify({'success': False, 'errors': ['No data provided']}), 400

        results = {
            'success': True,
            'modules': {},
            'input_values': {},
            'location': {}
        }

        # 1. Parse soil & climate parameters
        user_input = {}
        for feature in config.FEATURE_NAMES:
            val = data.get(feature)
            if val is not None and val != '':
                try:
                    user_input[feature] = float(val)
                except (ValueError, TypeError):
                    pass
        results['input_values'] = user_input

        # 2. Crop Recommendation (ML)
        crop_result = None
        if len(user_input) == len(config.FEATURE_NAMES):
            crop_result = get_crop_recommendation(user_input)
            if crop_result.get('success'):
                results['modules']['crop_recommendation'] = {
                    'data': crop_result['prediction'],
                    'source': 'Machine Learning (Random Forest)',
                    'available': True,
                }
            else:
                results['modules']['crop_recommendation'] = {
                    'available': False,
                    'reason': '; '.join(crop_result.get('errors', ['Invalid inputs'])),
                }
        else:
            results['modules']['crop_recommendation'] = {
                'available': False,
                'reason': 'Provide all 7 parameters (N, P, K, Temperature, Humidity, pH, Rainfall) for crop prediction.',
            }

        # 3. Soil Analysis (Rule-based)
        n = user_input.get('N')
        p = user_input.get('P')
        k = user_input.get('K')
        ph = user_input.get('ph', 7.0)
        if n is not None and p is not None and k is not None:
            soil = analyze_soil(n, p, k, ph)
            results['modules']['soil_analysis'] = {
                'data': soil,
                'source': 'Rule-based Interpretation (ICAR Standards)',
                'available': True,
            }
        else:
            results['modules']['soil_analysis'] = {
                'available': False,
                'reason': 'Provide N, P, K values for soil analysis.'
            }

        # 4. Fertilizer Guidance (Rule-based, crop-specific)
        selected_crop = (data.get('selected_crop') or '').strip()
        predicted_crop = selected_crop or (
            crop_result['prediction']['crop'] if (crop_result and crop_result.get('success')) else None
        )
        if n is not None and p is not None and k is not None:
            fert = get_fertilizer_recommendation(n, p, k, predicted_crop=predicted_crop, ph=ph)
            results['modules']['fertilizer_guidance'] = {
                'data': fert,
                'source': 'Rule-based Guidance (ICAR Nutrient Thresholds)',
                'available': True,
            }
        else:
            results['modules']['fertilizer_guidance'] = {
                'available': False,
                'reason': 'Provide N, P, K values for fertilizer guidance.'
            }

        # 5. Disease Detection (optional uploaded leaf image)
        disease_data = None
        if 'image' in request.files and request.files['image'].filename:
            img_file = request.files['image']
            if _allowed_image(img_file.filename):
                fname = secure_filename(img_file.filename) or 'leaf.jpg'
                uname = f"{uuid.uuid4().hex[:8]}_{fname}"
                os.makedirs(config.UPLOAD_DIR, exist_ok=True)
                fpath = os.path.join(config.UPLOAD_DIR, uname)
                img_file.save(fpath)
                from ml.disease_detection.disease_service import analyze_disease_image
                d_res = analyze_disease_image(fpath)
                if d_res.get('success'):
                    disease_data = d_res
                    disease_data['image_url'] = f'/static/uploads/diseases/{uname}'
                    results['modules']['disease_detection'] = {
                        'data': d_res,
                        'source': 'Deep Learning (CNN — MobileNetV2 Transfer Learning)',
                        'available': True,
                    }
                else:
                    results['modules']['disease_detection'] = {
                        'available': False,
                        'reason': d_res.get('error', 'Disease model unavailable'),
                    }
            else:
                results['modules']['disease_detection'] = {
                    'available': False,
                    'reason': 'Unsupported image format',
                }
        else:
            results['modules']['disease_detection'] = {
                'available': False,
                'reason': 'No leaf image uploaded (optional). Upload an image to include disease screening.',
            }

        # 6. Weather & Advisories (External API)
        state = (data.get('state') or '').strip()
        district = (data.get('district') or '').strip()
        weather_data = None
        if state:
            try:
                from services.location_service import get_location_coords, get_districts
                from services.weather_service import get_weather
                if not district:
                    dists = get_districts(state)
                    if dists:
                        district = dists[0]
                coords = get_location_coords(state, district)
                if coords:
                    results['location'] = coords
                    weather = get_weather(coords['latitude'], coords['longitude'])
                    if not weather.get('error'):
                        weather_data = weather
                        results['modules']['weather'] = {
                            'data': weather,
                            'source': 'Open-Meteo API + Rule-based Weather Advisories',
                            'available': True,
                        }
                    else:
                        results['modules']['weather'] = {
                            'available': False,
                            'reason': weather.get('error', 'Weather API error'),
                        }
                else:
                    results['modules']['weather'] = {
                        'available': False,
                        'reason': f'Coordinates not found for {district}, {state}',
                    }
            except Exception as we:
                results['modules']['weather'] = {
                    'available': False,
                    'reason': str(we),
                }
        else:
            results['modules']['weather'] = {
                'available': False,
                'reason': 'No location selected (optional). Select a state/district for live weather & advisories.',
            }

        # Save to history if crop prediction ran
        if crop_result and crop_result.get('success'):
            w_summary = None
            if weather_data and weather_data.get('current'):
                w_summary = {
                    'current': weather_data['current'],
                    'advisories': weather_data.get('advisories', [])
                }
            record_id = database.save_analysis(
                user_input, crop_result,
                weather_summary=w_summary,
                disease_result=disease_data.get('prediction') if disease_data else None,
                location_state=state or None,
                location_district=district or None,
            )
            results['record_id'] = record_id

        results['disclaimer'] = (
            "This integrated summary displays each module independently with its source clearly labeled. "
            "ML/DL predictions are probabilistic estimates, rule-based recommendations use standard agricultural "
            "thresholds, and weather data comes from Open-Meteo. Model confidence does not measure overall crop health."
        )

        return jsonify(results)

    except Exception as e:
        return jsonify({'success': False, 'errors': [str(e)]}), 500


# ============================================================
# PDF REPORT API — Phase 3
# ============================================================

@api_bp.route('/report/generate', methods=['POST'])
def generate_report():
    """Generate a PDF report from analysis data or an analysis record ID."""
    try:
        data = request.get_json(silent=True) or request.form
        if not data:
            return jsonify({'success': False, 'errors': ['No data provided']}), 400

        report_payload = dict(data)

        # Support generating from stored analysis_id
        if 'analysis_id' in report_payload:
            rec = database.get_analysis_by_id(int(report_payload['analysis_id']))
            if not rec:
                return jsonify({'success': False, 'errors': ['Analysis record not found']}), 404
            inputs = {
                'N': rec['nitrogen'], 'P': rec['phosphorus'], 'K': rec['potassium'],
                'temperature': rec['temperature'], 'humidity': rec['humidity'],
                'ph': rec['ph'], 'rainfall': rec['rainfall']
            }
            soil = analyze_soil(inputs['N'], inputs['P'], inputs['K'], inputs['ph'])
            fert = get_fertilizer_recommendation(
                inputs['N'], inputs['P'], inputs['K'],
                predicted_crop=rec.get('predicted_crop'), ph=inputs['ph']
            )
            report_payload = {
                'input_values': inputs,
                'prediction': {
                    'crop': rec.get('predicted_crop', 'N/A'),
                    'confidence': rec.get('confidence', 0),
                },
                'soil_analysis': soil,
                'fertilizer_guidance': fert,
                'weather': rec.get('weather_summary') or {},
                'disease_result': rec.get('disease_result') or {},
            }
        elif 'modules' in report_payload:
            # Normalize integrated-analysis response shape for report_service
            mods = report_payload['modules']
            normalized = {
                'input_values': report_payload.get('input_values', {}),
                'prediction': mods.get('crop_recommendation', {}).get('data', {}) if mods.get('crop_recommendation', {}).get('available') else {},
                'soil_analysis': mods.get('soil_analysis', {}).get('data', {}) if mods.get('soil_analysis', {}).get('available') else {},
                'fertilizer_guidance': mods.get('fertilizer_guidance', {}).get('data', {}) if mods.get('fertilizer_guidance', {}).get('available') else {},
                'weather': mods.get('weather', {}).get('data', {}) if mods.get('weather', {}).get('available') else {},
            }
            if mods.get('disease_detection', {}).get('available'):
                d_data = mods['disease_detection']['data']
                d_pred = dict(d_data.get('prediction', {}))
                d_pred['predicted_class'] = d_pred.get('class') or d_pred.get('predicted_class')
                d_pred['disease_info'] = d_data.get('disease_info', {})
                normalized['disease_result'] = d_pred
            report_payload = normalized

        from services.report_service import generate_pdf_report
        pdf_buffer = generate_pdf_report(report_payload)

        if pdf_buffer is None:
            return jsonify({'success': False, 'errors': ['Failed to generate report']}), 500

        return send_file(
            io.BytesIO(pdf_buffer),
            mimetype='application/pdf',
            as_attachment=True,
            download_name=f'AgriSense_Report_{uuid.uuid4().hex[:6]}.pdf'
        )

    except Exception as e:
        return jsonify({'success': False, 'errors': [str(e)]}), 500


# ============================================================
# TRANSLATIONS API — Phase 4
# ============================================================

@api_bp.route('/translations/<lang>', methods=['GET'])
def get_translations(lang):
    """Get translations for a language."""
    try:
        from services.i18n_service import get_translations as _get_trans
        translations = _get_trans(lang)
        return jsonify({'success': True, 'translations': translations, 'language': lang})
    except Exception as e:
        return jsonify({'success': False, 'errors': [str(e)]}), 500


# ============================================================
# LOCATIONS API — Phase 4
# ============================================================

@api_bp.route('/locations/states', methods=['GET'])
def location_states():
    """Get list of Indian states."""
    try:
        from services.location_service import get_states
        return jsonify({'success': True, 'states': get_states()})
    except Exception as e:
        return jsonify({'success': False, 'errors': [str(e)]}), 500


@api_bp.route('/locations/districts', methods=['GET'])
def location_districts():
    """Get districts for a state."""
    try:
        state = request.args.get('state', '')
        if not state:
            return jsonify({'success': False, 'errors': ['State is required']}), 400
        from services.location_service import get_districts
        return jsonify({'success': True, 'districts': get_districts(state)})
    except Exception as e:
        return jsonify({'success': False, 'errors': [str(e)]}), 500


# ============================================================
# KNOWLEDGE INTELLIGENCE ENGINE API — LLM-Free Hybrid RAG
# ============================================================

@api_bp.route('/knowledge/ask', methods=['POST'])
def knowledge_ask():
    """Answer an agricultural question via local FAISS + BM25 hybrid retrieval."""
    try:
        data = request.get_json(silent=True) or {}
        query = (data.get('query') or '').strip()
        if not query:
            return jsonify({'success': False, 'errors': ['Question query is required']}), 400

        mode = (data.get('mode') or 'hybrid').lower()
        if mode not in ('hybrid', 'semantic', 'keyword'):
            mode = 'hybrid'

        top_k = max(1, min(int(data.get('top_k') or 5), 10))
        filters = data.get('filters') or {}

        from services.knowledge_service import ask_knowledge_assistant
        result = ask_knowledge_assistant(query=query, filters=filters, mode=mode, top_k=top_k)
        return jsonify(result)
    except Exception as e:
        return jsonify({'success': False, 'errors': [str(e)]}), 500


@api_bp.route('/knowledge/context', methods=['POST'])
def knowledge_context():
    """Retrieve grounded agricultural knowledge anchored to an AgriSense module output."""
    try:
        data = request.get_json(silent=True) or {}
        module = (data.get('module') or '').strip().lower()
        from services import knowledge_service

        if module == 'crop':
            res = knowledge_service.get_crop_knowledge(
                crop_name=data.get('crop', ''),
                soil_context=data.get('soil_context') or {},
            )
        elif module == 'disease':
            res = knowledge_service.get_disease_knowledge(
                crop_name=data.get('crop', ''),
                disease_name=data.get('disease', ''),
            )
        elif module == 'soil':
            res = knowledge_service.get_soil_fertilizer_knowledge(
                soil_result=data.get('soil_analysis') or {},
                crop=data.get('crop'),
            )
        elif module == 'weather':
            res = knowledge_service.get_weather_advisory_knowledge(
                weather_data=data.get('weather') or {},
            )
        elif module == 'scheme':
            res = knowledge_service.get_scheme_knowledge(
                query=data.get('query', ''),
            )
        else:
            return jsonify({'success': False, 'errors': ['Unsupported integration module']}), 400

        return jsonify(res)
    except Exception as e:
        return jsonify({'success': False, 'errors': [str(e)]}), 500


@api_bp.route('/knowledge/documents', methods=['GET'])
def knowledge_documents():
    """Return knowledge base statistics, indexed documents, and ingestion logs."""
    try:
        from services.knowledge_service import get_kb_overview
        return jsonify(get_kb_overview())
    except Exception as e:
        return jsonify({'success': False, 'errors': [str(e)]}), 500


@api_bp.route('/knowledge/upload', methods=['POST'])
def knowledge_upload():
    """Upload and index an agricultural PDF/TXT document safely (local admin)."""
    try:
        file_obj = request.files.get('document')
        form_meta = {
            'title': request.form.get('title', ''),
            'organization': request.form.get('organization', ''),
            'category': request.form.get('category', 'crop_cultivation'),
            'publication_date': request.form.get('publication_date', ''),
            'source_url': request.form.get('source_url', ''),
            'source_type': request.form.get('source_type', 'user_uploaded'),
            'crops': request.form.get('crops', ''),
            'diseases': request.form.get('diseases', ''),
            'regions': request.form.get('regions', ''),
        }
        from services.knowledge_service import upload_and_index_document
        res = upload_and_index_document(file_obj, form_meta)
        status_code = 200 if res.get('success') else 400
        return jsonify(res), status_code
    except Exception as e:
        return jsonify({'success': False, 'errors': [str(e)]}), 500


@api_bp.route('/knowledge/reindex', methods=['POST'])
def knowledge_reindex():
    """Trigger incremental or full re-indexing of knowledge base documents."""
    try:
        data = request.get_json(silent=True) or {}
        force = bool(data.get('force', False))
        from services.knowledge_service import reindex_knowledge_base
        return jsonify(reindex_knowledge_base(force=force))
    except Exception as e:
        return jsonify({'success': False, 'errors': [str(e)]}), 500


@api_bp.route('/knowledge/documents/<doc_id>', methods=['DELETE'])
def knowledge_delete_document(doc_id):
    """Remove a document from the knowledge base and update FAISS + BM25 indexes."""
    try:
        from services.knowledge_service import delete_indexed_document
        res = delete_indexed_document(doc_id)
        if not res.get('success'):
            return jsonify(res), 404
        return jsonify(res)
    except Exception as e:
        return jsonify({'success': False, 'errors': [str(e)]}), 500


@api_bp.route('/knowledge/evaluation', methods=['GET'])
def knowledge_evaluation():
    """Return latest RAG evaluation metrics report."""
    try:
        if os.path.isfile(config.RAG_EVAL_REPORT_FILE):
            with open(config.RAG_EVAL_REPORT_FILE, 'r', encoding='utf-8') as f:
                return jsonify({'success': True, 'report': json.load(f)})
        return jsonify({'success': False, 'errors': ['Evaluation report not generated yet.']}), 404
    except Exception as e:
        return jsonify({'success': False, 'errors': [str(e)]}), 500
