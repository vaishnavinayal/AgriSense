"""
Configuration for AgriSense Agricultural Knowledge Intelligence Engine.
Strict No-LLM Policy: uses local embeddings, persistent FAISS vector store,
BM25 keyword retrieval, and deterministic evidence-grounded response construction.
"""
import os

ENGINE_DIR = os.path.abspath(os.path.dirname(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(ENGINE_DIR, '..'))

# Knowledge Base Directories
DATA_DIR = os.path.join(PROJECT_ROOT, 'data')
KNOWLEDGE_BASE_DIR = os.path.join(DATA_DIR, 'knowledge_base')
RAW_DOCS_DIR = os.path.join(KNOWLEDGE_BASE_DIR, 'raw')
PROCESSED_DOCS_DIR = os.path.join(KNOWLEDGE_BASE_DIR, 'processed')
METADATA_DIR = os.path.join(KNOWLEDGE_BASE_DIR, 'metadata')
PUBLIC_MANIFEST_FILE = os.path.join(METADATA_DIR, 'documents_manifest.json')
LOCAL_MANIFEST_FILE = os.path.join(METADATA_DIR, 'documents_manifest.local.json')
MANIFEST_FILE = LOCAL_MANIFEST_FILE if os.path.exists(LOCAL_MANIFEST_FILE) else PUBLIC_MANIFEST_FILE
KNOWLEDGE_DB_FILE = os.path.join(METADATA_DIR, 'knowledge.db')

# Persistent Index Directories
INDEXES_DIR = os.path.join(DATA_DIR, 'indexes')
FAISS_INDEX_FILE = os.path.join(INDEXES_DIR, 'agrisense_faiss.index')
FAISS_ID_MAP_FILE = os.path.join(INDEXES_DIR, 'faiss_chunk_ids.json')
BM25_INDEX_FILE = os.path.join(INDEXES_DIR, 'agrisense_bm25.pkl')
EVAL_REPORT_FILE = os.path.join(INDEXES_DIR, 'rag_eval_report.json')

# Evaluation & Output Paths
EVAL_DATASET_FILE = os.path.join(ENGINE_DIR, 'evaluation', 'eval_dataset.json')
EVAL_PLOTS_DIR = os.path.join(PROJECT_ROOT, 'static', 'images', 'plots')

# Local Embedding Configuration (NO External LLM / API Keys)
EMBEDDING_MODEL_NAME = os.environ.get(
    'AGRISENSE_EMBEDDING_MODEL',
    'sentence-transformers/all-MiniLM-L6-v2'
)
EMBEDDING_DIM = 384
LLM_ENABLED = False
SYSTEM_MODE = 'AgriSense Agricultural Knowledge Intelligence Engine'

# Chunking Configuration (~400-700 tokens target via word-based approximation)
# Note: 1 English word ~= 1.33 tokens, so 320-480 words ~= 425-640 tokens.
CHUNK_TARGET_WORDS = 320
CHUNK_MAX_WORDS = 460
CHUNK_MIN_WORDS = 45
CHUNK_OVERLAP_WORDS = 55

# PDF Ingestion Validation
MAX_PDF_UPLOAD_MB = 25
MIN_CHARS_PER_PAGE_FOR_TEXT_PDF = 40

# Hybrid Retrieval Weights & Thresholds
DEFAULT_TOP_K = 5
SEMANTIC_WEIGHT = 0.58
BM25_WEIGHT = 0.42
RRF_K = 60

# Relevance Gating — prevent returning unrelated passages just to fill top-K
MIN_HYBRID_THRESHOLD = 0.24
MIN_SEMANTIC_ONLY_THRESHOLD = 0.30
MIN_KEYWORD_ONLY_THRESHOLD = 0.20
DUPLICATE_SIMILARITY_THRESHOLD = 0.85

# Supported Logical Categories
CATEGORIES = [
    'crop_cultivation',
    'disease_management',
    'soil_health',
    'fertilizer_nutrition',
    'irrigation_water',
    'weather_advisory',
    'government_schemes',
    'sustainable_farming',
    'regional_uttarakhand',
]

# Source Distinction Labels
SOURCE_TYPES = {
    'official_government': 'Official Government Manual / Scheme Portal',
    'international_guideline': 'International Agricultural Publication (FAO)',
    'research_extension': 'ICAR / Agricultural University Extension Publication',
    'agrisense_curated_reference': 'AgriSense Curated Technical Reference (Synthesized KB)',
    'user_uploaded': 'Locally Uploaded Administrator Document',
}

INSUFFICIENT_EVIDENCE_MESSAGE = (
    "No sufficiently relevant information was found. Try refining your question or selecting another topic."
)


def ensure_directories():
    """Ensure all knowledge base and index directories exist."""
    for directory in [
        KNOWLEDGE_BASE_DIR, RAW_DOCS_DIR, PROCESSED_DOCS_DIR,
        METADATA_DIR, INDEXES_DIR, EVAL_PLOTS_DIR,
    ]:
        os.makedirs(directory, exist_ok=True)
