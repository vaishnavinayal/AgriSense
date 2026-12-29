"""
PlantVillage Dataset Download Instructions
==========================================

This script provides instructions for downloading the PlantVillage dataset
for training the AgriSense disease detection model.

Dataset: PlantVillage Dataset
Source: https://github.com/spMohanty/PlantVillage-Dataset
License: Not independently verified; check the upstream dataset terms before redistribution.
Citation: Hughes, D.P., Salathé, M., 2015. An open access repository of images
          on plant health to enable the development of mobile disease diagnostics.
          arXiv:1511.08060

The dataset contains 54,303 images of healthy and diseased plant leaves across
38 classes from 14 crop species.

AgriSense uses a subset of 13 classes (Tomato: 9 disease + 1 healthy,
Potato: 2 disease + 1 healthy):

Selected Classes (folder names in the dataset):
  - Tomato___Bacterial_spot
  - Tomato___Early_blight
  - Tomato___Late_blight
  - Tomato___Leaf_Mold
  - Tomato___Septoria_leaf_spot
  - Tomato___Spider_mites_Two_spotted_spider_mite
  - Tomato___Target_Spot
  - Tomato___Tomato_Yellow_Leaf_Curl_Virus
  - Tomato___Tomato_mosaic_virus
  - Tomato___healthy
  - Potato___Early_blight
  - Potato___Late_blight
  - Potato___healthy
"""
import os
import sys
import shutil

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))
import config

# Classes used by AgriSense (matching data/raw/disease_knowledge.json)
SELECTED_CLASSES = [
    'Tomato___Bacterial_spot',
    'Tomato___Early_blight',
    'Tomato___Late_blight',
    'Tomato___Leaf_Mold',
    'Tomato___Septoria_leaf_spot',
    'Tomato___Spider_mites Two-spotted_spider_mite',
    'Tomato___Target_Spot',
    'Tomato___Tomato_Yellow_Leaf_Curl_Virus',
    'Tomato___Tomato_mosaic_virus',
    'Tomato___healthy',
    'Potato___Early_blight',
    'Potato___Late_blight',
    'Potato___healthy',
]

# Mapping from dataset folder names to standardized folder names
CLASS_NAME_MAP = {
    'Tomato___Bacterial_spot': 'Tomato___Bacterial_spot',
    'Tomato___Early_blight': 'Tomato___Early_blight',
    'Tomato___Late_blight': 'Tomato___Late_blight',
    'Tomato___Leaf_Mold': 'Tomato___Leaf_Mold',
    'Tomato___Septoria_leaf_spot': 'Tomato___Septoria_leaf_spot',
    'Tomato___Spider_mites Two-spotted_spider_mite': 'Tomato___Spider_mites Two-spotted_spider_mite',
    'Tomato___Target_Spot': 'Tomato___Target_Spot',
    'Tomato___Tomato_Yellow_Leaf_Curl_Virus': 'Tomato___Tomato_Yellow_Leaf_Curl_Virus',
    'Tomato___Tomato_mosaic_virus': 'Tomato___Tomato_mosaic_virus',
    'Tomato___healthy': 'Tomato___healthy',
    'Potato___Early_blight': 'Potato___Early_blight',
    'Potato___Late_blight': 'Potato___Late_blight',
    'Potato___healthy': 'Potato___healthy',
}


