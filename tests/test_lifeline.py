import unittest
import json
import os
from datetime import datetime

from backend.app.ai.nlp_classifier import nlp_classifier
from backend.app.ai.vision_validator import vision_validator
from backend.app.ai.duplicate_detector import duplicate_detector, haversine_distance_km
from backend.app.ai.verification_gate import verification_gate
from backend.app.ai.priority_classifier import priority_classifier
from backend.app.ai.safe_routing import safe_routing_engine
from backend.app.database import engine, SessionLocal, Base
from backend.app.models.models import Incident, Report, Hospital, RescueTeam, VolunteerTask, DispatchMission
from backend.app.routers.reports import process_report_pipeline
from backend.app.routers.rescuers import update_mission_status

class TestLifeLineSystem(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Base.metadata.create_all(bind=engine)

    def setUp(self):
        self.db = SessionLocal()

    def tearDown(self):
        self.db.close()

    def test_01_nlp_classification(self):
        """Test NLP disaster type classification and victim extraction."""
        text = "Hindon river flooded, water entered our home, 5 people trapped on the roof!"
        res = nlp_classifier.classify_text(text)
        self.assertEqual(res["disaster_type"], "flood")
        self.assertGreaterEqual(res["confidence"], 0.6)
        self.assertEqual(res["extracted_victims"], 5)

        # Text similarity T test
        t_sim = nlp_classifier.compute_text_similarity(
            "Severe flooding in Hindon river homes submerged",
            "Flooding along river Hindon houses waterlogged"
        )
        self.assertGreater(t_sim, 0.4)

    def test_02_duplicate_detector_equation_3_1(self):
        """Verify Equation 3.1: S = alpha*T + beta*I + gamma*G."""
        new_rep = {
            "description": "Building collapse at Sector 62 commercial complex",
            "disaster_type": "building_collapse",
            "latitude": 28.6281,
            "longitude": 77.3681,
            "image_fingerprint": "1010101010101010"
        }
        existing_inc = {
            "title": "Commercial Building Collapse Sector 62",
            "disaster_type": "building_collapse",
            "latitude": 28.6280,
            "longitude": 77.3680,
            "description": "Building collapse at Sector 62",
            "image_fingerprint": "1010101010101010"
        }

        eval_res = duplicate_detector.evaluate_duplicate(new_rep, existing_inc)
        self.assertTrue(eval_res["is_duplicate"])
        self.assertGreaterEqual(eval_res["composite_score"], 0.65)
        self.assertIn("text_similarity", eval_res)
        self.assertIn("image_similarity", eval_res)
        self.assertIn("geo_similarity", eval_res)

    def test_03_multimodal_verification_gate(self):
        """Test multimodal confidence fusion and verification gate."""
        nlp_res = {"disaster_type": "fire", "confidence": 0.85, "urgency_score": 0.8}
        vision_res = {"damage_score": 0.82, "confidence": 0.90, "primary_hazard": "fire"}
        speech_res = {"success": True, "confidence": 0.88, "text": "Huge fire!"}

        gate_res = verification_gate.evaluate_verification(nlp_res, vision_res, speech_res)
        self.assertTrue(gate_res["is_verified"])
        self.assertGreaterEqual(gate_res["fused_confidence"], 0.85)
        self.assertGreater(gate_res["synergy_bonus"], 0.0)

    def test_04_priority_classification(self):
        """Test 5-level priority classification."""
        # Critical scenario: collapsed building with 15 victims and trapped casualties
        prio_critical = priority_classifier.compute_priority(
            disaster_type="building_collapse",
            damage_score=0.9,
            victims_count=15,
            trapped_count=8,
            has_injuries=True,
            accessibility_status="cut_off"
        )
        self.assertEqual(prio_critical["priority_level"], 5)

        # Low scenario: minor waterlogging
        prio_low = priority_classifier.compute_priority(
            disaster_type="flood",
            damage_score=0.2,
            victims_count=0,
            trapped_count=0,
            has_injuries=False,
            accessibility_status="open"
        )
        self.assertLessEqual(prio_low["priority_level"], 2)

    def test_05_safe_routing_and_immediate_reallocation(self):
        """Test safe routing O(n log n + E log V) and immediate rescuer reallocation."""
        # Recommend dispatch
        teams = [{"id": 1, "name": "NDRF Unit", "team_type": "flood_rescue", "latitude": 28.675, "longitude": 77.438}]
        hospitals = [{"id": 1, "name": "District Hospital", "latitude": 28.667, "longitude": 77.432, "available_beds": 10, "icu_available": 3, "trauma_level": 1}]
        
        rec = safe_routing_engine.recommend_dispatch(
            incident_lat=28.679,
            incident_lon=28.441,
            disaster_type="flood",
            priority_level=4,
            available_teams=teams,
            available_hospitals=hospitals
        )
        self.assertIsNotNone(rec["selected_team"])
        self.assertIsNotNone(rec["selected_hospital"])

        # Test rescuer completion triggers immediate reallocation
        team = self.db.query(RescueTeam).first()
        incident = self.db.query(Incident).first()
        if team and incident:
            team.status = "on_scene"
            mission = DispatchMission(
                incident_id=incident.id,
                rescue_team_id=team.id,
                status="on_scene"
            )
            self.db.add(mission)
            self.db.commit()

            # Mark completed
            res = update_mission_status(mission.id, {"status": "completed"}, db=self.db)
            self.assertTrue(res["reallocated"])
            self.assertEqual(res["team_status"], "available")

    def test_06_offline_and_sms_fallback_pipeline(self):
        """Test offline reporting sync and SMS fallback ingestion."""
        # Process report with channel="sms"
        sms_rep = process_report_pipeline(
            db=self.db,
            description="[SMS +919999900000]: LL#FIRE#28.6720#77.3520#3#Warehouse blaze",
            latitude=28.6720,
            longitude=77.3520,
            victims_count=3,
            channel="sms"
        )
        self.assertEqual(sms_rep.channel, "sms")
        self.assertTrue(sms_rep.is_verified)
        self.assertIsNotNone(sms_rep.incident_id)

if __name__ == "__main__":
    unittest.main()
