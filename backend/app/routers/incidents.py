from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from datetime import datetime
import json

from backend.app.database import get_db
from backend.app.models.models import Incident, Report
from backend.app.schemas.schemas import IncidentResponse, IncidentOverride, ReportResponse

router = APIRouter(prefix="/incidents", tags=["Incidents"])

@router.get("", response_model=List[IncidentResponse])
def get_incidents(
    status: Optional[str] = None,
    min_priority: Optional[int] = None,
    db: Session = Depends(get_db)
):
    """List verified incidents ordered by Priority Level descending (Level 5 first)."""
    query = db.query(Incident)
    if status:
        query = query.filter(Incident.status == status)
    if min_priority:
        query = query.filter(Incident.priority_level >= min_priority)
    
    # Priority level descending (5 -> 1), then updated_at descending
    incidents = query.order_by(Incident.priority_level.desc(), Incident.updated_at.desc()).all()
    
    results = []
    for inc in incidents:
        reports_count = db.query(Report).filter(Report.incident_id == inc.id).count()
        inc_dict = IncidentResponse.model_validate(inc)
        inc_dict.reports_count = reports_count
        results.append(inc_dict)
    return results

@router.get("/{incident_id}")
def get_incident_detail(incident_id: int, db: Session = Depends(get_db)):
    """Fetch incident details along with all merged citizen reports."""
    incident = db.query(Incident).filter(Incident.id == incident_id).first()
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    
    reports = db.query(Report).filter(Report.incident_id == incident_id).all()
    ai_meta = json.loads(incident.ai_analysis_json) if incident.ai_analysis_json else {}

    return {
        "incident": IncidentResponse.model_validate(incident),
        "reports": [ReportResponse.model_validate(r) for r in reports],
        "ai_analysis": ai_meta
    }

@router.patch("/{incident_id}/override", response_model=IncidentResponse)
def override_incident(incident_id: int, override: IncidentOverride, db: Session = Depends(get_db)):
    """Incident Commander override: adjust priority level or status (Human-in-the-loop)."""
    incident = db.query(Incident).filter(Incident.id == incident_id).first()
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")

    if override.priority_level is not None:
        if not (1 <= override.priority_level <= 5):
            raise HTTPException(status_code=400, detail="Priority level must be between 1 and 5")
        incident.priority_level = override.priority_level

    if override.status is not None:
        incident.status = override.status

    if override.total_victims is not None:
        incident.total_victims = override.total_victims

    incident.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(incident)
    return incident
