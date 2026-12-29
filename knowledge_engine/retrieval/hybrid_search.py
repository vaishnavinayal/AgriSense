"""
Hybrid Retrieval Orchestrator for AgriSense Knowledge Engine.
Combines query intent/signal detection, FAISS semantic retrieval,
BM25 keyword search, metadata filtering, and threshold gating.
Completely independent of Flask UI for standalone testing and evaluation.
"""
import re
from typing import Dict, List, Optional
from knowledge_engine import config
from knowledge_engine.storage.vector_store import load_indexes
from knowledge_engine.retrieval.vector_search import semantic_search
from knowledge_engine.retrieval.keyword_search import keyword_search
from knowledge_engine.retrieval.ranking import rank_and_filter_results

_KNOWN_CROPS = {
    'rice', 'wheat', 'maize', 'corn', 'tomato', 'potato', 'cotton', 'sugarcane',
    'chickpea', 'lentil', 'pigeonpea', 'mungbean', 'blackgram', 'soybean',
    'coffee', 'banana', 'mango', 'apple', 'orange', 'grapes', 'coconut',
    'jute', 'mustard', 'millet', 'finger millet', 'mandua', 'ragi', 'barley',
}
_KNOWN_DISEASES = {
    'early blight', 'late blight', 'bacterial spot', 'leaf mold', 'septoria',
    'spider mites', 'target spot', 'mosaic virus', 'yellow leaf curl', 'blight', 'rot', 'wilt',
}
_KNOWN_REGIONS = {
    'uttarakhand', 'nainital', 'dehradun', 'almora', 'haridwar', 'udham singh nagar',
    'tehri', 'chamoli', 'pithoragarh', 'pauri', 'bageshwar', 'champawat', 'rudraprayag', 'uttarkashi',
    'himalaya', 'hills', 'india',
}
_TOPIC_HINTS = {
    'government_schemes': {'scheme', 'pm-kisan', 'pmkisan', 'pmfby', 'insurance', 'subsidy', 'kcc', 'loan', 'credit card', 'soil health card'},
    'disease_management': {'disease', 'blight', 'spot', 'fungus', 'fungicide', 'mancozeb', 'symptom', 'infection', 'pest', 'mold', 'virus'},
    'soil_health': {'soil', 'ph', 'acidic', 'alkaline', 'lime', 'gypsum', 'organic carbon', 'salinity'},
    'fertilizer_nutrition': {'fertilizer', 'nitrogen', 'phosphorus', 'potassium', 'urea', 'dap', 'npk', 'deficiency', 'nutrient', 'manure'},
    'irrigation_water': {'irrigation', 'drip', 'sprinkler', 'water', 'drainage', 'moisture', 'waterlogging'},
    'weather_advisory': {'rainfall', 'heavy rain', 'heat', 'drought', 'frost', 'humidity', 'monsoon', 'storm', 'precaution'},
    'regional_uttarakhand': {'uttarakhand', 'hill', 'terrace', 'garwhal', 'garhwal', 'kumaon', 'mountain'},
}


def detect_query_signals(query: str) -> dict:
    """Detect agricultural entities and candidate categories cleanly for transparency & boosting."""
    q_low = (query or '').lower()
    crops = [c for c in _KNOWN_CROPS if re.search(rf'\b{re.escape(c)}\b', q_low)]
    diseases = [d for d in _KNOWN_DISEASES if d in q_low]
    regions = [r for r in _KNOWN_REGIONS if re.search(rf'\b{re.escape(r)}\b', q_low)]
    categories = [
        cat for cat, kws in _TOPIC_HINTS.items()
        if any(kw in q_low for kw in kws)
    ]
    return {
        'crops': sorted(set(crops)),
        'diseases': sorted(set(diseases)),
        'regions': sorted(set(regions)),
        'categories': sorted(set(categories)),
    }


class HybridRetriever:
    """Stateless retrieval facade backed by cached FAISS + BM25 indexes."""

    def retrieve(
        self,
        query: str,
        top_k: int = config.DEFAULT_TOP_K,
        mode: str = 'hybrid',
        filters: Optional[dict] = None,
        min_threshold: Optional[float] = None,
        index_state: Optional[dict] = None,
    ) -> dict:
        clean_q = ' '.join((query or '').strip().split())
        if not clean_q:
            return {
                'success': False,
                'error': 'Empty query provided.',
                'query': query,
                'mode': mode,
                'passages': [],
                'insufficient_evidence': True,
                'signals': {'crops': [], 'diseases': [], 'regions': [], 'categories': []},
            }

        state = index_state or load_indexes()
        if not state or not state.get('chunks_by_id'):
            return {
                'success': False,
                'error': 'Knowledge index is not built or contains no documents.',
                'query': clean_q,
                'mode': mode,
                'passages': [],
                'insufficient_evidence': True,
                'signals': detect_query_signals(clean_q),
            }

        signals = detect_query_signals(clean_q)
        mode_norm = (mode or 'hybrid').lower()

        sem_scores = {}
        kw_scores = {}
        if mode_norm in ('hybrid', 'semantic'):
            sem_scores = semantic_search(clean_q, top_k=top_k, filters=filters, index_state=state)
        if mode_norm in ('hybrid', 'keyword'):
            kw_scores = keyword_search(clean_q, top_k=top_k, filters=filters, index_state=state)

        ranked = rank_and_filter_results(
            chunks_by_id=state['chunks_by_id'],
            semantic_scores=sem_scores,
            keyword_scores=kw_scores,
            detected_signals=signals,
            mode=mode_norm,
            top_k=top_k,
            min_threshold=min_threshold,
        )

        return {
            'success': True,
            'query': clean_q,
            'mode': mode_norm,
            'filters_applied': filters or {},
            'signals': signals,
            'passages': ranked,
            'insufficient_evidence': len(ranked) == 0,
            'candidate_counts': {
                'semantic': len(sem_scores),
                'keyword': len(kw_scores),
                'selected': len(ranked),
            },
        }
