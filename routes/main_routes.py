"""
AgriSense Main Routes
Page rendering routes for the web application.
"""
import os
import json
from flask import Blueprint, render_template, request
from database import database
from services.crop_service import SAMPLE_INPUTS
from ml.predict import get_predictor
import config

main_bp = Blueprint('main', __name__)


@main_bp.route('/')
def index():
    """Farm Overview Dashboard."""
    database.check_overdue_operations()
    stats = database.get_analysis_stats()
    fields = database.get_fields()
    op_stats = database.get_operation_stats()
    recent_activities = database.get_recent_activities(limit=8)
    upcoming_ops = database.get_operations(status='Planned', limit=5)
    overdue_ops = database.get_operations(status='Overdue', limit=5)
    return render_template('index.html', title='Overview',
                           stats=stats, fields=fields, op_stats=op_stats,
                           recent_activities=recent_activities,
                           upcoming_ops=upcoming_ops, overdue_ops=overdue_ops)


@main_bp.route('/farm')
def farm():
    """Farm workspace — manage fields."""
    fields = database.get_fields()
    return render_template('farm.html', title='My Farm', fields=fields)


@main_bp.route('/farm/fields/<int:field_id>')
def field_detail(field_id):
    """Field detail workspace."""
    field = database.get_field(field_id)
    if not field:
        return render_template('index.html', title='Overview',
                               stats=database.get_analysis_stats(),
                               fields=database.get_fields(),
                               op_stats=database.get_operation_stats(),
                               recent_activities=[], upcoming_ops=[], overdue_ops=[]), 404

    operations = database.get_operations(field_id=field_id)
    activities = database.get_field_activities(field_id, limit=30)
    return render_template('field_detail.html', title=field['name'],
                           field=field, operations=operations,
                           activities=activities, samples=SAMPLE_INPUTS)


@main_bp.route('/crop-recommendation')
def crop_recommendation():
    """Standalone crop recommendation page (preserved)."""
    return render_template('crop_recommendation.html',
                           title='Crop Recommendation', samples=SAMPLE_INPUTS)


@main_bp.route('/soil-analysis')
def soil_analysis():
    """Standalone soil & fertilizer page (preserved)."""
    return render_template('soil_analysis.html', title='Soil & Fertilizer')


@main_bp.route('/operations')
def operations():
    """Operations Board page."""
    database.check_overdue_operations()
    fields = database.get_fields()
    return render_template('operations.html', title='Operations Board', fields=fields)


@main_bp.route('/operations/calendar')
def calendar():
    """Operations calendar / timeline."""
    fields = database.get_fields()
    return render_template('calendar.html', title='Calendar', fields=fields)


@main_bp.route('/history')
def history():
    """Prediction history page (preserved)."""
    analyses = database.get_analysis_history(limit=50)
    return render_template('history.html', title='Analysis History', analyses=analyses)


@main_bp.route('/ml-lab')
def ml_lab():
    """ML Lab — dataset info, EDA visualizations, model performance."""
    predictor = get_predictor()
    model_info = predictor.get_model_info()

    import pandas as pd
    dataset_stats = {}
    try:
        df = pd.read_csv(config.DATASET_FILE)
        dataset_stats = {
            'rows': len(df),
            'columns': len(df.columns),
            'features': config.FEATURE_NAMES,
            'target': config.TARGET_NAME,
            'classes': sorted(df[config.TARGET_NAME].unique().tolist()),
            'num_classes': df[config.TARGET_NAME].nunique(),
            'missing_values': int(df.isnull().sum().sum()),
            'duplicates': int(df.duplicated().sum()),
            'class_distribution': df[config.TARGET_NAME].value_counts().to_dict(),
            'feature_stats': json.loads(df[config.FEATURE_NAMES].describe().to_json()),
        }
    except Exception:
        pass

    # Get disease model info
    disease_model_info = {}
    try:
        from ml.disease_detection.predict_disease import get_disease_predictor
        dp = get_disease_predictor()
        disease_model_info = dp.get_model_info()
    except Exception:
        disease_model_info = {'available': False}

    plots_dir = config.PLOTS_DIR
    plot_files = []
    if os.path.exists(plots_dir):
        plot_files = sorted([f for f in os.listdir(plots_dir) if f.endswith('.png')])

    return render_template('ml_lab.html', title='ML Lab',
                           model_info=model_info,
                           disease_model_info=disease_model_info,
                           dataset_stats=dataset_stats,
                           plot_files=plot_files)


@main_bp.route('/reports')
def reports():
    """Field reports page."""
    fields = database.get_fields()
    return render_template('reports.html', title='Reports', fields=fields)


@main_bp.route('/about')
def about():
    """About AgriSense page."""
    predictor = get_predictor()
    model_info = predictor.get_model_info()
    return render_template('about.html', title='About', model_info=model_info)


# ============================================================
# PHASE 3 & 4 — New Page Routes
# ============================================================

@main_bp.route('/disease-detection')
def disease_detection():
    """Plant disease detection page."""
    disease_model_info = {}
    try:
        from ml.disease_detection.predict_disease import get_disease_predictor
        dp = get_disease_predictor()
        disease_model_info = dp.get_model_info()
    except Exception:
        disease_model_info = {'available': False}
    return render_template('disease_detection.html',
                           title='Disease Detection',
                           disease_model_info=disease_model_info)


@main_bp.route('/weather')
def weather():
    """Weather intelligence page."""
    locations = {'states': []}
    try:
        from services.location_service import get_states
        locations = {'states': get_states()}
    except Exception:
        pass
    return render_template('weather.html', title='Weather Intelligence',
                           locations=locations)


@main_bp.route('/integrated-analysis')
def integrated_analysis():
    """Integrated crop health analysis page."""
    locations = {'states': []}
    try:
        from services.location_service import get_states
        locations = {'states': get_states()}
    except Exception:
        pass
    return render_template('integrated_analysis.html',
                           title='Integrated Analysis',
                           samples=SAMPLE_INPUTS, locations=locations)


@main_bp.route('/mandi-prices')
def mandi_prices():
    """Agricultural market price information page."""
    return render_template('mandi_prices.html', title='Mandi Prices')


@main_bp.route('/government-schemes')
def government_schemes():
    """Government agricultural scheme discovery page."""
    return render_template('government_schemes.html',
                           title='Government Schemes')


@main_bp.route('/knowledge-assistant')
def knowledge_assistant():
    """AgriSense Knowledge Assistant (LLM-Free Hybrid RAG)."""
    kb_stats = {}
    try:
        from services.knowledge_service import get_kb_overview
        overview = get_kb_overview()
        kb_stats = overview.get('stats', {})
    except Exception:
        kb_stats = {'total_documents': 0, 'total_passages': 0}

    eval_report = None
    try:
        if os.path.isfile(config.RAG_EVAL_REPORT_FILE):
            with open(config.RAG_EVAL_REPORT_FILE, 'r', encoding='utf-8') as f:
                eval_report = json.load(f)
    except Exception:
        eval_report = None

    return render_template('knowledge_assistant.html',
                           title='Knowledge Assistant',
                           kb_stats=kb_stats,
                           eval_report=eval_report)
