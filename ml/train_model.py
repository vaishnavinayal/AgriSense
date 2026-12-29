"""
AgriSense - Model Training Pipeline
Trains multiple ML algorithms, evaluates them, selects the best, and saves it.
"""
import os
import sys
import json
import time
import numpy as np
import pandas as pd
import joblib

from sklearn.ensemble import RandomForestClassifier
from sklearn.tree import DecisionTreeClassifier
from sklearn.neighbors import KNeighborsClassifier
from sklearn.svm import SVC
from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import GaussianNB
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    classification_report, confusion_matrix
)

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import config
from ml.preprocessing import (
    load_dataset, inspect_dataset, clean_dataset,
    compute_dataset_statistics, preprocess_data,
    save_preprocessing_artifacts
)


def get_models():
    """Return a dictionary of models to train and compare."""
    return {
        'Random Forest': RandomForestClassifier(
            n_estimators=100,
            criterion='entropy',
            random_state=config.RANDOM_STATE,
            n_jobs=-1
        ),
        'Decision Tree': DecisionTreeClassifier(
            random_state=config.RANDOM_STATE,
            max_depth=None
        ),
        'K-Nearest Neighbors': KNeighborsClassifier(
            n_neighbors=5,
            n_jobs=-1
        ),
        'Support Vector Machine': SVC(
            kernel='rbf',
            probability=True,
            random_state=config.RANDOM_STATE
        ),
        'Logistic Regression': LogisticRegression(
            max_iter=2000,
            multi_class='multinomial',
            solver='lbfgs',
            random_state=config.RANDOM_STATE,
            n_jobs=-1
        ),
        'Gaussian Naive Bayes': GaussianNB()
    }


def train_and_evaluate_models(data):
    """
    Train all models and evaluate them on the test set.
    Returns results dict with metrics for each model.
    """
    models = get_models()
    results = {}

    X_train = data['X_train']
    X_test = data['X_test']
    y_train = data['y_train']
    y_test = data['y_test']
    class_names = data['class_names']

    print("\n" + "=" * 70)
    print("MODEL TRAINING AND EVALUATION")
    print("=" * 70)

    for name, model in models.items():
        print(f"\n{'-' * 50}")
        print(f"Training: {name}")
        print(f"{'-' * 50}")

        # Train
        start_time = time.time()
        model.fit(X_train, y_train)
        train_time = time.time() - start_time

        # Predict
        y_pred = model.predict(X_test)

        # Evaluate
        accuracy = accuracy_score(y_test, y_pred)
        precision = precision_score(y_test, y_pred, average='macro', zero_division=0)
        recall = recall_score(y_test, y_pred, average='macro', zero_division=0)
        f1 = f1_score(y_test, y_pred, average='macro', zero_division=0)

        # Classification report
        report = classification_report(
            y_test, y_pred,
            target_names=class_names,
            output_dict=True,
            zero_division=0
        )

        # Confusion matrix
        cm = confusion_matrix(y_test, y_pred)

        # Feature importance (for tree-based models)
        feature_importance = None
        if hasattr(model, 'feature_importances_'):
            feature_importance = dict(zip(
                config.FEATURE_NAMES,
                [round(float(x), 4) for x in model.feature_importances_]
            ))

        results[name] = {
            'model': model,
            'accuracy': round(float(accuracy), 4),
            'precision': round(float(precision), 4),
            'recall': round(float(recall), 4),
            'f1_score': round(float(f1), 4),
            'train_time_seconds': round(train_time, 3),
            'classification_report': report,
            'confusion_matrix': cm.tolist(),
            'feature_importance': feature_importance
        }

        print(f"  Accuracy:  {accuracy:.4f}")
        print(f"  Precision: {precision:.4f}")
        print(f"  Recall:    {recall:.4f}")
        print(f"  F1-Score:  {f1:.4f}")
        print(f"  Train Time: {train_time:.3f}s")

        if feature_importance:
            sorted_fi = sorted(feature_importance.items(), key=lambda x: x[1], reverse=True)
            print(f"  Top Features: {', '.join([f'{k} ({v})' for k, v in sorted_fi[:3]])}")

    return results


def select_best_model(results):
    """
    Select the best model based on F1-macro score.
    Returns the name and details of the best model.
    """
    print("\n" + "=" * 70)
    print("MODEL COMPARISON")
    print("=" * 70)

    # Build comparison table
    comparison = []
    for name, res in results.items():
        comparison.append({
            'Model': name,
            'Accuracy': res['accuracy'],
            'Precision': res['precision'],
            'Recall': res['recall'],
            'F1-Score': res['f1_score'],
            'Train Time (s)': res['train_time_seconds']
        })

    comparison_df = pd.DataFrame(comparison)
    comparison_df = comparison_df.sort_values('F1-Score', ascending=False)
    print("\n" + comparison_df.to_string(index=False))

    # Select best by F1-Score (macro)
    best_name = comparison_df.iloc[0]['Model']
    best_result = results[best_name]

    print(f"\n{'=' * 70}")
    print(f"BEST MODEL: {best_name}")
    print(f"  F1-Score: {best_result['f1_score']}")
    print(f"  Accuracy: {best_result['accuracy']}")
    print(f"{'=' * 70}")

    return best_name, best_result, comparison_df


