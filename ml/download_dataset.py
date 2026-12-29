"""
AgriSense - Download the Crop Recommendation Dataset
Downloads from Kaggle or a reliable mirror.
"""
import os
import sys
import urllib.request
import ssl

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import config


def download_dataset():
    """Download the Crop Recommendation Dataset."""
    os.makedirs(config.DATA_RAW_DIR, exist_ok=True)

    if os.path.exists(config.DATASET_FILE):
        print(f"Dataset already exists at {config.DATASET_FILE}")
        return True

    # Try multiple sources
    urls = [
        "https://raw.githubusercontent.com/dphi-official/Datasets/master/Crop_recommendation.csv",
        "https://raw.githubusercontent.com/Gladiator07/Harvestify/master/Data-processed/Crop_recommendation.csv",
    ]

    # Allow unverified SSL for GitHub raw content if needed
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE

    for url in urls:
        try:
            print(f"Downloading from: {url}")
            urllib.request.urlretrieve(url, config.DATASET_FILE)

            # Verify the file
            file_size = os.path.getsize(config.DATASET_FILE)
            if file_size > 10000:  # Should be ~150KB
                print(f"Dataset downloaded successfully ({file_size:,} bytes)")
                print(f"Saved to: {config.DATASET_FILE}")
                return True
            else:
                print(f"File too small ({file_size} bytes), trying next source...")
                os.remove(config.DATASET_FILE)
        except Exception as e:
            print(f"Failed from {url}: {e}")
            if os.path.exists(config.DATASET_FILE):
                os.remove(config.DATASET_FILE)
            continue

    # If direct download fails, try with urllib and SSL context
    for url in urls:
        try:
            print(f"Retrying with SSL bypass: {url}")
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, context=ctx) as response:
                data = response.read()
                with open(config.DATASET_FILE, 'wb') as f:
                    f.write(data)

            file_size = os.path.getsize(config.DATASET_FILE)
            if file_size > 10000:
                print(f"Dataset downloaded successfully ({file_size:,} bytes)")
                return True
            else:
                os.remove(config.DATASET_FILE)
        except Exception as e:
            print(f"Retry failed: {e}")
            if os.path.exists(config.DATASET_FILE):
                os.remove(config.DATASET_FILE)

    print("\nERROR: Could not download dataset automatically.")
    print("Please download 'Crop_recommendation.csv' manually from:")
    print("  https://www.kaggle.com/datasets/atharvaingle/crop-recommendation-dataset")
    print(f"And place it in: {config.DATA_RAW_DIR}/")
    return False


if __name__ == '__main__':
    download_dataset()
