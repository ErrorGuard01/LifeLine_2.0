import os
import uuid
import json
import logging
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, Query
from sqlalchemy.orm import Session
from datetime import datetime

from backend.app.database import get_db
from backend.app.models.models import Report, Incident, User, RescueTeam, DispatchMission
from backend.app.schemas.schemas import ReportResponse, SMSReportCreate, OfflineSyncBatch, ReportCreate
from backend.app.core.config import settings

# AI pipeline
from backend.app.ai.nlp_classifier import nlp_classifier
from backend.app.ai.speech_transcriber import speech_transcriber
from backend.app.ai.vision_validator import vision_validator
from backend.app.ai.duplicate_detector import duplicate_detector
from backend.app.ai.verification_gate import verification_gate
from backend.app.ai.priority_classifier import priority_classifier

logger = logging.getLogger("lifeline.reports")
router = APIRouter(prefix="/reports", tags=["Reports"])

def process_report_pipeline(
    db: Session,
    description: str,
    latitude: float,
    longitude: float,
    victims_count: int = 0,
    trapped_count: int = 0,
    has_injuries: bool = False,
    accessibility_status: str = "open",
    channel: str = "web",
    address: Optional[str] = None,
    photo_path: Optional[str] = None,
    audio_path: Optional[str] = None,
    custom_ticket_id: Optional[str] = None,
    user_id: Optional[int] = None
) -> Report:
    """Core AI processing pipeline: Whisper -> NLP -> YOLO -> Verification Gate -> Duplicate Detection -> Priority Classification"""
    ticket_id = custom_ticket_id or str(uuid.uuid4())[:8].upper()

    # 1. Audio Speech-to-Text (Whisper)
    transcribed_text = ""
    speech_res = None
    if audio_path and os.path.exists(audio_path):
        speech_res = speech_transcriber.transcribe_audio(audio_path)
        if speech_res.get("success"):
            transcribed_text = speech_res.get("text", "")

    # Combine text
    combined_text = (description + (" [Voice: " + transcribed_text + "]" if transcribed_text else "")).strip()

    # 2. NLP Disaster Type Classification
    nlp_res = nlp_classifier.classify_text(combined_text)
    disaster_type = nlp_res["disaster_type"]
    if nlp_res["extracted_victims"] > victims_count:
        victims_count = nlp_res["extracted_victims"]

    # 3. YOLO Vision Validation
    vision_res = None
    if photo_path and os.path.exists(photo_path):
        vision_res = vision_validator.analyze_image(photo_path)
        # If image indicates flood or fire with higher certainty, align disaster type
        if vision_res.get("is_disaster_detected") and vision_res.get("primary_hazard") in ["fire", "flood_water", "collapsed_structure"]:
            mapped_hazard = {
                "fire": "fire",
                "flood_water": "flood",
                "collapsed_structure": "building_collapse"
            }.get(vision_res.get("primary_hazard"), disaster_type)
            if disaster_type == "general_emergency":
                disaster_type = mapped_hazard

    # 4. Multimodal Confidence Fusion & Verification Gate
    gate_res = verification_gate.evaluate_verification(
        nlp_res=nlp_res,
        vision_res=vision_res,
        speech_res=speech_res,
        has_gps=bool(latitude and longitude)
    )

    is_verified = gate_res["is_verified"]
    confidence_score = gate_res["fused_confidence"]

    # Construct AI metadata record
    ai_metadata = {
        "nlp": nlp_res,
        "vision": vision_res,
        "speech": speech_res,
        "gate": gate_res,
        "timestamp": datetime.utcnow().isoformat()
    }

    report = Report(
        ticket_id=ticket_id,
        user_id=user_id,
        description=description,
        transcribed_text=transcribed_text,
        disaster_type=disaster_type,
        photo_url=photo_path,
        audio_url=audio_path,
        latitude=latitude,
        longitude=longitude,
        address=address or f"Coordinates ({latitude:.4f}, {longitude:.4f})",
        victims_count=victims_count,
        trapped_count=trapped_count,
        has_injuries=has_injuries,
        accessibility_status=accessibility_status,
        channel=channel,
        is_verified=is_verified,
        verification_confidence=confidence_score,
        status="verified" if is_verified else "flagged_human_review",
        ai_metadata=json.dumps(ai_metadata)
    )

    # 5. Duplicate Detection & Incident Association
    if is_verified:
        # Fetch active open incidents
        active_incidents = db.query(Incident).filter(Incident.status.in_(["verifying", "verified", "dispatched"])).all()
        incidents_data = []
        for inc in active_incidents:
            inc_meta = json.loads(inc.ai_analysis_json) if inc.ai_analysis_json else {}
            incidents_data.append({
                "id": inc.id,
                "title": inc.title,
                "disaster_type": inc.disaster_type,
                "latitude": inc.latitude,
                "longitude": inc.longitude,
                "description": inc.title,
                "image_fingerprint": inc_meta.get("image_fingerprint", "")
            })

        new_report_data = {
            "description": combined_text,
            "disaster_type": disaster_type,
            "latitude": latitude,
            "longitude": longitude,
            "image_fingerprint": vision_res.get("image_fingerprint", "") if vision_res else ""
        }

        dup_match = duplicate_detector.find_best_incident_match(new_report_data, incidents_data)

        if dup_match:
            # Report is duplicate of existing incident: merge
            matched_inc = db.query(Incident).filter(Incident.id == dup_match["incident_id"]).first()
            report.is_duplicate = True
            report.duplicate_similarity_score = dup_match["evaluation"]["composite_score"]
            report.incident_id = matched_inc.id
            report.status = "duplicate_merged"

            # Aggregate into incident
            matched_inc.total_victims = max(matched_inc.total_victims, matched_inc.total_victims + victims_count)
            matched_inc.trapped_count = max(matched_inc.trapped_count, trapped_count)
            if has_injuries:
                matched_inc.medical_urgency = min(1.0, matched_inc.medical_urgency + 0.2)
            matched_inc.updated_at = datetime.utcnow()
            ai_metadata["duplicate_detection"] = dup_match["evaluation"]
            report.ai_metadata = json.dumps(ai_metadata)

        else:
            # 6. Priority Classification for New Incident
            prio_res = priority_classifier.compute_priority(
                disaster_type=disaster_type,
                damage_score=vision_res.get("damage_score", 0.5) if vision_res else 0.4,
                victims_count=victims_count,
                trapped_count=trapped_count,
                has_injuries=has_injuries,
                accessibility_status=accessibility_status,
                nlp_urgency_score=nlp_res.get("urgency_score", 0.3)
            )

            new_incident = Incident(
                title=f"{disaster_type.replace('_', ' ').title()} at {address or f'Sector ({latitude:.3f}, {longitude:.3f})'}",
                disaster_type=disaster_type,
                priority_level=prio_res["priority_level"],
                status="verified",
                latitude=latitude,
                longitude=longitude,
                address=address or f"Location ({latitude:.4f}, {longitude:.4f})",
                total_victims=victims_count,
                trapped_count=trapped_count,
                medical_urgency=prio_res["medical_score"],
                severity_score=prio_res["severity_score"],
                confidence_score=confidence_score,
                hazard_radius_meters=250.0 if prio_res["priority_level"] >= 4 else 150.0,
                ai_analysis_json=json.dumps({
                    "priority_analysis": prio_res,
                    "verification": gate_res,
                    "image_fingerprint": vision_res.get("image_fingerprint", "") if vision_res else ""
                })
            )
            db.add(new_incident)
            db.flush() # obtain new_incident.id

            report.incident_id = new_incident.id
            ai_metadata["priority_analysis"] = prio_res
            report.ai_metadata = json.dumps(ai_metadata)

    db.add(report)
    db.commit()
    db.refresh(report)
    return report

