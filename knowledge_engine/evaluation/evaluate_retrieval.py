"""
Retrieval Evaluation Script for AgriSense RAG Engine.
Computes authentic Precision@K, Recall@K, MRR, Hit Rate, and Negative Refusal Accuracy
across Semantic-Only, BM25-Only, and Hybrid retrieval modes, saving JSON metrics and plots.
"""
import json
import os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

from knowledge_engine import config
from knowledge_engine.retrieval.hybrid_search import HybridRetriever
from knowledge_engine.answering.response_builder import build_rag_response


def evaluate_mode(retriever: HybridRetriever, queries: list, mode: str, top_k: int = 5) -> dict:
    answerable = [q for q in queries if q.get('expected_answerable', True)]
    unanswerable = [q for q in queries if not q.get('expected_answerable', True)]

    p1_list, p3_list, p5_list = [], [], []
    r3_list, r5_list, rr_list = [], [], []
    hits_at_3, hits_at_5 = 0, 0
    per_query = []

    for q in answerable:
        res = retriever.retrieve(q['query'], top_k=top_k, mode=mode)
        passages = res.get('passages', [])
        retrieved_docs = [p['doc_id'] for p in passages]
        rel_set = set(q.get('relevant_doc_ids', []))

        # Document-level deduplicated relevance ranking for fair Precision@K & Recall@K
        seen_docs = []
        for did in retrieved_docs:
            if did not in seen_docs:
                seen_docs.append(did)

        def _prec(k):
            top = seen_docs[:k]
            return sum(1 for d in top if d in rel_set) / k if k > 0 else 0.0

        def _rec(k):
            top = seen_docs[:k]
            return len(set(top) & rel_set) / max(len(rel_set), 1)

        p1 = 1.0 if (seen_docs[:1] and seen_docs[0] in rel_set) else 0.0
        p3 = sum(1 for d in seen_docs[:3] if d in rel_set) / max(min(3, len(seen_docs)), 1)
        p5 = sum(1 for d in seen_docs[:5] if d in rel_set) / max(min(5, len(seen_docs)), 1)
        r3 = _rec(3)
        r5 = _rec(5)

        rr = 0.0
        for rank, did in enumerate(seen_docs, start=1):
            if did in rel_set:
                rr = 1.0 / rank
                break

        if r3 > 0:
            hits_at_3 += 1
        if r5 > 0:
            hits_at_5 += 1

        p1_list.append(p1)
        p3_list.append(p3)
        p5_list.append(p5)
        r3_list.append(r3)
        r5_list.append(r5)
        rr_list.append(rr)

        per_query.append({
            'id': q['id'],
            'query': q['query'],
            'query_type': q.get('query_type', 'hybrid'),
            'expected_docs': list(rel_set),
            'retrieved_docs': seen_docs[:5],
            'top_score': passages[0]['hybrid_score'] if passages else 0.0,
            'rr': round(rr, 4),
            'recall_at_5': round(r5, 4),
        })

    # Unanswerable / Out-of-domain Refusal Accuracy
    refusals_correct = 0
    neg_details = []
    for q in unanswerable:
        res = retriever.retrieve(q['query'], top_k=top_k, mode=mode)
        qa = build_rag_response(res)
        rejected = bool(qa.get('insufficient_evidence', False))
        if rejected:
            refusals_correct += 1
        neg_details.append({
            'id': q['id'],
            'query': q['query'],
            'correctly_refused': rejected,
            'returned_count': len(res.get('passages', [])),
        })

    return {
        'mode': mode,
        'answerable_queries': len(answerable),
        'unanswerable_queries': len(unanswerable),
        'precision_at_1': round(float(np.mean(p1_list)) if p1_list else 0.0, 4),
        'precision_at_3': round(float(np.mean(p3_list)) if p3_list else 0.0, 4),
        'precision_at_5': round(float(np.mean(p5_list)) if p5_list else 0.0, 4),
        'recall_at_3': round(float(np.mean(r3_list)) if r3_list else 0.0, 4),
        'recall_at_5': round(float(np.mean(r5_list)) if r5_list else 0.0, 4),
        'mrr': round(float(np.mean(rr_list)) if rr_list else 0.0, 4),
        'hit_rate_at_3': round(hits_at_3 / max(len(answerable), 1), 4),
        'hit_rate_at_5': round(hits_at_5 / max(len(answerable), 1), 4),
        'no_result_refusal_accuracy': round(refusals_correct / max(len(unanswerable), 1), 4),
        'per_query': per_query,
        'negative_cases': neg_details,
    }


