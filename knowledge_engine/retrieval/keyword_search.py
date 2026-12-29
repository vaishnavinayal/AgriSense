"""
BM25 Keyword Retrieval Engine.
Matches exact agricultural entities (crops, pathogens, schemes, nutrients)
with domain-specific acronym expansion and normalized BM25 scoring.
"""
from typing import Dict, List, Optional
from knowledge_engine.storage.vector_store import load_indexes, tokenize_for_bm25
from knowledge_engine.retrieval.vector_search import matches_filters

# Agricultural synonym / acronym expansions (strictly deterministic, domain-grounded)
_QUERY_EXPANSIONS = {
    'pmfby': 'pmfby pradhan mantri fasal bima yojana crop insurance',
    'pm-kisan': 'pm-kisan pmkisan kisan samman nidhi income support',
    'kcc': 'kcc kisan credit card loan interest',
    'shc': 'shc soil health card testing nutrients',
    'npk': 'nitrogen phosphorus potassium npk fertilizer',
    'n': 'nitrogen urea leaf yellowing',
    'p': 'phosphorus dap phosphate root',
    'k': 'potassium potash mop grain',
    'blight': 'blight alternaria solani phytophthora infestans',
    'ph': 'ph acidic alkaline lime gypsum',
    'waterlogging': 'waterlogging drainage excess rainfall stagnation',
}


def expand_agricultural_query(query: str) -> List[str]:
    """Tokenize query and include bounded acronym expansions without altering exact terms."""
    base_tokens = tokenize_for_bm25(query)
    expanded = list(base_tokens)
    seen = set(base_tokens)
    for tok in base_tokens:
        if tok in _QUERY_EXPANSIONS:
            for ext_tok in tokenize_for_bm25(_QUERY_EXPANSIONS[tok]):
                if ext_tok not in seen:
                    expanded.append(ext_tok)
                    seen.add(ext_tok)
    return expanded


def keyword_search(
    query: str,
    top_k: int = 12,
    filters: Optional[dict] = None,
    index_state: Optional[dict] = None,
) -> Dict[str, float]:
    """
    Execute BM25 search and normalize positive scores to (0, 1].
    Includes an exact-phrase match bonus for literal scientific/scheme names.
    """
    state = index_state or load_indexes()
    if not state or not state.get('bm25'):
        return {}

    q_tokens = expand_agricultural_query(query)
    if not q_tokens:
        return {}

    bm25 = state['bm25']
    chunk_ids = state['bm25_chunk_ids']
    chunks_by_id = state['chunks_by_id']

    raw_scores = bm25.get_scores(q_tokens)
    if len(raw_scores) == 0:
        return {}

    positive_scores = [float(s) for s in raw_scores if float(s) > 0.0]
    if not positive_scores:
        return {}

    # Normalize relative to maximum raw BM25 score (smoothed to avoid inflating 1-word noise)
    max_raw = max(max(positive_scores), 10.0)
    q_lower = ' '.join((query or '').lower().split())
    q_unique = set(q_tokens)
    min_required_matches = 2 if len(q_unique) >= 3 else 1

    scored_candidates: List[tuple] = []
    for cid, score in zip(chunk_ids, raw_scores):
        s_val = float(score)
        if s_val <= 0.0:
            continue
        chunk = chunks_by_id.get(cid)
        if not chunk or not matches_filters(chunk, filters):
            continue

        chunk_tokens = set(tokenize_for_bm25(
            f"{chunk.get('title', '')} {chunk.get('section_heading', '')} {chunk.get('text', '')}"
        ))
        overlap_count = len(q_unique & chunk_tokens)
        if overlap_count < min_required_matches:
            continue

        coverage = min(1.0, overlap_count / max(min(len(q_unique), 4), 1))
        norm_score = min(1.0, (s_val / max_raw) * (0.35 + 0.65 * coverage))
        # Small boost for direct multi-word phrase or title alignment
        text_lower = chunk.get('text', '').lower()
        title_lower = chunk.get('title', '').lower()
        if len(q_lower) >= 6 and (q_lower in text_lower or q_lower in title_lower):
            norm_score = min(1.0, norm_score + 0.15)

        scored_candidates.append((cid, norm_score))

    scored_candidates.sort(key=lambda x: x[1], reverse=True)
    return {cid: sc for cid, sc in scored_candidates[: top_k * 3]}