@router.post("", response_model=ReportResponse)
async def submit_report(
    description: str = Form(...),
    latitude: float = Form(...),
    longitude: float = Form(...),
    address: Optional[str] = Form(None),
    victims_count: int = Form(0),
    trapped_count: int = Form(0),
    has_injuries: bool = Form(False),
    accessibility_status: str = Form("open"),
    channel: str = Form("web"),
    ticket_id: Optional[str] = Form(None),
    photo: Optional[UploadFile] = File(None),
    audio: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db)
):
    """Multipart multimodal emergency report submission."""
    photo_path = None
    if photo and photo.filename:
        filename = f"img_{uuid.uuid4().hex[:8]}_{photo.filename}"
        photo_path = os.path.join(settings.UPLOAD_DIR, filename)
        content = await photo.read()
        with open(photo_path, "wb") as f:
            f.write(content)

    audio_path = None
    if audio and audio.filename:
        filename = f"aud_{uuid.uuid4().hex[:8]}_{audio.filename}"
        audio_path = os.path.join(settings.UPLOAD_DIR, filename)
        content = await audio.read()
        with open(audio_path, "wb") as f:
            f.write(content)

    report = process_report_pipeline(
        db=db,
        description=description,
        latitude=latitude,
        longitude=longitude,
        address=address,
        victims_count=victims_count,
        trapped_count=trapped_count,
        has_injuries=has_injuries,
        accessibility_status=accessibility_status,
        channel=channel,
        photo_path=photo_path,
        audio_path=audio_path,
        custom_ticket_id=ticket_id
    )
    return report

