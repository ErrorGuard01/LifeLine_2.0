import json
from datetime import datetime
from sqlalchemy.orm import Session
from backend.app.database import engine, SessionLocal, Base
from backend.app.models.models import (
    User, Incident, Report, Hospital, RescueTeam, VolunteerTask, DispatchMission,
    EmergencyStation, Unit, Shelter
)
from backend.app.routers.auth import hash_password

REGIONAL_HUBS = [
    # Northeast India (Assam / Meghalaya / Tripura / Manipur)
    ("GHY", "Guwahati", "Assam", 26.1445, 91.7362, "+91 361-2540101", "GMCH Trauma Hospital", "Guwahati Relief Camp"),
    ("BNG", "Bongaigaon & Goalpara", "Assam", 26.1850, 90.5620, "+91 3664-222101", "Bongaigaon Civil Hospital", "Goalpara Flood Relief Shelter"),
    ("SHL", "Shillong", "Meghalaya", 25.5788, 91.8933, "+91 364-2224101", "NEIGRIHMS Trauma Center", "Shillong Civil Defense Shelter"),
    ("AGT", "Agartala", "Tripura", 23.8315, 91.2868, "+91 381-2325101", "GBP Medical College Hospital", "Agartala Relief Camp"),
    ("IMP", "Imphal", "Manipur", 24.8170, 93.9368, "+91 385-2440101", "RIMS Trauma Center", "Imphal Community Shelter"),
    # East India
    ("CCU", "Kolkata", "West Bengal", 22.5726, 88.3639, "+91 33-22440101", "SSKM Trauma Care Center", "Kolkata Disaster Shelter"),
    ("SLG", "Siliguri", "West Bengal", 26.7271, 88.3953, "+91 353-2524101", "North Bengal Medical College", "Siliguri Relief Hub"),
    ("PAT", "Patna", "Bihar", 25.5941, 85.1376, "+91 612-2222101", "PMCH Emergency Hospital", "Patna Flood Relief Camp"),
    ("BBI", "Bhubaneswar", "Odisha", 20.2961, 85.8245, "+91 674-2300101", "AIIMS Bhubaneswar Trauma", "Odisha Cyclone Shelter"),
    ("IXR", "Ranchi", "Jharkhand", 23.3441, 85.3096, "+91 651-2244101", "RIMS Ranchi Hospital", "Ranchi Relief Shelter"),
    # West & Central India
    ("BOM", "Mumbai", "Maharashtra", 19.0760, 72.8777, "+91 22-22694101", "KEM Trauma Center", "Mumbai BMC Relief Shelter"),
    ("PNQ", "Pune", "Maharashtra", 18.5204, 73.8567, "+91 20-26124101", "Sassoon General Hospital", "Pune Disaster Shelter"),
    ("AMD", "Ahmedabad", "Gujarat", 23.0225, 72.5714, "+91 79-22144101", "Civil Hospital Trauma Center", "Ahmedabad Relief Camp"),
    ("JAI", "Jaipur", "Rajasthan", 26.9124, 75.7873, "+91 141-2614101", "SMS Trauma Hospital", "Jaipur Relief Shelter"),
    ("BHO", "Bhopal", "Madhya Pradesh", 23.2599, 77.4126, "+91 755-2424101", "Hamidia Emergency Hospital", "Bhopal Relief Shelter"),
    ("RPR", "Raipur", "Chhattisgarh", 21.2514, 81.6296, "+91 771-2234101", "AIIMS Raipur Trauma Center", "Raipur Relief Camp"),
    # North India
    ("LKO", "Lucknow", "Uttar Pradesh", 26.8467, 80.9462, "+91 522-2254101", "KGMU Trauma Center", "Lucknow Relief Shelter"),
    ("IXC", "Chandigarh", "Chandigarh", 30.7333, 76.7794, "+91 172-2744101", "PGIMER Trauma Center", "Chandigarh Civil Shelter"),
    ("DED", "Dehradun", "Uttarakhand", 30.3165, 78.0322, "+91 135-2714101", "AIIMS Rishikesh / Doon Hospital", "Dehradun Hill Rescue Shelter"),
    ("SXR", "Srinagar", "Jammu & Kashmir", 34.0837, 74.7973, "+91 194-2454101", "SMHS Trauma Hospital", "Srinagar Relief Shelter"),
    # South India
    ("BLR", "Bengaluru", "Karnataka", 12.9716, 77.5946, "+91 80-22974101", "NIMHANS / Victoria Hospital", "Bengaluru Relief Shelter"),
    ("MAA", "Chennai", "Tamil Nadu", 13.0827, 80.2707, "+91 44-25304101", "RGGGH Trauma Center", "Chennai Cyclone Shelter"),
    ("HYD", "Hyderabad", "Telangana", 17.3850, 78.4867, "+91 40-24604101", "Osmania General Hospital", "Hyderabad Relief Camp"),
    ("COK", "Kochi", "Kerala", 9.9312, 76.2673, "+91 484-2354101", "Ernakulam General Hospital", "Kochi Flood Relief Shelter"),
    ("VTZ", "Visakhapatnam", "Andhra Pradesh", 17.6868, 83.2185, "+91 891-2564101", "KGH Trauma Hospital", "Vizag Cyclone Shelter"),
]


