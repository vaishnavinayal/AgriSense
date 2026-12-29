"""
AgriSense Disease Detection — Inference Module
===============================================
Singleton DiseasePredictor class for real-time leaf disease classification.

Usage:
    from ml.disease_detection.predict_disease import get_disease_predictor
    predictor = get_disease_predictor()
    result = predictor.predict('path/to/leaf_image.jpg')
"""
import os
import sys
import json

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))
import config

try:
    import torch
    import torch.nn as nn
    from torchvision import transforms, models
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False

IMAGE_SIZE = 224
IMAGENET_MEAN = [0.485, 0.456, 0.406]
IMAGENET_STD = [0.229, 0.224, 0.225]
CONFIDENCE_THRESHOLD = 0.40  # Below this, flag as uncertain


class DiseasePredictor:
    """
    Singleton class for plant disease prediction.
    Loads the trained MobileNetV2 model and performs inference on leaf images.
    """
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        self.model = None
        self.class_names = None
        self.metadata = None
        self.device = None
        self.transform = None
        self._model_available = False
        self._load_error = None
        self._try_load()

    def _try_load(self):
        """Attempt to load the model and artifacts."""
        if not TORCH_AVAILABLE:
            self._load_error = "PyTorch is not installed"
            return

        # Check if model file exists
        if not os.path.exists(config.DISEASE_MODEL_FILE):
            self._load_error = (
                "Disease detection model not found. "
                "Train the model first using: python -m ml.disease_detection.train_disease_model"
            )
            return

        # Load class names
        if not os.path.exists(config.DISEASE_CLASSES_FILE):
            self._load_error = "Disease class names file not found"
            return

        try:
            with open(config.DISEASE_CLASSES_FILE) as f:
                self.class_names = json.load(f)

            # Load metadata
            if os.path.exists(config.DISEASE_METADATA_FILE):
                with open(config.DISEASE_METADATA_FILE) as f:
                    self.metadata = json.load(f)

            # Set up device
            if torch.cuda.is_available():
                self.device = torch.device('cuda')
            elif hasattr(torch.backends, 'mps') and torch.backends.mps.is_available():
                self.device = torch.device('mps')
            else:
                self.device = torch.device('cpu')

            # Build model architecture
            num_classes = len(self.class_names)
            weights = None  # Don't load pretrained weights, we have our own
            self.model = models.mobilenet_v2(weights=weights)
            in_features = self.model.classifier[1].in_features
            self.model.classifier = nn.Sequential(
                nn.Dropout(p=0.3),
                nn.Linear(in_features, 256),
                nn.ReLU(),
                nn.Dropout(p=0.2),
                nn.Linear(256, num_classes),
            )

            # Load trained weights
            state_dict = torch.load(config.DISEASE_MODEL_FILE,
                                     map_location=self.device, weights_only=True)
            self.model.load_state_dict(state_dict)
            self.model.to(self.device)
            self.model.eval()

            # Set up inference transform
            self.transform = transforms.Compose([
                transforms.Resize((IMAGE_SIZE, IMAGE_SIZE)),
                transforms.ToTensor(),
                transforms.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD),
            ])

            self._model_available = True
            self._load_error = None

        except Exception as e:
            self._load_error = f"Failed to load disease model: {str(e)}"
            self.model = None

    @property
    def is_available(self):
        """Check if the model is loaded and ready (auto-reloads if weights just appeared)."""
        if not self._model_available and os.path.exists(config.DISEASE_MODEL_FILE):
            self._try_load()
        return self._model_available

    @property
    def load_error(self):
        """Get the load error message, if any."""
        return self._load_error

    def _generate_gradcam(self, image, input_tensor, predicted_idx, save_dir, base_name):
        """
        Compute genuine PyTorch Grad-CAM activation map from MobileNetV2's last
        convolutional layer (model.features[-1]) and save a COLORMAP_JET heatmap PNG.
        """
        import cv2
        import uuid

        target_layer = self.model.features[-1]
        captured = {}

        def _fwd_hook(_module, _inp, output):
            output.retain_grad()
            captured['act'] = output

        handle = target_layer.register_forward_hook(_fwd_hook)
        try:
            grad_input = input_tensor.clone().detach().requires_grad_(True)
            self.model.zero_grad()
            with torch.enable_grad():
                logits = self.model(grad_input)
                score = logits[0, predicted_idx]
                score.backward()

            act = captured.get('act')
            if act is None or act.grad is None:
                return None

            grads = act.grad[0]            # (C, H, W)
            fmap = act[0].detach()         # (C, H, W)
            weights = grads.mean(dim=(1, 2), keepdim=True)
            cam = torch.relu((weights * fmap).sum(dim=0)).cpu().numpy()

            cam_max = float(cam.max())
            if cam_max > 1e-8:
                cam = (cam - float(cam.min())) / (cam_max - float(cam.min()) + 1e-8)
            else:
                cam = np.zeros_like(cam, dtype=np.float32)

            w, h = image.size
            cam_resized = cv2.resize(cam.astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC)
            heatmap_bgr = cv2.applyColorMap(np.uint8(255 * np.clip(cam_resized, 0, 1)), cv2.COLORMAP_JET)
            heatmap_rgb = cv2.cvtColor(heatmap_bgr, cv2.COLOR_BGR2RGB)

            os.makedirs(save_dir, exist_ok=True)
            out_name = f"gradcam_{uuid.uuid4().hex[:8]}_{os.path.splitext(base_name)[0]}.png"
            out_path = os.path.join(save_dir, out_name)
            Image.fromarray(heatmap_rgb).save(out_path)
            return out_name
        except Exception:
            return None
        finally:
            handle.remove()

    def predict(self, image_path, generate_gradcam=True):
        """
        Predict disease from a leaf image (with optional Grad-CAM explainability map).
        """
        if not self._model_available:
            return {
                'error': self._load_error or 'Model not available',
                'predicted_class': None,
                'confidence': 0,
            }

        if not os.path.exists(image_path):
            return {
                'error': f'Image file not found: {image_path}',
                'predicted_class': None,
                'confidence': 0,
            }

        try:
            # Load and preprocess image
            image = Image.open(image_path).convert('RGB')
            input_tensor = self.transform(image).unsqueeze(0).to(self.device)

            # Run inference
            with torch.no_grad():
                outputs = self.model(input_tensor)
                probabilities = torch.softmax(outputs, dim=1)[0]

            # Get top predictions
            top_k = min(5, len(self.class_names))
            top_probs, top_indices = probabilities.topk(top_k)

            predicted_idx = top_indices[0].item()
            predicted_class = self.class_names[predicted_idx]
            confidence = top_probs[0].item()

            gradcam_filename = None
            if generate_gradcam:
                gradcam_filename = self._generate_gradcam(
                    image, input_tensor, predicted_idx,
                    os.path.dirname(image_path), os.path.basename(image_path)
                )

            # Parse class name
            is_healthy = 'Healthy' in predicted_class or 'healthy' in predicted_class
            crop_type = predicted_class.split('_')[0]
            disease_name = predicted_class.replace(f'{crop_type}_', '').replace('_', ' ')

            top_predictions = [
                {
                    'class': self.class_names[top_indices[i].item()],
                    'confidence': round(top_probs[i].item(), 4),
                    'confidence_pct': round(top_probs[i].item() * 100, 2),
                }
                for i in range(top_k)
            ]

            return {
                'predicted_class': predicted_class,
                'confidence': round(confidence, 4),
                'confidence_pct': round(confidence * 100, 2),
                'is_healthy': is_healthy,
                'is_uncertain': confidence < CONFIDENCE_THRESHOLD,
                'crop_type': crop_type,
                'disease_name': disease_name,
                'top_predictions': top_predictions,
                'gradcam_filename': gradcam_filename,
                'image_size': image.size,
                'model_type': 'MobileNetV2 (Transfer Learning)',
                'source': 'Deep Learning (CNN)',
            }

        except Exception as e:
            return {
                'error': f'Prediction failed: {str(e)}',
                'predicted_class': None,
                'confidence': 0,
            }

    def get_model_info(self):
        """Get model information and metadata."""
        if not self._model_available:
            return {
                'available': False,
                'error': self._load_error,
            }

        info = {
            'available': True,
            'model_type': 'MobileNetV2',
            'framework': 'PyTorch',
            'num_classes': len(self.class_names),
            'class_names': self.class_names,
            'image_size': IMAGE_SIZE,
            'device': str(self.device),
        }

        if self.metadata:
            eval_data = self.metadata.get('evaluation', {})
            info.update({
                'test_accuracy': eval_data.get('test_accuracy_pct', 'N/A'),
                'trained_at': self.metadata.get('trained_at', 'Unknown'),
                'training_dataset': self.metadata.get('training', {}).get('dataset', 'Unknown'),
                'total_images': self.metadata.get('training', {}).get('total_images', 'Unknown'),
            })

        return info


# Module-level singleton accessor
_predictor = None

def get_disease_predictor():
    """Get or create the DiseasePredictor singleton."""
    global _predictor
    if _predictor is None:
        _predictor = DiseasePredictor()
    return _predictor
