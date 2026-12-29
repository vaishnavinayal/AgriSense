# AgriSense RAG Technical Methodology

## 1. Document Ingestion & PDF Extraction (`pymupdf`)
- Uses **PyMuPDF (`pymupdf`)** to parse `.pdf` files page-by-page in reading order (`sort=True`), extracting grid tables on concise technical manuals (`<= 30 pages`) while avoiding slow vector graph scans on 100+ page publications.
- **Scanned PDF Detection:** Computes average extracted characters per page; if below `40 chars/page`, marks the file `needs_ocr` and logs an actionable warning rather than indexing noise.
- **Incremental Indexing:** Computes file SHA-256 digests and caches per-document `.embeddings.npy` matrices in `data/knowledge_base/processed/` so adding or removing a single document reuses existing chunk embeddings without recomputing untouched files.

## 2. Text Cleaning & Heading-Aware Chunking
- **Cleaning (`text_cleaner.py`):** Applies Unicode NFKC normalization (fixing ligatures), rejoins PDF line-wrap hyphens (`nutri-\nents` → `nutrients`), and strips standalone page-number footers while preserving lists and section headers.
- **Chunking (`chunker.py`):** Targets **320–460 words (~425–640 tokens)** with a **55-word overlap** across chunk boundaries, tracking active section headings, `[page_start, page_end]`, and SHA-256 `chunk_hash` to suppress duplicate passages.

## 3. Local Embeddings & Vector Search (`all-MiniLM-L6-v2` + FAISS)
- **Why `sentence-transformers/all-MiniLM-L6-v2`:** Compact (~90 MB), fast on CPU without a GPU, and produces 384-dimensional semantic sentence embeddings well-suited for English agricultural prose and paraphrased questions.
- **Vector Database (`faiss-cpu`):** Stores L2-normalized float32 embeddings inside a persistent `faiss.IndexFlatIP` index (`agrisense_faiss.index`), where inner product equals exact cosine similarity. Stored alongside SQLite `knowledge.db` metadata.

## 4. BM25 Keyword Search & Hybrid Fusion (`rank_bm25` + RRF)
- **BM25 (`keyword_search.py`):** Domain tokenizer preserves hyphenated scheme codes (`pm-kisan`) and agricultural acronyms (`pmfby`, `shc`, `npk`, `ph`). Expands key acronyms deterministically and penalizes accidental single-token hits on multi-word queries (`coverage` multiplier + minimum token overlap) to eliminate spurious keyword false positives.
- **Hybrid Ranking (`ranking.py`):** Combines weighted normalized scores (`0.58 * semantic + 0.42 * bm25`), Reciprocal Rank Fusion (`RRF_K = 60`) consensus bonus, and bounded metadata matching (`+0.10 max`). Enforces both a semantic floor (`>= 0.18`) and minimum hybrid threshold (`>= 0.24`), suppressing near-duplicates via Jaccard similarity (`>= 0.85`).

## 5. Deterministic Evidence-Grounded Answering (No LLM)
- `evidence_extractor.py` splits top passages into individual sentences, ranks them via `0.50 * sentence_cosine + 0.30 * query_overlap + 0.20 * chunk_score`, and separates **Direct Summary**, **Key Practices**, and **Precautions**.
- `response_builder.py` attaches inline `[Source #]` citations, page numbers, source-type badges, and expandable full passages. If no chunk clears the relevance threshold, it returns the explicit refusal: *"I could not find sufficiently relevant information in the available agricultural knowledge base."*
