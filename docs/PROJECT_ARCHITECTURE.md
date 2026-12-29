# AgriSense System Architecture

## 1. High-Level Architecture

AgriSense follows a layered **Flask + SQLite + Local ML/DL** modular monolith design:

```
Browser UI (Jinja2 HTML + Vanilla JS + CSS Design System w/ Light/Dark + i18n)
       │
       ├── Page Routes (`routes/main_routes.py`)
       └── REST APIs   (`routes/api_routes.py`, `/api/*`)
                 │
                 ├── ML & DL Layer (`ml/`)
                 │     ├── `ml/predict.py`                    -> RandomForest Crop Predictor
                 │     └── `ml/disease_detection/`          -> PyTorch MobileNetV2 CNN + Knowledge Wrapper
                 │
                 ├── Deterministic & External Services (`services/`)
                 │     ├── `crop_service.py`                -> ML + Soil + Fertilizer orchestration
                 │     ├── `soil_service.py`                -> ICAR NPK + pH thresholds
                 │     ├── `fertilizer_service.py`          -> Crop-specific nutrient/pH guidance
                 │     ├── `weather_service.py`             -> Open-Meteo HTTP + TTL/file cache + advisories
                 │     ├── `mandi_service.py`               -> Sample CSV price queries & trend series
                 │     ├── `scheme_service.py`              -> Gov scheme search + rule-based eligibility
                 │     ├── `location_service.py`            -> State/District -> Lat/Lon lookup
                 │     ├── `i18n_service.py`                -> Local EN/HI dictionary lookup
                 │     └── `report_service.py`              -> ReportLab PDF generator
                 │
                 └── Persistence Layer (`database/database.py` -> `database/agrisense.db`)
                       ├── `analysis_history`
                       ├── `disease_analyses`
                       ├── `fields`
                       ├── `operations`
                       └── `field_activities`
```

## 2. Source Separation Principle

Every response displayed to users or exported in PDF reports preserves module boundaries:
1. **ML Prediction:** `crop_model.pkl` via `scikit-learn` `predict_proba()`.
2. **Deep Learning Prediction:** `disease_model.pth` via `PyTorch` MobileNetV2 `softmax()`.
3. **Rule-Based Logic:** `soil_service.py`, `fertilizer_service.py`, `scheme_service.py`, weather advisory rules.
4. **External Live Data:** `weather_service.py` querying `https://api.open-meteo.com/v1/forecast` with graceful offline fallback.
5. **Sample Demonstration Data:** `data/raw/mandi_prices.csv`, explicitly badged as sample historical data.

## 3. Configuration & Security Practices

- Centralized configuration in `config.py` (`BASE_DIR`, paths, `INPUT_RANGES`, `MAX_IMAGE_SIZE = 10 MB`, `ALLOWED_IMAGE_EXTENSIONS`).
- Parameterized SQL queries across all functions in `database/database.py`.
- Safe upload handling with `werkzeug.utils.secure_filename`, extension filtering, size limits, and PIL `Image.verify()` validation before inference.
- Zero external generative AI / LLM API keys or SDKs.
