"""
Hybrid Fusion, Deduplication & Threshold Ranking.
Combines dense semantic similarity, BM25 keyword relevance, Reciprocal Rank Fusion (RRF),
and domain metadata alignment, then filters duplicates and low-relevance passages.
"""
from typing import Dict, List, Set
from knowledge_engine import config
from knowledge_engine.storage.vector_store import tokenize_for_bm25


def _token_jaccard(tokens_a: Set[str], tokens_b: Set[str]) -> float:
    if not tokens_a or not tokens_b:
        return 0.0
    union = tokens_a | tokens_b
    return len(tokens_a & tokens_b) / max(len(union), 1)


def rank_and_filter_results(
    chunks_by_id: Dict[str, dict],
    semantic_scores: Dict[str, float],
    keyword_scores: Dict[str, float],
    detected_signals: dict,
    mode: str = 'hybrid',
    top_k: int = config.DEFAULT_TOP_K,
    min_threshold: float = None,
) -> List[dict]:
    """
    Fuse semantic & keyword candidate dictionaries cleanly and suppress near-duplicates.
    Strictly drops candidates below relevance threshold so unrelated queries return [].
    """
    mode = (mode or 'hybrid').lower()
    if mode == 'semantic':
        candidate_ids = set(semantic_scores.keys())
        threshold = min_threshold if min_threshold is not None else config.MIN_SEMANTIC_ONLY_THRESHOLD
    elif mode == 'keyword':
        candidate_ids = set(keyword_scores.keys())
        threshold = min_threshold if min_threshold is not None else config.MIN_KEYWORD_ONLY_THRESHOLD
    else:
        candidate_ids = set(semantic_scores.keys()) | set(keyword_scores.keys())
        threshold = min_threshold if min_threshold is not None else config.MIN_HYBRID_THRESHOLD

    if not candidate_ids:
        return []

    # Build rank maps for Reciprocal Rank Fusion bonus
    sem_order = {
        cid: rank for rank, (cid, _) in enumerate(
            sorted(semantic_scores.items(), key=lambda x: x[1], reverse=True), start=1
        )
    }
    kw_order = {
        cid: rank for rank, (cid, _) in enumerate(
            sorted(keyword_scores.items(), key=lambda x: x[1], reverse=True), start=1
        )
    }
    max_rrf = (1.0 / (config.RRF_K + 1)) * 2.0

    q_crops = set(detected_signals.get('crops', []))
    q_diseases = set(detected_signals.get('diseases', []))
    q_regions = set(detected_signals.get('regions', []))
    q_categories = set(detected_signals.get('categories', []))

    scored_items: List[dict] = []
    for cid in candidate_ids:
        chunk = chunks_by_id.get(cid)
        if not chunk:
            continue

        sem_s = float(semantic_scores.get(cid, 0.0))
        kw_s = float(keyword_scores.get(cid, 0.0))

        # Dual-signal RRF stability component
        rrf_val = 0.0
        if cid in sem_order:
            rrf_val += 1.0 / (config.RRF_K + sem_order[cid])
        if cid in kw_order:
            rrf_val += 1.0 / (config.RRF_K + kw_order[cid])
        rrf_norm = rrf_val / max_rrf

        # Metadata domain match bonus (bounded at +0.10 max)
        meta_bonus = 0.0
        if q_crops & set(chunk.get('crops', [])):
            meta_bonus += 0.05
        if q_diseases & set(chunk.get('diseases', [])):
            meta_bonus += 0.05
        if q_regions & set(chunk.get('regions', [])):
            meta_bonus += 0.04
        if chunk.get('category') in q_categories:
            meta_bonus += 0.03
        meta_bonus = min(0.10, meta_bonus)

        if mode == 'semantic':
            final_score = sem_s
        elif mode == 'keyword':
            final_score = kw_s
        else:
            weighted_base = (config.SEMANTIC_WEIGHT * sem_s) + (config.BM25_WEIGHT * kw_s)
            # Small RRF reinforcement when both dense & lexical agree
            both_agree = 0.06 * rrf_norm if (sem_s > 0.20 and kw_s > 0.15) else 0.0
            final_score = min(1.0, weighted_base + both_agree + meta_bonus)

            # Safeguard against out-of-domain queries triggering loose lexical or semantic noise:
            # 1) Never surface passages with near-zero semantic cosine (< 0.18) even if a stray keyword matched.
            # 2) Require either strong semantic alignment (>= 0.28) OR meaningful lexical overlap (>= 0.12).
            if sem_s < 0.18:
                continue
            if sem_s < 0.28 and kw_s < 0.12:
                continue

        if final_score < threshold:
            continue

        item = dict(chunk)
        item['semantic_score'] = round(sem_s, 4)
        item['bm25_score'] = round(kw_s, 4)
        item['hybrid_score'] = round(final_score, 4)
        item['retrieval_mode'] = mode
        scored_items.append(item)

    scored_items.sort(key=lambda x: x['hybrid_score'], reverse=True)

    # Suppress near-duplicate passages while keeping diverse complementary pages
    selected: List[dict] = []
    selected_token_sets: List[Set[str]] = []
    for cand in scored_items:
        cand_tokens = set(tokenize_for_bm25(cand.get('text', '')))
        is_dup = any(
            _token_jaccard(cand_tokens, prev_tokens) >= config.DUPLICATE_SIMILARITY_THRESHOLD
            for prev_tokens in selected_token_sets
        )
        if is_dup:
            continue
        selected.append(cand)
        selected_token_sets.append(cand_tokens)
        if len(selected) >= top_k:
            break

    return selected
