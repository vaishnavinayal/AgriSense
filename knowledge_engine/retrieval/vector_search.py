"""
Semantic Vector Search using persistent FAISS IndexFlatIP.
"""
from typing import Dict, Optional
import numpy as np

from knowledge_engine.embeddings.embedding_model import encode_query
from knowledge_engine.storage.vector_store import load_indexes


def matches_filters(chunk: dict, filters: Optional[dict] = None) -> bool:
    """Apply optional metadata filters across category, crop, disease, region, and source_type."""
    if not filters:
        return True

    cat = (filters.get('category') or '').strip().lower()
    if cat and cat != 'all' and chunk.get('category', '').lower() != cat:
        return False

    src_type = (filters.get('source_type') or '').strip().lower()
    if src_type and src_type != 'all' and chunk.get('source_type', '').lower() != src_type:
        return False

    crop = (filters.get('crop') or '').strip().lower()
    if crop:
        crops_list = [c.lower() for c in chunk.get('crops', [])]
        if crop not in crops_list and crop not in chunk.get('text', '').lower() and crop not in chunk.get('title', '').lower():
            return False

    disease = (filters.get('disease') or '').strip().lower()
    if disease:
        dis_list = [d.lower() for d in chunk.get('diseases', [])]
        if disease not in dis_list and disease not in chunk.get('text', '').lower() and disease not in chunk.get('title', '').lower():
            return False

    region = (filters.get('region') or '').strip().lower()
    if region:
        reg_list = [r.lower() for r in chunk.get('regions', [])]
        if region not in reg_list and region not in chunk.get('text', '').lower() and region not in chunk.get('title', '').lower():
            return False

    return True


def semantic_search(
    query: str,
    top_k: int = 12,
    filters: Optional[dict] = None,
    index_state: Optional[dict] = None,
) -> Dict[str, float]:
    """
    Search FAISS IndexFlatIP using normalized query embeddings.
    Returns mapping of chunk_id -> clipped cosine similarity in [0.0, 1.0].
    """
    state = index_state or load_indexes()
    if not state or state['faiss_index'].ntotal == 0:
        return {}

    q_vec = encode_query(query)
    total = state['faiss_index'].ntotal
    search_k = min(total, max(top_k * 4, 25))
    scores, indices = state['faiss_index'].search(np.ascontiguousarray(q_vec, dtype=np.float32), search_k)

    chunk_ids = state['chunk_ids']
    chunks_by_id = state['chunks_by_id']
    out: Dict[str, float] = {}

    for raw_score, idx in zip(scores[0], indices[0]):
        if idx < 0 or idx >= len(chunk_ids):
            continue
        cid = chunk_ids[idx]
        chunk = chunks_by_id.get(cid)
        if not chunk or not matches_filters(chunk, filters):
            continue
        sim = max(0.0, min(1.0, float(raw_score)))
        out[cid] = sim
        if len(out) >= top_k * 3:
            break

    return out
