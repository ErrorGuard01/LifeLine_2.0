import logging
import math
import os
import re
from collections import Counter
from typing import Dict, Any

logger = logging.getLogger("lifeline.nlp")

WEIGHTS_DIR = os.path.join(os.path.dirname(__file__), "weights")
MODEL_PATH = os.path.join(WEIGHTS_DIR, "crisismmd_model.pkl")
VECTORIZER_PATH = os.path.join(WEIGHTS_DIR, "crisismmd_vectorizer.pkl")

DISASTER_KEYWORDS = {
    "flood": [
        "flood", "flooding", "water", "river", "drowning", "submerged", "dam", "overflow",
        "stranded", "boat", "inundated", "deluge", "waterlogging", "current", "drainage",
        # Hinglish / regional cues
        "baadh", "badh", "paani", "pani", "doob", "dub", "nadi", "jalbharav", "baha",
    ],
    "fire": [
        "fire", "blaze", "smoke", "flames", "burning", "explosion", "gas leak", "chemical",
        "spark", "burnt", "wildfire", "inferno", "suffocation", "toxic",
        # Hinglish / regional cues
        "aag", "dhua", "jal raha", "dhamaka", "visphot", "gas",
    ],
    "earthquake": [
        "earthquake", "tremor", "quake", "aftershock", "ground shaking", "fault", "epicenter",
        "cracked", "fissure", "shook", "vibration",
        # Hinglish / regional cues
        "bhukamp", "jhatka", "zameen", "hil",
    ],
    "building_collapse": [
        "collapse", "collapsed", "rubble", "debris", "trapped under", "structural damage",
        "slab", "crushed", "buried", "beam", "concrete", "fallen wall", "ruins",
        # Hinglish / regional cues
        "malba", "gir gaya", "gira", "dab", "imarat", "deewar", "chhat",
    ],
    "landslide": [
        "landslide", "mudslide", "rockfall", "mud", "debris flow", "hillside", "slope collapse",
        "blocked highway", "erosion", "bhuskhalan", "chattan",
    ],
    "medical_emergency": [
        "unconscious", "bleeding", "cardiac", "heart attack", "stroke", "severe injury",
        "pregnant", "critical", "oxygen", "ambulance", "casualty", "burns", "fracture",
        "hypothermia", "injured",
        # Hinglish / regional cues
        "khoon", "ghayal", "behosh", "dawai", "aspatal", "heart", "mariz", "chot",
    ],
}

URGENCY_KEYWORDS = [
    "critical", "trapped", "dying", "urgent", "immediate", "bleeding", "unconscious",
    "children", "baby", "elderly", "suffocating", "help immediately", "sos", "screaming",
    # Hinglish / regional cues
    "bachao", "madad", "jaldi", "phase", "fanse", "mar", "bacche", "bujurg",
]

PRANK_PHRASES = [
    "just testing", "test 123", "fake report", "prank", "just joking", "for fun",
    "test report", "dummy report", "ignore this", "nothing happening", "pizza order",
    "order pizza", "party time", "movie ticket", "testing app", "testing api",
]

CRISISMMS_MAP = {
    "Earthquake": "earthquake",
    "Fire": "fire",
    "Flood": "flood",
    "Infrastructure Damage": "building_collapse",
    "Medical": "medical_emergency",
    "General Disaster Alert": "general_emergency",
    "Humanitarian Assistance": "general_emergency",
    "Rescue & Relief": "general_emergency",
}