def print_download_instructions():
    """Print step-by-step download instructions."""
    target_dir = config.PLANTVILLAGE_DIR
    print("=" * 70)
    print("PlantVillage Dataset Download Instructions")
    print("=" * 70)
    print()
    print("Option 1: Download from GitHub (Recommended)")
    print("-" * 50)
    print("1. Visit: https://github.com/spMohanty/PlantVillage-Dataset")
    print("2. Click 'Code' -> 'Download ZIP'")
    print("3. Extract the ZIP file")
    print("4. Copy the 'raw/color' folder contents to:")
    print(f"   {target_dir}")
    print()
    print("Option 2: Clone with Git")
    print("-" * 50)
    print("   git clone https://github.com/spMohanty/PlantVillage-Dataset.git")
    print(f"   Then copy the relevant class folders to: {target_dir}")
    print()
    print("Option 3: Kaggle")
    print("-" * 50)
    print("1. Visit: https://www.kaggle.com/datasets/emmarex/plantdisease")
    print("2. Download and extract")
    print(f"3. Copy class folders to: {target_dir}")
    print()
    print("Required folder structure:")
    print(f"  {target_dir}/")
    for cls in sorted(CLASS_NAME_MAP.values()):
        print(f"    {cls}/")
        print(f"      image001.jpg")
        print(f"      image002.jpg")
        print(f"      ...")
    print()
    print("After downloading, run this script with --organize to rename folders")
    print("to AgriSense's standardized class names.")
    print()
    print(f"Total selected classes: {len(SELECTED_CLASSES)}")


def organize_dataset(source_dir, target_dir=None):
    """
    Organize downloaded PlantVillage dataset into standardized class folders.

    Args:
        source_dir: Path to the downloaded dataset (e.g., PlantVillage-Dataset/raw/color)
        target_dir: Target directory (defaults to config.PLANTVILLAGE_DIR)
    """
    if target_dir is None:
        target_dir = config.PLANTVILLAGE_DIR

    os.makedirs(target_dir, exist_ok=True)

    if not os.path.exists(source_dir):
        print(f"Error: Source directory not found: {source_dir}")
        return False

    copied = 0
    for original_name, standard_name in CLASS_NAME_MAP.items():
        src_path = os.path.join(source_dir, original_name)
        dst_path = os.path.join(target_dir, standard_name)

        if not os.path.exists(src_path):
            # Try alternate naming patterns
            alt_names = [
                original_name.replace(',', ''),
                original_name.replace(' ', '_'),
                original_name.replace('___', '_'),
            ]
            found = False
            for alt in alt_names:
                alt_path = os.path.join(source_dir, alt)
                if os.path.exists(alt_path):
                    src_path = alt_path
                    found = True
                    break
            if not found:
                print(f"  Warning: Class folder not found: {original_name}")
                continue

        if os.path.exists(dst_path):
            print(f"  Skipping (already exists): {standard_name}")
            copied += 1
            continue

        print(f"  Copying: {original_name} -> {standard_name}")
        shutil.copytree(src_path, dst_path)
        copied += 1

    print(f"\nOrganized {copied}/{len(CLASS_NAME_MAP)} classes to {target_dir}")
    return copied == len(CLASS_NAME_MAP)


def verify_dataset():
    """Verify the dataset is properly set up."""
    target_dir = config.PLANTVILLAGE_DIR
    if not os.path.exists(target_dir):
        print(f"Dataset directory not found: {target_dir}")
        print("Run this script for download instructions.")
        return False

    total_images = 0
    classes_found = 0
    print(f"\nDataset verification: {target_dir}")
    print("-" * 50)

    for class_name in sorted(CLASS_NAME_MAP.values()):
        class_dir = os.path.join(target_dir, class_name)
        if os.path.exists(class_dir):
            images = [f for f in os.listdir(class_dir)
                      if f.lower().endswith(('.jpg', '.jpeg', '.png', '.webp'))]
            count = len(images)
            total_images += count
            classes_found += 1
            status = "✓" if count > 50 else "⚠ (low count)"
            print(f"  {status} {class_name}: {count} images")
        else:
            print(f"  ✗ {class_name}: MISSING")

    print(f"\nSummary: {classes_found}/{len(CLASS_NAME_MAP)} classes, {total_images} total images")

    if classes_found == len(CLASS_NAME_MAP) and total_images > 1000:
        print("Dataset is ready for training!")
        return True
    else:
        print("Dataset is incomplete. Please download missing classes.")
        return False


