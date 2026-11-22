import logging
from typing import Dict, Any, Optional
from backend.app.core.config import settings

logger = logging.getLogger("lifeline.verification_gate")

class MultimodalVerificationGate:
    """Multimodal confidence fusion and gating mechanism."""

    def __init__(self, threshold: float = settings.VERIFICATION_CONFIDENCE_THRESHOLD):
        self.threshold = threshold

    def evaluate_verification(
        self,
        nlp_res: Dict[str, Any],
        vision_res: Optional[Dict[str, Any]] = None,
        speech_res: Optional[Dict[str, Any]] = None,
        has_gps: bool = True
    ) -> Dict[str, Any]:
        """Merge confidence scores across modalities with multi-evidence synergy bonus."""
        active_modalities = 0
        total_weight = 0.0
        weighted_sum = 0.0

        # Modality 1: Text NLP
        text_conf = nlp_res.get("confidence", 0.5)
        weighted_sum += text_conf * 1.0
        total_weight += 1.0
        active_modalities += 1

        # Modality 2: Image YOLO
        has_image = vision_res is not None and vision_res.get("damage_score", 0.0) > 0.0
        if has_image:
            img_conf = vision_res.get("confidence", 0.6)
            weighted_sum += img_conf * 1.2
            total_weight += 1.2
            active_modalities += 1

        # Modality 3: Audio / Whisper Speech
        has_audio = speech_res is not None and speech_res.get("success", False)
        if has_audio:
            aud_conf = speech_res.get("confidence", 0.7)
            weighted_sum += aud_conf * 1.0
            total_weight += 1.0
            active_modalities += 1

        # Base fused confidence
        base_confidence = weighted_sum / total_weight

        # Multi-evidence synergy bonus (Section 3.2.3: reports with >1 modality have higher confidence)
        synergy_bonus = 0.0
        if active_modalities >= 3:
            synergy_bonus = 0.12
        elif active_modalities == 2:
            synergy_bonus = 0.07

        # Cross-modality agreement check
        # e.g., if text detected fire and image detected fire
        agreement_bonus = 0.0
        if has_image:
            text_type = nlp_res.get("disaster_type", "").lower()
            img_hazard = vision_res.get("primary_hazard", "").lower()
            if (("fire" in text_type and "fire" in img_hazard) or
                ("flood" in text_type and "flood" in img_hazard) or
                ("collapse" in text_type and ("collapse" in img_hazard or "debris" in img_hazard))):
                agreement_bonus = 0.08

        # Location credibility factor
        gps_factor = 0.05 if has_gps else -0.15

        fused_confidence = min(0.99, max(0.10, base_confidence + synergy_bonus + agreement_bonus + gps_factor))
        passes_gate = fused_confidence >= self.threshold

        return {
            "is_verified": passes_gate,
            "fused_confidence": round(fused_confidence, 4),
            "threshold": self.threshold,
            "active_modalities_count": active_modalities,
            "synergy_bonus": round(synergy_bonus, 3),
            "agreement_bonus": round(agreement_bonus, 3),
            "status": "verified" if passes_gate else "flagged_human_review",
            "reason": (
                "Multimodal verification passed with high confidence."
                if passes_gate
                else "Confidence below threshold; queued for operator human review."
            )
        }

verification_gate = MultimodalVerificationGate()
