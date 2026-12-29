# ML Methodology

## Overview

AgriSense uses a supervised machine learning approach for crop recommendation. This document describes the complete ML pipeline from data preparation to model deployment.

## Pipeline Architecture

```
Real Agricultural Dataset (Crop Recommendation Dataset)
    |
    v
Exploratory Data Analysis (EDA)
    |
    v
Data Preprocessing
    |  - Feature/target separation
    |  - Label encoding (LabelEncoder)
    |  - Feature scaling (StandardScaler)
    |  - Stratified train/test split (80/20)
    |
    v
Model Training (6 algorithms)
    |  - Random Forest
    |  - Decision Tree
    |  - K-Nearest Neighbors
    |  - Support Vector Machine
    |  - Logistic Regression
    |  - Gaussian Naive Bayes
    |
    v
Model Evaluation
    |  - Accuracy
    |  - Precision (macro)
    |  - Recall (macro)
    |  - F1-Score (macro)
    |  - Classification report (per-class)
    |  - Confusion matrix
    |
    v
Model Selection (best F1-macro)
    |
    v
Model Persistence (joblib)
    |  - crop_model.pkl
    |  - scaler.pkl
    |  - label_encoder.pkl
    |  - model_metadata.json
    |
    v
Flask Inference Service
    |  - Load saved artifacts at startup
    |  - Preprocess user input with same scaler
    |  - Model.predict() for crop recommendation
    |  - predict_proba() for confidence
    |  - Feature importance for explainability
```

## Exploratory Data Analysis

Before training, we performed thorough EDA:

1. **Class Distribution** - Verified all 22 crops have equal representation (100 samples each)
2. **Feature Distributions** - Examined the spread and skewness of each input feature
3. **Correlation Matrix** - Analyzed inter-feature correlations to understand dependencies
4. **N/P/K Distribution by Crop** - Identified nutrient preferences for different crops
5. **pH Distribution by Crop** - Mapped pH preferences across crop categories
6. **Rainfall Distribution** - Analyzed water requirements by crop
7. **Temperature-Humidity Scatter** - Visualized climate clusters by crop

Key findings:
- Features like Potassium and Phosphorus have distinct clusters for certain crops (e.g., grapes, apple)
- Rainfall is a strong discriminator between crop categories
- pH shows clear crop-specific preferences
- No significant feature collinearity issues

## Data Preprocessing

### Feature Scaling
**StandardScaler** was applied to normalize all 7 features to zero mean and unit variance. This is particularly important for:
- **SVM**: Sensitive to feature magnitude differences
- **KNN**: Distance-based, affected by scale
- **Logistic Regression**: Gradient-based optimization benefits from normalization

The scaler was fitted on the training set only, then applied to both training and test sets (and later to user inputs during inference).

### Label Encoding
**LabelEncoder** converts crop name strings to integer labels (0-21). The same encoder is saved and used during inference to convert predictions back to crop names.

### Train/Test Split
- **Split ratio**: 80% training (1,760 samples), 20% testing (440 samples)
- **Stratification**: Applied to maintain class balance in both splits
- **Random state**: 42 (for reproducibility)

## Models Trained

### 1. Random Forest Classifier
- **Type**: Ensemble (bagging) of decision trees
- **Parameters**: 100 estimators, entropy criterion
- **Strengths**: Handles non-linear boundaries, robust to overfitting, provides feature importance
- **Why included**: Industry standard for tabular classification

### 2. Decision Tree Classifier
- **Type**: Single tree, unrestricted depth
- **Strengths**: Highly interpretable, fast training
- **Why included**: Baseline tree model for comparison

### 3. K-Nearest Neighbors
- **Type**: Instance-based (lazy) learning
- **Parameters**: 5 neighbors
- **Strengths**: Simple, effective for clustered data
- **Why included**: Non-parametric baseline

### 4. Support Vector Machine
- **Type**: Kernel-based classifier (RBF kernel)
- **Parameters**: Probability estimation enabled
- **Strengths**: Effective in high-dimensional spaces
- **Why included**: Strong theoretical foundation for classification

### 5. Logistic Regression
- **Type**: Linear classifier (multinomial)
- **Parameters**: L-BFGS solver, max 2000 iterations
- **Strengths**: Probabilistic output, well-calibrated
- **Why included**: Linear baseline

### 6. Gaussian Naive Bayes
- **Type**: Probabilistic (generative) classifier
- **Strengths**: Very fast, works well with Gaussian-distributed features
- **Why included**: Probabilistic baseline

## Model Evaluation Results

All models were evaluated on the same held-out test set (440 samples).

| Model | Accuracy | Precision | Recall | F1-Score | Train Time |
|---|---|---|---|---|---|
| **Random Forest** | **99.55%** | **99.57%** | **99.55%** | **99.55%** | 0.305s |
| Gaussian Naive Bayes | 99.55% | 99.59% | 99.55% | 99.54% | 0.003s |
| Support Vector Machine | 98.41% | 98.56% | 98.41% | 98.40% | 0.291s |
| Decision Tree | 97.95% | 98.06% | 97.95% | 97.94% | 0.017s |
| K-Nearest Neighbors | 97.95% | 98.04% | 97.95% | 97.93% | 0.007s |
| Logistic Regression | 97.27% | 97.40% | 97.27% | 97.25% | 3.353s |

## Model Selection

**Random Forest** was selected as the best model based on the highest F1-Score (macro) of **0.9955**.

