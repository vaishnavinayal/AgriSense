# AgriSense — Data-Driven Agricultural Decision Support System

> *Data-driven decisions for smarter farming.*

AgriSense is a comprehensive agricultural decision-support web platform built with **Python, Flask, SQLite, scikit-learn, PyTorch, FAISS, SentenceTransformers, PyMuPDF, and ReportLab**. It unifies crop & soil intelligence, leaf disease screening, live regional weather advisories, agricultural knowledge retrieval, market price insights, government scheme discovery, farm operations tracking, and bilingual English/Hindi support.

**Core Design Principles:**
- **Local Privacy & Offline Reliability** — Crop ML, Disease CNN, and Semantic/BM25 Knowledge Search execute locally without external text-generation API keys.
- **Explicit Source Attribution** — Every module clearly distinguishes predictive outputs, deterministic agronomic guidelines, live Open-Meteo weather feeds, indexed publications with page citations, and historical market reference datasets.

---

## Platform Modules

| Module | Type | Description |
|---|---|---|
| **Crop Recommendation** | ML (`RandomForestClassifier`) | Predicts suitability across 22 crops from N, P, K, temperature, humidity, pH, rainfall (99.55% test accuracy on 2,200 records) |
| **Soil Analysis** | Rule-Based (ICAR thresholds) | Classifies N, P, K levels (Low/Medium/High) and soil pH across 7 ranges |
| **Crop-Specific Fertilizer Guidance** | Rule-Based (Agronomy) | Deficiency/excess guidance, crop-specific advice (15+ crops), pH-aware soil amendments & precautions |
| **Crop Disease Detection** | Deep Learning (PyTorch MobileNetV2) | Leaf screening across 13 Tomato & Potato classes + Grad-CAM visual attention overlays + confidence warnings |
| **Agricultural Knowledge Assistant** | Searches AgriSense-curated agricultural guides and government scheme summaries using local hybrid retrieval (FAISS + BM25 + MiniLM), with page-level citations and insufficient-evidence handling |
| **Weather Intelligence** | External API (Open-Meteo) + Rules | Current weather & 7-day forecast across Indian states/districts with file+memory caching and preventive agricultural advisories |
| **Integrated Crop Health Analysis** | Unified Multi-Module View | Combines Crop ML, Soil, Fertilizer, optional Leaf Disease CNN, and Weather into one source-labeled summary |
| **Analysis History & PDF Reports** | SQLite + ReportLab | Persistent analysis records + downloadable branded PDF reports with disclaimers |
| **Farm & Operations Workspace** | SQLite CRUD | Field management, farm operations Kanban board, calendar timeline, activity logs |
| **Mandi Price Intelligence** | Sample CSV Dataset (Demo) | Filter by state/district/commodity, compare modal/min/max prices, view trend charts (clearly labeled sample data) |
| **Government Scheme Discovery** | Verified Local JSON + Rules | Search 8 central agricultural schemes (PM-KISAN, PMFBY, SHC, KCC, PMKSY, etc.) + deterministic eligibility screening |
| **Multilingual & Theme Support** | Local JSON (`en`/`hi`) + CSS | Instant English / हिन्दी UI switching and Light / Dark theme toggle |

---

## Installation & Setup

### 1. Create Virtual Environment & Install Dependencies
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. Run the Web Application
```powershell
python app.py
```
Open `http://127.0.0.1:5000` in your browser.

### 3. Disease Detection Dataset & Training (PlantVillage)
AgriSense includes a trained MobileNetV2 disease classifier (`ml/models/disease_model.pth`, **`89.30%` held-out test accuracy**) trained on `1,950` PlantVillage images sourced from `spMohanty/PlantVillage-Dataset` (`150` per class across `13` Tomato & Potato classes). To fetch or re-train locally:

1. Fetch balanced PlantVillage subset (`150` images/class) directly from `spMohanty/PlantVillage-Dataset`:
   ```powershell
   python -m ml.disease_detection.download_plant_dataset --fetch --per-class 150
   ```
   *(Or use `--organize <PATH_TO_RAW_COLOR>` if you already downloaded PlantVillage manually.)*
2. Train and evaluate the MobileNetV2 model:
   ```powershell
   python -m ml.disease_detection.train_disease_model --epochs 10 --batch-size 32
   python -m ml.disease_detection.evaluate_disease_model
   ```
   This saves `ml/models/disease_model.pth`, `disease_classes.json`, `disease_metadata.json`, and evaluation plots in `static/images/plots/`.

### 4. Knowledge Base Index & Evaluation (Local Hybrid RAG)

The six AgriSense-curated knowledge documents are included in `data/knowledge_base/raw/`. Two additional FAO PDFs are retained in the local-only knowledge manifest and are not distributed in this repository. The SQLite knowledge database, document embeddings, and FAISS/BM25 search indexes are generated locally and are not included in the repository. Run the build command below after installing the dependencies to recreate the public knowledge index.

```powershell
python -m knowledge_engine.build_index
python -m knowledge_engine.evaluation.evaluate_retrieval
```

---

## Testing

```powershell
python -m pytest tests/ -v
```

---

## Documentation Index

- [Project Architecture](docs/PROJECT_ARCHITECTURE.md)
- [RAG Architecture](docs/RAG_ARCHITECTURE.md)
- [RAG Technical Methodology](docs/RAG_METHODOLOGY.md)
- [Knowledge Sources & Provenance](docs/KNOWLEDGE_SOURCES.md)
- [RAG Retrieval Evaluation](docs/RAG_EVALUATION.md)
- [ML Methodology](docs/ml_methodology.md)
- [Data Sources & Licenses](docs/DATA_SOURCES.md)
- [Model Limitations & Disclaimers](docs/MODEL_LIMITATIONS.md)
- [Examiner Demo Guide](docs/DEMO_GUIDE.md)
- [Project Progress Report](docs/PROJECT_PROGRESS.md)
