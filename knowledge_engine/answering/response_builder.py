"""
Deterministic Evidence-Based Response Builder (Strict No-LLM Architecture).
Constructs readable, source-grounded answers directly from extracted passages,
distinguishes official/institutional vs. research/curated publications,
and refuses cleanly when retrieved evidence is insufficient.
"""
from typing import Dict, List
from knowledge_engine import config
from knowledge_engine.answering.evidence_extractor import extract_grounded_evidence


def build_rag_response(retrieval_result: dict, context_note: str = '') -> dict:
    """
    Construct a deterministic, cited QA payload from HybridRetriever output.
    Never invents facts or overrides insufficient-evidence refusal.
    """
    query = retrieval_result.get('query', '')
    passages = retrieval_result.get('passages', [])
    insufficient = retrieval_result.get('insufficient_evidence', True) or not passages

    if not retrieval_result.get('success', False) and retrieval_result.get('error'):
        return {
            'success': False,
            'error': retrieval_result['error'],
            'query': query,
            'insufficient_evidence': True,
            'answer_text': config.INSUFFICIENT_EVIDENCE_MESSAGE,
            'direct_points': [],
            'practices': [],
            'precautions': [],
            'sources': [],
            'passages': [],
            'signals': retrieval_result.get('signals', {}),
            'llm_used': False,
            'mode': retrieval_result.get('mode', 'hybrid'),
        }

    if insufficient:
        return {
            'success': True,
            'query': query,
            'insufficient_evidence': True,
            'answer_text': config.INSUFFICIENT_EVIDENCE_MESSAGE,
            'direct_points': [],
            'practices': [],
            'precautions': [],
            'sources': [],
            'passages': [],
            'signals': retrieval_result.get('signals', {}),
            'candidate_counts': retrieval_result.get('candidate_counts', {}),
            'llm_used': False,
            'mode': retrieval_result.get('mode', 'hybrid'),
            'system_note': (
                'Try rephrasing your question with specific crop, soil, disease, or scheme names, '
                'or select a topic category to narrow your search.'
            ),
        }

    evidence = extract_grounded_evidence(query, passages)

    # Deduplicate source documents in citation order [1], [2], ...
    sources: List[dict] = []
    doc_to_source_num: Dict[str, int] = {}
    for idx, p in enumerate(passages, start=1):
        did = p['doc_id']
        if did not in doc_to_source_num:
            s_num = len(sources) + 1
            doc_to_source_num[did] = s_num
            p_start = p.get('page_start', 1)
            p_end = p.get('page_end', 1)
            pages_seen = sorted({
                f"p.{ps}" if ps == pe else f"pp.{ps}–{pe}"
                for ps, pe in [(p_start, p_end)]
            })
            sources.append({
                'source_num': s_num,
                'doc_id': did,
                'title': p.get('title', 'Unknown Document'),
                'organization': p.get('organization', 'Unknown Organization'),
                'publication_date': p.get('publication_date', ''),
                'document_name': p.get('document_name', ''),
                'source_url': p.get('source_url', ''),
                'source_type': p.get('source_type', 'agrisense_curated_reference'),
                'source_type_label': p.get(
                    'source_type_label',
                    config.SOURCE_TYPES.get(p.get('source_type', ''), 'Reference Document'),
                ),
                'category': p.get('category', ''),
                'pages': ', '.join(pages_seen),
                'license_info': p.get('license_info', ''),
                'top_score': p.get('hybrid_score', 0.0),
            })

    # Format expandable passage records with accurate source badge + scores
    formatted_passages = []
    for p in passages:
        s_num = doc_to_source_num.get(p['doc_id'], 1)
        p_start = p.get('page_start', 1)
        p_end = p.get('page_end', 1)
        page_label = f"Page {p_start}" if p_start == p_end else f"Pages {p_start}–{p_end}"
        formatted_passages.append({
            'chunk_id': p['chunk_id'],
            'source_num': s_num,
            'doc_id': p['doc_id'],
            'title': p.get('title', ''),
            'document_name': p.get('document_name', ''),
            'organization': p.get('organization', ''),
            'source_type': p.get('source_type', ''),
            'source_type_label': p.get('source_type_label', ''),
            'category': p.get('category', ''),
            'section_heading': p.get('section_heading', 'General'),
            'page_label': page_label,
            'page_start': p_start,
            'page_end': p_end,
            'text': p.get('text', ''),
            'semantic_score': p.get('semantic_score', 0.0),
            'bm25_score': p.get('bm25_score', 0.0),
            'hybrid_score': p.get('hybrid_score', 0.0),
        })

    # Compose cohesive deterministic summary paragraph from direct evidence points
    if evidence['direct_points']:
        summary_sentences = [
            f"{pt['text']} [{doc_to_source_num.get(passages[pt['source_num'] - 1]['doc_id'], pt['source_num'])}]"
            for pt in evidence['direct_points']
        ]
        answer_text = ' '.join(summary_sentences)
    else:
        top_p = passages[0]
        snippet = ' '.join(top_p.get('text', '').split()[:75])
        answer_text = f"{snippet}... [1]"

    # Flag distinction notice across official vs. curated/research sources
    source_kinds = sorted({s['source_type_label'] for s in sources})

    return {
        'success': True,
        'query': query,
        'insufficient_evidence': False,
        'context_note': context_note,
        'answer_text': answer_text,
        'direct_points': evidence['direct_points'],
        'practices': evidence['practices'],
        'precautions': evidence['precautions'],
        'sources': sources,
        'source_distinction': source_kinds,
        'passages': formatted_passages,
        'signals': retrieval_result.get('signals', {}),
        'candidate_counts': retrieval_result.get('candidate_counts', {}),
        'llm_used': False,
        'mode': retrieval_result.get('mode', 'hybrid'),
        'system_note': (
            'Relevant agricultural guidance with supporting references and page citations from indexed publications.'
        ),
    }
