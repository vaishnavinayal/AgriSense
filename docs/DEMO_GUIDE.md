# AgriSense Examiner Demonstration Guide

## Quick Startup
```powershell
.\.venv\Scripts\Activate.ps1
python app.py
```
Navigate to `http://127.0.0.1:5000`.

## Recommended 8-Minute Demo Flow

1. **Dashboard Overview (`/`):** Show farm metrics, existing Phase 1–2 fields/operations summary, and light/dark + EN/हिन्दी toggles in the bottom-left sidebar.
2. **ML Crop Recommendation (`/crop-recommendation`):**
   - Click *Sample 1 — Typical Rice Conditions* -> Click **Analyze Parameters**.
   - Highlight predicted crop (`Rice`), genuine `predict_proba()` confidence, feature importance, soil snapshot, and fertilizer guidance.
3. **Soil & Crop-Specific Fertilizer Guidance (`/soil-analysis`):**
   - Enter low Nitrogen (`30`), low Phosphorus (`20`), Potassium (`25`), acidic pH (`5.2`), select Target Crop `Potato`.
   - Show ICAR nutrient classification, pH soil-improvement notes, SOP vs. MOP crop-specific guidance, and explicit *Rule-Based* label.
4. **Crop Disease Detection (`/disease-detection`):**
   - Demonstrate drag-and-drop leaf upload, validation, and explain the MobileNetV2 transfer-learning pipeline (`ml/disease_detection/train_disease_model.py`) + curated pathology knowledge base (`disease_knowledge.json`).
   - Show how missing weights or low-confidence images are handled responsibly without fabrication.
5. **Weather Intelligence (`/weather`):**
   - Select e.g. `Maharashtra` -> `Pune` -> Click **Get Weather**.
   - Show Open-Meteo source badge, 7-day forecast, and deterministic crop advisories (or clean offline error handling if disconnected).
6. **Integrated Crop Health Analysis & PDF Export (`/integrated-analysis`):**
   - Load sample parameters, select location, click **Run Integrated Analysis**.
   - Show all modules side-by-side with separate source attribution badges, then click **Download PDF Report** to open the ReportLab-generated PDF.
7. **Mandi Prices (`/mandi-prices`) & Government Schemes (`/government-schemes`):**
   - Filter commodities (`Tomato`, `Wheat`, `Rice`), show historical trend bars and explicit **Sample Data** banner.
   - Search `PM-KISAN` / `PMFBY` and run the **Eligibility Checker** (`1.5 ha`, age `35`) to show transparent met/unmet criteria.
8. **ML Lab (`/ml-lab`) & Automated Tests:**
   - Show 2,200-row dataset statistics, 6-model comparison table, EDA plots, and run `python -m pytest tests/ -v` in terminal.
