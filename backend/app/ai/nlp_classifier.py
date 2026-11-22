import re
import math
from typing import Dict, Any, Tuple
from collections import Counter

DISASTER_KEYWORDS = {
    "flood": [
        "flood", "flooding", "water", "river", "drowning", "submerged", "dam", "overflow",
        "stranded", "boat", "inundated", "deluge", "waterlogging", "current", "drainage"
    ],
    "fire": [
        "fire", "blaze", "smoke", "flames", "burning", "explosion", "gas leak", "chemical",
        "spark", "burnt", "wildfire", "inferno", "suffocation", "toxic"
    ],
    "earthquake": [
        "earthquake", "tremor", "quake", "aftershock", "ground shaking", "fault", "epicenter",
        "cracked", "fissure", "collapsed", "shook", "vibration"
    ],
    "building_collapse": [
        "collapse", "rubble", "debris", "trapped under", "structural damage", "slab", "crushed",
        "buried", "beam", "concrete", "fallen wall", "ruins"
    ],
    "landslide": [
        "landslide", "mudslide", "rockfall", "mud", "debris flow", "hillside", "slope collapse",
        "blocked highway", "erosion"
    ],
    "medical_emergency": [
        "unconscious", "bleeding", "cardiac", "stroke", "severe injury", "pregnant", "critical",
        "oxygen", "ambulance", "casualty", "burns", "fracture", "hypothermia"
    ]
}

URGENCY_KEYWORDS = [
    "critical", "trapped", "dying", "urgent", "immediate", "bleeding", "unconscious",
    "children", "baby", "elderly", "suffocating", "help immediately", "sos"
]

class NLPDisasterClassifier:
    """Disaster NLP classifier for type prediction, entity extraction, and text similarity."""
    
    def __init__(self):
        self.disaster_types = list(DISASTER_KEYWORDS.keys())

    def classify_text(self, text: str) -> Dict[str, Any]:
        """Classify disaster type, severity score, and extract victim counts from text."""
        clean_text = text.lower()
        scores = {dtype: 0.05 for dtype in self.disaster_types}
        
        # Word counts
        words = re.findall(r'\b\w+\b', clean_text)
        total_words = max(len(words), 1)

        for dtype, keywords in DISASTER_KEYWORDS.items():
            for kw in keywords:
                if kw in clean_text:
                    scores[dtype] += 1.5 if kw == dtype else 0.8
        
        # Normalise softmax-like
        max_type = max(scores, key=scores.get)
        total_score = sum(scores.values())
        confidence = min(0.99, max(0.55, scores[max_type] / max(total_score, 0.001) * 1.5))
        
        # If no explicit disaster keywords matched, default to general emergency
        if scores[max_type] <= 0.1:
            max_type = "general_emergency"
            confidence = 0.50

        # Extract victim numbers if present
        victim_matches = re.findall(r'(\d+)\s*(?:people|persons|victims|injured|trapped|dead)', clean_text)
        extracted_victims = 0
        if victim_matches:
            extracted_victims = max(int(m) for m in victim_matches)

        # Check urgency keywords
        urgency_score = 0.3
        for kw in URGENCY_KEYWORDS:
            if kw in clean_text:
                urgency_score = min(1.0, urgency_score + 0.2)

        return {
            "disaster_type": max_type,
            "confidence": round(confidence, 4),
            "all_scores": {k: round(v, 3) for k, v in scores.items()},
            "urgency_score": round(urgency_score, 3),
            "extracted_victims": extracted_victims
        }

    @staticmethod
    def compute_text_similarity(text1: str, text2: str) -> float:
        """Compute cosine similarity between two texts using word token frequencies."""
        if not text1 or not text2:
            return 0.0
        
        words1 = re.findall(r'\b\w+\b', text1.lower())
        words2 = re.findall(r'\b\w+\b', text2.lower())
        
        if not words1 or not words2:
            return 0.0
            
        counter1 = Counter(words1)
        counter2 = Counter(words2)
        
        all_words = set(counter1.keys()).union(set(counter2.keys()))
        
        dot_product = sum(counter1[w] * counter2[w] for w in all_words)
        mag1 = math.sqrt(sum(c * c for c in counter1.values()))
        mag2 = math.sqrt(sum(c * c for c in counter2.values()))
        
        if mag1 == 0 or mag2 == 0:
            return 0.0
            
        return max(0.0, min(1.0, dot_product / (mag1 * mag2)))

nlp_classifier = NLPDisasterClassifier()
