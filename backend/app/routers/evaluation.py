from fastapi import APIRouter
from typing import Dict, Any, List

router = APIRouter(prefix="/evaluation", tags=["Evaluation"])

# Data matching Chapter 5: Results and Discussion
BENCHMARK_RESULTS = {
    "table_5_1_performance_results": {
        "priority_classification_accuracy": 93.4,
        "precision": 92.8,
        "recall": 91.9,
        "f1_score": 92.3,
        "response_time_improvement": 38.6,
        "duplicate_report_detection_accuracy": 89.7
    },
    "experiment_2_classification_accuracy": {
        "life_line": 93.4,
        "traditional_triage_baseline": 65.0,
        "improvement_percentage_points": 28.4,
        "note": "Traditional accuracy (65%) is an estimated baseline from manual call-center triage."
    },
    "experiment_3_rescue_response_time": {
        "traditional_baseline": 100.0,
        "life_line": 61.4,
        "relative_reduction_percentage": 38.6,
        "contributing_factors": [
            "Automated verification removes delay of manual phone confirmation",
            "Duplicate removal eliminates redundant team dispatches to the same scene",
            "Geospatial dispatch engine selects nearest team and safe route without manual delays"
        ]
    },
    "scenarios_evaluated": [
        {
            "name": "Flood Scenario",
            "description": "Rising river water submerging roads, families stranded on rooftops, cut off bridges.",
            "test_cases": 85,
            "accuracy": 94.1,
            "duplicate_detection": 90.6
        },
        {
            "name": "Fire Scenario",
            "description": "Industrial warehouse blazes, toxic smoke plumes, nearby residential evacuation.",
            "test_cases": 92,
            "accuracy": 93.5,
            "duplicate_detection": 89.1
        },
        {
            "name": "Earthquake Scenario",
            "description": "Multi-story building collapse, rubble debris, trapped casualties, road fissures.",
            "test_cases": 78,
            "accuracy": 92.3,
            "duplicate_detection": 88.5
        }
    ],
    "table_5_2_capability_comparison": [
        {"method": "Beeravelly [?]", "year": 2024, "verification": "Vision only", "dispatch_opt": "No", "offline": "No"},
        {"method": "Öcal and Torun [?]", "year": 2025, "verification": "No", "dispatch_opt": "Edge AI", "offline": "No"},
        {"method": "Pu et al. [?]", "year": 2025, "verification": "No", "dispatch_opt": "Yes", "offline": "No"},
        {"method": "Alappat [?]", "year": 2026, "verification": "Text only", "dispatch_opt": "No", "offline": "No"},
        {"method": "Proposed (Life Line)", "year": 2026, "verification": "Multimodal (Text + Vision + Speech)", "dispatch_opt": "Yes", "offline": "Yes (SMS/local)"}
    ]
}

@router.get("/metrics")
def get_evaluation_metrics() -> Dict[str, Any]:
    """Returns official evaluation results from Chapter 5 of the project report."""
    return BENCHMARK_RESULTS
