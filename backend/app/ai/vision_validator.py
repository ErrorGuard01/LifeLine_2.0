import logging
import os
from typing import Dict, Any, List
import numpy as np
from PIL import Image

try:
    import cv2
except ImportError:
    cv2 = None

logger = logging.getLogger("lifeline.vision")

WEIGHTS_DIR = os.path.join(os.path.dirname(__file__), "weights")
AUTH_PT_PATH = os.path.join(WEIGHTS_DIR, "crisismmd_vision_authenticity.pt")
DMG_PT_PATH = os.path.join(WEIGHTS_DIR, "crisismmd_vision_damage.pt")

DISASTER_CLASSES = ["fire", "smoke", "flood_water", "collapsed_structure", "damaged_road", "stranded_person"]
DAMAGE_LABELS = ["little_or_no_damage", "mild_damage", "severe_damage"]
DAMAGE_SCORE_MAP = {0: 0.22, 1: 0.58, 2: 0.90}


class VisionValidator:
    """MobileNetV3-Small CrisisMMD vision validator + OpenCV hazard masks & perceptual hash."""

    def __init__(self):
        self.classes = DISASTER_CLASSES
        self._torch = None
        self._transform = None
        self._auth_model = None
        self._dmg_model = None
        self.models_loaded = False
        self._load_models()

    def _load_models(self):
        if not (os.path.exists(AUTH_PT_PATH) and os.path.exists(DMG_PT_PATH)):
            return
        try:
            import torch
            import torch.nn as nn
            from torchvision import models, transforms

            def build_mobilenet(num_classes: int, ckpt_path: str):
                m = models.mobilenet_v3_small(weights=None)
                in_feats = m.classifier[3].in_features
                m.classifier[3] = nn.Linear(in_feats, num_classes)
                state = torch.load(ckpt_path, map_location="cpu", weights_only=True)
                m.load_state_dict(state)
                m.eval()
                return m

            self._auth_model = build_mobilenet(2, AUTH_PT_PATH)
            self._dmg_model = build_mobilenet(3, DMG_PT_PATH)
            self._torch = torch
            self._transform = transforms.Compose([
                transforms.Resize((224, 224)),
                transforms.ToTensor(),
                transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
            ])
            self.models_loaded = True
            logger.info("Loaded MobileNetV3-Small CrisisMMD authenticity & damage checkpoints.")
        except Exception as exc:
            self.models_loaded = False
            logger.warning(f"MobileNetV3 weights unavailable ({exc}); using OpenCV heuristic fallback.")

    def _compute_fingerprint(self, image_path: str) -> str:
        try:
            if cv2 is not None:
                gray = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
                if gray is not None:
                    resized = cv2.resize(gray, (16, 16))
                    diff = resized > resized.mean()
                    return "".join("1" if b else "0" for b in diff.flatten())
            with Image.open(image_path) as im:
                g = np.array(im.convert("L").resize((16, 16)))
                diff = g > g.mean()
                return "".join("1" if b else "0" for b in diff.flatten())
        except Exception:
            return ""

    def _opencv_hazard_hints(self, image_path: str) -> Dict[str, Any]:
        if cv2 is None:
            return {"primary_hazard": "general_emergency", "damage_score": 0.45, "detected_objects": []}
        img = cv2.imread(image_path)
        if img is None:
            return {"primary_hazard": "none", "damage_score": 0.0, "detected_objects": []}
        h, w, _ = img.shape
        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
        fire_ratio = float(np.sum(cv2.inRange(hsv, np.array([0, 120, 120]), np.array([22, 255, 255])) > 0)) / (h * w)
        water_ratio = float(np.sum(cv2.inRange(hsv, np.array([85, 45, 45]), np.array([135, 255, 255])) > 0)) / (h * w)
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        edge_density = float(np.sum(cv2.Canny(gray, 50, 150) > 0)) / (h * w)

        objs: List[Dict[str, Any]] = []
        if fire_ratio > 0.06:
            hz, dmg = "fire", min(0.95, 0.50 + fire_ratio * 2.5)
            objs.append({"class_name": "fire", "confidence": round(min(0.95, 0.65 + fire_ratio * 2), 3),
                         "bbox": [int(w * 0.2), int(h * 0.2), int(w * 0.6), int(h * 0.5)]})
        elif water_ratio > 0.14:
            hz, dmg = "flood_water", min(0.92, 0.45 + water_ratio * 2.0)
            objs.append({"class_name": "flood_water", "confidence": round(min(0.94, 0.70 + water_ratio), 3),
                         "bbox": [0, int(h * 0.4), w, int(h * 0.6)]})
        elif edge_density > 0.14:
            hz, dmg = "collapsed_structure", min(0.90, 0.40 + edge_density * 2.2)
            objs.append({"class_name": "collapsed_structure", "confidence": round(min(0.90, 0.68 + edge_density), 3),
                         "bbox": [int(w * 0.1), int(h * 0.25), int(w * 0.8), int(h * 0.65)]})
        else:
            hz, dmg = "structural_damage", 0.35
        return {"primary_hazard": hz, "damage_score": round(dmg, 3), "detected_objects": objs}

    def analyze_image(self, image_path: str) -> Dict[str, Any]:
        """Validate image authenticity and damage using MobileNetV3-Small checkpoints + OpenCV hints."""
        if not image_path or not os.path.exists(image_path):
            return {
                "is_disaster_detected": False,
                "is_authentic": False,
                "damage_score": 0.0,
                "damage_label": "none",
                "confidence": 0.0,
                "detected_objects": [],
                "primary_hazard": "none",
                "image_fingerprint": "",
                "engine": "none",
            }

        fingerprint = self._compute_fingerprint(image_path)
        hints = self._opencv_hazard_hints(image_path)

        if self.models_loaded and self._torch is not None:
            try:
                with Image.open(image_path) as im:
                    rgb = im.convert("RGB")
                tensor = self._transform(rgb).unsqueeze(0)
                with self._torch.inference_mode():
                    auth_probs = self._torch.softmax(self._auth_model(tensor)[0], dim=0)
                    dmg_probs = self._torch.softmax(self._dmg_model(tensor)[0], dim=0)

                auth_score = float(auth_probs[1])
                dmg_idx = int(dmg_probs.argmax())
                dmg_conf = float(dmg_probs[dmg_idx])
                dmg_score = round(sum(float(dmg_probs[k]) * DAMAGE_SCORE_MAP[k] for k in range(3)), 3)
                is_authentic = auth_score >= 0.45

                return {
                    "is_disaster_detected": is_authentic and dmg_score >= 0.35,
                    "is_authentic": is_authentic,
                    "authenticity_score": round(auth_score, 4),
                    "damage_score": dmg_score,
                    "damage_label": DAMAGE_LABELS[dmg_idx],
                    "damage_confidence": round(dmg_conf, 4),
                    "confidence": round(max(auth_score, dmg_conf * 0.85), 4),
                    "detected_objects": hints["detected_objects"],
                    "primary_hazard": hints["primary_hazard"] if is_authentic else "non_disaster",
                    "image_fingerprint": fingerprint,
                    "engine": "mobilenetv3+opencv",
                }
            except Exception as exc:
                logger.warning(f"MobileNetV3 inference error ({exc}); falling back to OpenCV hints.")

        # Safe OpenCV fallback
        dmg = hints["damage_score"]
        return {
            "is_disaster_detected": dmg > 0.42,
            "is_authentic": dmg > 0.35,
            "authenticity_score": round(min(0.85, max(0.30, dmg)), 4),
            "damage_score": dmg,
            "damage_label": "severe_damage" if dmg >= 0.72 else "mild_damage" if dmg >= 0.45 else "little_or_no_damage",
            "confidence": round(min(0.90, max(0.40, dmg)), 4),
            "detected_objects": hints["detected_objects"],
            "primary_hazard": hints["primary_hazard"],
            "image_fingerprint": fingerprint,
            "engine": "opencv-heuristic",
        }

    @staticmethod
    def compute_image_similarity(fp1: str, fp2: str) -> float:
        """Compute Hamming similarity between two image perceptual fingerprints."""
        if not fp1 or not fp2 or len(fp1) != len(fp2):
            return 0.0
        matches = sum(c1 == c2 for c1, c2 in zip(fp1, fp2))
        return round(matches / len(fp1), 4)


vision_validator = VisionValidator()
