# System Architecture

## Overview

AgriSense follows a modular architecture with clear separation between the ML pipeline, business logic services, database layer, and web interface.

## Architecture Diagram

```
+------------------------------------------------------------+
|                     USER INTERFACE                          |
|  HTML5 + CSS3 + JavaScript                                  |
|  Landing | Dashboard | Crop Rec | Soil | History | About    |
+-----------------------------+------------------------------+
                              |
                         HTTP Requests
                              |
+-----------------------------v------------------------------+
|                      FLASK BACKEND                          |
|  app.py (Application Factory)                               |
|                                                             |
|  +------------------+  +------------------+                 |
|  | main_routes.py   |  | api_routes.py    |                 |
|  | (Page rendering) |  | (API endpoints)  |                 |
|  +--------+---------+  +--------+---------+                 |
|           |                      |                          |
|           v                      v                          |
|  +------------------------------------------------+        |
|  |           SERVICE LAYER                         |        |
|  |                                                 |        |
|  |  crop_service.py    (Orchestration)             |        |
|  |       |                                         |        |
|  |       +-- ML Prediction (predict.py)            |        |
|  |       |      |                                  |        |
|  |       |      +-- crop_model.pkl (trained model) |        |
|  |       |      +-- scaler.pkl (preprocessing)     |        |
|  |       |      +-- label_encoder.pkl              |        |
|  |       |      +-- model_metadata.json            |        |
|  |       |                                         |        |
|  |       +-- Soil Analysis (soil_service.py)       |        |
|  |       |      [RULE-BASED]                       |        |
|  |       |                                         |        |
|  |       +-- Fertilizer Guidance                   |        |
|  |              (fertilizer_service.py)             |        |
|  |              [RULE-BASED]                       |        |
|  +------------------------------------------------+        |
|                                                             |
|  +------------------------------------------------+        |
|  |           DATABASE LAYER                        |        |
|  |  database.py -> SQLite (agrisense.db)           |        |
|  |  - Analysis history                             |        |
|  |  - Dashboard statistics                         |        |
|  +------------------------------------------------+        |
+------------------------------------------------------------+

OFFLINE ML PIPELINE (runs separately):

+------------------+     +------------------+     +------------------+
| Dataset          | --> | Preprocessing    | --> | Model Training   |
| Crop_rec.csv     |     | - Clean          |     | - 6 algorithms   |
| 2200 records     |     | - Scale          |     | - Evaluate       |
| 22 crops         |     | - Encode         |     | - Compare        |
| 7 features       |     | - Split 80/20    |     | - Select best    |
+------------------+     +------------------+     +--------+---------+
                                                           |
                                                           v
                                                  +------------------+
                                                  | Save Artifacts   |
                                                  | - crop_model.pkl |
                                                  | - scaler.pkl     |
                                                  | - label_enc.pkl  |
                                                  | - metadata.json  |
                                                  +------------------+
```

## Component Details

### 1. Frontend Layer
- **Technology**: HTML5, CSS3, Vanilla JavaScript
- **Templates**: Jinja2 (server-side rendering)
- **Responsibility**: User interface, form input, result display
- **API Communication**: Fetch API (JSON)

### 2. Flask Backend
- **Framework**: Flask 3.x
- **Pattern**: Application Factory + Blueprints
- **Blueprints**:
  - `main_bp`: Page routes (GET requests for rendering templates)
  - `api_bp`: API endpoints (POST/GET for data operations)

### 3. Service Layer

#### Crop Service (Orchestrator)
- Coordinates ML prediction + soil analysis + fertilizer guidance
- Returns unified result to the API layer

#### ML Prediction Service
- **Type**: Machine Learning (trained model)
- Loads saved model artifacts once at startup
- Applies same preprocessing (StandardScaler) used during training
- Returns prediction, confidence (predict_proba), top-5 predictions
- Generates deterministic explainability using feature importance and dataset statistics

#### Soil Analysis Service
- **Type**: Rule-Based (NOT ML)
- Classifies N, P, K levels as Low/Medium/High using ICAR thresholds
- Interprets pH using standard agricultural ranges
- Returns overall soil health assessment and recommendations

#### Fertilizer Guidance Service
- **Type**: Rule-Based (NOT ML)
- Maps nutrient deficiencies to fertilizer categories
- Provides chemical and organic fertilizer options
- Explains the agronomic reasoning for each recommendation

### 4. Database Layer
- **Technology**: SQLite
- **ORM**: None (raw sqlite3 for simplicity)
- **Tables**: `analysis_history`
- **Purpose**: Store prediction results for history and dashboard statistics

### 5. ML Pipeline (Offline)
- **Training**: Runs once via `python ml/train_model.py`
- **Not called during web requests**
- **Artifacts**: Saved to `ml/models/` directory
- **Reproducible**: Fixed random state (42)

## Data Flow

### Prediction Request Flow
```
User Input (N, P, K, Temp, Humidity, pH, Rainfall)
    |
    v
JavaScript validates input (client-side)
    |
    v
POST /api/predict (JSON body)
    |
    v
Flask validates input (server-side, range checks)
    |
    v
crop_service.get_crop_recommendation()
    |
    +-- predict.py: Load saved model -> Scale input -> Predict -> Confidence
    +-- soil_service.py: Classify nutrients -> Interpret pH -> Health assessment
    +-- fertilizer_service.py: Check deficiencies -> Map to fertilizers
    |
    v
Combined result (JSON)
    |
    v
database.save_analysis() -> SQLite
    |
    v
JSON response to frontend
    |
    v
JavaScript renders results
```

## Key Design Decisions

1. **Separation of Training and Inference**: The ML model is trained offline and saved. The web application only loads and uses the saved model.

2. **Clear ML vs Rule-Based Labeling**: Soil analysis and fertilizer guidance are explicitly labeled as rule-based, not ML. This distinction is maintained throughout the codebase and UI.

3. **Singleton Predictor**: The ML model is loaded once and reused across requests, avoiding the overhead of loading model files for each prediction.

4. **Input Validation at Multiple Levels**: Client-side (JavaScript) and server-side (Flask) validation ensures data integrity.

5. **Deterministic Explainability**: All explanations are generated from actual model outputs and dataset statistics, without any LLM dependency.
