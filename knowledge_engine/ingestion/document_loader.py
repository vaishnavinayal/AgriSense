"""
Document Ingestion & Incremental Indexing Pipeline.
Pipeline: Original document -> Extract -> Clean -> Chunk -> Embed (cached per doc)
-> SQLite metadata store -> Persistent FAISS + BM25 indexes.
"""
import json
import os
from typing import Dict, List, Optional

import numpy as np

from knowledge_engine import config
from knowledge_engine.ingestion.metadata import (
    DocumentMetadata,
    build_metadata_from_dict,
    compute_file_sha256,
)
from knowledge_engine.ingestion.pdf_extractor import extract_document
from knowledge_engine.ingestion.text_cleaner import clean_page_text
from knowledge_engine.ingestion.chunker import chunk_document_pages
from knowledge_engine.embeddings.embedding_model import encode_texts
from knowledge_engine.storage.document_store import (
    init_knowledge_db,
    get_document,
    get_all_chunks,
    get_existing_chunk_hashes,
    upsert_document_and_chunks,
    delete_document,
)
from knowledge_engine.storage.vector_store import (
    tokenize_for_bm25,
    save_vector_and_bm25_indexes,
    invalidate_index_cache,
)


def _doc_embeddings_cache_path(doc_id: str, processed_dir: str = None) -> str:
    base = processed_dir or config.PROCESSED_DOCS_DIR
    os.makedirs(base, exist_ok=True)
    return os.path.join(base, f"{doc_id}.embeddings.npy")


def _rebuild_global_indexes(
    db_path: str = None,
    processed_dir: str = None,
    faiss_path: str = None,
    id_map_path: str = None,
    bm25_path: str = None,
) -> dict:
    """
    Assemble global FAISS + BM25 index from SQLite chunks + cached per-document embeddings.
    Only encodes documents whose .embeddings.npy cache is missing or size-mismatched.
    """
    all_chunks = get_all_chunks(db_path=db_path)
    if not all_chunks:
        save_vector_and_bm25_indexes(
            embeddings=np.zeros((0, config.EMBEDDING_DIM), dtype=np.float32),
            chunk_ids=[],
            tokenized_corpus=[],
            faiss_path=faiss_path,
            id_map_path=id_map_path,
            bm25_path=bm25_path,
        )
        return {'total_chunks': 0, 'reencoded_docs': 0}

    by_doc: Dict[str, List[dict]] = {}
    for ch in all_chunks:
        by_doc.setdefault(ch['doc_id'], []).append(ch)

    ordered_vecs = []
    chunk_ids = []
    tokenized_corpus = []
    reencoded_docs = 0

    for doc_id, doc_chunks in by_doc.items():
        cache_file = _doc_embeddings_cache_path(doc_id, processed_dir=processed_dir)
        doc_vecs = None
        if os.path.isfile(cache_file):
            try:
                loaded = np.load(cache_file)
                if loaded.ndim == 2 and loaded.shape[0] == len(doc_chunks) and loaded.shape[1] == config.EMBEDDING_DIM:
                    doc_vecs = loaded.astype(np.float32)
            except Exception:
                doc_vecs = None

        if doc_vecs is None:
            texts_to_embed = [
                f"{ch['title']} | {ch.get('section_heading', '')}\n{ch['text']}".strip()
                for ch in doc_chunks
            ]
            doc_vecs = encode_texts(texts_to_embed)
            np.save(cache_file, doc_vecs)
            reencoded_docs += 1

        ordered_vecs.append(doc_vecs)
        for ch in doc_chunks:
            chunk_ids.append(ch['chunk_id'])
            enriched_bm25_text = (
                f"{ch['title']} {ch.get('section_heading', '')} "
                f"{' '.join(ch.get('crops', []))} {' '.join(ch.get('diseases', []))} "
                f"{ch['text']}"
            )
            tokenized_corpus.append(tokenize_for_bm25(enriched_bm25_text))

    all_embeddings = np.vstack(ordered_vecs) if ordered_vecs else np.zeros((0, config.EMBEDDING_DIM), dtype=np.float32)
    save_vector_and_bm25_indexes(
        embeddings=all_embeddings,
        chunk_ids=chunk_ids,
        tokenized_corpus=tokenized_corpus,
        faiss_path=faiss_path,
        id_map_path=id_map_path,
        bm25_path=bm25_path,
    )
    return {'total_chunks': len(chunk_ids), 'reencoded_docs': reencoded_docs}