def ensure_regional_hubs(db: Session):
    """Idempotently seed pan-India regional fallback depots, units, hospitals & shelters."""
    added = 0
    existing_st_codes = {s.station_code for s in db.query(EmergencyStation.station_code).all()}
    existing_u_codes = {u.unit_code for u in db.query(Unit.unit_code).all()}
    existing_sh_codes = {s.shelter_code for s in db.query(Shelter.shelter_code).all()}
    existing_hosp_names = {h.name for h in db.query(Hospital.name).all()}

    for code, city, state, lat, lon, phone, hosp_name, shelter_name in REGIONAL_HUBS:
        # 1. Fire & Multi-Hazard Rescue Station + Unit
        st_fire = f"STATION-FIRE-{code}"
        if st_fire not in existing_st_codes:
            db.add(EmergencyStation(
                station_code=st_fire,
                name=f"{city} Central Fire & Disaster Rescue Station",
                station_type="Fire & Multi-Hazard Rescue",
                address=f"Central Emergency Complex, {city}, {state}",
                contact_number=phone,
                latitude=lat + 0.008,
                longitude=lon + 0.006,
                stockpile_supplies="20x Foam Cannons, 10x Hydraulic Cutters, Thermal Cameras, Ladders, Fire Suits",
                status="ACTIVE",
            ))
            added += 1
        u_fire = f"FIRE-{code}-01"
        if u_fire not in existing_u_codes:
            db.add(Unit(
                unit_code=u_fire,
                station_code=st_fire,
                station_name=f"{city} Central Fire & Disaster Rescue Station",
                type="Heavy Rescue Fire Tender & Multi-Hazard Unit",
                capabilities="fire,burns,smoke,flames,explosion,chemical,blaze,trapped,collapse,earthquake,general",
                supplies_payload="3000L Water Tank, Foam Extinguishers, Hydraulic Cutters, Rescue Ladder, Fire Blankets",
                capacity=6,
                speed_kmh=42.0,
                latitude=lat + 0.008,
                longitude=lon + 0.006,
                status="AVAILABLE",
            ))

        # 2. Flood / Medical / NDRF Rapid Response Station + Unit
        st_med = f"STATION-MED-{code}"
        if st_med not in existing_st_codes:
            db.add(EmergencyStation(
                station_code=st_med,
                name=f"{city} District Trauma, Flood & Rapid Response Base",
                station_type="Trauma EMS & Flood Evacuation",
                address=f"District Disaster Management Hub, {city}, {state}",
                contact_number=phone,
                latitude=lat - 0.007,
                longitude=lon - 0.006,
                stockpile_supplies="Oxygen Cylinders, Trauma Kits, Inflatable Rescue Boats, Lifejackets, Relief Rations",
                status="ACTIVE",
            ))
            added += 1
        u_med = f"EMERG-{code}-01"
        if u_med not in existing_u_codes:
            db.add(Unit(
                unit_code=u_med,
                station_code=st_med,
                station_name=f"{city} District Trauma, Flood & Rapid Response Base",
                type="ALS Trauma Ambulance & Flood/Relief Squad",
                capabilities="medical,trauma,first-aid,injuries,hospital,ambulance,flood,water,boat,drowning,submerged,food,ration,relief,blanket,shelter,general",
                supplies_payload="Oxygen Cylinders, AED Defibrillator, Trauma Kits, Inflatable Raft, Lifejackets, Water & Food Packs",
                capacity=6,
                speed_kmh=48.0,
                latitude=lat - 0.007,
                longitude=lon - 0.006,
                status="AVAILABLE",
            ))

        # 3. Hospital
        if hosp_name not in existing_hosp_names:
            db.add(Hospital(
                name=hosp_name,
                latitude=lat - 0.012,
                longitude=lon + 0.010,
                address=f"{city}, {state}",
                phone=phone,
                total_beds=220,
                available_beds=42,
                icu_total=28,
                icu_available=7,
                trauma_level=1,
                has_burn_unit=True,
                status="operational",
            ))

        # 4. Shelter
        sh_code = f"SHELTER-{code}"
        if sh_code not in existing_sh_codes:
            db.add(Shelter(
                shelter_code=sh_code,
                name=shelter_name,
                latitude=lat + 0.014,
                longitude=lon - 0.012,
                total_capacity=400,
                occupied_beds=65,
                status="ACTIVE",
            ))

    if added > 0:
        db.commit()
        print(f"Seeded {added} pan-India regional emergency stations and attached response assets.")


def seed_database():
    """Seed comprehensive Life Line project report & enterprise stations/units/incidents."""
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    try:
        # Check if core NCR stations exist
        if db.query(EmergencyStation).first() is not None:
            ensure_regional_hubs(db)
            print("Database stations already seeded (regional hubs verified).")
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
        ensure_regional_hubs(db)
        print("Database seeded successfully with all stations, units, shelters, incidents, and tasks!")

    except Exception as e:
        db.rollback()
        print(f"Error seeding database: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    seed_database()