def save_best_model(best_name, best_result, comparison_df, dataset_stats, class_names, data_report):
    """Save the best model and metadata."""
    os.makedirs(config.ML_MODELS_DIR, exist_ok=True)

    # Save model
    joblib.dump(best_result['model'], config.MODEL_FILE)
    print(f"\nModel saved to {config.MODEL_FILE}")

    # Build metadata
    metadata = {
        'model_name': best_name,
        'model_type': type(best_result['model']).__name__,
        'accuracy': best_result['accuracy'],
        'precision': best_result['precision'],
        'recall': best_result['recall'],
        'f1_score': best_result['f1_score'],
        'train_time_seconds': best_result['train_time_seconds'],
        'feature_names': config.FEATURE_NAMES,
        'class_names': class_names,
        'feature_importance': best_result['feature_importance'],
        'dataset_stats': dataset_stats,
        'dataset_info': {
            'total_records': data_report['shape'][0],
            'num_features': len(config.FEATURE_NAMES),
            'num_classes': data_report['num_classes'],
            'test_size': config.TEST_SIZE,
            'random_state': config.RANDOM_STATE
        },
        'model_comparison': comparison_df.to_dict(orient='records'),
        'confusion_matrix': best_result['confusion_matrix'],
        'per_class_report': {
            k: v for k, v in best_result['classification_report'].items()
            if k not in ['accuracy', 'macro avg', 'weighted avg']
        }
    }

    with open(config.MODEL_METADATA_FILE, 'w') as f:
        json.dump(metadata, f, indent=2)
    print(f"Metadata saved to {config.MODEL_METADATA_FILE}")

    return metadata


def run_full_pipeline():
    """Run the complete ML training pipeline."""
    print("=" * 70)
    print("AgriSense - Complete ML Training Pipeline")
    print("=" * 70)

    # Step 1: Load dataset
    print("\n[STEP 1] Loading dataset...")
    df = load_dataset()

    # Step 2: Inspect dataset
    print("\n[STEP 2] Inspecting dataset...")
    report = inspect_dataset(df)
    print(f"  Records: {report['shape'][0]}")
    print(f"  Features: {report['shape'][1] - 1}")
    print(f"  Classes: {report['num_classes']}")
    print(f"  Missing values: {report['total_missing']}")
    print(f"  Duplicates: {report['duplicates']}")
    print(f"  Class distribution: {'Balanced' if len(set(report['class_distribution'].values())) == 1 else 'Imbalanced'}")

    # Step 3: Clean dataset
    print("\n[STEP 3] Cleaning dataset...")
    df_clean, cleaning_log = clean_dataset(df)

    # Step 4: Compute per-crop statistics (for explainability)
    print("\n[STEP 4] Computing dataset statistics for explainability...")
    dataset_stats = compute_dataset_statistics(df_clean)

    # Step 5: Preprocess
    print("\n[STEP 5] Preprocessing data...")
    data = preprocess_data(df_clean)

    # Step 6: Save preprocessing artifacts
    print("\n[STEP 6] Saving preprocessing artifacts...")
    save_preprocessing_artifacts(data['scaler'], data['label_encoder'], dataset_stats)

    # Step 7: Train and evaluate models
    print("\n[STEP 7] Training and evaluating models...")
    results = train_and_evaluate_models(data)

    # Step 8: Select best model
    print("\n[STEP 8] Selecting best model...")
    best_name, best_result, comparison_df = select_best_model(results)

    # Step 9: Save best model and metadata
    print("\n[STEP 9] Saving best model and metadata...")
    metadata = save_best_model(
        best_name, best_result, comparison_df,
        dataset_stats, data['class_names'], report
    )

    print("\n" + "=" * 70)
    print("TRAINING PIPELINE COMPLETE")
    print("=" * 70)
    print(f"  Best Model: {best_name}")
    print(f"  Accuracy: {best_result['accuracy']}")
    print(f"  F1-Score: {best_result['f1_score']}")
    print(f"  Model saved to: {config.MODEL_FILE}")
    print(f"  Metadata saved to: {config.MODEL_METADATA_FILE}")

    return metadata


if __name__ == '__main__':
    run_full_pipeline()
