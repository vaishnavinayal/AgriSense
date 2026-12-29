"""
AgriSense Configuration
"""
import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

# Data paths
DATA_RAW_DIR = os.path.join(BASE_DIR, 'data', 'raw')
DATA_PROCESSED_DIR = os.path.join(BASE_DIR, 'data', 'processed')
DATASET_FILE = os.path.join(DATA_RAW_DIR, 'Crop_recommendation.csv')

# ML paths
ML_MODELS_DIR = os.path.join(BASE_DIR, 'ml', 'models')
MODEL_FILE = os.path.join(ML_MODELS_DIR, 'crop_model.pkl')
SCALER_FILE = os.path.join(ML_MODELS_DIR, 'scaler.pkl')
LABEL_ENCODER_FILE = os.path.join(ML_MODELS_DIR, 'label_encoder.pkl')
MODEL_METADATA_FILE = os.path.join(ML_MODELS_DIR, 'model_metadata.json')

# Disease detection paths
DISEASE_MODEL_DIR = os.path.join(ML_MODELS_DIR)
DISEASE_MODEL_FILE = os.path.join(DISEASE_MODEL_DIR, 'disease_model.pth')
DISEASE_CLASSES_FILE = os.path.join(DISEASE_MODEL_DIR, 'disease_classes.json')
DISEASE_METADATA_FILE = os.path.join(DISEASE_MODEL_DIR, 'disease_metadata.json')
DISEASE_KNOWLEDGE_FILE = os.path.join(DATA_RAW_DIR, 'disease_knowledge.json')
PLANTVILLAGE_DIR = os.path.join(DATA_RAW_DIR, 'plantvillage')

# Upload paths
UPLOAD_DIR = os.path.join(BASE_DIR, 'static', 'uploads', 'diseases')

# EDA output
PLOTS_DIR = os.path.join(BASE_DIR, 'static', 'images', 'plots')

# Database
DATABASE_FILE = os.path.join(BASE_DIR, 'database', 'agrisense.db')

# Translation / i18n
TRANSLATIONS_DIR = os.path.join(BASE_DIR, 'data', 'translations')

# External data files
MANDI_DATA_FILE = os.path.join(DATA_RAW_DIR, 'mandi_prices.csv')
SCHEMES_FILE = os.path.join(DATA_RAW_DIR, 'gov_schemes.json')
LOCATIONS_FILE = os.path.join(DATA_RAW_DIR, 'indian_locations.json')

# Weather cache
WEATHER_CACHE_DIR = os.path.join(BASE_DIR, 'data', 'cache')

# Knowledge Intelligence Engine (LLM-Free Local RAG)
KNOWLEDGE_BASE_DIR = os.path.join(BASE_DIR, 'data', 'knowledge_base')
KNOWLEDGE_INDEXES_DIR = os.path.join(BASE_DIR, 'data', 'indexes')
RAG_EVAL_REPORT_FILE = os.path.join(KNOWLEDGE_INDEXES_DIR, 'rag_eval_report.json')

# Feature configuration
FEATURE_NAMES = ['N', 'P', 'K', 'temperature', 'humidity', 'ph', 'rainfall']
TARGET_NAME = 'label'

# Input validation ranges
INPUT_RANGES = {
    'N': {'min': 0, 'max': 200, 'unit': 'kg/ha', 'label': 'Nitrogen'},
    'P': {'min': 0, 'max': 200, 'unit': 'kg/ha', 'label': 'Phosphorus'},
    'K': {'min': 0, 'max': 250, 'unit': 'kg/ha', 'label': 'Potassium'},
    'temperature': {'min': 0, 'max': 60, 'unit': '°C', 'label': 'Temperature'},
    'humidity': {'min': 0, 'max': 100, 'unit': '%', 'label': 'Humidity'},
    'ph': {'min': 0, 'max': 14, 'unit': '', 'label': 'pH'},
    'rainfall': {'min': 0, 'max': 500, 'unit': 'mm', 'label': 'Rainfall'},
}

# Upload limits
MAX_IMAGE_SIZE = 10 * 1024 * 1024  # 10 MB
ALLOWED_IMAGE_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp'}

# Train/test split
TEST_SIZE = 0.2
RANDOM_STATE = 42

# Flask
SECRET_KEY = os.environ.get('SECRET_KEY', 'agrisense-local-dev-key')
DEBUG = os.environ.get('FLASK_DEBUG', 'False').lower() == 'true'
