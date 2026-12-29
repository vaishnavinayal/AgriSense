"""
Extractive Evidence Selector (LLM-Free).
Identifies query-relevant sentences across retrieved passages and classifies
them into Direct Answers, Recommended Practices, and Precautions/Constraints
using lexical + local embedding cosine similarity.
"""
import re
from typing import Dict, List
import numpy as np

from knowledge_engine.embeddings.embedding_model import encode_texts
from knowledge_engine.storage.vector_store import tokenize_for_bm25

_PRECAUTION_KWS = {
    'avoid', 'prevent', 'precaution', 'warning', 'risk', 'excess', 'over-',
    'never', 'exclude', 'excluded', 'not recommended', 'drainage', 'sanitize',
    'burn', 'destroy', 'do not', 'toxicity', 'waterlogging', 'acidic', 'burn',
    'resistance', 'quarantine', 'caution', 'stress', 'deficiency',
}
_PRACTICE_KWS = {
    'apply', 'practice', 'use ', 'plant', 'sow', 'sowing', 'irrigate', 'irrigation',
    'rotate', 'rotation', 'fertilizer', 'mulch', 'harvest', 'spray', 'treat',
    'application', 'recommended', 'select', 'maintain', 'schedule', 'drip',
    'eligibility', 'eligible', 'apply through', 'portal', 'benefit', 'coverage',
}


def _split_sentences(text: str) -> List[str]:
    """Split chunk text into clean informative sentences/bullet items."""
    raw_lines = []
    for line in (text or '').splitlines():
        s = line.strip().lstrip('•-*').strip()
        if not s or (s.startswith('[') and s.endswith(']')):
            continue
        # Strip inline markdown heading hashes or pipe prefixes cleanly
        s = s.lstrip('#').strip()
        if len(s.split()) < 5:
            continue
        # Further split long prose lines into individual sentences
        parts = re.split(r'(?<=[.!?])\s+(?=[A-Z0-9])', s)
        for p in parts:
            p_clean = ' '.join(p.split()).strip()
            if len(p_clean.split()) >= 5 and len(p_clean) <= 450:
                raw_lines.append(p_clean)
    return raw_lines


def extract_grounded_evidence(query: str, passages: List[dict], max_evidence: int = 8) -> dict:
    """
    Score sentences from top retrieved passages against the query and classify
    verbatim extracted statements without generative rewriting.
    """
    if not passages:
        return {'direct_points': [], 'practices': [], 'precautions': []}

    q_tokens = set(tokenize_for_bm25(query))
    candidates = []

    for src_idx, p in enumerate(passages, start=1):
        sents = _split_sentences(p.get('text', ''))
        for sent in sents[:16]:
            s_tokens = set(tokenize_for_bm25(sent))
            overlap = len(q_tokens & s_tokens) / max(len(q_tokens), 1) if q_tokens else 0.0
            candidates.append({
                'text': sent,
                'source_num': src_idx,
                'doc_id': p.get('doc_id'),
                'title': p.get('title', ''),
                'page_start': p.get('page_start', 1),
                'page_end': p.get('page_end', 1),
                'chunk_score': p.get('hybrid_score', 0.0),
                'lexical_overlap': overlap,
            })

    if not candidates:
        return {'direct_points': [], 'practices': [], 'precautions': []}

    # Batch encode query + candidate sentences with local all-MiniLM-L6-v2
    try:
        all_vecs = encode_texts([query] + [c['text'] for c in candidates], batch_size=32)
        q_vec = all_vecs[0]
        sent_vecs = all_vecs[1:]
        sem_sims = sent_vecs @ q_vec
    except Exception:
        sem_sims = np.zeros(len(candidates), dtype=np.float32)

    for c, sim_val in zip(candidates, sem_sims):
        c['relevance'] = round(
            0.50 * max(0.0, float(sim_val)) + 0.30 * c['lexical_overlap'] + 0.20 * c['chunk_score'],
            4
        )

    candidates.sort(key=lambda x: x['relevance'], reverse=True)

    seen_norm = set()
    direct_points: List[dict] = []
    practices: List[dict] = []
    precautions: List[dict] = []

    for c in candidates:
        norm = ' '.join(c['text'].lower().split())
        if norm in seen_norm:
            continue
        seen_norm.add(norm)

        low = c['text'].lower()
        is_precaution = any(kw in low for kw in _PRECAUTION_KWS)
        is_practice = any(kw in low for kw in _PRACTICE_KWS)

        entry = {
            'text': c['text'],
            'citation': f"[{c['source_num']}]",
            'source_num': c['source_num'],
            'title': c['title'],
            'page': f"p.{c['page_start']}" if c['page_start'] == c['page_end'] else f"pp.{c['page_start']}–{c['page_end']}",
            'relevance': c['relevance'],
        }

        if len(direct_points) < 4:
            direct_points.append(entry)
        if is_precaution and len(precautions) < 4:
            precautions.append(entry)
        elif is_practice and len(practices) < 5:
            practices.append(entry)

        if len(direct_points) >= 4 and len(practices) >= 4 and len(precautions) >= 3:
            break

    return {
        'direct_points': direct_points[:4],
        'practices': practices[:5],
        'precautions': precautions[:4],
    }
