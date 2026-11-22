import unittest
from fastapi.testclient import TestClient
from backend.app.main import app

class TestLifeLineAPI(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_health(self):
        res = self.client.get("/health")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["status"], "healthy")

    def test_auth_login(self):
        res = self.client.post("/api/auth/login", json={"username": "admin", "password": "lifeline@2026"})
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertTrue(data.get("authenticated"))
        self.assertIn("OFFICER", data.get("badge"))

    def test_stats(self):
        res = self.client.get("/api/stats")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("total_incidents", data)
        self.assertIn("available_units", data)
        self.assertGreaterEqual(data["total_incidents"], 1)

    def test_incidents_list(self):
        res = self.client.get("/api/incidents")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("incidents", data)
        self.assertGreaterEqual(len(data["incidents"]), 1)
        first = data["incidents"][0]
        self.assertIn("incident_code", first)
        self.assertIn("severity", first)

    def test_incident_detail_and_track(self):
        res = self.client.get("/api/incidents/INC-2026-0001")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("incident", data)
        self.assertEqual(data["incident"]["incident_code"], "INC-2026-0001")

    def test_units_and_shelters(self):
        u_res = self.client.get("/api/units")
        self.assertEqual(u_res.status_code, 200)
        self.assertGreaterEqual(len(u_res.json()["units"]), 1)

        s_res = self.client.get("/api/shelters")
        self.assertEqual(s_res.status_code, 200)
        self.assertGreaterEqual(len(s_res.json()["shelters"]), 1)

        st_res = self.client.get("/api/stations")
        self.assertEqual(st_res.status_code, 200)
        self.assertGreaterEqual(len(st_res.json()["stations"]), 1)

    def test_fake_report_blocked(self):
        res = self.client.post("/api/incidents/report", data={
            "reporter_name": "Prankster",
            "reporter_phone": "+91 99999 00000",
            "description": "Just testing 123 pizza prank order party time",
            "latitude": 28.67,
            "longitude": 77.50
        })
        self.assertEqual(res.status_code, 403)
        self.assertTrue(res.json().get("is_fake"))

    def test_genuine_report_and_dispatch(self):
        res = self.client.post("/api/incidents/report", data={
            "reporter_name": "Citizen Rakesh",
            "reporter_phone": "+91 98711 55667",
            "description": "Massive fire broke out in warehouse, black smoke and people screaming inside!",
            "category": "Fire",
            "demands": "Fire tender and burn treatment",
            "latitude": 28.6780,
            "longitude": 77.4980
        })
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data.get("status"), "success")
        self.assertTrue(data.get("incident_code").startswith("INC-2026-"))

if __name__ == "__main__":
    unittest.main()
