from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy.orm import Session
from datetime import datetime

from backend.app.database import get_db
from backend.app.models.models import VolunteerTask
from backend.app.schemas.schemas import VolunteerTaskResponse

router = APIRouter(prefix="/volunteers", tags=["Volunteers"])

@router.get("/tasks", response_model=List[VolunteerTaskResponse])
def get_volunteer_tasks(status: Optional[str] = None, db: Session = Depends(get_db)):
    """Fetch approved volunteer assignments to coordinate relief and prevent duplicate effort."""
    query = db.query(VolunteerTask)
    if status:
        query = query.filter(VolunteerTask.status == status)
    return query.order_by(VolunteerTask.created_at.desc()).all()

@router.post("/tasks/{task_id}/join", response_model=VolunteerTaskResponse)
def join_task(task_id: int, db: Session = Depends(get_db)):
    """Volunteer registers for a specific approved task."""
    task = db.query(VolunteerTask).filter(VolunteerTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Volunteer task not found")

    if task.assigned_volunteers >= task.required_volunteers:
        raise HTTPException(status_code=400, detail="This task has already reached required volunteer quota")

    task.assigned_volunteers += 1
    if task.assigned_volunteers >= task.required_volunteers:
        task.status = "in_progress"

    db.commit()
    db.refresh(task)
    return task

@router.post("/tasks", response_model=VolunteerTaskResponse)
def create_task(task_in: dict = Body(...), db: Session = Depends(get_db)):
    """Authority approves and posts a coordinated volunteer task."""
    new_task = VolunteerTask(
        title=task_in.get("title", "Community Relief Support"),
        description=task_in.get("description", "Aid distribution and shelter assistance"),
        disaster_type=task_in.get("disaster_type", "general"),
        latitude=float(task_in.get("latitude", 28.67)),
        longitude=float(task_in.get("longitude", 77.45)),
        required_volunteers=int(task_in.get("required_volunteers", 5)),
        assigned_volunteers=0,
        status="open"
    )
    db.add(new_task)
    db.commit()
    db.refresh(new_task)
    return new_task

@router.patch("/tasks/{task_id}/complete", response_model=VolunteerTaskResponse)
def complete_task(task_id: int, db: Session = Depends(get_db)):
    task = db.query(VolunteerTask).filter(VolunteerTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Volunteer task not found")
    task.status = "completed"
    db.commit()
    db.refresh(task)
    return task
