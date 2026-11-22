from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy.orm import Session
from datetime import datetime
import json

from backend.app.database import get_db
from backend.app.models.models import RescueTeam, DispatchMission, Incident
from backend.app.schemas.schemas import RescueTeamResponse, MissionResponse

router = APIRouter(prefix="/rescuers", tags=["Rescuers"])

@router.get("/teams", response_model=List[RescueTeamResponse])
def get_teams(status: Optional[str] = None, db: Session = Depends(get_db)):
    query = db.query(RescueTeam)
    if status:
        query = query.filter(RescueTeam.status == status)
    return query.all()

@router.get("/missions", response_model=List[MissionResponse])
def get_rescuer_missions(team_id: Optional[int] = None, db: Session = Depends(get_db)):
    """Fetch prioritised mission list for rescue teams (ordered Level 5 first)."""
    query = db.query(DispatchMission).join(Incident)
    if team_id:
        query = query.filter(DispatchMission.rescue_team_id == team_id)
    
    # Sort active missions first, then by incident priority descending
    missions = query.order_by(Incident.priority_level.desc(), DispatchMission.dispatched_at.desc()).all()
    return missions

@router.patch("/missions/{mission_id}/status")
def update_mission_status(
    mission_id: int,
    status_update: dict = Body(...),
    db: Session = Depends(get_db)
):
    """Rescuer mission status update: en_route -> on_scene -> completed.
    Completion triggers immediate rescue team reallocation to 'available'.
    """
    new_status = status_update.get("status")
    if new_status not in ["dispatched", "en_route", "on_scene", "completed"]:
        raise HTTPException(status_code=400, detail="Invalid mission status")

    mission = db.query(DispatchMission).filter(DispatchMission.id == mission_id).first()
    if not mission:
        raise HTTPException(status_code=404, detail="Mission not found")

    mission.status = new_status
    team = db.query(RescueTeam).filter(RescueTeam.id == mission.rescue_team_id).first()
    incident = db.query(Incident).filter(Incident.id == mission.incident_id).first()

    if new_status == "completed":
        mission.completed_at = datetime.utcnow()
        if incident:
            incident.status = "resolved"
        # Immediate reallocation: team becomes available for next critical task!
        if team:
            team.status = "available"
    elif new_status == "on_scene":
        if team:
            team.status = "on_scene"
    elif new_status == "en_route":
        if team:
            team.status = "en_route"

    db.commit()
    db.refresh(mission)
    return {
        "mission_id": mission.id,
        "new_status": mission.status,
        "team_status": team.status if team else None,
        "incident_status": incident.status if incident else None,
        "reallocated": new_status == "completed"
    }
