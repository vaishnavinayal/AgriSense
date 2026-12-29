# AgriSense Agricultural Knowledge Intelligence Engine — Architecture

> **Strict No-LLM Declaration:** This system is an **LLM-free, retrieval-based agricultural question-answering engine**. It does **NOT** call OpenAI, Gemini, Claude, Groq, hosted Hugging Face inference APIs, or any external generative model, and requires zero API keys.

## 1. What RAG Is & Why AgriSense Needs It

In AgriSense, predictive modules output structured numeric signals:
- **Random Forest Crop Model:** predicts an optimal crop label with class probabilities (`99.55%` test accuracy on 2,200 tabular NPK/climate samples).
- **MobileNetV2 Disease CNN:** classifies leaf images into 13 Tomato/Potato classes (`89.30%` test accuracy on PlantVillage).
- **Rule-Based Soil/Fertilizer Engine & Open-Meteo Weather:** flags NPK deficiencies, acidic/alkaline pH, and rain/heat hazards.

However, farmers and reviewers often ask open-ended *how* and *why* questions (*"How should acidic agricultural soil be managed?"*, *"What precautions should farmers take during heavy rainfall?"*, *"Which government scheme provides crop insurance?"*) that fixed tabular labels cannot answer in depth. **Retrieval-Augmented Generation (RAG)** bridges structured ML outputs and unstructured verified agricultural manuals by indexing authoritative documents locally and returning evidence-grounded passages with exact page citations.

## 2. System Architecture Diagram

```mermaid
flowchart LR
    Docs["Raw Agricultural Docs (.pdf / .txt / .md)"] --> PyMuPDF["PyMuPDF Extractor (Page + Table + Scanned/OCR Check)"]
    PyMuPDF --> Clean["Text Cleaner (Unicode NFKC, De-hyphenation, Boilerplate Removal)"]
    Clean --> Chunk["Heading-Aware Chunker (320-460 words, 55w overlap, SHA-256 dedup)"]
    Chunk --> MiniLM["Local SentenceTransformer (all-MiniLM-L6-v2, 384-d L2 Norm)"]
    Chunk --> SQLite["SQLite Store (knowledge.db: Metadata + Chunks + Logs)"]
    MiniLM --> FAISS["Persistent FAISS Index (IndexFlatIP Cosine)"]
    Chunk --> BM25["Persistent BM25Okapi Index"]

    UserQ["Farmer Question / ML-CNN-Soil-Weather Context"] --> Signals["Agricultural Entity & Intent Expansion"]
    Signals --> FAISS
    Signals --> BM25
    FAISS --> Fusion["Hybrid Ranker (0.58 Semantic + 0.42 BM25 + RRF + Threshold Gate)"]
    BM25 --> Fusion
    Fusion --> Gate{"Relevance >= Threshold?"}
    Gate -- No --> Refusal["Explicit Refusal: Insufficient Knowledge Base Evidence"]
    Gate -- Yes --> Evidence["Deterministic Extractive Response Builder + Citations"]
```

## 3. Data-Flow Across Existing AgriSense Modules

1. **Crop Recommendation → `get_crop_knowledge()`**: Passes the ML-predicted crop and pH context to retrieve cultivation & soil/water literature without altering or replacing the Random Forest prediction.
2. **Disease Detection → `get_disease_knowledge()`**: Passes the MobileNetV2 predicted crop/disease label to retrieve symptoms, causal pathogen, and IPM precautions, explicitly noting that retrieved literature **does not confirm the visual image diagnosis**.
3. **Soil & Fertilizer → `get_soil_fertilizer_knowledge()`**: Maps low NPK and acidic/alkaline pH findings to nutrient and soil-amendment guides while prohibiting invented chemical dosage rates.
4. **Weather Intelligence → `get_weather_advisory_knowledge()`**: Maps heavy rain, extreme heat, and high humidity to drainage and protective advisories, clarifying that weather warnings are precautionary only.
5. **Government Schemes → `get_scheme_knowledge()`**: Retrieves verified objectives, eligibility rules, and required documents without guaranteeing approval.

## 4. Module Structure (`knowledge_engine/`)

- `knowledge_engine/config.py`: Paths, chunking parameters, model name (`all-MiniLM-L6-v2`), weights, and thresholds.
- `knowledge_engine/ingestion/`: `metadata.py`, `pdf_extractor.py`, `text_cleaner.py`, `chunker.py`, `document_loader.py`.
- `knowledge_engine/embeddings/embedding_model.py`: Cached local 384-d SentenceTransformer wrapper.
- `knowledge_engine/storage/`: `document_store.py` (SQLite) & `vector_store.py` (FAISS + BM25 persistence).
- `knowledge_engine/retrieval/`: `vector_search.py`, `keyword_search.py`, `ranking.py`, `hybrid_search.py`.
- `knowledge_engine/answering/`: `evidence_extractor.py`, `response_builder.py`.
- `knowledge_engine/evaluation/evaluate_retrieval.py`: Quantitative retrieval benchmark & plot generator.
