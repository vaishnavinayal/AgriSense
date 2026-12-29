"""
AgriSense - Exploratory Data Analysis
Generates visualizations and statistical summaries of the crop dataset.
"""
import os
import sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')  # Non-interactive backend
import matplotlib.pyplot as plt
import seaborn as sns

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import config
from ml.preprocessing import load_dataset, inspect_dataset


def run_eda():
    """Run complete EDA and save plots."""
    print("=" * 60)
    print("AgriSense - Exploratory Data Analysis")
    print("=" * 60)

    # Create output directory
    os.makedirs(config.PLOTS_DIR, exist_ok=True)

    # Load dataset
    df = load_dataset()
    report = inspect_dataset(df)

    # Set style
    sns.set_style('whitegrid')
    plt.rcParams['figure.figsize'] = (12, 6)
    plt.rcParams['font.size'] = 11

    # 1. Class Distribution
    print("\n[1] Plotting class distribution...")
    fig, ax = plt.subplots(figsize=(14, 6))
    crop_counts = df[config.TARGET_NAME].value_counts()
    colors = sns.color_palette('Greens_d', len(crop_counts))
    bars = ax.bar(crop_counts.index, crop_counts.values, color=colors, edgecolor='white')
    ax.set_title('Crop Class Distribution', fontsize=16, fontweight='bold')
    ax.set_xlabel('Crop', fontsize=12)
    ax.set_ylabel('Number of Samples', fontsize=12)
    plt.xticks(rotation=45, ha='right')
    for bar, count in zip(bars, crop_counts.values):
        ax.text(bar.get_x() + bar.get_width()/2., bar.get_height() + 1,
                str(count), ha='center', va='bottom', fontsize=9)
    plt.tight_layout()
    plt.savefig(os.path.join(config.PLOTS_DIR, 'class_distribution.png'), dpi=150)
    plt.close()

    # 2. Feature Distributions
    print("[2] Plotting feature distributions...")
    fig, axes = plt.subplots(2, 4, figsize=(20, 10))
    axes = axes.flatten()
    for i, feature in enumerate(config.FEATURE_NAMES):
        ax = axes[i]
        ax.hist(df[feature], bins=30, color='#2d6a4f', edgecolor='white', alpha=0.8)
        ax.set_title(f'{config.INPUT_RANGES[feature]["label"]} Distribution',
                     fontsize=12, fontweight='bold')
        ax.set_xlabel(f'{feature} ({config.INPUT_RANGES[feature]["unit"]})')
        ax.set_ylabel('Frequency')
        ax.axvline(df[feature].mean(), color='red', linestyle='--',
                   label=f'Mean: {df[feature].mean():.1f}')
        ax.legend(fontsize=9)
    # Hide the 8th subplot (only 7 features)
    axes[7].set_visible(False)
    plt.suptitle('Feature Distributions', fontsize=16, fontweight='bold', y=1.02)
    plt.tight_layout()
    plt.savefig(os.path.join(config.PLOTS_DIR, 'feature_distributions.png'), dpi=150)
    plt.close()

    # 3. Correlation Matrix
    print("[3] Plotting correlation matrix...")
    fig, ax = plt.subplots(figsize=(10, 8))
    numeric_cols = df[config.FEATURE_NAMES]
    corr = numeric_cols.corr()
    mask = np.triu(np.ones_like(corr, dtype=bool))
    sns.heatmap(corr, mask=mask, annot=True, fmt='.2f', cmap='Greens',
                center=0, square=True, ax=ax, linewidths=1,
                cbar_kws={'label': 'Correlation Coefficient'})
    ax.set_title('Feature Correlation Matrix', fontsize=16, fontweight='bold')
    plt.tight_layout()
    plt.savefig(os.path.join(config.PLOTS_DIR, 'correlation_matrix.png'), dpi=150)
    plt.close()

    # 4. NPK Distribution by Crop
    print("[4] Plotting NPK distribution by crop...")
    fig, axes = plt.subplots(1, 3, figsize=(20, 7))
    for i, nutrient in enumerate(['N', 'P', 'K']):
        ax = axes[i]
        crop_means = df.groupby(config.TARGET_NAME)[nutrient].mean().sort_values(ascending=False)
        colors = sns.color_palette('YlGn', len(crop_means))
        ax.barh(crop_means.index, crop_means.values, color=colors, edgecolor='white')
        ax.set_title(f'{config.INPUT_RANGES[nutrient]["label"]} by Crop',
                     fontsize=13, fontweight='bold')
        ax.set_xlabel(f'{nutrient} ({config.INPUT_RANGES[nutrient]["unit"]})')
    plt.suptitle('N-P-K Distribution Across Crops', fontsize=16, fontweight='bold')
    plt.tight_layout()
    plt.savefig(os.path.join(config.PLOTS_DIR, 'npk_distribution.png'), dpi=150)
    plt.close()

    # 5. pH Distribution by Crop
    print("[5] Plotting pH distribution by crop...")
    fig, ax = plt.subplots(figsize=(14, 7))
    crop_order = df.groupby(config.TARGET_NAME)['ph'].mean().sort_values().index
    sns.boxplot(data=df, x=config.TARGET_NAME, y='ph', order=crop_order,
                palette='Greens', ax=ax)
    ax.set_title('pH Distribution by Crop', fontsize=16, fontweight='bold')
    ax.set_xlabel('Crop', fontsize=12)
    ax.set_ylabel('pH', fontsize=12)
    ax.axhline(y=7.0, color='red', linestyle='--', alpha=0.5, label='Neutral pH (7.0)')
    ax.legend()
    plt.xticks(rotation=45, ha='right')
    plt.tight_layout()
    plt.savefig(os.path.join(config.PLOTS_DIR, 'ph_distribution.png'), dpi=150)
    plt.close()

    # 6. Rainfall Distribution by Crop
    print("[6] Plotting rainfall distribution...")
    fig, ax = plt.subplots(figsize=(14, 7))
    crop_order = df.groupby(config.TARGET_NAME)['rainfall'].mean().sort_values().index
    sns.boxplot(data=df, x=config.TARGET_NAME, y='rainfall', order=crop_order,
                palette='Blues', ax=ax)
    ax.set_title('Rainfall Distribution by Crop', fontsize=16, fontweight='bold')
    ax.set_xlabel('Crop', fontsize=12)
    ax.set_ylabel('Rainfall (mm)', fontsize=12)
    plt.xticks(rotation=45, ha='right')
    plt.tight_layout()
    plt.savefig(os.path.join(config.PLOTS_DIR, 'rainfall_distribution.png'), dpi=150)
    plt.close()

    # 7. Temperature vs Humidity scatter
    print("[7] Plotting temperature vs humidity...")
    fig, ax = plt.subplots(figsize=(12, 8))
    crops = df[config.TARGET_NAME].unique()
    palette = sns.color_palette('husl', len(crops))
    for crop, color in zip(crops, palette):
        mask = df[config.TARGET_NAME] == crop
        ax.scatter(df.loc[mask, 'temperature'], df.loc[mask, 'humidity'],
                   label=crop, alpha=0.6, s=20, color=color)
    ax.set_title('Temperature vs Humidity by Crop', fontsize=16, fontweight='bold')
    ax.set_xlabel('Temperature (°C)', fontsize=12)
    ax.set_ylabel('Humidity (%)', fontsize=12)
    ax.legend(bbox_to_anchor=(1.05, 1), loc='upper left', fontsize=8, ncol=2)
    plt.tight_layout()
    plt.savefig(os.path.join(config.PLOTS_DIR, 'temp_humidity_scatter.png'), dpi=150,
                bbox_inches='tight')
    plt.close()

    # 8. Feature Statistics Summary
    print("[8] Generating feature statistics summary...")
    stats_df = df[config.FEATURE_NAMES].describe().round(2)
    stats_df.to_csv(os.path.join(config.DATA_PROCESSED_DIR, 'feature_statistics.csv'))

    print(f"\nEDA complete! Plots saved to {config.PLOTS_DIR}/")
    print(f"Statistics saved to {config.DATA_PROCESSED_DIR}/")

    return report


if __name__ == '__main__':
    # Ensure processed directory exists
    os.makedirs(config.DATA_PROCESSED_DIR, exist_ok=True)
    run_eda()
