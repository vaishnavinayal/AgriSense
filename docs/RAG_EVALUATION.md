# AgriSense RAG Retrieval Evaluation Report

## 1. Evaluation Setup
- **Benchmark Dataset:** [eval_dataset.json](file:///c:/Users/nayal/OneDrive/Desktop/AgriSense3/knowledge_engine/evaluation/eval_dataset.json) — **16 manually verified queries** (`14` answerable queries spanning hybrid semantic+keyword, exact acronym/scientific terms, and semantic paraphrases + `2` strict out-of-domain unanswerable queries).
- **Script:** `python -m knowledge_engine.evaluation.evaluate_retrieval`
- **Generated Plots:**
  - `static/images/plots/rag_evaluation_comparison.png`
  - `static/images/plots/rag_query_modes.png`

## 2. Quantitative Results (`data/indexes/rag_eval_report.json`)

| Retrieval Mode | Precision@1 | Precision@3 | Recall@3 | Recall@5 | MRR | No-Result Refusal Accuracy |
|---|---:|---:|---:|---:|---:|---:|
| **Semantic Only** (`FAISS + MiniLM-L6-v2`) | 0.857 | 0.607 | 0.821 | 0.821 | 0.893 | 1.000 |
| **Keyword Only** (`BM25Okapi`) | 1.000 | 0.595 | 0.929 | 0.964 | 1.000 | 1.000 |
| **Hybrid (`FAISS + BM25 + RRF`)** | **1.000** | **0.631** | **0.929** | 0.929 | **1.000** | **1.000** |

### Key Analytical Findings
1. **Why Hybrid Beats Semantic-Only:** Pure semantic embeddings achieved `MRR = 0.893` and `Recall@5 = 0.821` because high-level regional or scheme acronym queries (`q08` PMFBY ceilings, `q11` Himalayan terrace vegetable/water conservation) matched broad soil/cereal passages in the 242-page FAO corpus ahead of concise targeted guides. Hybrid fusion lifted **`MRR` to `1.000`** and **`Precision@1` to `1.000`**, and improved `Precision@3` (`0.631`) over both Semantic (`0.607`) and Keyword (`0.595`) alone.
2. **BM25 Noise Lesson & Fix:** During initial evaluation before coverage calibration, an out-of-domain query containing `"15"` (`iPhone 15 OLED screen`) matched incidental numbers inside crop tables and normalized to `1.0` under naive BM25 min-max scaling (`RefusalAcc = 0.0`). Requiring multi-term overlap coverage (`min_required_matches = 2` for multi-word queries) and a minimum semantic floor (`>= 0.18`) restored **`No-Result Refusal Accuracy = 1.000`** across all three modes without hurting answerable recall.

## 3. Limitations & Future Scope
- **Dataset Size & Domain Balance:** The current indexed corpus holds 8 documents (472 passages), heavily weighted by chunk count toward the two multi-hundred-page FAO manuals (453 of 472 chunks). Adding more compact ICAR/KVK crop bulletins per state will further balance source density.
- **No OCR Built In:** Scanned image-only PDFs are reliably detected and flagged (`needs_ocr`), rather than auto-OCR'd via Tesseract.
- **Extractive Summarization Ceiling:** Because the system strictly avoids generative LLMs, responses present verbatim extracted evidence points cleanly rather than free-form conversational paraphrasing. A future optional local open-weight model (disabled by default) could polish phrasing while retaining the exact same FAISS + BM25 citation grounding.
