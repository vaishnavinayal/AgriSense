# Dataset Documentation

## Crop Recommendation Dataset

### Source Information

| Property | Details |
|---|---|
| **Name** | Crop Recommendation Dataset |
| **Creator** | Atharva Ingle |
| **Source** | Kaggle |
| **URL** | https://www.kaggle.com/datasets/atharvaingle/crop-recommendation-dataset |
| **License** | CC BY 4.0 / Public Domain |
| **Origin** | Aggregated from Indian Council of Agricultural Research (ICAR) guidelines |
| **File** | `Crop_recommendation.csv` |

### Dataset Dimensions

| Metric | Value |
|---|---|
| **Total Records** | 2,200 |
| **Total Columns** | 8 (7 features + 1 target) |
| **Missing Values** | 0 |
| **Duplicate Rows** | 0 |
| **Class Balance** | Perfectly balanced (100 samples per crop) |

### Features

| Feature | Description | Unit | Min | Max | Mean | Std Dev |
|---|---|---|---|---|---|---|
| **N** | Nitrogen content in soil | kg/ha | 0 | 140 | 50.55 | 36.92 |
| **P** | Phosphorus content in soil | kg/ha | 5 | 145 | 53.36 | 32.99 |
| **K** | Potassium content in soil | kg/ha | 5 | 205 | 48.15 | 50.65 |
| **temperature** | Ambient temperature | Celsius (C) | 8.83 | 43.68 | 25.62 | 5.06 |
| **humidity** | Relative atmospheric humidity | % | 14.26 | 99.98 | 71.48 | 22.26 |
| **ph** | Soil acidity/alkalinity | pH scale (0-14) | 3.50 | 9.94 | 6.47 | 0.77 |
| **rainfall** | Seasonal rainfall | mm | 20.21 | 298.56 | 103.46 | 54.96 |

### Target Variable

- **Column:** `label`
- **Type:** Categorical (22 classes)
- **Crops:** apple, banana, blackgram, chickpea, coconut, coffee, cotton, grapes, jute, kidneybeans, lentil, maize, mango, mothbeans, mungbean, muskmelon, orange, papaya, pigeonpeas, pomegranate, rice, watermelon

### Class Distribution

Each crop has exactly **100 samples**, making the dataset perfectly balanced. No oversampling or undersampling was required.

### Data Quality

- **No missing values** were found in any column.
- **No duplicate rows** were present.
- **No invalid values** (negative N/P/K, out-of-range pH, etc.) were found.
- The dataset is **semi-synthetic**, generated around ICAR agronomic guidelines with Gaussian noise applied to create realistic variation within each crop's ecological envelope.

### Important Note

Because this dataset is semi-synthetic with well-separated class clusters, ML models typically achieve very high accuracy (95-99%). We acknowledge this in our methodology and discuss how real-world validation with actual field data would be necessary for production deployment.

### Data Pipeline

```
Raw Dataset (data/raw/Crop_recommendation.csv)
    |
    v
Data Loading (pandas.read_csv)
    |
    v
Data Inspection (missing values, duplicates, types)
    |
    v
Data Cleaning (remove duplicates, handle missing, validate ranges)
    |
    v
Feature/Target Separation
    |
    v
Label Encoding (LabelEncoder for crop names -> integers)
    |
    v
Feature Scaling (StandardScaler for normalization)
    |
    v
Train/Test Split (80/20 with stratification)
    |
    v
Processed Data Ready for Training
```
