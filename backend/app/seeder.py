import json
from datetime import datetime
from sqlalchemy.orm import Session
from backend.app.database import engine, SessionLocal, Base
from backend.app.models.models import User, Incident, Report, Hospital, RescueTeam, VolunteerTask, DispatchMission
from backend.app.routers.auth import hash_password

def seed_database():
    """Seed sample users, hospitals, rescue teams, incidents, and tasks."""
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    try:
        # Check if already seeded
        if db.query(User).first() is not None:
            print("Database already seeded.")
            return

        print("Seeding database with Life Line project report data...")

        # 1. Users
        users = [
            User(email="commander@lifeline.org", hashed_password=hash_password("commander123"), full_name="Dr. Sunil Kumar (Incident Commander)", role="authority", phone="+91 98765 43210"),
            User(email="rescuer@lifeline.org", hashed_password=hash_password("rescuer123"), full_name="Vijay Katiyar (NDRF Team Leader)", role="rescuer", phone="+91 98765 43211"),
            User(email="hospital@lifeline.org", hashed_password=hash_password("hospital123"), full_name="Dr. Rahul Sharma (Chief Trauma Officer)", role="hospital", phone="+91 98765 43212"),
            User(email="volunteer@lifeline.org", hashed_password=hash_password("volunteer123"), full_name="Priyanshu Kushwaha (Volunteer Coordinator)", role="volunteer", phone="+91 98765 43213"),
            User(email="citizen@lifeline.org", hashed_password=hash_password("citizen123"), full_name="Pranshu (Citizen Reporter)", role="citizen", phone="+91 98765 43214"),
        ]
        db.add_all(users)
        db.flush()

        # 2. Hospitals (Capacity-aware recommendation)
        hospitals = [
            Hospital(
                name="District MMG Hospital Trauma Center",
                latitude=28.6678,
                longitude=77.4325,
                address="GT Road, Kotgaon, Ghaziabad",
                phone="+91 120 2854000",
                total_beds=250,
                available_beds=48,
                icu_total=30,
                icu_available=9,
                trauma_level=1,
                has_burn_unit=True,
                status="operational"
            ),
            Hospital(
                name="Yashoda Super Speciality Hospital",
                latitude=28.6432,
                longitude=77.3789,
                address="Kaushambi, Ghaziabad",
                phone="+91 120 4182000",
                total_beds=320,
                available_beds=64,
                icu_total=40,
                icu_available=14,
                trauma_level=1,
                has_burn_unit=True,
                status="operational"
            ),
            Hospital(
                name="Max Super Speciality Hospital",
                latitude=28.6465,
                longitude=77.3398,
                address="W-3, Sector 1, Vaishali, Ghaziabad",
                phone="+91 120 4173000",
                total_beds=210,
                available_beds=22,
                icu_total=25,
                icu_available=4,
                trauma_level=2,
                has_burn_unit=False,
                status="operational"
            ),
            Hospital(
                name="Santosh Medical College & Hospital",
                latitude=28.6601,
                longitude=77.4421,
                address="1, Santosh Nagar, Pratap Vihar, Ghaziabad",
                phone="+91 120 2740700",
                total_beds=180,
                available_beds=35,
                icu_total=18,
                icu_available=7,
                trauma_level=2,
                has_burn_unit=False,
                status="operational"
            )
        ]
        db.add_all(hospitals)
        db.flush()

        # 3. Rescue Teams
        teams = [
            RescueTeam(
                name="NDRF 8th Battalion Quick USAR Unit",
                team_type="usar_collapse",
                latitude=28.6750,
                longitude=77.4380,
                personnel_count=12,
                equipment="Concrete cutters, life-detectors, hydraulic jacks, canine unit",
                contact_phone="+91 98111 00001",
                status="available",
                user_id=users[1].id
            ),
            RescueTeam(
                name="UP Fire & Rescue Unit Station 1",
                team_type="fire_fighting",
                latitude=28.6580,
                longitude=77.4250,
                personnel_count=8,
                equipment="Water tenders, foam tenders, thermal cameras, breathing apparatus",
                contact_phone="+91 98111 00002",
                status="available"
            ),
            RescueTeam(
                name="SDRF Inflatable Boat Flood Rescue Team",
                team_type="flood_rescue",
                latitude=28.6820,
                longitude=77.4610,
                personnel_count=10,
                equipment="4 OBM rescue boats, life jackets, throw bags, satellite radios",
                contact_phone="+91 98111 00003",
                status="available"
            ),
            RescueTeam(
                name="Red Cross Mobile Medical Emergency Unit",
                team_type="medical_ems",
                latitude=28.6510,
                longitude=77.3650,
                personnel_count=6,
                equipment="Advanced life support ambulances, trauma kits, ventilators",
                contact_phone="+91 98111 00004",
                status="available"
            )
        ]
        db.add_all(teams)
        db.flush()

        # 4. Verified Incidents across Floods, Fires, Earthquakes
        inc1 = Incident(
            title="Catastrophic Building Collapse at Sector 62 Commercial Complex",
            disaster_type="building_collapse",
            priority_level=5,
            status="verified",
            latitude=28.6280,
            longitude=77.3680,
            address="Plot B-9, Sector 62, Noida-Ghaziabad Border",
            total_victims=18,
            trapped_count=7,
            medical_urgency=0.95,
            severity_score=0.92,
            confidence_score=0.96,
            hazard_radius_meters=300.0,
            ai_analysis_json=json.dumps({
                "priority_analysis": {
                    "priority_level": 5,
                    "label": "Level 5 - Critical / Catastrophic",
                    "action_code": "RED_IMMEDIATE_AIR_GROUND_DISPATCH"
                },
                "verification": {"fused_confidence": 0.96, "active_modalities_count": 3}
            })
        )

        inc2 = Incident(
            title="Severe Flash Flooding & Submerged Homes along Hindon Riverbank",
            disaster_type="flood",
            priority_level=4,
            status="verified",
            latitude=28.6795,
            longitude=77.4410,
            address="Hindon Pusta Road, Kanawani, Ghaziabad",
            total_victims=12,
            trapped_count=4,
            medical_urgency=0.75,
            severity_score=0.82,
            confidence_score=0.94,
            hazard_radius_meters=400.0,
            ai_analysis_json=json.dumps({
                "priority_analysis": {
                    "priority_level": 4,
                    "label": "Level 4 - High / Severe",
                    "action_code": "ORANGE_TACTICAL_TEAM_DEPLOYMENT"
                },
                "verification": {"fused_confidence": 0.94, "active_modalities_count": 3}
            })
        )

        inc3 = Incident(
            title="Industrial Chemical Storage Fire at Sahibabad Industrial Area",
            disaster_type="fire",
            priority_level=4,
            status="verified",
            latitude=28.6720,
            longitude=77.3520,
            address="Site IV Industrial Area, Sahibabad, Ghaziabad",
            total_victims=6,
            trapped_count=2,
            medical_urgency=0.80,
            severity_score=0.88,
            confidence_score=0.92,
            hazard_radius_meters=350.0,
            ai_analysis_json=json.dumps({
                "priority_analysis": {
                    "priority_level": 4,
                    "label": "Level 4 - High / Severe",
                    "action_code": "ORANGE_TACTICAL_TEAM_DEPLOYMENT"
                },
                "verification": {"fused_confidence": 0.92, "active_modalities_count": 2}
            })
        )

        inc4 = Incident(
            title="Seismic Fissure and Partial Masonry Failure at Raj Nagar Market",
            disaster_type="earthquake",
            priority_level=3,
            status="verified",
            latitude=28.6850,
            longitude=77.4470,
            address="Sector 10 Market, Raj Nagar, Ghaziabad",
            total_victims=3,
            trapped_count=0,
            medical_urgency=0.45,
            severity_score=0.58,
            confidence_score=0.89,
            hazard_radius_meters=150.0,
            ai_analysis_json=json.dumps({
                "priority_analysis": {
                    "priority_level": 3,
                    "label": "Level 3 - Significant",
                    "action_code": "YELLOW_LOCAL_STATION_DISPATCH"
                },
                "verification": {"fused_confidence": 0.89, "active_modalities_count": 2}
            })
        )

        db.add_all([inc1, inc2, inc3, inc4])
        db.flush()

        # 5. Citizen Reports (linked to incidents, showing duplicate detection)
        rep1 = Report(
            ticket_id="LL-8910A",
            incident_id=inc1.id,
            description="Four-story commercial building collapsed suddenly, screams coming from under concrete slab!",
            disaster_type="building_collapse",
            latitude=28.6280,
            longitude=77.3680,
            address="Plot B-9, Sector 62",
            victims_count=10,
            trapped_count=7,
            has_injuries=True,
            accessibility_status="partially_blocked",
            channel="web",
            is_verified=True,
            verification_confidence=0.96,
            is_duplicate=False,
            duplicate_similarity_score=0.0,
            status="verified",
            created_at=datetime.utcnow()
        )

        # Duplicate report of inc1 to demonstrate Equation 3.1 duplicate resolution
        rep2 = Report(
            ticket_id="LL-8911B",
            incident_id=inc1.id,
            description="Commercial building collapse at sector 62, people trapped under debris, urgent rescue needed!",
            disaster_type="building_collapse",
            latitude=28.6282,
            longitude=77.3683,
            address="Sector 62 near B-9 block",
            victims_count=8,
            trapped_count=5,
            has_injuries=True,
            accessibility_status="partially_blocked",
            channel="web",
            is_verified=True,
            verification_confidence=0.95,
            is_duplicate=True,
            duplicate_similarity_score=0.894,
            status="duplicate_merged",
            created_at=datetime.utcnow()
        )

        rep3 = Report(
            ticket_id="LL-8920C",
            incident_id=inc2.id,
            description="Hindon river water overflowed into houses, water level is chest deep, families on roof waiting for boats!",
            disaster_type="flood",
            latitude=28.6795,
            longitude=77.4410,
            address="Hindon Pusta Road, Kanawani",
            victims_count=12,
            trapped_count=4,
            has_injuries=False,
            accessibility_status="cut_off",
            channel="offline_sync",
            is_verified=True,
            verification_confidence=0.94,
            is_duplicate=False,
            duplicate_similarity_score=0.0,
            status="verified",
            created_at=datetime.utcnow()
        )

        db.add_all([rep1, rep2, rep3])
        db.flush()

        # 6. Volunteer Tasks
        tasks = [
            VolunteerTask(
                title="Hindon Pusta Relief Camp Clean Water & Ration Distribution",
                description="Distribute packed meals, drinking water jerrycans, and ORS packets to 80 displaced families.",
                disaster_type="flood",
                latitude=28.6810,
                longitude=77.4430,
                required_volunteers=8,
                assigned_volunteers=5,
                status="open"
            ),
            VolunteerTask(
                title="Sector 62 Medical Triage & First Aid Tent Setup",
                description="Assist EMS doctors with registration, blankets, hydration, and stretcher logistics for injured survivors.",
                disaster_type="building_collapse",
                latitude=28.6295,
                longitude=77.3690,
                required_volunteers=6,
                assigned_volunteers=6,
                status="in_progress"
            ),
            VolunteerTask(
                title="Sahibabad Smoke Zone Community Evacuation Support",
                description="Distribute N95 smoke-filtering respirators and guide local residents away from chemical plume to safe school shelter.",
                disaster_type="fire",
                latitude=28.6705,
                longitude=77.3500,
                required_volunteers=10,
                assigned_volunteers=4,
                status="open"
            )
        ]
        db.add_all(tasks)

        db.commit()
        print("Database seeded successfully with all roles, hospitals, teams, incidents, and tasks!")

    except Exception as e:
        db.rollback()
        print(f"Error seeding database: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    seed_database()
