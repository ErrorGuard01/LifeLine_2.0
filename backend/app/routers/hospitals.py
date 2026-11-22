from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime

from backend.app.database import get_db
from backend.app.models.models import Hospital, DispatchMission, Incident
from backend.app.schemas.schemas import HospitalResponse, HospitalUpdate, MissionResponse

router = APIRouter(prefix="/hospitals", tags=["Hospitals"])

@router.get("", response_model=List[HospitalResponse])
def get_hospitals(status: Optional[str] = None, db: Session = Depends(get_db)):
    query = db.query(Hospital)
    if status:
        query = query.filter(Hospital.status == status)
    return query.all()

@router.patch("/{hospital_id}/capacity", response_model=HospitalResponse)
def update_capacity(hospital_id: int, update_data: HospitalUpdate, db: Session = Depends(get_db)):
    hospital = db.query(Hospital).filter(Hospital.id == hospital_id).first()
    if not hospital:
        raise HTTPException(status_code=404, detail="Hospital not found")

    if update_data.available_beds is not None:
        hospital.available_beds = max(0, min(hospital.total_beds, update_data.available_beds))
    if update_data.icu_available is not None:
        hospital.icu_available = max(0, min(hospital.icu_total, update_data.icu_available))
    if update_data.status is not None:
        hospital.status = update_data.status

    hospital.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(hospital)
    return hospital

@router.get("/{hospital_id}/incoming")
def get_incoming_patients(hospital_id: int, db: Session = Depends(get_db)):
    """Advance alerts of incoming patients for hospital triage and trauma readiness."""
    hospital = db.query(Hospital).filter(Hospital.id == hospital_id).first()
    if not hospital:
        raise HTTPException(status_code=404, detail="Hospital not found")

    active_missions = db.query(DispatchMission).filter(
        DispatchMission.hospital_id == hospital_id,
        DispatchMission.status.in_(["dispatched", "en_route", "on_scene"])
    ).all()

    incoming_alerts = []
    total_expected_victims = 0

    for m in active_missions:
        inc = db.query(Incident).filter(Incident.id == m.incident_id).first()
        victims = inc.total_victims if inc else 1
        total_expected_victims += victims
        incoming_alerts.append({
            "mission_id": m.id,
            "incident_title": inc.title if inc else "Emergency Transfer",
            "priority_level": inc.priority_level if inc else 3,
            "disaster_type": inc.disaster_type if inc else "unknown",
            "expected_victims": victims,
            "medical_urgency": inc.medical_urgency if inc else 0.5,
            "eta_minutes": m.estimated_time_min,
            "status": m.status
        })

    return {
        "hospital_id": hospital.id,
        "hospital_name": hospital.name,
        "available_beds": hospital.available_beds,
        "icu_available": hospital.icu_available,
        "total_incoming_patients": total_expected_victims,
        "alerts": incoming_alerts
    }
