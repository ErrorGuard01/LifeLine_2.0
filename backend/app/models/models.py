from datetime import datetime
import json
from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from backend.app.database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(120), unique=True, index=True, nullable=False)
    hashed_password = Column(String(256), nullable=False)
    full_name = Column(String(100), nullable=False)
    role = Column(String(30), default="citizen")  # citizen, rescuer, hospital, volunteer, authority
    phone = Column(String(20), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    reports = relationship("Report", back_populates="reporter")
    rescue_team = relationship("RescueTeam", back_populates="commander_user", uselist=False)

class Incident(Base):
    __tablename__ = "incidents"

    id = Column(Integer, primary_key=True, index=True)
    incident_code = Column(String(50), unique=True, index=True, nullable=True)
    title = Column(String(200), nullable=False)
    disaster_type = Column(String(50), nullable=False)  # flood, fire, earthquake, collapse, etc.
    category = Column(String(50), nullable=True)        # Flood, Fire, Earthquake, etc.
    priority_level = Column(Integer, default=3)         # 1 to 5
    status = Column(String(30), default="QUEUED")       # QUEUED, VERIFIED, DISPATCHED, ON_SCENE, RESOLVED
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    address = Column(String(255), nullable=True)
    
    # Reporter details
    reporter_name = Column(String(100), nullable=True)
    reporter_phone = Column(String(50), nullable=True)
    description = Column(Text, nullable=True)
    demands = Column(Text, nullable=True)
    needs = Column(Text, nullable=True)
    image_url = Column(Text, nullable=True)
    video_url = Column(Text, nullable=True)
    assigned_unit_code = Column(String(50), nullable=True)
    
    # Aggregated metrics & AI scores
    total_victims = Column(Integer, default=0)
    trapped_count = Column(Integer, default=0)
    medical_urgency = Column(Float, default=0.0)
    severity_score = Column(Float, default=0.5)
    composite_severity = Column(Float, default=3.0)     # 1.0 to 5.0
    confidence_score = Column(Float, default=0.8)       # Multimodal fused confidence
    hazard_radius_meters = Column(Float, default=200.0)
    confirmations_count = Column(Integer, default=1)
    
    # AI verification details (stored as JSON string)
    ai_analysis_json = Column(Text, nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    reports = relationship("Report", back_populates="incident")
    missions = relationship("DispatchMission", back_populates="incident")

class Report(Base):
    __tablename__ = "reports"

    id = Column(Integer, primary_key=True, index=True)
    ticket_id = Column(String(36), unique=True, index=True, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    incident_id = Column(Integer, ForeignKey("incidents.id"), nullable=True)
    
    # Input content
    description = Column(Text, nullable=False)
    transcribed_text = Column(Text, nullable=True)  # From Whisper speech-to-text
    disaster_type = Column(String(50), nullable=True)
    
    # Media paths
    photo_url = Column(String(255), nullable=True)
    audio_url = Column(String(255), nullable=True)
    
    # Geospatial
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    address = Column(String(255), nullable=True)
    
    # Victims & Severity inputs
    victims_count = Column(Integer, default=0)
    trapped_count = Column(Integer, default=0)
    has_injuries = Column(Boolean, default=False)
    accessibility_status = Column(String(50), default="open")  # open, partially_blocked, cut_off
    
    # Submission channel & offline sync
    channel = Column(String(20), default="web")  # web, offline_sync, sms
    is_synced = Column(Boolean, default=True)
    
    # Verification details
    is_verified = Column(Boolean, default=False)
    verification_confidence = Column(Float, default=0.0)
    is_duplicate = Column(Boolean, default=False)
    duplicate_similarity_score = Column(Float, default=0.0)
    status = Column(String(30), default="submitted")  # submitted, verifying, verified, duplicate, rejected
    
    # Raw AI payload
    ai_metadata = Column(Text, nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)

    reporter = relationship("User", back_populates="reports")
    incident = relationship("Incident", back_populates="reports")

class EmergencyStation(Base):
    __tablename__ = "emergency_stations"

    id = Column(Integer, primary_key=True, index=True)
    station_code = Column(String(50), unique=True, index=True, nullable=False)
    name = Column(String(150), nullable=False)
    station_type = Column(String(100), nullable=False)
    address = Column(String(255), nullable=False)
    contact_number = Column(String(50), nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    stockpile_supplies = Column(Text, nullable=False)
    status = Column(String(30), default="ACTIVE")

class Unit(Base):
    __tablename__ = "units"

    id = Column(Integer, primary_key=True, index=True)
    unit_code = Column(String(50), unique=True, index=True, nullable=False)
    station_code = Column(String(50), nullable=False)
    station_name = Column(String(150), nullable=False)
    type = Column(String(100), nullable=False)
    capabilities = Column(Text, nullable=False)
    supplies_payload = Column(Text, nullable=False)
    capacity = Column(Integer, default=4)
    speed_kmh = Column(Float, default=35.0)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    status = Column(String(30), default="AVAILABLE")
    last_dispatch_at = Column(DateTime, nullable=True)

class Shelter(Base):
    __tablename__ = "shelters"

    id = Column(Integer, primary_key=True, index=True)
    shelter_code = Column(String(50), unique=True, index=True, nullable=False)
    name = Column(String(150), nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    total_capacity = Column(Integer, default=100)
    occupied_beds = Column(Integer, default=0)
    status = Column(String(30), default="ACTIVE")

class Hospital(Base):
    __tablename__ = "hospitals"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(150), nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    address = Column(String(255), nullable=True)
    phone = Column(String(20), nullable=True)
    
    total_beds = Column(Integer, default=100)
    available_beds = Column(Integer, default=20)
    icu_total = Column(Integer, default=20)
    icu_available = Column(Integer, default=5)
    trauma_level = Column(Integer, default=1)
    has_burn_unit = Column(Boolean, default=False)
    status = Column(String(30), default="operational")
    
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    missions = relationship("DispatchMission", back_populates="hospital")

class RescueTeam(Base):
    __tablename__ = "rescue_teams"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    team_type = Column(String(50), default="general")
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    personnel_count = Column(Integer, default=6)
    equipment = Column(String(255), default="Standard First Aid, Ropes, Extrication Tools")
    contact_phone = Column(String(20), nullable=True)
    status = Column(String(30), default="available")
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)

    commander_user = relationship("User", back_populates="rescue_team")
    missions = relationship("DispatchMission", back_populates="rescue_team")

class VolunteerTask(Base):
    __tablename__ = "volunteer_tasks"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(150), nullable=False)
    description = Column(Text, nullable=False)
    disaster_type = Column(String(50), default="general")
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    required_volunteers = Column(Integer, default=5)
    assigned_volunteers = Column(Integer, default=0)
    status = Column(String(30), default="open")
    created_at = Column(DateTime, default=datetime.utcnow)

class DispatchMission(Base):
    __tablename__ = "dispatch_missions"

    id = Column(Integer, primary_key=True, index=True)
    incident_id = Column(Integer, ForeignKey("incidents.id"), nullable=False)
    rescue_team_id = Column(Integer, ForeignKey("rescue_teams.id"), nullable=True)
    unit_code = Column(String(50), nullable=True)
    hospital_id = Column(Integer, ForeignKey("hospitals.id"), nullable=True)
    
    status = Column(String(30), default="dispatched")
    distance_km = Column(Float, default=0.0)
    estimated_time_min = Column(Float, default=0.0)
    safe_route_geojson = Column(Text, nullable=True)
    supplies_dispatched = Column(Text, nullable=True)
    xai_rationale = Column(Text, nullable=True)
    
    dispatched_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)

    incident = relationship("Incident", back_populates="missions")
    rescue_team = relationship("RescueTeam", back_populates="missions")
    hospital = relationship("Hospital", back_populates="missions")
