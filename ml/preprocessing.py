"""
AgriSense - Data Preprocessing Pipeline
Handles loading, cleaning, and preparing the crop recommendation dataset.
"""
import os
import json
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler, LabelEncoder
import joblib

import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import config


def load_dataset(filepath=None):
    """Load the raw crop recommendation dataset."""
    if filepath is None:
        filepath = config.DATASET_FILE

    if not os.path.exists(filepath):
        raise FileNotFoundError(
            f"Dataset not found at {filepath}. "
            f"Please place 'Crop_recommendation.csv' in {config.DATA_RAW_DIR}/"
        )

    df = pd.read_csv(filepath)
    print(f"Dataset loaded: {df.shape[0]} rows, {df.shape[1]} columns")
    return df


def inspect_dataset(df):
    """Inspect dataset for quality issues. Returns a report dict."""
    report = {
        'shape': df.shape,
        'columns': list(df.columns),
        'dtypes': df.dtypes.astype(str).to_dict(),
        'missing_values': df.isnull().sum().to_dict(),
        'total_missing': int(df.isnull().sum().sum()),
        'duplicates': int(df.duplicated().sum()),
        'class_distribution': df[config.TARGET_NAME].value_counts().to_dict(),
        'num_classes': df[config.TARGET_NAME].nunique(),
        'feature_stats': {}
    }

    for feature in config.FEATURE_NAMES:
        if feature in df.columns:
            report['feature_stats'][feature] = {
                'min': float(df[feature].min()),
                'max': float(df[feature].max()),
                'mean': round(float(df[feature].mean()), 2),
                'std': round(float(df[feature].std()), 2),
                'median': round(float(df[feature].median()), 2)
            }

    return report


def clean_dataset(df):
    """Clean the dataset: handle missing values, duplicates, invalid entries."""
    original_shape = df.shape
    cleaning_log = []

    # 1. Remove duplicates
    n_duplicates = df.duplicated().sum()
    if n_duplicates > 0:
        df = df.drop_duplicates()
        cleaning_log.append(f"Removed {n_duplicates} duplicate rows")

    # 2. Handle missing values
    n_missing = df.isnull().sum().sum()
    if n_missing > 0:
        # For numerical features, fill with median
        for feature in config.FEATURE_NAMES:
            if feature in df.columns and df[feature].isnull().any():
                median_val = df[feature].median()
                df[feature] = df[feature].fillna(median_val)
                cleaning_log.append(
                    f"Filled {df[feature].isnull().sum()} missing values in '{feature}' with median ({median_val})"
                )
        # For target, drop rows with missing labels
        if df[config.TARGET_NAME].isnull().any():
            n_missing_labels = df[config.TARGET_NAME].isnull().sum()
            df = df.dropna(subset=[config.TARGET_NAME])
            cleaning_log.append(f"Dropped {n_missing_labels} rows with missing labels")

    # 3. Remove rows with invalid/negative values for features that should be non-negative
    non_negative_features = ['N', 'P', 'K', 'temperature', 'humidity', 'rainfall']
    for feature in non_negative_features:
        if feature in df.columns:
            n_invalid = (df[feature] < 0).sum()
            if n_invalid > 0:
                df = df[df[feature] >= 0]
                cleaning_log.append(f"Removed {n_invalid} rows with negative {feature}")

    # 4. Validate pH range (0-14)
    if 'ph' in df.columns:
        n_invalid_ph = ((df['ph'] < 0) | (df['ph'] > 14)).sum()
        if n_invalid_ph > 0:
            df = df[(df['ph'] >= 0) & (df['ph'] <= 14)]
            cleaning_log.append(f"Removed {n_invalid_ph} rows with pH outside 0-14 range")

    # 5. Validate humidity range (0-100)
    if 'humidity' in df.columns:
        n_invalid_hum = ((df['humidity'] < 0) | (df['humidity'] > 100)).sum()
        if n_invalid_hum > 0:
            df = df[(df['humidity'] >= 0) & (df['humidity'] <= 100)]
            cleaning_log.append(f"Removed {n_invalid_hum} rows with humidity outside 0-100 range")

    if not cleaning_log:
        cleaning_log.append("No cleaning required - dataset is clean")

    print(f"Cleaning: {original_shape} -> {df.shape}")
    for log in cleaning_log:
        print(f"  - {log}")

    return df, cleaning_log


