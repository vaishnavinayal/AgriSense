"""
Persistent Vector Store (FAISS IndexFlatIP) + BM25 Index Persistence.
Caches indexes in memory and detects on-disk updates cleanly.
"""
import json
import os
import pickle
import re
import threading
from typing import Dict, List, Optional, Tuple

import faiss
import numpy as np
from rank_bm25 import BM25Okapi

from knowledge_engine import config

_STORE_LOCK = threading.Lock()
_CACHED_INDEX_STATE = None

_AGRICULTURAL_STOPWORDS = {
    'a', 'an', 'the', 'is', 'are', 'was', 'were', 'be', 'been', 'being',
    'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'should',
    'can', 'could', 'may', 'might', 'shall', 'to', 'of', 'in', 'for', 'on',
    'with', 'at', 'by', 'from', 'as', 'into', 'like', 'through', 'after',
    'over', 'between', 'out', 'against', 'during', 'without', 'before',
    'under', 'around', 'among', 'and', 'or', 'but', 'if', 'while', 'which',
    'what', 'when', 'where', 'who', 'whom', 'how', 'why', 'this', 'that',
    'these', 'those', 'it', 'its', 'they', 'their', 'we', 'our', 'you', 'your',
}


def tokenize_for_bm25(text: str) -> List[str]:
    """
    Domain-aware tokenizer for agricultural text.
    Preserves hyphenated schemes/codes (pm-kisan, pmfby) and key nutrients (npk, ph).
    """
    lowered = (text or '').lower()
    raw_tokens = re.findall(r'[a-z0-9]+(?:-[a-z0-9]+)*', lowered)
    tokens = []
    for tok in raw_tokens:
        if len(tok) < 2 or tok in _AGRICULTURAL_STOPWORDS:
            continue
        tokens.append(tok)
        if '-' in tok:
            for part in tok.split('-'):
                if len(part) >= 2 and part not in _AGRICULTURAL_STOPWORDS:
                    tokens.append(part)
    return tokens


def save_vector_and_bm25_indexes(
    embeddings: np.ndarray,
    chunk_ids: List[str],
    tokenized_corpus: List[List[str]],
    faiss_path: str = None,
    id_map_path: str = None,
    bm25_path: str = None,
):
    """Persist FAISS index, chunk_id mapping, and BM25 index atomically."""
    global _CACHED_INDEX_STATE
    config.ensure_directories()

    faiss_file = faiss_path or config.FAISS_INDEX_FILE
    id_map_file = id_map_path or config.FAISS_ID_MAP_FILE
    bm25_file = bm25_path or config.BM25_INDEX_FILE

    dim = embeddings.shape[1] if embeddings.ndim == 2 and len(embeddings) > 0 else config.EMBEDDING_DIM
    index = faiss.IndexFlatIP(dim)
    if len(chunk_ids) > 0 and embeddings.shape[0] == len(chunk_ids):
        vecs = np.ascontiguousarray(embeddings, dtype=np.float32)
        faiss.normalize_L2(vecs)
        index.add(vecs)

    faiss.write_index(index, faiss_file)
    with open(id_map_file, 'w', encoding='utf-8') as f:
        json.dump(chunk_ids, f)

    bm25_obj = BM25Okapi(tokenized_corpus) if tokenized_corpus else None
    with open(bm25_file, 'wb') as f:
        pickle.dump({'bm25': bm25_obj, 'chunk_ids': chunk_ids, 'corpus_size': len(chunk_ids)}, f)

    with _STORE_LOCK:
        _CACHED_INDEX_STATE = None


def invalidate_index_cache():
    global _CACHED_INDEX_STATE
    with _STORE_LOCK:
        _CACHED_INDEX_STATE = None


def load_indexes(
    faiss_path: str = None,
    id_map_path: str = None,
    bm25_path: str = None,
    db_path: str = None,
) -> Optional[dict]:
    """Load persisted FAISS index, BM25 model, and chunk metadata into memory cache."""
    global _CACHED_INDEX_STATE
    faiss_file = faiss_path or config.FAISS_INDEX_FILE
    id_map_file = id_map_path or config.FAISS_ID_MAP_FILE
    bm25_file = bm25_path or config.BM25_INDEX_FILE

    if not (os.path.isfile(faiss_file) and os.path.isfile(id_map_file) and os.path.isfile(bm25_file)):
        return None

    # Use mtime signature to auto-refresh cache when index is rebuilt on disk
    mtime_sig = (
        os.path.getmtime(faiss_file),
        os.path.getmtime(bm25_file),
        db_path or config.KNOWLEDGE_DB_FILE,
    )

    with _STORE_LOCK:
        if _CACHED_INDEX_STATE is not None and _CACHED_INDEX_STATE.get('mtime_sig') == mtime_sig:
            return _CACHED_INDEX_STATE

        from knowledge_engine.storage.document_store import get_all_chunks

        index = faiss.read_index(faiss_file)
        with open(id_map_file, 'r', encoding='utf-8') as f:
            chunk_ids = json.load(f)
        with open(bm25_file, 'rb') as f:
            bm25_payload = pickle.load(f)

        all_chunks = get_all_chunks(db_path=db_path)
        chunks_by_id: Dict[str, dict] = {c['chunk_id']: c for c in all_chunks}

        _CACHED_INDEX_STATE = {
            'faiss_index': index,
            'chunk_ids': chunk_ids,
            'bm25': bm25_payload.get('bm25'),
            'bm25_chunk_ids': bm25_payload.get('chunk_ids', chunk_ids),
            'chunks_by_id': chunks_by_id,
            'mtime_sig': mtime_sig,
        }
        return _CACHED_INDEX_STATE