def _generate_evaluation_plots(report: dict):
    config.ensure_directories()
    modes = ['semantic', 'keyword', 'hybrid']
    labels = ['Precision@1', 'Recall@3', 'Recall@5', 'MRR', 'No-Result\nRefusal Acc']
    metrics_keys = ['precision_at_1', 'recall_at_3', 'recall_at_5', 'mrr', 'no_result_refusal_accuracy']

    x = np.arange(len(labels))
    width = 0.25
    colors = {'semantic': '#3B82F6', 'keyword': '#F59E0B', 'hybrid': '#1A6B3C'}
    names = {'semantic': 'Semantic (FAISS MiniLM)', 'keyword': 'Keyword (BM25)', 'hybrid': 'Hybrid (FAISS + BM25 + RRF)'}

    fig, ax = plt.subplots(figsize=(10, 5.2), dpi=150)
    for i, m in enumerate(modes):
        vals = [report['modes'][m][k] for k in metrics_keys]
        bars = ax.bar(x + (i - 1) * width, vals, width, label=names[m], color=colors[m], alpha=0.92)
        for b in bars:
            h = b.get_height()
            ax.annotate(f'{h:.2f}', xy=(b.get_x() + b.get_width() / 2, h),
                        xytext=(0, 3), textcoords='offset points', ha='center', fontsize=8)

    ax.set_ylim(0, 1.15)
    ax.set_ylabel('Score (0.0 to 1.0)')
    ax.set_title('AgriSense RAG Retrieval Benchmark: Semantic vs. BM25 vs. Hybrid', fontweight='bold')
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.legend(frameon=True, loc='upper right')
    ax.grid(axis='y', linestyle='--', alpha=0.3)
    plt.tight_layout()
    plt.savefig(os.path.join(config.EVAL_PLOTS_DIR, 'rag_evaluation_comparison.png'))
    plt.close(fig)

    # Second chart: Hybrid MRR across query categories/types
    hq = report['modes']['hybrid']['per_query']
    by_type = {}
    for row in hq:
        by_type.setdefault(row['query_type'], []).append(row['rr'])
    t_labels = list(by_type.keys())
    t_vals = [float(np.mean(by_type[t])) for t in t_labels]

    fig2, ax2 = plt.subplots(figsize=(8.2, 4.4), dpi=150)
    bars2 = ax2.bar(t_labels, t_vals, color='#1A6B3C', width=0.5, alpha=0.9)
    for b in bars2:
        h = b.get_height()
        ax2.annotate(f'{h:.2f}', xy=(b.get_x() + b.get_width() / 2, h),
                     xytext=(0, 4), textcoords='offset points', ha='center', fontsize=9)
    ax2.set_ylim(0, 1.15)
    ax2.set_ylabel('Mean Reciprocal Rank (MRR)')
    ax2.set_title('Hybrid Retrieval MRR by Query Category Type', fontweight='bold')
    ax2.grid(axis='y', linestyle='--', alpha=0.3)
    plt.tight_layout()
    plt.savefig(os.path.join(config.EVAL_PLOTS_DIR, 'rag_query_modes.png'))
    plt.close(fig2)


def run_evaluation(save_outputs: bool = True) -> dict:
    with open(config.EVAL_DATASET_FILE, 'r', encoding='utf-8') as f:
        dataset = json.load(f)
    queries = dataset.get('queries', [])
    retriever = HybridRetriever()

    modes_report = {}
    for mode in ('semantic', 'keyword', 'hybrid'):
        modes_report[mode] = evaluate_mode(retriever, queries, mode=mode, top_k=5)

    report = {
        'dataset_size': len(queries),
        'modes': modes_report,
        'methodology_note': (
            'Evaluated locally without any LLM API. Positive queries verify document-level ground truth '
            'ranking via Precision@K, Recall@K, and MRR; out-of-domain queries verify strict threshold refusal.'
        ),
    }

    if save_outputs:
        config.ensure_directories()
        with open(config.EVAL_REPORT_FILE, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2)
        _generate_evaluation_plots(report)

    return report


if __name__ == '__main__':
    rep = run_evaluation(save_outputs=True)
    for m, vals in rep['modes'].items():
        print(
            f"[{m.upper():8s}] P@1={vals['precision_at_1']:.3f} | "
            f"R@3={vals['recall_at_3']:.3f} | R@5={vals['recall_at_5']:.3f} | "
            f"MRR={vals['mrr']:.3f} | RefusalAcc={vals['no_result_refusal_accuracy']:.3f}"
        )