def compute_dataset_statistics(df):
    """Compute per-crop statistics for explainability during inference."""
    stats = {}
    for crop in df[config.TARGET_NAME].unique():
        crop_data = df[df[config.TARGET_NAME] == crop]
        crop_stats = {}
        for feature in config.FEATURE_NAMES:
            if feature in crop_data.columns:
                crop_stats[feature] = {
                    'min': round(float(crop_data[feature].min()), 2),
                    'max': round(float(crop_data[feature].max()), 2),
                    'mean': round(float(crop_data[feature].mean()), 2),
                    'std': round(float(crop_data[feature].std()), 2),
                    'q1': round(float(crop_data[feature].quantile(0.25)), 2),
                    'q3': round(float(crop_data[feature].quantile(0.75)), 2)
                }
        stats[crop] = crop_stats
    return stats


def preprocess_data(df, test_size=None, random_state=None):
    """
    Full preprocessing pipeline:
    1. Separate features and target
    2. Encode labels
    3. Scale features
    4. Train/test split
    Returns processed data and fitted transformers.
    """
    if test_size is None:
        test_size = config.TEST_SIZE
    if random_state is None:
        random_state = config.RANDOM_STATE

    # Separate features and target
    X = df[config.FEATURE_NAMES].values
    y = df[config.TARGET_NAME].values

    # Encode target labels
    label_encoder = LabelEncoder()
    y_encoded = label_encoder.fit_transform(y)

    # Scale features
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    # Train/test split with stratification
    X_train, X_test, y_train, y_test = train_test_split(
        X_scaled, y_encoded,
        test_size=test_size,
        random_state=random_state,
        stratify=y_encoded
    )

    print(f"Preprocessing complete:")
    print(f"  Training set: {X_train.shape[0]} samples")
    print(f"  Test set: {X_test.shape[0]} samples")
    print(f"  Features: {X_train.shape[1]}")
    print(f"  Classes: {len(label_encoder.classes_)}")

    return {
        'X_train': X_train,
        'X_test': X_test,
        'y_train': y_train,
        'y_test': y_test,
        'scaler': scaler,
        'label_encoder': label_encoder,
        'feature_names': config.FEATURE_NAMES,
        'class_names': list(label_encoder.classes_)
    }


def save_preprocessing_artifacts(scaler, label_encoder, dataset_stats):
    """Save preprocessing artifacts for inference."""
    os.makedirs(config.ML_MODELS_DIR, exist_ok=True)

    joblib.dump(scaler, config.SCALER_FILE)
    print(f"Scaler saved to {config.SCALER_FILE}")

    joblib.dump(label_encoder, config.LABEL_ENCODER_FILE)
    print(f"Label encoder saved to {config.LABEL_ENCODER_FILE}")

    return True


def load_preprocessing_artifacts():
    """Load saved preprocessing artifacts for inference."""
    scaler = joblib.load(config.SCALER_FILE)
    label_encoder = joblib.load(config.LABEL_ENCODER_FILE)
    return scaler, label_encoder


def preprocess_user_input(user_input, scaler):
    """
    Preprocess user input for prediction.
    Uses the SAME scaler fitted during training.

    Args:
        user_input: dict with keys matching FEATURE_NAMES
        scaler: fitted StandardScaler from training

    Returns:
        scaled numpy array ready for prediction
    """
    # Build feature array in correct order
    features = []
    for feature_name in config.FEATURE_NAMES:
        value = user_input.get(feature_name)
        if value is None:
            raise ValueError(f"Missing required feature: {feature_name}")
        features.append(float(value))

    features_array = np.array([features])
    features_scaled = scaler.transform(features_array)
    return features_scaled


if __name__ == '__main__':
    # Run preprocessing pipeline standalone
    print("=" * 60)
    print("AgriSense - Data Preprocessing Pipeline")
    print("=" * 60)

    # Load
    df = load_dataset()

    # Inspect
    report = inspect_dataset(df)
    print(f"\nDataset Report:")
    print(f"  Shape: {report['shape']}")
    print(f"  Missing values: {report['total_missing']}")
    print(f"  Duplicates: {report['duplicates']}")
    print(f"  Classes: {report['num_classes']}")

    # Clean
    df_clean, cleaning_log = clean_dataset(df)

    # Compute stats
    dataset_stats = compute_dataset_statistics(df_clean)

    # Preprocess
    data = preprocess_data(df_clean)

    # Save
    save_preprocessing_artifacts(data['scaler'], data['label_encoder'], dataset_stats)

    print("\nPreprocessing pipeline complete!")