def fetch_subset_from_github(per_class=150, seed=42):
    """
    Download a balanced stratified subset of PlantVillage images
    for the 13 selected Tomato & Potato classes directly from the official
    spMohanty/PlantVillage-Dataset GitHub repository, and cache MobileNetV2 weights.
    """
    import random
    import subprocess
    import urllib.parse
    from concurrent.futures import ThreadPoolExecutor, as_completed
    import requests

    target_dir = config.PLANTVILLAGE_DIR
    temp_repo = os.path.join(config.DATA_RAW_DIR, '_pv_temp')
    os.makedirs(target_dir, exist_ok=True)

    # Ensure sparse git tree metadata exists
    if not os.path.exists(os.path.join(temp_repo, '.git')):
        subprocess.run(
            ['git', 'clone', '--depth', '1', '--filter=blob:none', '--sparse',
             'https://github.com/spMohanty/PlantVillage-Dataset.git', temp_repo],
            check=True
        )

    rng = random.Random(seed)
    session = requests.Session()
    base_raw = 'https://raw.githubusercontent.com/spMohanty/PlantVillage-Dataset/master/raw/color'

    tasks = []
    for cls_name in SELECTED_CLASSES:
        cls_dir = os.path.join(target_dir, cls_name)
        os.makedirs(cls_dir, exist_ok=True)

        existing = [f for f in os.listdir(cls_dir)
                    if f.lower().endswith(('.jpg', '.jpeg', '.png', '.webp'))]
        if len(existing) >= per_class:
            print(f"  Skipping {cls_name} (already has {len(existing)} images)")
            continue

        out = subprocess.check_output(
            ['git', '-C', temp_repo, 'ls-tree', '--name-only', f'HEAD:raw/color/{cls_name}'],
            text=True
        )
        all_files = [line.strip() for line in out.splitlines() if line.strip()]
        rng.shuffle(all_files)
        selected = all_files[:per_class]
        for fname in selected:
            dst = os.path.join(cls_dir, fname)
            if not os.path.exists(dst):
                url = f"{base_raw}/{urllib.parse.quote(cls_name)}/{urllib.parse.quote(fname)}"
                tasks.append((url, dst))

    print(f"Downloading {len(tasks)} real PlantVillage images across {len(SELECTED_CLASSES)} classes...")

    def _download_one(item):
        url, dst = item
        try:
            r = session.get(url, timeout=20)
            if r.status_code == 200 and len(r.content) > 500:
                with open(dst, 'wb') as f:
                    f.write(r.content)
                return True
        except Exception:
            pass
        return False

    ok = 0
    with ThreadPoolExecutor(max_workers=16) as ex:
        futures = [ex.submit(_download_one, t) for t in tasks]
        for i, fut in enumerate(as_completed(futures), 1):
            if fut.result():
                ok += 1
            if i % 250 == 0 or i == len(futures):
                print(f"  Progress: {i}/{len(futures)} (saved {ok})")

    # Also cache MobileNetV2 ImageNet weights for offline training
    try:
        from torchvision import models
        print("Caching ImageNet pretrained MobileNetV2 weights...")
        models.mobilenet_v2(weights=models.MobileNet_V2_Weights.DEFAULT)
        print("MobileNetV2 weights cached.")
    except Exception as e:
        print(f"Warning caching MobileNetV2 weights: {e}")

    return ok


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description='PlantVillage Dataset Setup')
    parser.add_argument('--organize', type=str, metavar='SOURCE_DIR',
                        help='Organize dataset from SOURCE_DIR to standardized format')
    parser.add_argument('--verify', action='store_true',
                        help='Verify dataset is properly set up')
    parser.add_argument('--fetch', action='store_true',
                        help='Fetch balanced subset directly from spMohanty/PlantVillage-Dataset GitHub')
    parser.add_argument('--per-class', type=int, default=150,
                        help='Images per class when using --fetch (default: 150)')
    args = parser.parse_args()

    if args.fetch:
        fetch_subset_from_github(per_class=args.per_class)
        verify_dataset()
    elif args.organize:
        organize_dataset(args.organize)
    elif args.verify:
        verify_dataset()
    else:
        print_download_instructions()
