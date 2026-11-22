import json
from datetime import datetime
from sqlalchemy.orm import Session
from backend.app.database import engine, SessionLocal, Base
from backend.app.models.models import (
    User, Incident, Report, Hospital, RescueTeam, VolunteerTask, DispatchMission,
    EmergencyStation, Unit, Shelter
)
from backend.app.routers.auth import hash_password

def seed_database():
    """Seed comprehensive Life Line project report & enterprise stations/units/incidents."""
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    try:
        # Check if stations exist
        if db.query(EmergencyStation).first() is not None:
            print("Database stations already seeded.")
            return

        print("Seeding database with Life Line stations, units, shelters, incidents, and users...")

        # 1. Users
        users = [
            User(email="admin@lifeline.org", hashed_password=hash_password("lifeline@2026"), full_name="Incident Commander (Command Center)", role="authority", phone="+91 98765 43210"),
            User(email="commander@lifeline.org", hashed_password=hash_password("commander123"), full_name="Dr. Sunil Kumar (Incident Commander)", role="authority", phone="+91 98765 43210"),
            User(email="rescuer@lifeline.org", hashed_password=hash_password("rescuer123"), full_name="Vijay Katiyar (NDRF Lead)", role="rescuer", phone="+91 98765 43211"),
            User(email="hospital@lifeline.org", hashed_password=hash_password("hospital123"), full_name="Dr. Rahul Sharma (Chief Trauma Officer)", role="hospital", phone="+91 98765 43212"),
            User(email="volunteer@lifeline.org", hashed_password=hash_password("volunteer123"), full_name="Priyanshu Kushwaha (Volunteer Coordinator)", role="volunteer", phone="+91 98765 43213"),
            User(email="citizen@lifeline.org", hashed_password=hash_password("citizen123"), full_name="Pranshu (Citizen Reporter)", role="citizen", phone="+91 98765 43214"),
        ]
        db.add_all(users)
        db.flush()

        # 2. Emergency Response Stations
        stations = [
            EmergencyStation(
                station_code="STATION-FIRE-01",
                name="Ghaziabad Central Fire & Disaster Rescue Station",
                station_type="Fire & Hazmat Rescue",
                address="GT Road, Sector 1, Industrial Area, Ghaziabad",
                contact_number="+91 120-2734101",
                latitude=28.6792,
                longitude=77.4975,
                stockpile_supplies="24x Heavy Foam Cannons, 12x Hydraulic Cutters, 6x Thermal Sensors, 8x Telescopic Ladders, 100x Fire Suits",
                status="ACTIVE"
            ),
            EmergencyStation(
                station_code="STATION-MED-01",
                name="District Emergency Trauma & Medical Care Depot",
                station_type="Trauma & Emergency Medical Services",
                address="Hindon Hospital Road, Near District MMG Hospital, Ghaziabad",
                contact_number="+91 120-2825102",
                latitude=28.6710,
                longitude=77.5080,
                stockpile_supplies="50x Medical Oxygen Cylinders, 25x Ventilators, 40x Defibrillators, 200x Critical Trauma Packs",
                status="ACTIVE"
            ),
            EmergencyStation(
                station_code="STATION-BOAT-01",
                name="Hindon River Flood Rescue & Evacuation Base",
                station_type="Water & Flood Evacuation Depot",
                address="Hindon River Barrage Post, Riverfront Bypass, Ghaziabad",
                contact_number="+91 120-2863103",
                latitude=28.6730,
                longitude=77.5180,
                stockpile_supplies="15x Motorized Inflatable Rescue Boats, 150x Certified Lifejackets, 40x Diving Kits, 30x Ring Buoys",
                status="ACTIVE"
            ),
            EmergencyStation(
                station_code="STATION-NDRF-01",
                name="8th Battalion NDRF Regional Disaster Rescue Depot",
                station_type="Urban Search & Structural Collapse Extrication",
                address="Govindpuram NDRF Complex, Hapur Road, Ghaziabad",
                contact_number="+91 120-2782104",
                latitude=28.6870,
                longitude=77.4850,
                stockpile_supplies="Life Detector Ground Radar, Acoustic Sensors, Concrete Diamond Cutters, High-Tensile Rescue Winches, Canine Units",
                status="ACTIVE"
            ),
            EmergencyStation(
                station_code="STATION-SUPPLY-01",
                name="Central Disaster Relief Logistics & Supplies Hub",
                station_type="Relief Supplies & Humanitarian Aid",
                address="Raj Nagar Extension Warehousing Logistics Hub, Meerut Bypass Road",
                contact_number="+91 120-2981105",
                latitude=28.6830,
                longitude=77.4620,
                stockpile_supplies="5000x Drinking Water Pouches, 2000x Ready-to-Eat Food Rations, 500x Thermal Blankets, 100x Family Tent Kits",
                status="ACTIVE"
            ),
            EmergencyStation(
                station_code="STATION-RAPID-01",
                name="Rapid Disaster Quick-Response Station",
                station_type="First-Response Recon & Quick Medic Unit",
                address="RDC Raj Nagar Flyover Junction, Ghaziabad",
                contact_number="+91 120-2804106",
                latitude=28.6650,
                longitude=77.5250,
                stockpile_supplies="20x First-Response Medic Bags, High-Intensity Floodlights, Satellite Radios, Portable Stretchers",
                status="ACTIVE"
            )
        ]
        db.add_all(stations)
        db.flush()

        # 3. Response Units
        units = [
            Unit(
                unit_code="AMBULANCE-01",
                station_code="STATION-MED-01",
                station_name="District Emergency Trauma & Medical Care Depot",
                type="Advanced Life Support (ALS) Ambulance",
                capabilities="medical,trauma,cardiac,respiratory,critical,first-aid,injuries,hospital",
                supplies_payload="Portable ICU Ventilator, 4x Medical Oxygen Cylinders, AED Defibrillator, Trauma Bandages, 2x Stretchers",
                capacity=3,
                speed_kmh=50.0,
                latitude=28.6710,
                longitude=77.5080,
                status="AVAILABLE"
            ),
            Unit(
                unit_code="AMBULANCE-02",
                station_code="STATION-RAPID-01",
                station_name="Rapid Disaster Quick-Response Station",
                type="Rapid Paramedic First-Response Ambulance",
                capabilities="medical,first-aid,triaging,injuries,bleeding,unconscious",
                supplies_payload="2x Oxygen Cylinders, 4x Emergency Trauma Bags, Cervical Braces, IV Fluid Packs, Pulse Oximeters",
                capacity=2,
                speed_kmh=55.0,
                latitude=28.6650,
                longitude=77.5250,
                status="AVAILABLE"
            ),
            Unit(
                unit_code="FIRE-ENGINE-01",
                station_code="STATION-FIRE-01",
                station_name="Ghaziabad Central Fire & Disaster Rescue Station",
                type="Heavy Rescue Fire Tender & Foam Extinguisher",
                capabilities="fire,burns,smoke,flames,explosion,chemical,blaze,trapped",
                supplies_payload="12x High-Pressure Foam Cannons, Thermal Imaging Camera, 2x Hydraulic Cutters, 15m Telescopic Ladder, SCBA",
                capacity=6,
                speed_kmh=40.0,
                latitude=28.6792,
                longitude=77.4975,
                status="AVAILABLE"
            ),
            Unit(
                unit_code="RESCUE-BOAT-01",
                station_code="STATION-BOAT-01",
                station_name="Hindon River Flood Rescue & Evacuation Base",
                type="Motorized Flood Rescue Boat",
                capabilities="flood,water,drowning,submerged,overflow,river,waterlogging,boat,evacuation",
                supplies_payload="8x Inflatable Lifejackets, 2x Ring Buoys, Diver Retrieval Winch, 1x Inflatable Raft, High-Power Searchlight",
                capacity=8,
                speed_kmh=25.0,
                latitude=28.6730,
                longitude=77.5180,
                status="AVAILABLE"
            ),
            Unit(
                unit_code="NDRF-USAR-01",
                station_code="STATION-NDRF-01",
                station_name="8th Battalion NDRF Regional Disaster Rescue Depot",
                type="NDRF Heavy Urban Search & Rescue (USAR)",
                capabilities="earthquake,collapse,debris,rubble,trapped,building,structure,masonry",
                supplies_payload="Ground Penetrating Radar, Acoustic Life Detectors, Hydraulic Concrete Cutters, Heavy Rescue Air Bags",
                capacity=10,
                speed_kmh=35.0,
                latitude=28.6870,
                longitude=77.4850,
                status="AVAILABLE"
            ),
            Unit(
                unit_code="RELIEF-TRUCK-01",
                station_code="STATION-SUPPLY-01",
                station_name="Central Disaster Relief Logistics & Supplies Hub",
                type="Emergency Relief & Supplies Logistics Truck",
                capabilities="food,water,ration,hunger,blanket,shelter,relief,supplies",
                supplies_payload="1500x Drinking Water Pouches, 500x Ready-to-Eat Food Meals, 100x Blankets, 20x First Aid Packs",
                capacity=5,
                speed_kmh=45.0,
                latitude=28.6830,
                longitude=77.4620,
                status="AVAILABLE"
            )
        ]
        db.add_all(units)
        db.flush()

        # 4. Shelters & Hospitals
        shelters = [
            Shelter(
                shelter_code="SHELTER-01",
                name="District Emergency Flood Relief Camp (Hindon Barrage)",
                latitude=28.6720,
                longitude=77.5160,
                total_capacity=350,
                occupied_beds=120,
                status="ACTIVE"
            ),
            Shelter(
                shelter_code="SHELTER-02",
                name="Civil Defense Disaster Shelter (Raj Nagar Extension)",
                latitude=28.6840,
                longitude=77.4650,
                total_capacity=500,
                occupied_beds=85,
                status="ACTIVE"
            )
        ]
        db.add_all(shelters)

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
            )
        ]
        db.add_all(hospitals)
        db.flush()

        # 5. Incidents matching both report priority levels (1-5) and enterprise codes
        incidents = [
            Incident(
                incident_code="INC-2026-0001",
                title="Catastrophic Building Collapse at Sector 62 Commercial Complex",
                disaster_type="building_collapse",
                category="Earthquake",
                priority_level=5,
                status="QUEUED",
                latitude=28.6280,
                longitude=77.3680,
                address="Plot B-9, Sector 62, Noida-Ghaziabad Border",
                reporter_name="Sunil Sharma",
                reporter_phone="+91 98111 22334",
                description="Four-story commercial building collapsed suddenly, screams coming from under concrete slab!",
                demands="Life detectors, concrete cutters, 4 ambulances, stretchers",
                needs="Search & Rescue, Urgent Medical Attention",
                total_victims=18,
                trapped_count=7,
                medical_urgency=0.95,
                severity_score=0.92,
                composite_severity=4.8,
                confidence_score=0.96,
                hazard_radius_meters=300.0,
                image_url="/static/uploads/1786973508_1403.jpg",
                created_at=datetime.utcnow()
            ),
            Incident(
                incident_code="INC-2026-0002",
                title="Severe Flash Flooding & Submerged Homes along Hindon Riverbank",
                disaster_type="flood",
                category="Flood",
                priority_level=4,
                status="DISPATCHED",
                assigned_unit_code="RESCUE-BOAT-01",
                latitude=28.6795,
                longitude=77.4410,
                address="Hindon Pusta Road, Kanawani, Ghaziabad",
                reporter_name="Rajesh Verma",
                reporter_phone="+91 98222 33445",
                description="Hindon river water overflowed into houses, water level is chest deep, families on roof waiting for boats!",
                demands="2 motorized rescue boats, clean drinking water, food packets",
                needs="Boat Evacuation, Food & Water",
                total_victims=12,
                trapped_count=4,
                medical_urgency=0.75,
                severity_score=0.82,
                composite_severity=4.2,
                confidence_score=0.94,
                hazard_radius_meters=400.0,
                image_url="/static/uploads/1786994154205-752116866.jpg",
                created_at=datetime.utcnow()
            ),
            Incident(
                incident_code="INC-2026-0003",
                title="Industrial Chemical Storage Fire at Sahibabad Industrial Area",
                disaster_type="fire",
                category="Fire",
                priority_level=4,
                status="QUEUED",
                latitude=28.6720,
                longitude=77.3520,
                address="Site IV Industrial Area, Sahibabad, Ghaziabad",
                reporter_name="Anil Kumar",
                reporter_phone="+91 98333 44556",
                description="Massive blaze in chemical warehouse storage, dense toxic black smoke billowing and spreading to colony!",
                demands="Chemical foam tenders, breathing apparatus, burn dressing kits",
                needs="Fire Rescue, Urgent Medical Attention",
                total_victims=6,
                trapped_count=2,
                medical_urgency=0.80,
                severity_score=0.88,
                composite_severity=4.0,
                confidence_score=0.92,
                hazard_radius_meters=350.0,
                image_url="/static/uploads/1788021536254-351341577.jpg",
                created_at=datetime.utcnow()
            )
        ]
        db.add_all(incidents)
        db.flush()

        # Seed Dispatch Mission for inc2 (already dispatched to RESCUE-BOAT-01)
        mission = DispatchMission(
            incident_id=incidents[1].id,
            unit_code="RESCUE-BOAT-01",
            status="dispatched",
            distance_km=3.8,
            estimated_time_min=11.5,
            supplies_dispatched="8x Inflatable Lifejackets, 2x Ring Buoys, Inflatable Raft, First Aid Pack",
            xai_rationale="Proximity-first dispatch: Selected RESCUE-BOAT-01 from Hindon River Flood Rescue Base (3.8 km away). Best capability score for flood evacuation.",
            dispatched_at=datetime.utcnow()
        )
        db.add(mission)

        # 6. Volunteer Tasks
        tasks = [
            VolunteerTask(
                title="Hindon Pusta Relief Camp Clean Water & Ration Distribution",
                description="Distribute packed meals, drinking water jerrycans, and ORS packets to displaced families.",
                disaster_type="flood",
                latitude=28.6810,
                longitude=77.4430,
                required_volunteers=8,
                assigned_volunteers=5,
                status="open"
            ),
            VolunteerTask(
                title="Sector 62 Medical Triage & First Aid Tent Setup",
                description="Assist EMS doctors with registration, blankets, hydration, and stretcher logistics.",
                disaster_type="building_collapse",
                latitude=28.6295,
                longitude=77.3690,
                required_volunteers=6,
                assigned_volunteers=6,
                status="in_progress"
            )
        ]
        db.add_all(tasks)

        db.commit()
        print("Database seeded successfully with all stations, units, shelters, incidents, and tasks!")

    except Exception as e:
        db.rollback()
        print(f"Error seeding database: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    seed_database()