def ingest_single_document(
    meta: DocumentMetadata,
    force: bool = False,
    rebuild_index: bool = True,
    db_path: str = None,
    processed_dir: str = None,
    faiss_path: str = None,
    id_map_path: str = None,
    bm25_path: str = None,
) -> dict:
    """Ingest a single document incrementally. Skips unchanged files unless force=True."""
    config.ensure_directories()
    init_knowledge_db(db_path=db_path)

    if not os.path.isfile(meta.file_path):
        upsert_document_and_chunks(
            meta, [], status='error',
            error_message=f'File not found: {meta.file_path}',
            db_path=db_path,
        )
        return {'doc_id': meta.doc_id, 'status': 'error', 'error': f'File not found: {meta.file_path}', 'chunks': 0}

    current_hash = compute_file_sha256(meta.file_path)
    meta.file_hash = current_hash
    existing = get_document(meta.doc_id, db_path=db_path)
    if (
        not force
        and existing
        and existing.get('file_hash') == current_hash
        and existing.get('status') == 'indexed'
        and os.path.isfile(_doc_embeddings_cache_path(meta.doc_id, processed_dir=processed_dir))
    ):
        return {'doc_id': meta.doc_id, 'status': 'skipped_unchanged', 'chunks': existing.get('chunk_count', 0)}

    extraction = extract_document(meta.file_path)
    if not extraction.success:
        status = 'needs_ocr' if extraction.needs_ocr else 'error'
        meta.total_pages = extraction.total_pages
        upsert_document_and_chunks(meta, [], status=status, error_message=extraction.error or 'Extraction failed', db_path=db_path)
        return {'doc_id': meta.doc_id, 'status': status, 'needs_ocr': extraction.needs_ocr, 'error': extraction.error, 'chunks': 0}

    meta.total_pages = extraction.total_pages
    cleaned_pages = []
    for pg in extraction.pages:
        cleaned = clean_page_text(pg.text)
        if cleaned:
            cleaned_pages.append((pg.page_number, cleaned))

    if not cleaned_pages:
        upsert_document_and_chunks(meta, [], status='error', error_message='No usable text remained after cleaning.', db_path=db_path)
        return {'doc_id': meta.doc_id, 'status': 'error', 'error': 'No usable text remained after cleaning.', 'chunks': 0}

    # Save cleaned intermediate text snapshot for reproducibility/debugging
    proc_base = processed_dir or config.PROCESSED_DOCS_DIR
    os.makedirs(proc_base, exist_ok=True)
    with open(os.path.join(proc_base, f"{meta.doc_id}.cleaned.txt"), 'w', encoding='utf-8') as f:
        for pno, ptxt in cleaned_pages:
            f.write(f"--- Page {pno} ---\n{ptxt}\n\n")

    existing_hashes = get_existing_chunk_hashes(exclude_doc_id=meta.doc_id, db_path=db_path)
    chunks = chunk_document_pages(meta.doc_id, cleaned_pages, existing_hashes=existing_hashes)

    # Encode and cache embeddings only for this document's chunks
    texts_to_embed = [f"{meta.title} | {ch.section_heading}\n{ch.text}".strip() for ch in chunks]
    vecs = encode_texts(texts_to_embed)
    np.save(_doc_embeddings_cache_path(meta.doc_id, processed_dir=proc_base), vecs)

    upsert_document_and_chunks(meta, chunks, status='indexed', error_message='', db_path=db_path)

    if rebuild_index:
        _rebuild_global_indexes(
            db_path=db_path, processed_dir=proc_base,
            faiss_path=faiss_path, id_map_path=id_map_path, bm25_path=bm25_path,
        )

    return {'doc_id': meta.doc_id, 'status': 'indexed', 'chunks': len(chunks), 'pages': meta.total_pages}


def ingest_from_manifest(
    manifest_path: str = None,
    force: bool = False,
    db_path: str = None,
    processed_dir: str = None,
    faiss_path: str = None,
    id_map_path: str = None,
    bm25_path: str = None,
) -> dict:
    """Ingest all documents listed in documents_manifest.json incrementally."""
    config.ensure_directories()
    m_path = manifest_path or config.MANIFEST_FILE
    if not os.path.isfile(m_path):
        return {'success': False, 'error': f'Manifest not found: {m_path}', 'results': []}

    with open(m_path, 'r', encoding='utf-8') as f:
        manifest = json.load(f)

    entries = manifest.get('documents', [])
    results = []
    any_updated = False

    for entry in entries:
        meta = build_metadata_from_dict(entry, base_dir=config.PROJECT_ROOT)
        res = ingest_single_document(
            meta, force=force, rebuild_index=False,
            db_path=db_path, processed_dir=processed_dir,
        )
        results.append(res)
        if res.get('status') == 'indexed':
            any_updated = True

    index_files_missing = not (
        os.path.isfile(faiss_path or config.FAISS_INDEX_FILE)
        and os.path.isfile(bm25_path or config.BM25_INDEX_FILE)
    )
    if any_updated or index_files_missing or force:
        rebuild_info = _rebuild_global_indexes(
            db_path=db_path, processed_dir=processed_dir,
            faiss_path=faiss_path, id_map_path=id_map_path, bm25_path=bm25_path,
        )
    else:
        rebuild_info = {'total_chunks': len(get_all_chunks(db_path=db_path)), 'reencoded_docs': 0}

    return {
        'success': True,
        'results': results,
        'indexed_count': sum(1 for r in results if r.get('status') == 'indexed'),
        'skipped_count': sum(1 for r in results if r.get('status') == 'skipped_unchanged'),
        'error_count': sum(1 for r in results if r.get('status') in ('error', 'needs_ocr')),
        'index_summary': rebuild_info,
    }


def remove_document_from_index(
    doc_id: str,
    db_path: str = None,
    processed_dir: str = None,
    faiss_path: str = None,
    id_map_path: str = None,
    bm25_path: str = None,
) -> dict:
    """Remove a document and rebuild FAISS + BM25 from remaining cached embeddings."""
    deleted = delete_document(doc_id, db_path=db_path)
    if not deleted:
        return {'success': False, 'error': 'Document not found'}

    cache_file = _doc_embeddings_cache_path(doc_id, processed_dir=processed_dir)
    if os.path.isfile(cache_file):
        os.remove(cache_file)

    cleaned_file = os.path.join(processed_dir or config.PROCESSED_DOCS_DIR, f"{doc_id}.cleaned.txt")
    if os.path.isfile(cleaned_file):
        os.remove(cleaned_file)

    rebuild_info = _rebuild_global_indexes(
        db_path=db_path, processed_dir=processed_dir,
        faiss_path=faiss_path, id_map_path=id_map_path, bm25_path=bm25_path,
    )
    invalidate_index_cache()
    return {'success': True, 'deleted_doc_id': doc_id, 'index_summary': rebuild_info}
