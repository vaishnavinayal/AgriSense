"""
AgriSense Disease Detection Model Evaluation
=============================================
Generates evaluation metrics, confusion matrix plots, and training curves.
"""
import os
import sys
import json

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))
import config

try:
    import torch
    from torch.utils.data import DataLoader, Subset
    from torchvision import datasets, transforms, models
    import torch.nn as nn
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False

try:
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import seaborn as sns
    from sklearn.metrics import (classification_report, confusion_matrix,
                                  precision_recall_fscore_support, accuracy_score)
    PLOT_AVAILABLE = True
except ImportError:
    PLOT_AVAILABLE = False

IMAGE_SIZE = 224
IMAGENET_MEAN = [0.485, 0.456, 0.406]
IMAGENET_STD = [0.229, 0.224, 0.225]


def plot_training_curves(metadata, output_dir=None):
    """Plot training/validation loss and accuracy curves."""
    if not PLOT_AVAILABLE:
        print("matplotlib/seaborn not available, skipping plots")
        return

    output_dir = output_dir or config.PLOTS_DIR
    os.makedirs(output_dir, exist_ok=True)

    history = metadata.get('training_history', {})
    if not history.get('train_loss'):
        print("No training history to plot")
        return

    epochs = range(1, len(history['train_loss']) + 1)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))

    # Loss curves
    ax1.plot(epochs, history['train_loss'], 'b-o', markersize=4, label='Train Loss')
    ax1.plot(epochs, history['val_loss'], 'r-s', markersize=4, label='Val Loss')
    ax1.set_xlabel('Epoch')
    ax1.set_ylabel('Loss')
    ax1.set_title('Training & Validation Loss')
    ax1.legend()
    ax1.grid(True, alpha=0.3)

    # Accuracy curves
    ax2.plot(epochs, [a * 100 for a in history['train_acc']], 'b-o',
             markersize=4, label='Train Accuracy')
    ax2.plot(epochs, [a * 100 for a in history['val_acc']], 'r-s',
             markersize=4, label='Val Accuracy')
    ax2.set_xlabel('Epoch')
    ax2.set_ylabel('Accuracy (%)')
    ax2.set_title('Training & Validation Accuracy')
    ax2.legend()
    ax2.grid(True, alpha=0.3)

    plt.suptitle('AgriSense Disease Detection — Training Curves', fontsize=14, y=1.02)
    plt.tight_layout()
    path = os.path.join(output_dir, 'disease_training_curves.png')
    plt.savefig(path, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"Saved training curves to {path}")


def plot_confusion_matrix(cm, class_names, output_dir=None):
    """Plot confusion matrix heatmap."""
    if not PLOT_AVAILABLE:
        return

    output_dir = output_dir or config.PLOTS_DIR
    os.makedirs(output_dir, exist_ok=True)

    # Shorten class names for display
    short_names = [n.replace('Tomato_', 'T_').replace('Potato_', 'P_')
                   .replace('Pepper_Bell_', 'PB_') for n in class_names]

    fig, ax = plt.subplots(figsize=(12, 10))
    sns.heatmap(cm, annot=True, fmt='d', cmap='YlGnBu',
                xticklabels=short_names, yticklabels=short_names, ax=ax)
    ax.set_xlabel('Predicted', fontsize=12)
    ax.set_ylabel('Actual', fontsize=12)
    ax.set_title('Disease Detection — Confusion Matrix', fontsize=14)
    plt.xticks(rotation=45, ha='right', fontsize=8)
    plt.yticks(rotation=0, fontsize=8)
    plt.tight_layout()
    path = os.path.join(output_dir, 'disease_confusion_matrix.png')
    plt.savefig(path, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"Saved confusion matrix to {path}")


def plot_per_class_metrics(report, class_names, output_dir=None):
    """Plot per-class precision, recall, F1 bar chart."""
    if not PLOT_AVAILABLE:
        return

    output_dir = output_dir or config.PLOTS_DIR
    os.makedirs(output_dir, exist_ok=True)

    metrics = []
    for name in class_names:
        if name in report:
            metrics.append({
                'class': name.replace('Tomato_', 'T_').replace('Potato_', 'P_')
                         .replace('Pepper_Bell_', 'PB_'),
                'precision': report[name]['precision'],
                'recall': report[name]['recall'],
                'f1-score': report[name]['f1-score'],
            })

    if not metrics:
        return

    x = np.arange(len(metrics))
    width = 0.25

    fig, ax = plt.subplots(figsize=(14, 6))
    ax.bar(x - width, [m['precision'] for m in metrics], width, label='Precision', color='#2196F3')
    ax.bar(x, [m['recall'] for m in metrics], width, label='Recall', color='#4CAF50')
    ax.bar(x + width, [m['f1-score'] for m in metrics], width, label='F1-Score', color='#FF9800')
    ax.set_xlabel('Class')
    ax.set_ylabel('Score')
    ax.set_title('Per-Class Precision, Recall, F1-Score')
    ax.set_xticks(x)
    ax.set_xticklabels([m['class'] for m in metrics], rotation=45, ha='right', fontsize=8)
    ax.legend()
    ax.set_ylim(0, 1.1)
    ax.grid(True, alpha=0.3, axis='y')
    plt.tight_layout()
    path = os.path.join(output_dir, 'disease_per_class_metrics.png')
    plt.savefig(path, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"Saved per-class metrics to {path}")


def evaluate_from_metadata():
    """
    Generate evaluation plots from saved metadata (no dataset required).
    Useful when the model is already trained.
    """
    metadata_path = config.DISEASE_METADATA_FILE
    if not os.path.exists(metadata_path):
        print(f"Metadata not found: {metadata_path}")
        print("Train the model first with train_disease_model.py")
        return None

    with open(metadata_path) as f:
        metadata = json.load(f)

    evaluation = metadata.get('evaluation', {})
    class_names = metadata.get('class_names', [])

    print("=" * 60)
    print("Disease Detection Model Evaluation Results")
    print("=" * 60)
    print(f"Model: {metadata.get('model_type', 'Unknown')}")
    print(f"Classes: {metadata.get('num_classes', 0)}")
    print(f"Test Accuracy: {evaluation.get('test_accuracy_pct', 0)}%")
    print(f"Test Loss: {evaluation.get('test_loss', 0)}")
    print()

    # Print classification report from metadata
    report = evaluation.get('classification_report', {})
    if report:
        print("Per-Class Metrics:")
        print(f"{'Class':<35} {'Precision':>10} {'Recall':>10} {'F1':>10} {'Support':>10}")
        print("-" * 75)
        for name in class_names:
            if name in report:
                r = report[name]
                print(f"{name:<35} {r['precision']:>10.4f} {r['recall']:>10.4f} "
                      f"{r['f1-score']:>10.4f} {r['support']:>10}")

    # Generate plots
    plot_training_curves(metadata)
    cm = evaluation.get('confusion_matrix')
    if cm:
        plot_confusion_matrix(np.array(cm), class_names)
    if report:
        plot_per_class_metrics(report, class_names)

    return metadata


if __name__ == '__main__':
    evaluate_from_metadata()
