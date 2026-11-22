import logging
from typing import Dict, Any

logger = logging.getLogger("lifeline.priority_classifier")

class PriorityClassifier:
    """Classifies verified incidents into 5 priority levels based on report metrics."""

    SEVERITY_BY_TYPE = {
        "earthquake": 0.85,
        "building_collapse": 0.90,
        "fire": 0.80,
        "flood": 0.75,
        "landslide": 0.70,
        "medical_emergency": 0.65,
        "general_emergency": 0.40
    }

    def compute_priority(
        self,
        disaster_type: str,
        damage_score: float = 0.5,
        victims_count: int = 0,
        trapped_count: int = 0,
        has_injuries: bool = False,
        accessibility_status: str = "open",
        nlp_urgency_score: float = 0.3
    ) -> Dict[str, Any]:
        """Calculates 5-level priority score and label."""
        # 1. Base hazard severity
        base_severity = self.SEVERITY_BY_TYPE.get(disaster_type.lower(), 0.5)
        # Blend with visual damage score
        severity_score = (base_severity * 0.6) + (damage_score * 0.4)

        # 2. Victims score
        if victims_count == 0:
            victim_score = 0.05
        elif victims_count <= 2:
            victim_score = 0.25
        elif victims_count <= 5:
            victim_score = 0.50
        elif victims_count <= 15:
            victim_score = 0.75
        else:
            victim_score = 1.0

        # Trapped bonus
        trapped_bonus = min(0.35, trapped_count * 0.10)

        # 3. Medical Urgency
        medical_score = 0.35 if has_injuries else 0.05
        medical_score = max(medical_score, nlp_urgency_score * 0.4)

        # 4. Accessibility difficulty
        access_score = 0.0
        if accessibility_status == "partially_blocked":
            access_score = 0.10
        elif accessibility_status == "cut_off":
            access_score = 0.25

        # Weighted composite priority metric
        # Weights: Severity (35%), Victims & Trapped (35%), Medical (20%), Accessibility (10%)
        composite = (
            (0.35 * severity_score) +
            (0.35 * min(1.0, victim_score + trapped_bonus)) +
            (0.20 * medical_score) +
            (0.10 * access_score)
        )
        composite = min(1.0, max(0.05, composite))

        # Assign 5-Level Priority (1=Least risky, 5=Most critical)
        if composite >= 0.80 or trapped_count >= 5 or (victims_count >= 10 and has_injuries):
            priority_level = 5
            label = "Level 5 - Critical / Catastrophic"
            action_code = "RED_IMMEDIATE_AIR_GROUND_DISPATCH"
        elif composite >= 0.62 or victims_count >= 4 or trapped_count > 0:
            priority_level = 4
            label = "Level 4 - High / Severe"
            action_code = "ORANGE_TACTICAL_TEAM_DEPLOYMENT"
        elif composite >= 0.42 or victims_count > 0 or has_injuries:
            priority_level = 3
            label = "Level 3 - Significant"
            action_code = "YELLOW_LOCAL_STATION_DISPATCH"
        elif composite >= 0.25:
            priority_level = 2
            label = "Level 2 - Moderate"
            action_code = "BLUE_CONTAINMENT_INVESTIGATION"
        else:
            priority_level = 1
            label = "Level 1 - Low / Advisory"
            action_code = "GREEN_MONITOR_COMMUNITY_ADVISORY"

        return {
            "priority_level": priority_level,
            "label": label,
            "composite_score": round(composite, 4),
            "severity_score": round(severity_score, 4),
            "victim_score": round(victim_score, 4),
            "trapped_bonus": round(trapped_bonus, 4),
            "medical_score": round(medical_score, 4),
            "access_score": round(access_score, 4),
            "action_code": action_code
        }

priority_classifier = PriorityClassifier()