class NLPDisasterClassifier:
    """Hybrid CrisisMMD v2.0 soft-voting NLP ensemble + multilingual keyword & entity extractor."""

    def __init__(self):
        self.disaster_types = list(DISASTER_KEYWORDS.keys())
        self._model = None
        self._vectorizer = None
        self.model_loaded = False
        self._load_error = None
        self._load_weights()

    def _load_weights(self):
        if os.path.exists(MODEL_PATH) and os.path.exists(VECTORIZER_PATH):
            try:
                import joblib
                self._vectorizer = joblib.load(VECTORIZER_PATH)
                self._model = joblib.load(MODEL_PATH)
                self.model_loaded = True
                logger.info("Loaded real CrisisMMD v2.0 NLP ensemble weights from disk.")
            except Exception as exc:
                self._load_error = str(exc)
                self.model_loaded = False
                logger.warning(f"Failed to load CrisisMMD NLP weights ({exc}); using keyword fallback.")

    def classify_text(self, text: str) -> Dict[str, Any]:
        """Classify disaster type, extract victim counts, detect prank signals, and compute urgency."""
        clean_text = (text or "").strip().lower()
        scores = {dtype: 0.0 for dtype in self.disaster_types}

        # 1. Keyword/Hinglish signal extraction
        kw_hits = 0
        for dtype, keywords in DISASTER_KEYWORDS.items():
            for kw in keywords:
                pattern = r"\b" + re.escape(kw) + r"\b" if " " not in kw else re.escape(kw)
                if re.search(pattern, clean_text):
                    scores[dtype] += 1.5 if kw == dtype else 0.8
                    kw_hits += 1

        # 2. Prank / test intent analysis (stronger than naive single-keyword bypass)
        prank_hits = sum(1 for p in PRANK_PHRASES if p in clean_text)
        has_victim_context = bool(re.search(
            r"\b(\d+\s*(?:people|persons|victims|injured|trapped|dead|families|kids|children)|help|rescue|bachao|madad|trapped|fanse|screaming|ambulance|urgent)\b",
            clean_text,
        ))
        is_prank_signal = prank_hits > 0 and not has_victim_context and kw_hits <= 1

        # 3. CrisisMMD v2.0 Ensemble Inference (when weights are loaded)
        ml_type = None
        ml_conf = 0.0
        ml_label_raw = None
        if self.model_loaded and clean_text:
            try:
                vec = self._vectorizer.transform([clean_text])
                probs = self._model.predict_proba(vec)[0]
                classes = list(self._model.classes_)
                best_idx = int(probs.argmax())
                ml_label_raw = str(classes[best_idx])
                ml_conf = float(probs[best_idx])
                ml_type = CRISISMMS_MAP.get(ml_label_raw, "general_emergency")
                # Blend ML probability distribution into scores when not a clear prank
                if not is_prank_signal:
                    for cls_name, p in zip(classes, probs):
                        mapped = CRISISMMS_MAP.get(str(cls_name))
                        if mapped in scores:
                            scores[mapped] += float(p) * 2.2
            except Exception as exc:
                logger.debug(f"CrisisMMD inference fallback triggered: {exc}")

        # 4. Combine decision honestly
        max_type = max(scores, key=scores.get) if scores else "general_emergency"
        max_score = scores.get(max_type, 0.0)

        if is_prank_signal:
            final_type = "general_emergency"
            confidence = 0.18
            engine = "crisismmd-ensemble+prank-guard" if self.model_loaded else "keyword+prank-guard"
        elif kw_hits == 0 and (not ml_type or ml_conf < 0.30):
            final_type = "general_emergency"
            confidence = round(max(0.25, ml_conf), 4) if ml_type else 0.30
            engine = "crisismmd-ensemble" if self.model_loaded else "keyword-fallback"
        elif kw_hits > 0 and (ml_type is None or max_score >= 0.8):
            final_type = max_type
            total_pos = sum(v for v in scores.values() if v > 0) or 1.0
            kw_conf = min(0.95, max(0.55, (max_score / total_pos) * 1.15))
            confidence = max(kw_conf, ml_conf * 0.95) if ml_type == final_type else kw_conf
            engine = "crisismmd-ensemble+lexicon" if self.model_loaded else "keyword-lexicon"
        else:
            final_type = ml_type or max_type
            confidence = min(0.96, max(0.45, ml_conf))
            engine = "crisismmd-ensemble" if self.model_loaded else "keyword-fallback"

        # 5. Victim extraction (English + Hinglish cues)
        victim_matches = re.findall(
            r"(\d+)\s*(?:people|persons|victims|injured|trapped|dead|families|log|ghayal|fanse)",
            clean_text,
        )
        extracted_victims = max((int(m) for m in victim_matches), default=0)

        # 6. Urgency score
        urgency_score = 0.20 if is_prank_signal else 0.30
        for kw in URGENCY_KEYWORDS:
            if kw in clean_text:
                urgency_score = min(1.0, urgency_score + 0.18)

        return {
            "disaster_type": final_type,
            "confidence": round(min(0.98, max(0.10, confidence)), 4),
            "all_scores": {k: round(v, 3) for k, v in scores.items()},
            "urgency_score": round(urgency_score, 3),
            "extracted_victims": extracted_victims,
            "is_prank_signal": is_prank_signal,
            "has_keyword_cue": kw_hits > 0,
            "ml_label": ml_label_raw,
            "ml_confidence": round(ml_conf, 4) if ml_label_raw else 0.0,
            "engine": engine,
        }

    @staticmethod
    def compute_text_similarity(text1: str, text2: str) -> float:
        """Compute cosine similarity between two texts using word token frequencies."""
        if not text1 or not text2:
            return 0.0
        words1 = re.findall(r"\b\w+\b", text1.lower())
        words2 = re.findall(r"\b\w+\b", text2.lower())
        if not words1 or not words2:
            return 0.0
        c1, c2 = Counter(words1), Counter(words2)
        all_words = set(c1.keys()).union(c2.keys())
        dot = sum(c1[w] * c2[w] for w in all_words)
        mag1 = math.sqrt(sum(v * v for v in c1.values()))
        mag2 = math.sqrt(sum(v * v for v in c2.values()))
        if mag1 == 0 or mag2 == 0:
            return 0.0
        return max(0.0, min(1.0, dot / (mag1 * mag2)))


nlp_classifier = NLPDisasterClassifier()
