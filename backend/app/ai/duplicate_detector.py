import math
import logging
from typing import Dict, Any, List, Optional, Tuple
from backend.app.core.config import settings
from backend.app.ai.nlp_classifier import nlp_classifier
from backend.app.ai.vision_validator import vision_validator

logger = logging.getLogger("lifeline.duplicate_detector")

def haversine_distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate the great circle distance between two points on the earth in km."""
    R = 6371.0 # Earth radius in kilometers
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (math.sin(dlat / 2.0) ** 2 +
         math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) *
         math.sin(dlon / 2.0) ** 2)
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return R * c

class DuplicateDetector:
    """Implements Equation 3.1: S = alpha * T + beta * I + gamma * G."""

    def __init__(
        self,
        alpha: float = settings.ALPHA_TEXT,
        beta: float = settings.BETA_IMAGE,
        gamma: float = settings.GAMMA_GEO,
        threshold: float = settings.DUPLICATE_SIMILARITY_THRESHOLD,
        max_geo_radius_km: float = settings.GEO_MAX_RADIUS_KM
    ):
        self.alpha = alpha
        self.beta = beta
        self.gamma = gamma
        self.threshold = threshold
        self.max_geo_radius_km = max_geo_radius_km

    def compute_geographic_similarity(self, lat1: float, lon1: float, lat2: float, lon2: float) -> Tuple[float, float]:
        """Compute geographic proximity similarity G in [0, 1] and distance in km."""
        dist_km = haversine_distance_km(lat1, lon1, lat2, lon2)
        if dist_km >= self.max_geo_radius_km:
            return 0.0, dist_km
        g_sim = max(0.0, 1.0 - (dist_km / self.max_geo_radius_km))
        return round(g_sim, 4), round(dist_km, 3)

    def evaluate_duplicate(
        self,
        new_report: Dict[str, Any],
        existing_incident: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Compute composite similarity score S between new report and existing incident."""
        # 1. Text Similarity T
        text1 = (new_report.get("description", "") + " " + new_report.get("transcribed_text", "")).strip()
        text2 = (existing_incident.get("title", "") + " " + existing_incident.get("disaster_type", "") + " " + (existing_incident.get("description") or "")).strip()
        T = nlp_classifier.compute_text_similarity(text1, text2)

        # 2. Image Similarity I
        fp1 = new_report.get("image_fingerprint", "")
        fp2 = existing_incident.get("image_fingerprint", "")
        if fp1 and fp2:
            I = vision_validator.compute_image_similarity(fp1, fp2)
        else:
            # If one or both reports lack an image, dynamically reallocate weight to text and geo
            I = 0.5 if new_report.get("disaster_type") == existing_incident.get("disaster_type") else 0.2

        # 3. Geographic Similarity G
        lat1, lon1 = new_report.get("latitude", 0.0), new_report.get("longitude", 0.0)
        lat2, lon2 = existing_incident.get("latitude", 0.0), existing_incident.get("longitude", 0.0)
        G, dist_km = self.compute_geographic_similarity(lat1, lon1, lat2, lon2)

        # Composite Similarity Score Equation 3.1: S = alpha*T + beta*I + gamma*G
        S = (self.alpha * T) + (self.beta * I) + (self.gamma * G)
        is_dup = S >= self.threshold

        return {
            "composite_score": round(S, 4),
            "text_similarity": round(T, 4),
            "image_similarity": round(I, 4),
            "geo_similarity": round(G, 4),
            "distance_km": dist_km,
            "is_duplicate": is_dup,
            "threshold": self.threshold,
            "weights": {"alpha": self.alpha, "beta": self.beta, "gamma": self.gamma}
        }

    def find_best_incident_match(
        self,
        new_report: Dict[str, Any],
        existing_incidents: List[Dict[str, Any]]
    ) -> Optional[Dict[str, Any]]:
        """Find the matching incident with the highest similarity exceeding the threshold."""
        best_match = None
        highest_score = -1.0

        for inc in existing_incidents:
            eval_res = self.evaluate_duplicate(new_report, inc)
            if eval_res["is_duplicate"] and eval_res["composite_score"] > highest_score:
                highest_score = eval_res["composite_score"]
                best_match = {
                    "incident_id": inc["id"],
                    "incident": inc,
                    "evaluation": eval_res
                }

        return best_match

duplicate_detector = DuplicateDetector()