@router.post("/json", response_model=ReportResponse)
def submit_report_json(report_in: ReportCreate, db: Session = Depends(get_db)):
    """JSON report submission for testing, API clients, and offline sync."""
    report = process_report_pipeline(
        db=db,
        description=report_in.description,
        latitude=report_in.latitude,
        longitude=report_in.longitude,
        address=report_in.address,
        victims_count=report_in.victims_count,
        trapped_count=report_in.trapped_count,
        has_injuries=report_in.has_injuries,
        accessibility_status=report_in.accessibility_status,
        channel=report_in.channel,
        custom_ticket_id=report_in.ticket_id
    )
    return report

@router.post("/sms-fallback", response_model=ReportResponse)
def submit_sms_report(sms_in: SMSReportCreate, db: Session = Depends(get_db)):
    """SMS emergency ingest: parses format LL#DISASTER#LAT#LNG#VICTIMS#MSG or free text."""
    msg = sms_in.message.strip()
    disaster_type = "general_emergency"
    lat, lng = 28.6692, 77.4538 # Default Ghaziabad center if absent
    victims = 1
    desc = msg

    if msg.startswith("LL#") or "#" in msg:
        parts = [p.strip() for p in msg.split("#") if p.strip()]
        # E.g. ["LL", "FLOOD", "28.6692", "77.4538", "4", "water rising"]
        if parts[0] == "LL":
            parts = parts[1:]
        if len(parts) >= 1:
            disaster_type = parts[0].lower()
        if len(parts) >= 3:
            try:
                lat = float(parts[1])
                lng = float(parts[2])
            except ValueError:
                pass
        if len(parts) >= 4:
            try:
                victims = int(parts[3])
            except ValueError:
                pass
        if len(parts) >= 5:
            desc = " ".join(parts[4:])

    report = process_report_pipeline(
        db=db,
        description=f"[SMS from {sms_in.sender_phone}]: {desc}",
        latitude=lat,
        longitude=lng,
        address=f"SMS Cell Triangulation ({lat:.4f}, {lng:.4f})",
        victims_count=victims,
        channel="sms"
    )
    return report

@router.post("/offline-sync")
def sync_offline_reports(batch: OfflineSyncBatch, db: Session = Depends(get_db)):
    """Receives array of offline reports stored locally in browser and batch syncs them."""
    processed = []
    for r in batch.reports:
        rep = process_report_pipeline(
            db=db,
            description=r.description,
            latitude=r.latitude,
            longitude=r.longitude,
            address=r.address,
            victims_count=r.victims_count,
            trapped_count=r.trapped_count,
            has_injuries=r.has_injuries,
            accessibility_status=r.accessibility_status,
            channel="offline_sync",
            custom_ticket_id=r.ticket_id
        )
        processed.append({
            "ticket_id": rep.ticket_id,
            "status": rep.status,
            "incident_id": rep.incident_id,
            "is_duplicate": rep.is_duplicate
        })
    return {"synchronized_count": len(processed), "results": processed}

@router.get("/track/{ticket_id}")
def track_report(ticket_id: str, db: Session = Depends(get_db)):
    """Citizens track the real-time progress and dispatch status of their submitted report."""
    report = db.query(Report).filter(Report.ticket_id == ticket_id.upper()).first()
    if not report:
        raise HTTPException(status_code=404, detail="Emergency ticket ID not found")
    
    incident = None
    mission = None
    team = None
    if report.incident_id:
        incident = db.query(Incident).filter(Incident.id == report.incident_id).first()
        if incident:
            mission = db.query(DispatchMission).filter(DispatchMission.incident_id == incident.id).first()
            if mission:
                team = db.query(RescueTeam).filter(RescueTeam.id == mission.rescue_team_id).first()

    ai_meta = json.loads(report.ai_metadata) if report.ai_metadata else {}

    return {
        "ticket_id": report.ticket_id,
        "submitted_at": report.created_at,
        "status": report.status,
        "is_verified": report.is_verified,
        "verification_confidence": report.verification_confidence,
        "is_duplicate": report.is_duplicate,
        "disaster_type": report.disaster_type,
        "incident": {
            "id": incident.id if incident else None,
            "title": incident.title if incident else None,
            "priority_level": incident.priority_level if incident else None,
            "status": incident.status if incident else None
        } if incident else None,
        "mission": {
            "status": mission.status if mission else "Awaiting Dispatch",
            "team_name": team.name if team else None,
            "team_contact": team.contact_phone if team else None,
            "estimated_arrival_min": mission.estimated_time_min if mission else None
        } if mission else None,
        "ai_summary": {
            "nlp_type": ai_meta.get("nlp", {}).get("disaster_type"),
            "priority_action": ai_meta.get("priority_analysis", {}).get("action_code"),
            "verification_status": ai_meta.get("gate", {}).get("status")
        }
    }

@router.get("", response_model=List[ReportResponse])
def list_reports(limit: int = 50, db: Session = Depends(get_db)):
    reports = db.query(Report).order_by(Report.created_at.desc()).limit(limit).all()
    return reports
