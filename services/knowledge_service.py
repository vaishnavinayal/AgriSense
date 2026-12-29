"""
AgriSense Agricultural Knowledge Intelligence Service
Connects the LLM-free Hybrid RAG Engine (FAISS + BM25 + PyMuPDF + MiniLM)
with existing Crop, Disease, Soil/Fertilizer, Weather, and Government Scheme modules,
plus safe local Knowledge Base administration.
"""
import os
import re
from typing import Optional
from werkzeug.utils import secure_filename

from knowledge_engine import config
from knowledge_engine.ingestion.metadata import DocumentMetadata, normalize_category
from knowledge_engine.ingestion.document_loader import (
    ingest_single_document,
    ingest_from_manifest,
    remove_document_from_index,
    _rebuild_global_indexes,
)
from knowledge_engine.storage.document_store import (
    list_documents,
    get_knowledge_stats,
    get_ingestion_logs,
)
from knowledge_engine.retrieval.hybrid_search import HybridRetriever
from knowledge_engine.answering.response_builder import build_rag_response
from knowledge_engine.embeddings.embedding_model import get_embedding_info

_RETRIEVER = HybridRetriever()
ALLOWED_DOC_EXTENSIONS = {'.pdf', '.txt', '.md'}


def ensure_index_ready():
    """Lazily verify whether indexes exist; build from manifest cleanly if missing."""
    if not (os.path.isfile(config.FAISS_INDEX_FILE) and os.path.isfile(config.BM25_INDEX_FILE)):
        if os.path.isfile(config.MANIFEST_FILE):
            ingest_from_manifest(force=False)


def ask_knowledge_assistant(
    query: str,
    filters: Optional[dict] = None,
    mode: str = 'hybrid',
    top_k: int = 5,
    context_note: str = '',
) -> dict:
    """Answer an agricultural question using LLM-free Hybrid Retrieval + Evidence Grounding."""
    ensure_index_ready()
    retrieval = _RETRIEVER.retrieve(query=query, top_k=top_k, mode=mode, filters=filters)
    response = build_rag_response(retrieval, context_note=context_note)
    return response


# ── Module Integrations ──────────────────────────────────────────────────────

def get_crop_knowledge(crop_name: str, soil_context: Optional[dict] = None) -> dict:
    """
    Retrieve cultivation, sowing, soil, and water guidance for an ML-predicted crop.
    Does NOT replace the Random Forest crop prediction model.
    """
    crop_clean = (crop_name or '').strip()
    if not crop_clean:
        return {'success': False, 'error': 'Crop name is required'}

    extra = ''
    if soil_context:
        if soil_context.get('ph') is not None:
            extra += f" soil pH {soil_context['ph']}"
    query = f"{crop_clean} cultivation practices suitable soil conditions water moisture nutrients{extra}"

    note = (
        f"Supporting cultivation, soil, and water guidance for '{crop_clean.title()}' from indexed agricultural publications. "
        "Combine general reference guidance with local field conditions and soil tests."
    )
    # Try crop filter first; fall back cleanly to unrestricted query if specific crop tag absent
    res = ask_knowledge_assistant(query=query, filters={'crop': crop_clean.lower()}, top_k=4, context_note=note)
    if res.get('insufficient_evidence'):
        res = ask_knowledge_assistant(query=query, top_k=4, context_note=note)
    return res


def get_disease_knowledge(crop_name: str, disease_name: str) -> dict:
    """
    Retrieve pathology symptoms, causes, management, and prevention for a CNN prediction.
    Explicitly distinguishes retrieved literature from visual CNN inference.
    """
    clean_disease = (disease_name or '').replace('___', ' ').replace('_', ' ').strip()
    clean_crop = (crop_name or '').strip()
    if not clean_disease and not clean_crop:
        return {'success': False, 'error': 'Crop or disease name is required'}

    query = f"{clean_crop} {clean_disease} disease symptoms causes management prevention".strip()
    note = (
        f"Reference guidance covering symptoms, causes, and prevention for '{clean_disease}'. "
        "Visual leaf screening is preliminary and does NOT independently confirm a disease diagnosis — "
        "consult a qualified agronomist before applying treatments."
    )
    res = ask_knowledge_assistant(query=query, filters={'category': 'disease_management'}, top_k=4, context_note=note)
    if res.get('insufficient_evidence'):
        res = ask_knowledge_assistant(query=query, top_k=4, context_note=note)
    return res


def get_soil_fertilizer_knowledge(soil_result: dict, crop: Optional[str] = None) -> dict:
    """
    Use soil nutrient status & pH analysis as context for targeted soil/INM retrieval.
    Never invents chemical dosages or quantities.
    """
    parts = []
    nutrients = soil_result.get('nutrients', {}) if soil_result else {}
    for nk, full_name in (('N', 'nitrogen'), ('P', 'phosphorus'), ('K', 'potassium')):
        st = (nutrients.get(nk, {}).get('status') or '').lower()
        if st == 'low':
            parts.append(f"{full_name} deficiency management")

    ph_val = (soil_result.get('ph', {}) or {}).get('value')
    if ph_val is not None:
        try:
            ph_f = float(ph_val)
            if ph_f < 6.2:
                parts.append("acidic agricultural soil liming pH management")
            elif ph_f > 7.8:
                parts.append("alkaline sodic soil gypsum management")
        except (TypeError, ValueError):
            pass

    if crop:
        parts.append(f"nutrient requirements for {crop}")
    if not parts:
        parts.append("integrated soil nutrient management soil health card")

    query = ' '.join(parts)
    note = (
        "Guidance retrieved from soil health documentation based on your NPK and pH profile. "
        "Exact field-specific fertilizer quantities should be obtained from a certified Soil Health Card laboratory."
    )
    return ask_knowledge_assistant(query=query, top_k=4, context_note=note)


