"""
Local Embedding Engine (LLM-Free).
Uses cached sentence-transformers/all-MiniLM-L6-v2 locally to generate
L2-normalized 384-dimensional dense vectors for cosine similarity via FAISS.
"""
import os
import threading
import numpy as np
from knowledge_engine import config

_MODEL_LOCK = threading.Lock()
_CACHED_MODEL = None
_CACHED_BACKEND = None


def get_embedding_model():
    """Load and cache the local SentenceTransformer model cleanly (singleton)."""
    global _CACHED_MODEL, _CACHED_BACKEND
    if _CACHED_MODEL is not None:
        return _CACHED_MODEL

    with _MODEL_LOCK:
        if _CACHED_MODEL is not None:
            return _CACHED_MODEL

        from sentence_transformers import SentenceTransformer

        model_name = config.EMBEDDING_MODEL_NAME
        # Prefer local cached snapshot immediately to work cleanly without internet
        try:
            _CACHED_MODEL = SentenceTransformer(model_name, local_files_only=True, device='cpu')
            _CACHED_BACKEND = model_name
        except Exception:
            _CACHED_MODEL = SentenceTransformer(model_name, device='cpu')
            _CACHED_BACKEND = model_name
        return _CACHED_MODEL


def encode_texts(texts: list, batch_size: int = 32) -> np.ndarray:
    """
    Encode list of texts into float32 L2-normalized vectors of shape (N, D).
    L2 normalization ensures FAISS inner product equals cosine similarity.
    """
    if not texts:
        return np.zeros((0, config.EMBEDDING_DIM), dtype=np.float32)

    model = get_embedding_model()
    vecs = model.encode(
        texts,
        batch_size=batch_size,
        show_progress_bar=False,
        normalize_embeddings=True,
        convert_to_numpy=True,
    )
    arr = np.asarray(vecs, dtype=np.float32)
    if arr.ndim == 1:
        arr = arr.reshape(1, -1)
    return arr


def encode_query(query: str) -> np.ndarray:
    """Encode a single natural-language query into shape (1, D) float32 vector."""
    return encode_texts([query], batch_size=1)


def get_embedding_info() -> dict:
    return {
        'model_name': _CACHED_BACKEND or config.EMBEDDING_MODEL_NAME,
        'dimension': config.EMBEDDING_DIM,
        'loaded': _CACHED_MODEL is not None,
        'local_execution': True,
        'external_llm_api': False,
    }
