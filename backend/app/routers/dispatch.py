import json
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime

from backend.app.database import get_db
from backend.app.models.models import Incident, RescueTeam, Hospital, DispatchMission
from backend.app.schemas.schemas import DispatchRequest, MissionResponse
from backend.app.ai.safe_routing import safe_routing_engine

router = APIRouter(prefix="/dispatch", tags=["Dispatch"])

@router.post("/recommend")
def recommend_dispatch(req: DispatchRequest, db: Session = Depends(get_db)):
    """AI Geospatial Dispatch: Recommends nearest team, capacity-aware hospital, and hazard-avoiding route."""
    incident = db.query(Incident).filter(Incident.id == req.incident_id).first()
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")

    teams = db.query(RescueTeam).filter(RescueTeam.status == "available").all()
    if not teams:
        teams = db.query(RescueTeam).all()  # Fallback to any team if all deployed

    hospitals = db.query(Hospital).filter(Hospital.status == "operational").all()

    # Active hazard zones to avoid in safe-route calculation
    other_incidents = db.query(Incident).filter(Incident.id != incident.id, Incident.status.in_(["verifying", "verified", "dispatched"])).all()
    hazard_zones = [{"lat": inc.latitude, "lon": inc.longitude, "radius_meters": inc.hazard_radius_meters} for inc in other_incidents]

    teams_data = [{"id": t.id, "name": t.name, "team_type": t.team_type, "latitude": t.latitude, "longitude": t.longitude} for t in teams]
    hospitals_data = [{
        "id": h.id, "name": h.name, "latitude": h.latitude, "longitude": h.longitude,
        "available_beds": h.available_beds, "icu_available": h.icu_available, "trauma_level": h.trauma_level
    } for h in hospitals]

    recommendation = safe_routing_engine.recommend_dispatch(
        incident_lat=incident.latitude,
        incident_lon=incident.longitude,
        disaster_type=incident.disaster_type,
        priority_level=incident.priority_level,
        available_teams=teams_data,
        available_hospitals=hospitals_data,
        hazard_zones=hazard_zones
    )

    return {
        "incident_id": incident.id,
        "priority_level": incident.priority_level,
        "recommended_team": recommendation["selected_team"],
        "recommended_hospital": recommendation["selected_hospital"],
        "route_to_incident": recommendation["route_to_incident"],
        "route_to_hospital": recommendation["route_to_hospital"],
        "total_eta_min": recommendation["total_eta_min"]
    }

@router.post("/execute", response_model=MissionResponse)
def execute_dispatch(req: DispatchRequest, db: Session = Depends(get_db)):
    """Authorize dispatch mission: Deploys rescue team and reserves hospital capacity."""
    incident = db.query(Incident).filter(Incident.id == req.incident_id).first()
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")

    # Team selection (strictly nearest available team)
    if req.rescue_team_id:
        team = db.query(RescueTeam).filter(RescueTeam.id == req.rescue_team_id).first()
    else:
        from backend.app.ai.duplicate_detector import haversine_distance_km
        teams = db.query(RescueTeam).filter(RescueTeam.status == "available").all()
        if not teams:
            teams = db.query(RescueTeam).all()
        team = min(
            teams,
            key=lambda t: haversine_distance_km(incident.latitude, incident.longitude, t.latitude, t.longitude),
            default=None,
        )

    if not team:
        raise HTTPException(status_code=400, detail="No rescue team available")

    # Hospital selection (strictly nearest hospital with available beds)
    if req.hospital_id:
        hospital = db.query(Hospital).filter(Hospital.id == req.hospital_id).first()
    else:
        from backend.app.ai.duplicate_detector import haversine_distance_km
        hosp_pool = db.query(Hospital).filter(Hospital.available_beds > 0).all()
        if not hosp_pool:
            hosp_pool = db.query(Hospital).all()
        hospital = min(
            hosp_pool,
            key=lambda h: haversine_distance_km(incident.latitude, incident.longitude, h.latitude, h.longitude),
            default=None,
        )

    # Calculate route
    route = safe_routing_engine.calculate_safe_route(
        start_lat=team.latitude,
        start_lon=team.longitude,
        end_lat=incident.latitude,
        end_lon=incident.longitude
    )

    mission = DispatchMission(
        incident_id=incident.id,
        rescue_team_id=team.id,
        hospital_id=hospital.id if hospital else None,
        status="dispatched",
        distance_km=route["distance_km"],
        estimated_time_min=route["eta_minutes"],
        safe_route_geojson=json.dumps(route["geojson"]),
        dispatched_at=datetime.utcnow()
    )

    # Update states
    incident.status = "dispatched"
    team.status = "en_route"
    if hospital and incident.total_victims > 0:
        # Pre-reserve beds for victims
        hospital.available_beds = max(0, hospital.available_beds - min(hospital.available_beds, max(1, incident.total_victims)))

    db.add(mission)
    db.commit()
    db.refresh(mission)
    return mission

@router.get("/missions", response_model=List[MissionResponse])
def list_missions(db: Session = Depends(get_db)):
    missions = db.query(DispatchMission).order_by(DispatchMission.dispatched_at.desc()).all()
    return missions