def get_weather_advisory_knowledge(weather_data: dict) -> dict:
    """
    Retrieve drainage, heat-stress, or preventive care guidance from live weather metrics.
    Weather-based retrieval is precautionary only — never a disease diagnosis.
    """
    cur = (weather_data or {}).get('current', {})
    daily = (weather_data or {}).get('daily', {}) or {}
    precip = float(cur.get('precipitation') or 0)
    temp = float(cur.get('temperature') or 25)
    humidity = float(cur.get('humidity') or 60)

    daily_rain = max(daily.get('precipitation_sum', [0]) or [0])
    query_terms = []
    if precip >= 5 or daily_rain >= 15:
        query_terms.append("precautions farmers should take during heavy rainfall field drainage waterlogging")
    if temp >= 37:
        query_terms.append("high temperature heat wave crop stress mulching irrigation mitigation")
    if humidity >= 82:
        query_terms.append("high humidity disease prevention morning irrigation airflow precautions")
    if not query_terms:
        query_terms.append("irrigation scheduling critical crop stages weather risk management")

    query = ' '.join(query_terms)
    note = (
        f"Preventive farm practices based on current weather conditions (Temp {temp}°C, Humidity {humidity}%, "
        f"Rain {max(precip, daily_rain)} mm). Weather alerts are precautionary and do NOT constitute a confirmed disease diagnosis."
    )
    return ask_knowledge_assistant(query=query, top_k=4, context_note=note)


def get_scheme_knowledge(query: str) -> dict:
    """Retrieve scheme objectives, eligibility, application steps, and required documents."""
    note = (
        "Summarized from documented government scheme references. "
        "Eligibility details are informational only and do not guarantee approval or benefit sanction."
    )
    return ask_knowledge_assistant(
        query=query or "government agricultural schemes crop insurance PMFBY PM-KISAN KCC",
        filters={'category': 'government_schemes'},
        top_k=4,
        context_note=note,
    )


# ── Knowledge Base Management (Local Admin) ──────────────────────────────────

def get_kb_overview() -> dict:
    ensure_index_ready()
    stats = get_knowledge_stats()
    stats['embedding_info'] = get_embedding_info()
    stats['available_categories'] = config.CATEGORIES
    stats['source_type_labels'] = config.SOURCE_TYPES
    return {
        'success': True,
        'stats': stats,
        'documents': list_documents(),
        'logs': get_ingestion_logs(limit=25),
    }


def upload_and_index_document(file_storage, form_meta: dict) -> dict:
    """Validate and safely ingest a PDF/TXT document uploaded via the Knowledge Admin panel."""
    if not file_storage or not file_storage.filename:
        return {'success': False, 'error': 'No document file uploaded.'}

    fname = secure_filename(file_storage.filename)
    ext = os.path.splitext(fname)[1].lower()
    if ext not in ALLOWED_DOC_EXTENSIONS:
        return {
            'success': False,
            'error': f'Unsupported file type "{ext}". Allowed formats: .pdf, .txt, .md',
        }

    config.ensure_directories()
    save_path = os.path.join(config.RAW_DOCS_DIR, fname)
    file_storage.save(save_path)

    file_size = os.path.getsize(save_path)
    if file_size == 0:
        os.remove(save_path)
        return {'success': False, 'error': 'Uploaded file is empty (0 bytes).'}
    if file_size > config.MAX_PDF_UPLOAD_MB * 1024 * 1024:
        os.remove(save_path)
        return {'success': False, 'error': f'File exceeds {config.MAX_PDF_UPLOAD_MB} MB limit.'}

    slug = re.sub(r'[^a-z0-9_]+', '_', os.path.splitext(fname)[0].lower()).strip('_')
    doc_id = f"upload_{slug}"

    crops = [c.strip().lower() for c in (form_meta.get('crops') or '').split(',') if c.strip()]
    diseases = [d.strip().lower() for d in (form_meta.get('diseases') or '').split(',') if d.strip()]
    regions = [r.strip().lower() for r in (form_meta.get('regions') or '').split(',') if r.strip()]

    meta = DocumentMetadata(
        doc_id=doc_id,
        title=(form_meta.get('title') or '').strip() or fname,
        document_name=fname,
        file_path=save_path,
        category=normalize_category(form_meta.get('category')),
        organization=(form_meta.get('organization') or '').strip() or 'Uploaded Agricultural Reference',
        publication_date=(form_meta.get('publication_date') or '').strip(),
        source_url=(form_meta.get('source_url') or '').strip(),
        source_type=(form_meta.get('source_type') or 'user_uploaded').strip(),
        license_info=(form_meta.get('license_info') or 'Administrator uploaded document').strip(),
        crops=crops,
        diseases=diseases,
        regions=regions,
        file_type=ext.lstrip('.'),
    )

    result = ingest_single_document(meta, force=True, rebuild_index=True)
    ok = result.get('status') in ('indexed', 'skipped_unchanged')
    return {
        'success': ok,
        'result': result,
        'error': result.get('error', '') if not ok else '',
    }


def reindex_knowledge_base(force: bool = False) -> dict:
    summary = ingest_from_manifest(force=force)
    # Also ensure uploaded/custom docs already in SQLite remain included cleanly
    _rebuild_global_indexes()
    return {'success': True, 'summary': summary, 'stats': get_knowledge_stats()}


def delete_indexed_document(doc_id: str) -> dict:
    return remove_document_from_index(doc_id)
