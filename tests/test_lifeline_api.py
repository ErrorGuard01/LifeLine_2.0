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

    def test_nearest_dispatch_outside_ncr_assam(self):
        """Regression test for screenshot bug: Assam/Meghalaya report must NOT dispatch Ghaziabad."""
        from backend.app.database import SessionLocal
        from backend.app.models.models import Incident, DispatchMission, Report, Unit

        # Clean any leftover row from prior test runs so test is 100% idempotent
        with SessionLocal() as db:
            for old in db.query(Incident).filter(Incident.reporter_name == "Citizen Assam").all():
                if old.assigned_unit_code:
                    u = db.query(Unit).filter(Unit.unit_code == old.assigned_unit_code).first()
                    if u:
                        u.status = "AVAILABLE"
                db.query(DispatchMission).filter(DispatchMission.incident_id == old.id).delete()
                db.query(Report).filter(Report.incident_id == old.id).delete()
                db.delete(old)
            db.commit()

        res = self.client.post("/api/incidents/report", data={
            "reporter_name": "Citizen Assam",
            "reporter_phone": "+91 98640 12345",
            "description": "Severe fire and smoke trapped families near Bongaigaon highway, urgent fire tender needed!",
            "category": "Fire",
            "demands": "Fire tender and medical aid",
            "latitude": 26.1900,
            "longitude": 90.5700,
        })
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertTrue(data.get("is_dispatched"))
        self.assertLess(data.get("distance_km", 9999), 20.0, f"Dispatched too far: {data}")
        self.assertLess(data.get("travel_time_minutes", 9999), 45.0)
        self.assertNotIn("Ghaziabad", data.get("station_name", ""))

        inc_code = data["incident_code"]

        # Verify nearest-resources endpoint returns sorted lists
        nr_res = self.client.get(f"/api/nearby-resources?lat=26.1900&lon=90.5700&live=false")
        self.assertEqual(nr_res.status_code, 200)
        nr = nr_res.json()
        for key in ("nearest_stations", "nearest_hospitals", "nearest_shelters"):
            items = nr.get(key, [])
            self.assertGreaterEqual(len(items), 1)
            dists = [x["distance_km"] for x in items]
            self.assertEqual(dists, sorted(dists), f"{key} not sorted by distance: {dists}")

        # Obtain real JWT for authority-protected manual override
        login = self.client.post("/api/auth/login", json={"username": "admin", "password": "lifeline@2026"})
        self.assertEqual(login.status_code, 200)
        headers = {"Authorization": f"Bearer {login.json()['token']}"}

        # Unauthenticated manual assign MUST be rejected with 401
        unauth = self.client.post("/api/incidents/assign-manual", json={
            "incident_code": inc_code,
            "unit_code": "FIRE-ENGINE-01",
        })
        self.assertEqual(unauth.status_code, 401)

        # Simulate stale Ghaziabad assignment and verify reallocate-nearest snaps back to Assam!
        ok_man = self.client.post("/api/incidents/assign-manual", json={
            "incident_code": inc_code,
            "unit_code": "FIRE-ENGINE-01",
        }, headers=headers)
        self.assertEqual(ok_man.status_code, 200)
        stale = self.client.get(f"/api/incidents/{inc_code}").json()
        self.assertTrue(stale.get("is_distant_dispatch"), f"Expected distant flag on stale Ghaziabad dispatch: {stale}")

        realloc = self.client.post(f"/api/incidents/{inc_code}/reallocate-nearest")
        self.assertEqual(realloc.status_code, 200)
        rdata = realloc.json()
        self.assertFalse(rdata.get("is_distant_dispatch"))
        self.assertLess(rdata["dispatch"]["distance_km"], 20.0)
        self.assertNotIn("Ghaziabad", rdata["station"]["name"])

        # Resolve incident via lifecycle endpoint and confirm unit is automatically released
        res_upd = self.client.patch(f"/api/incidents/{inc_code}/status", json={"status": "RESOLVED"}, headers=headers)
        self.assertEqual(res_upd.status_code, 200)
        self.assertEqual(res_upd.json().get("new_status"), "RESOLVED")
        self.assertIsNotNone(res_upd.json().get("released_unit"))

    def test_safe_routing_dynamic_region(self):
        """Ensure safe_routing_engine builds a local grid outside NCR instead of snapping to Ghaziabad."""
        from backend.app.ai.safe_routing import safe_routing_engine
        route = safe_routing_engine.calculate_safe_route(
            start_lat=26.1445, start_lon=91.7362,
            end_lat=26.1650, end_lon=91.7600,
        )
        self.assertLess(route["distance_km"], 20.0)
        coords = route["geojson"]["geometry"]["coordinates"]
        for lon, lat in coords:
            self.assertTrue(25.0 < lat < 27.5 and 90.5 < lon < 93.0, f"Route escaped local region: {(lat, lon)}")

if __name__ == "__main__":
    unittest.main()
