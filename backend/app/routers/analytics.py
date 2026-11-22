from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func

from backend.app.database import get_db
from backend.app.models.models import Report, Incident, RescueTeam, Hospital, DispatchMission, VolunteerTask

router = APIRouter(prefix="/analytics", tags=["Analytics"])

@router.get("/summary")
def get_analytics_summary(db: Session = Depends(get_db)):
    total_reports = db.query(Report).count()
    verified_reports = db.query(Report).filter(Report.is_verified == True).count()
    duplicate_reports = db.query(Report).filter(Report.is_duplicate == True).count()
    
    total_incidents = db.query(Incident).count()
    active_incidents = db.query(Incident).filter(Incident.status.in_(["verifying", "verified", "dispatched"])).count()
    resolved_incidents = db.query(Incident).filter(Incident.status == "resolved").count()

    # Priority distribution
    priority_counts = {1: 0, 2: 0, 3: 0, 4: 0, 5: 0}
    inc_prio = db.query(Incident.priority_level, func.count(Incident.id)).group_by(Incident.priority_level).all()
    for p, c in inc_prio:
        if p in priority_counts:
            priority_counts[p] = c

    # Teams status
    total_teams = db.query(RescueTeam).count()
    available_teams = db.query(RescueTeam).filter(RescueTeam.status == "available").count()
    deployed_teams = db.query(RescueTeam).filter(RescueTeam.status.in_(["en_route", "on_scene"])).count()

    # Hospital capacity
    hospitals = db.query(Hospital).all()
    total_beds = sum(h.total_beds for h in hospitals)
    available_beds = sum(h.available_beds for h in hospitals)
    icu_total = sum(h.icu_total for h in hospitals)
    icu_available = sum(h.icu_available for h in hospitals)

    # Missions
    total_missions = db.query(DispatchMission).count()
    active_missions = db.query(DispatchMission).filter(DispatchMission.status != "completed").count()

    return {
        "reports": {
            "total": total_reports,
            "verified": verified_reports,
            "duplicate_merges_avoided": duplicate_reports,
            "human_review_flagged": total_reports - verified_reports
        },
        "incidents": {
            "total": total_incidents,
            "active": active_incidents,
            "resolved": resolved_incidents,
            "priority_distribution": priority_counts
        },
        "rescuers": {
            "total_teams": total_teams,
            "available": available_teams,
            "deployed": deployed_teams
        },
        "hospitals": {
            "count": len(hospitals),
            "total_beds": total_beds,
            "available_beds": available_beds,
            "icu_total": icu_total,
            "icu_available": icu_available,
            "bed_occupancy_rate": round(((total_beds - available_beds) / max(1, total_beds)) * 100, 1)
        },
        "missions": {
            "total": total_missions,
            "active": active_missions
        }
    }