### Why F1-Score (Macro)?
- F1-macro gives equal weight to all 22 crop classes
- Balances precision and recall
- More robust than accuracy alone for multi-class problems (though the dataset is balanced)

### Why Random Forest over Gaussian Naive Bayes?
Both achieved similar accuracy, but Random Forest was selected because:
1. Marginally higher F1-Score (0.9955 vs 0.9954)
2. Provides **feature importance** scores (essential for explainability)
3. More robust to real-world data variations
4. Better handles feature interactions

### Feature Importance (from Random Forest)

The model identified the following features as most influential in crop prediction:

1. **Humidity** - Most important feature
2. **Potassium (K)** - Second most important
3. **Rainfall** - Third most important
4. **Nitrogen (N)** - Fourth
5. **pH** - Fifth
6. **Temperature** - Sixth
7. **Phosphorus (P)** - Seventh

## Model Persistence

The trained model and preprocessing artifacts are saved using **joblib**:

| Artifact | File | Purpose |
|---|---|---|
| Trained model | `ml/models/crop_model.pkl` | RandomForestClassifier instance |
| Scaler | `ml/models/scaler.pkl` | StandardScaler fitted on training data |
| Label encoder | `ml/models/label_encoder.pkl` | LabelEncoder for crop labels |
| Metadata | `ml/models/model_metadata.json` | Metrics, feature importance, dataset stats |

## Inference Pipeline

During inference (when a user submits data through the web interface):

1. **Input validation** - Verify all 7 features are present and within valid ranges
2. **Preprocessing** - Apply the SAME StandardScaler from training
3. **Prediction** - Call `model.predict()` on the scaled features
4. **Confidence** - Call `model.predict_proba()` to get class probabilities
5. **Label decoding** - Convert integer prediction back to crop name
6. **Explainability** - Generate deterministic explanation using:
   - Feature importance from the trained model
   - Comparison of user input vs per-crop dataset statistics
   - Prediction probability distribution

**Important**: The model is loaded ONCE at application startup. It is NOT retrained on each prediction request.

## Explainability Approach

All explanations are generated using **deterministic logic** based on actual model outputs and dataset statistics:

1. **Feature Importance** - Real importance scores from the Random Forest model
2. **Input-vs-Dataset Comparison** - User's input values compared against the training data distribution for the predicted crop
3. **Prediction Confidence** - Actual probability from `predict_proba()`, not fabricated
4. **Status Assessment** - Whether each input value falls within the typical range for the predicted crop

**No LLM or generative AI is used for explanations.**

## Limitations and Future Work

1. **Dataset is semi-synthetic** - Real field validation needed
2. **Limited features** - Could include soil type, altitude, season, irrigation method
3. **Static model** - No online learning or model updating
4. **Single-crop recommendation** - Could be extended to crop rotation or multi-crop suggestions

## Reproducibility

All training code is available in `ml/train_model.py`. To reproduce:

```bash
python ml/train_model.py
```

This will:
1. Load the dataset
2. Preprocess the data
3. Train all 6 models
4. Evaluate and compare
5. Select the best model
6. Save all artifacts

The random state is fixed at 42 for reproducibility.

---

## Phase 3 Deep Learning Extension: Plant Disease Detection (`ml/disease_detection/`)

- **Model Architecture:** PyTorch **MobileNetV2** transfer learning (`torchvision.models.mobilenet_v2` with `MobileNet_V2_Weights.DEFAULT`), replacing the final classifier with `Dropout(0.3) -> Linear(1280, 256) -> ReLU -> Dropout(0.2) -> Linear(256, num_classes)`.
- **Dataset Scope:** PlantVillage leaf image subset covering 13 Tomato (9 diseases + healthy) and Potato (Early Blight, Late Blight, healthy) classes matching `data/raw/disease_knowledge.json`.
- **Anti-Leakage Split & Preprocessing:** Stratified `70% / 15% / 15%` train/validation/test split before transform assignment (`seed=42`). Training augmentation (`RandomCrop(224)`, horizontal/vertical flips, `RandomRotation(15)`, `ColorJitter`) is applied **exclusively** to the training subset; validation and test subsets use deterministic `Resize((224, 224))` and ImageNet normalization.
- **Training & Evaluation:** Two-phase training (frozen backbone head warmup with Adam `lr=0.001`, then backbone fine-tuning `lr=0.0001`), `ReduceLROnPlateau` scheduler, early stopping (`patience=5`), plus `evaluate_disease_model.py` generating accuracy, precision, recall, F1, confusion matrix, and training curves.
- **Inference & Safety Threshold:** `DiseasePredictor` singleton loads `ml/models/disease_model.pth`, computes real `softmax()` probabilities, flags predictions below `0.40` confidence as uncertain, and joins with the local curated knowledge base (`disease_service.py`) without any LLM calls.
- **Artifact & Evaluation Status:** trained locally on `1,950` PlantVillage images sourced from `spMohanty/PlantVillage-Dataset` (`150` per class across `13` Tomato & Potato classes; `1,365` train / `286` val / `299` test) for `10` epochs (`1260.4s` on CPU), achieving **`90.21%` validation accuracy** and **`89.30%` held-out test accuracy** (macro Precision `0.91`, Recall `0.89`, F1 `0.89`, Test Loss `0.2986`). Artifacts saved at `ml/models/disease_model.pth`, `disease_classes.json`, `disease_metadata.json`, plus plots in `static/images/plots/`.
