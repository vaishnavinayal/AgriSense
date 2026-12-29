"""
SQLite Document & Chunk Metadata Store for AgriSense Knowledge Engine.
Stores document provenance, SHA-256 hashes, extracted chunks, page references,
and ingestion status/error logs.
"""
import json
import sqlite3
from datetime import datetime
from typing import Dict, List, Optional
from knowledge_engine import config


def _connect(db_path: str = None) -> sqlite3.Connection:
    config.ensure_directories()
    conn = sqlite3.connect(db_path or config.KNOWLEDGE_DB_FILE)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys = ON')
    return conn


def init_knowledge_db(db_path: str = None):
    """Initialize SQLite schema for documents, chunks, and ingestion logs."""
    conn = _connect(db_path)
    cur = conn.cursor()

    cur.execute('''
        CREATE TABLE IF NOT EXISTS documents (
            doc_id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            document_name TEXT NOT NULL,
            file_path TEXT NOT NULL,
            category TEXT NOT NULL,
            organization TEXT NOT NULL,
            publication_date TEXT DEFAULT '',
            source_url TEXT DEFAULT '',
            source_type TEXT DEFAULT 'agrisense_curated_reference',
            license_info TEXT DEFAULT '',
            language TEXT DEFAULT 'en',
            crops_json TEXT DEFAULT '[]',
            diseases_json TEXT DEFAULT '[]',
            regions_json TEXT DEFAULT '[]',
            file_hash TEXT NOT NULL,
            file_type TEXT DEFAULT 'txt',
            total_pages INTEGER DEFAULT 1,
            chunk_count INTEGER DEFAULT 0,
            status TEXT DEFAULT 'indexed',
            error_message TEXT DEFAULT '',
            indexed_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    cur.execute('''
        CREATE TABLE IF NOT EXISTS chunks (
            chunk_id TEXT PRIMARY KEY,
            doc_id TEXT NOT NULL,
            chunk_index INTEGER NOT NULL,
            text TEXT NOT NULL,
            section_heading TEXT DEFAULT '',
            page_start INTEGER DEFAULT 1,
            page_end INTEGER DEFAULT 1,
            word_count INTEGER DEFAULT 0,
            approx_tokens INTEGER DEFAULT 0,
            chunk_hash TEXT NOT NULL,
            FOREIGN KEY (doc_id) REFERENCES documents(doc_id) ON DELETE CASCADE
        )
    ''')

    cur.execute('''
        CREATE TABLE IF NOT EXISTS ingestion_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            doc_id TEXT,
            document_name TEXT,
            status TEXT NOT NULL,
            message TEXT,
            chunks_created INTEGER DEFAULT 0,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    cur.execute('CREATE INDEX IF NOT EXISTS idx_chunks_doc_id ON chunks(doc_id)')
    cur.execute('CREATE INDEX IF NOT EXISTS idx_docs_category ON documents(category)')
    conn.commit()
    conn.close()


def _row_to_doc_dict(row: sqlite3.Row) -> dict:
    d = dict(row)
    d['crops'] = json.loads(d.pop('crops_json', '[]') or '[]')
    d['diseases'] = json.loads(d.pop('diseases_json', '[]') or '[]')
    d['regions'] = json.loads(d.pop('regions_json', '[]') or '[]')
    d['source_type_label'] = config.SOURCE_TYPES.get(d.get('source_type', ''), 'Reference Document')
    return d


def get_document(doc_id: str, db_path: str = None) -> Optional[dict]:
    init_knowledge_db(db_path)
    conn = _connect(db_path)
    row = conn.execute('SELECT * FROM documents WHERE doc_id = ?', (doc_id,)).fetchone()
    conn.close()
    return _row_to_doc_dict(row) if row else None


def list_documents(category: Optional[str] = None, db_path: str = None) -> List[dict]:
    init_knowledge_db(db_path)
    conn = _connect(db_path)
    if category:
        rows = conn.execute(
            'SELECT * FROM documents WHERE category = ? ORDER BY indexed_at DESC',
            (category,)
        ).fetchall()
    else:
        rows = conn.execute('SELECT * FROM documents ORDER BY indexed_at DESC').fetchall()
    conn.close()
    return [_row_to_doc_dict(r) for r in rows]


def get_all_chunks(db_path: str = None) -> List[dict]:
    """Return every chunk joined with parent document metadata."""
    init_knowledge_db(db_path)
    conn = _connect(db_path)
    rows = conn.execute('''
        SELECT c.*, d.title, d.document_name, d.category, d.organization,
               d.publication_date, d.source_url, d.source_type, d.license_info,
               d.crops_json, d.diseases_json, d.regions_json, d.file_type
        FROM chunks c
        JOIN documents d ON c.doc_id = d.doc_id
        WHERE d.status = 'indexed'
        ORDER BY d.doc_id, c.chunk_index
    ''').fetchall()
    conn.close()
    results = []
    for r in rows:
        item = dict(r)
        item['crops'] = json.loads(item.pop('crops_json', '[]') or '[]')
        item['diseases'] = json.loads(item.pop('diseases_json', '[]') or '[]')
        item['regions'] = json.loads(item.pop('regions_json', '[]') or '[]')
        item['source_type_label'] = config.SOURCE_TYPES.get(item.get('source_type', ''), 'Reference Document')
        results.append(item)
    return results


def get_existing_chunk_hashes(exclude_doc_id: Optional[str] = None, db_path: str = None) -> set:
    init_knowledge_db(db_path)
    conn = _connect(db_path)
    if exclude_doc_id:
        rows = conn.execute('SELECT chunk_hash FROM chunks WHERE doc_id != ?', (exclude_doc_id,)).fetchall()
    else:
        rows = conn.execute('SELECT chunk_hash FROM chunks').fetchall()
    conn.close()
    return {r['chunk_hash'] for r in rows}


def upsert_document_and_chunks(meta, chunks: list, status: str = 'indexed', error_message: str = '', db_path: str = None):
    """Save or update a document and replace its chunks atomically."""
    init_knowledge_db(db_path)
    conn = _connect(db_path)
    now_iso = datetime.now().isoformat(timespec='seconds')
    try:
        conn.execute('DELETE FROM chunks WHERE doc_id = ?', (meta.doc_id,))
        conn.execute('''
            INSERT OR REPLACE INTO documents (
                doc_id, title, document_name, file_path, category, organization,
                publication_date, source_url, source_type, license_info, language,
                crops_json, diseases_json, regions_json, file_hash, file_type,
                total_pages, chunk_count, status, error_message, indexed_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            meta.doc_id, meta.title, meta.document_name, meta.file_path, meta.category,
            meta.organization, meta.publication_date, meta.source_url, meta.source_type,
            meta.license_info, meta.language, json.dumps(meta.crops), json.dumps(meta.diseases),
            json.dumps(meta.regions), meta.file_hash, meta.file_type, meta.total_pages,
            len(chunks), status, error_message, now_iso
        ))

        for ch in chunks:
            conn.execute('''
                INSERT INTO chunks (
                    chunk_id, doc_id, chunk_index, text, section_heading,
                    page_start, page_end, word_count, approx_tokens, chunk_hash
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                ch.chunk_id, ch.doc_id, ch.chunk_index, ch.text, ch.section_heading,
                ch.page_start, ch.page_end, ch.word_count, ch.approx_tokens, ch.chunk_hash
            ))

        conn.execute('''
            INSERT INTO ingestion_logs (doc_id, document_name, status, message, chunks_created, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            meta.doc_id, meta.document_name, status,
            error_message or f'Indexed {len(chunks)} chunks across {meta.total_pages} pages.',
            len(chunks), now_iso
        ))
        conn.commit()
    finally:
        conn.close()


def delete_document(doc_id: str, db_path: str = None) -> bool:
    """Remove document metadata and cascading chunks from SQLite."""
    init_knowledge_db(db_path)
    conn = _connect(db_path)
    cur = conn.execute('DELETE FROM documents WHERE doc_id = ?', (doc_id,))
    deleted = cur.rowcount > 0
    if deleted:
        conn.execute('''
            INSERT INTO ingestion_logs (doc_id, document_name, status, message, chunks_created, created_at)
            VALUES (?, ?, 'deleted', 'Removed from knowledge index by administrator.', 0, ?)
        ''', (doc_id, doc_id, datetime.now().isoformat(timespec='seconds')))
    conn.commit()
    conn.close()
    return deleted


def get_ingestion_logs(limit: int = 30, db_path: str = None) -> List[dict]:
    init_knowledge_db(db_path)
    conn = _connect(db_path)
    rows = conn.execute('SELECT * FROM ingestion_logs ORDER BY id DESC LIMIT ?', (limit,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_knowledge_stats(db_path: str = None) -> dict:
    init_knowledge_db(db_path)
    conn = _connect(db_path)
    total_docs = conn.execute("SELECT COUNT(*) FROM documents WHERE status = 'indexed'").fetchone()[0]
    error_docs = conn.execute("SELECT COUNT(*) FROM documents WHERE status != 'indexed'").fetchone()[0]
    total_chunks = conn.execute('SELECT COUNT(*) FROM chunks').fetchone()[0]
    cat_rows = conn.execute(
        "SELECT category, COUNT(*) as cnt FROM documents WHERE status = 'indexed' GROUP BY category"
    ).fetchall()
    src_rows = conn.execute(
        "SELECT source_type, COUNT(*) as cnt FROM documents WHERE status = 'indexed' GROUP BY source_type"
    ).fetchall()
    conn.close()
    return {
        'total_documents': total_docs,
        'error_or_ocr_documents': error_docs,
        'total_passages': total_chunks,
        'categories': {r['category']: r['cnt'] for r in cat_rows},
        'source_types': {r['source_type']: r['cnt'] for r in src_rows},
        'embedding_model': config.EMBEDDING_MODEL_NAME,
        'llm_enabled': config.LLM_ENABLED,
        'system_mode': config.SYSTEM_MODE,
    }
