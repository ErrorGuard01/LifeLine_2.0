import json
import logging
import math
import os
import uuid
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, Query, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.core.security import (
    create_access_token,
    get_optional_claims,
    mask_phone,
    require_authority,
    verify_password,
)
from backend.app.database import get_db
from backend.app.models.models import (
    Incident, Report, EmergencyStation, Unit, Shelter, Hospital, DispatchMission, User
)

# Real AI Intelligence Pipeline
from backend.app.ai.nlp_classifier import nlp_classifier
from backend.app.ai.speech_transcriber import speech_transcriber
from backend.app.ai.vision_validator import vision_validator
from backend.app.ai.duplicate_detector import duplicate_detector
from backend.app.ai.verification_gate import verification_gate
from backend.app.ai.priority_classifier import priority_classifier
from backend.app.ai.nearby_locator import (
    ensure_local_resources_for_location,
    find_nearest_resources,
    select_best_nearest_unit,
)

logger = logging.getLogger("lifeline.api")
router = APIRouter(tags=["LifeLine Unified API"])

UPLOADS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static", "uploads")
os.makedirs(UPLOADS_DIR, exist_ok=True)

ALLOWED_IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".gif"}
ALLOWED_VIDEO_EXTS = {".webm", ".mp4", ".avi", ".mov", ".mkv", ".3gp", ".ogg"}
ALLOWED_AUDIO_EXTS = {".wav", ".mp3", ".m4a", ".aac", ".flac"}
ALLOWED_UPLOAD_EXTS = ALLOWED_IMAGE_EXTS | ALLOWED_VIDEO_EXTS | ALLOWED_AUDIO_EXTS
VALID_INCIDENT_STATUSES = {"QUEUED", "VERIFIED", "DISPATCHED", "EN_ROUTE", "ON_SCENE", "RESOLVED"}


def _utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _is_valid_coords(lat: float, lon: float) -> bool:
    if not (math.isfinite(lat) and math.isfinite(lon)):
        return False
    if not (-90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0):
        return False
    if lat == 0.0 and lon == 0.0:
        return False
    return True


def _is_authority(claims: Optional[Dict[str, Any]]) -> bool:
    return bool(claims and str(claims.get("role", "")).lower() in ("authority", "commander", "admin"))


def haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (
        math.sin(dlat / 2.0) ** 2
        + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2.0) ** 2
    )
    return R * 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))


async def _broadcast(event: str, payload: Dict[str, Any]):
    try:
        from backend.app.main import ws_manager
        await ws_manager.broadcast(event, payload)
    except Exception:
        pass


# --- Pydantic Request Models ---
class LoginRequest(BaseModel):
    username: str
    password: str


class AssignManualRequest(BaseModel):
    incident_code: str
    unit_code: str


class UpdateStatusRequest(BaseModel):
    status: str
    note: Optional[str] = None


# 1. Authentication (Real PBKDF2 verification + Signed HS256 JWT)
@router.post("/auth/login")
def admin_login(creds: LoginRequest, db: Session = Depends(get_db)):
    uname = creds.username.strip().lower()
    pwd = creds.password.strip()

    if not uname or not pwd:
        return JSONResponse(status_code=400, content={"authenticated": False, "message": "Username and password required."})

    # Env-configurable demo commander passkey (defaults to lifeline@2026 for smooth presentations)
    demo_pwd = os.getenv("LIFELINE_ADMIN_PASSWORD", "lifeline@2026")
    if uname in ("admin", "officer") and pwd == demo_pwd:
        token = create_access_token({
            "sub": "admin@lifeline.org",
            "role": "authority",
            "badge": "OFFICER-CMD-2026",
            "name": "Incident Commander Dr. Sunil Kumar",
        })
        return {
            "authenticated": True,
            "badge": "OFFICER-CMD-2026",
            "name": "Incident Commander Dr. Sunil Kumar",
            "role": "authority",
            "sector": "National Capital Region / Pan-India Command",
            "token": token,
            "access_token": token,
            "token_type": "bearer",
        }

    # Strict DB user verification (ALWAYS checks hashed password!)
    user = db.query(User).filter(User.email == uname).first()
    if user and user.role in ("authority", "commander", "admin") and verify_password(pwd, user.hashed_password):
        badge = f"BADGE-{user.id:04d}"
        token = create_access_token({
            "sub": user.email,
            "uid": user.id,
            "role": user.role,
            "badge": badge,
            "name": user.full_name,
        })
        return {
            "authenticated": True,
            "badge": badge,
            "name": user.full_name,
            "role": user.role,
            "sector": "National Capital Region / Pan-India Command",
            "token": token,
            "access_token": token,
            "token_type": "bearer",
        }

    return JSONResponse(
        status_code=401,
        content={"authenticated": False, "message": "Access Denied: Invalid Officer Credentials."},
    )


# 2. Real-Time Emergency KPIs & System Stats
@router.get("/stats")
def get_stats(db: Session = Depends(get_db)):
    total = db.query(Incident).count()
    critical = db.query(Incident).filter(Incident.composite_severity >= 4.0).count()
    available_units = db.query(Unit).filter(Unit.status == "AVAILABLE").count()
    active_shelters = db.query(Shelter).filter(Shelter.status == "ACTIVE").count()

    missions = db.query(DispatchMission).filter(DispatchMission.estimated_time_min > 0).all()
    avg_eta = round(sum(m.estimated_time_min for m in missions) / len(missions), 1) if missions else 0.0

    return {
        "total_incidents": total,
        "critical_incidents": critical,
        "available_units": available_units,
        "active_shelters": active_shelters,
        "avg_response_time": avg_eta,
    }


# 3. List Incidents (Ordered by Severity descending; masks phone PII for public callers)
@router.get("/incidents")
def list_incidents(request: Request, db: Session = Depends(get_db)):
    claims = get_optional_claims(request)
    is_auth = _is_authority(claims)

    rows = db.query(Incident).order_by(Incident.composite_severity.desc(), Incident.id.desc()).all()
    formatted = []
    for r in rows:
        raw_phone = r.reporter_phone or "Emergency Direct Line"
        formatted.append({
            "incident_id": r.incident_code or f"INC-2026-{r.id:04d}",
            "incident_code": r.incident_code or f"INC-2026-{r.id:04d}",
            "reporter_name": r.reporter_name or "Anonymous",
            "reporter_phone": raw_phone if is_auth else mask_phone(raw_phone),
            "description": r.description or r.title,
            "demands": r.demands or "",
            "category": r.category or r.disaster_type.capitalize(),
            "needs": r.needs or "",
            "severity": round(r.composite_severity or float(r.priority_level), 1),
            "composite_severity": round(r.composite_severity or float(r.priority_level), 1),
            "latitude": r.latitude,
            "longitude": r.longitude,
            "image_url": r.image_url,
            "video_url": r.video_url,
            "status": r.status,
            "assigned_unit": r.assigned_unit_code,
            "timestamp": r.created_at.strftime("%Y-%m-%d %H:%M:%S") if r.created_at else "",
        })
    return {"incidents": formatted}


# 4. Lookup Incident by Phone or Code
@router.get("/incidents/lookup")
def lookup_incident(
    request: Request,
    query: Optional[str] = Query(None),
    phone: Optional[str] = Query(None),
    code: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    search_str = (query or phone or code or "").strip()
    if not search_str:
        raise HTTPException(status_code=400, detail="Search query (phone or incident code) is required.")

    digits_only = "".join(filter(str.isdigit, search_str))
    search_tail = digits_only[-10:] if len(digits_only) >= 7 else digits_only

    filters = [
        (Incident.incident_code == search_str),
        (Incident.reporter_phone == search_str),
    ]
    if search_tail:
        filters.append(Incident.reporter_phone.like(f"%{search_tail}%"))
    else:
        filters.append(Incident.reporter_phone.like(f"%{search_str}%"))

    from sqlalchemy import or_
    inc = db.query(Incident).filter(or_(*filters)).order_by(Incident.id.desc()).first()
    if not inc:
        raise HTTPException(status_code=404, detail="No matching disaster report found for the provided details.")

    is_auth = _is_authority(get_optional_claims(request))
    return enrich_incident_payload(inc, db, include_pii=is_auth)


# 5. Incident Details by Code or ID
@router.get("/incidents/{code}")
def get_incident_by_code(code: str, request: Request, db: Session = Depends(get_db)):
    inc = db.query(Incident).filter(
        (Incident.incident_code == code) | (Incident.id == int(code) if code.isdigit() else False)
    ).first()
    if not inc:
        raise HTTPException(status_code=404, detail="Incident not found.")

    is_auth = _is_authority(get_optional_claims(request))
    return enrich_incident_payload(inc, db, include_pii=is_auth)


def enrich_incident_payload(inc: Incident, db: Session, include_pii: bool = False):
    assigned_unit = None
    dispatch = None
    station = None

    if inc.assigned_unit_code:
        unit = db.query(Unit).filter(Unit.unit_code == inc.assigned_unit_code).first()
        if unit:
            assigned_unit = {
                "unit_code": unit.unit_code,
                "station_code": unit.station_code,
                "station_name": unit.station_name,
                "type": unit.type,
                "capabilities": unit.capabilities,
                "supplies_payload": unit.supplies_payload,
                "capacity": unit.capacity,
                "speed_kmh": unit.speed_kmh,
                "latitude": unit.latitude,
                "longitude": unit.longitude,
                "status": unit.status,
            }
            st = db.query(EmergencyStation).filter(EmergencyStation.station_code == unit.station_code).first()
            if st:
                station = {
                    "station_code": st.station_code,
                    "name": st.name,
                    "station_type": st.station_type,
                    "address": st.address,
                    "contact_number": st.contact_number,
                    "latitude": st.latitude,
                    "longitude": st.longitude,
                    "stockpile_supplies": st.stockpile_supplies,
                    "status": st.status,
                }

    # Strictly match DispatchMission for THIS incident (never leak another incident's mission)
    mission = db.query(DispatchMission).filter(
        DispatchMission.incident_id == inc.id
    ).order_by(DispatchMission.id.desc()).first()

    if mission:
        dist_actual = haversine(station["latitude"], station["longitude"], inc.latitude, inc.longitude) if station else mission.distance_km
        dispatch = {
            "incident_code": inc.incident_code,
            "unit_code": mission.unit_code,
            "station_code": station["station_code"] if station else "STATION-01",
            "station_name": station["name"] if station else "Regional Emergency Base",
            "distance_km": round(mission.distance_km if mission.distance_km else dist_actual, 2),
            "travel_time_minutes": round(mission.estimated_time_min, 1),
            "supplies_dispatched": mission.supplies_dispatched,
            "xai_rationale": mission.xai_rationale,
        }
    elif assigned_unit and station:
        dist_km = haversine(station["latitude"], station["longitude"], inc.latitude, inc.longitude)
        time_mins = (dist_km / max(assigned_unit["speed_kmh"], 20.0)) * 60.0
        dispatch = {
            "incident_code": inc.incident_code,
            "unit_code": assigned_unit["unit_code"],
            "station_code": station["station_code"],
            "station_name": station["name"],
            "distance_km": round(dist_km, 2),
            "travel_time_minutes": round(time_mins, 1),
            "supplies_dispatched": assigned_unit["supplies_payload"],
            "xai_rationale": f"Auto-allocated from nearest station '{station['name']}' ({dist_km:.2f} km). ETA: {time_mins:.1f} mins.",
        }

    nearest_resources = find_nearest_resources(
        lat=inc.latitude,
        lon=inc.longitude,
        db=db,
        limit_per_group=5,
        allow_live=False,
        assigned_unit_code=inc.assigned_unit_code,
    )
    closest_avail_km = nearest_resources.get("closest_station_km")
    current_dist_km = dispatch["distance_km"] if dispatch else None
    is_distant_dispatch = bool(
        current_dist_km is not None
        and (
            current_dist_km > 50.0
            or (closest_avail_km is not None and current_dist_km > max(closest_avail_km + 15.0, closest_avail_km * 3.0))
        )
    )

    ai_meta = {}
    if inc.ai_analysis_json:
        try:
            ai_meta = json.loads(inc.ai_analysis_json)
        except Exception:
            ai_meta = {}

    raw_phone = inc.reporter_phone or "Emergency Line"
    return {
        "incident": {
            "id": inc.id,
            "incident_code": inc.incident_code,
            "reporter_name": inc.reporter_name or "Anonymous",
            "reporter_phone": raw_phone if include_pii else mask_phone(raw_phone),
            "description": inc.description or inc.title,
            "demands": inc.demands or "",
            "category": inc.category or inc.disaster_type.capitalize(),
            "disaster_type": inc.disaster_type,
            "needs": inc.needs or "",
            "severity": round(inc.composite_severity or float(inc.priority_level), 1),
            "composite_severity": round(inc.composite_severity or float(inc.priority_level), 1),
            "latitude": inc.latitude,
            "longitude": inc.longitude,
            "status": inc.status,
            "assigned_unit_code": inc.assigned_unit_code,
            "image_url": inc.image_url,
            "video_url": inc.video_url,
            "confidence_score": round(inc.confidence_score or 0.0, 3),
            "confirmations_count": inc.confirmations_count or 1,
            "ai_engines": {
                "nlp": (ai_meta.get("nlp") or {}).get("engine", "legacy"),
                "vision": (ai_meta.get("vision") or {}).get("engine", "none"),
                "speech": (ai_meta.get("speech") or {}).get("engine", "none"),
            },
            "created_at": inc.created_at.strftime("%Y-%m-%d %H:%M:%S") if inc.created_at else "",
        },
        "assigned_unit": assigned_unit,
        "dispatch": dispatch,
        "station": station,
        "is_distant_dispatch": is_distant_dispatch,
        "nearest_resources": nearest_resources,
    }


# 6. Citizen Emergency Intake (Validated GPS & Uploads + Real Multi-Modal AI Gatekeeper)
@router.post("/incidents/report")
async def report_incident(
    reporter_name: str = Form(...),
    reporter_phone: str = Form(...),
    description: str = Form(...),
    demands: Optional[str] = Form(None),
    category: Optional[str] = Form(None),
    needs: Optional[str] = Form(None),
    latitude: float = Form(28.6752),
    longitude: float = Form(77.5020),
    files: List[UploadFile] = File([]),
    db: Session = Depends(get_db),
):
    trimmed_name = reporter_name.strip()[:100]
    trimmed_phone = reporter_phone.strip()[:30]
    clean_desc = description.strip()[:2000]

    if not trimmed_name or not trimmed_phone:
        return JSONResponse(
            status_code=400,
            content={"status": "error", "message": "Contact details (Full Name and Phone Number) are required."},
        )

    if not _is_valid_coords(latitude, longitude):
        return JSONResponse(
            status_code=400,
            content={
                "status": "error",
                "message": "Invalid GPS coordinates. Latitude must be between -90 and 90, longitude between -180 and 180.",
            },
        )

    # Validate and save uploaded files (strict allowlist + 10 MB cap)
    image_paths: List[str] = []
    video_paths: List[str] = []
    primary_img_disk_path = None
    primary_aud_disk_path = None

    for f in files:
        if not f.filename:
            continue
        ext = os.path.splitext(os.path.basename(f.filename))[1].lower()
        if ext not in ALLOWED_UPLOAD_EXTS:
            return JSONResponse(
                status_code=400,
                content={
                    "status": "error",
                    "message": f"Unsupported or unsafe file type '{ext}'. Allowed: images, videos, and audio clips only.",
                },
            )

        content = await f.read()
        if len(content) > settings.MAX_UPLOAD_BYTES:
            return JSONResponse(
                status_code=400,
                content={
                    "status": "error",
                    "message": f"File '{f.filename}' exceeds the 10 MB maximum upload limit.",
                },
            )
        if not content:
            continue

        unique_fname = f"{int(_utc_now().timestamp() * 1000)}-{uuid.uuid4().hex[:8]}{ext}"
        saved_disk_path = os.path.join(UPLOADS_DIR, unique_fname)
        with open(saved_disk_path, "wb") as buffer:
            buffer.write(content)

        web_url = f"/uploads/{unique_fname}"
        if ext in ALLOWED_VIDEO_EXTS:
            video_paths.append(web_url)
        elif ext in ALLOWED_AUDIO_EXTS:
            if not primary_aud_disk_path:
                primary_aud_disk_path = saved_disk_path
        else:
            image_paths.append(web_url)
            if not primary_img_disk_path:
                primary_img_disk_path = saved_disk_path

    image_url_str = ",".join(image_paths) if image_paths else None
    video_url_str = ",".join(video_paths) if video_paths else None

    # A. Speech Transcription (Real Whisper only; never fabricates fake flood text!)
    transcribed_text = ""
    speech_res = None
    if primary_aud_disk_path:
        speech_res = speech_transcriber.transcribe_audio(primary_aud_disk_path)
        if speech_res.get("success"):
            transcribed_text = speech_res.get("text", "")

    corpus_text = f"{clean_desc} {demands or ''} {needs or ''} {transcribed_text}".strip()

    # B. Real CrisisMMD v2.0 NLP Ensemble + Multilingual Lexicon
    nlp_res = nlp_classifier.classify_text(corpus_text)
    inferred_cat = (category or "").strip() or nlp_res["disaster_type"].replace("_", " ").title()

    # C. Real MobileNetV3-Small Vision Validation + OpenCV Hazard Hints
    vision_res = None
    if primary_img_disk_path:
        vision_res = vision_validator.analyze_image(primary_img_disk_path)

    # D. Multimodal Verification Gate
    gate_res = verification_gate.evaluate_verification(
        nlp_res=nlp_res,
        vision_res=vision_res,
        speech_res=speech_res if (speech_res and speech_res.get("success")) else None,
        has_gps=True,
    )

    # Strict prank / non-disaster block (uses NLP prank signal + authenticity checks)
    has_disaster_cue = bool(nlp_res.get("has_keyword_cue")) or (
        nlp_res.get("ml_confidence", 0.0) >= 0.55 and nlp_res.get("disaster_type") != "general_emergency"
    )
    is_prank = bool(nlp_res.get("is_prank_signal"))
    vision_confirmed = bool(vision_res and vision_res.get("is_disaster_detected"))

    if is_prank or (not has_disaster_cue and not vision_confirmed and not transcribed_text):
        logger.warning(f"[AI Gatekeeper BLOCKED] Prank/non-disaster report from '{trimmed_name}': {corpus_text[:120]}")
        return JSONResponse(
            status_code=403,
            content={
                "status": "rejected_fake",
                "is_fake": True,
                "title": "Emergency Alert Flagged as Fake / Non-Disaster",
                "fake_reason": "AI Authenticity Filter detected prank phraseology or zero verified disaster signals.",
                "warning_message": "PLEASE DO NOT SUBMIT FAKE DISASTER REPORTS. False emergency calls waste critical life-saving rescue vehicles and are punishable under the Disaster Management Act.",
                "message": "Report rejected by LifeLine Multi-Modal AI Authenticity Gatekeeper.",
            },
        )

    # E. Priority Classification (1 to 5)
    prio_res = priority_classifier.compute_priority(
        disaster_type=nlp_res["disaster_type"],
        damage_score=vision_res.get("damage_score", 0.5) if vision_res else 0.4,
        victims_count=nlp_res.get("extracted_victims", 0),
        nlp_urgency_score=nlp_res.get("urgency_score", 0.3),
    )
    composite_sev = round(min(5.0, prio_res.get("composite_score", 0.7) * 4.0 + 1.0), 1)

    # F. REAL Equation 3.1 Duplicate Detection (S = αT + βI + γG + type compatibility!)
    active_incidents = db.query(Incident).filter(Incident.status != "RESOLVED").all()
    new_fp = vision_res.get("image_fingerprint", "") if vision_res else ""
    new_report_payload = {
        "description": clean_desc,
        "transcribed_text": transcribed_text,
        "disaster_type": nlp_res["disaster_type"],
        "image_fingerprint": new_fp,
        "latitude": latitude,
        "longitude": longitude,
    }

    best_dup = None
    best_dup_score = -1.0
    for inc in active_incidents:
        # Never merge two clearly different disaster types (e.g., Fire vs. Medical Heart Attack at same building!)
        if (
            nlp_res["disaster_type"] != "general_emergency"
            and inc.disaster_type != "general_emergency"
            and nlp_res["disaster_type"] != inc.disaster_type
        ):
            continue

        inc_fp = ""
        if inc.ai_analysis_json:
            try:
                inc_fp = ((json.loads(inc.ai_analysis_json)).get("vision") or {}).get("image_fingerprint", "")
            except Exception:
                inc_fp = ""

        eval_res = duplicate_detector.evaluate_duplicate(new_report_payload, {
            "id": inc.id,
            "title": inc.title or "",
            "disaster_type": inc.disaster_type or "",
            "description": inc.description or "",
            "image_fingerprint": inc_fp,
            "latitude": inc.latitude,
            "longitude": inc.longitude,
        })
        if eval_res["is_duplicate"] and eval_res["composite_score"] > best_dup_score:
            best_dup_score = eval_res["composite_score"]
            best_dup = (inc, eval_res)

    if best_dup:
        matched_inc, dup_eval = best_dup
        matched_inc.confirmations_count = (matched_inc.confirmations_count or 1) + 1
        matched_inc.composite_severity = min(5.0, round((matched_inc.composite_severity or 3.0) + 0.2, 1))
        matched_inc.updated_at = _utc_now()
        all_imgs = [matched_inc.image_url, image_url_str]
        matched_inc.image_url = ",".join(filter(None, all_imgs)) if any(all_imgs) else None
        all_vids = [matched_inc.video_url, video_url_str]
        matched_inc.video_url = ",".join(filter(None, all_vids)) if any(all_vids) else None
        db.commit()

        await _broadcast("duplicate_merged", {"incident_code": matched_inc.incident_code})
        return {
            "status": "success",
            "incident_code": matched_inc.incident_code,
            "category": matched_inc.category or inferred_cat,
            "composite_severity": matched_inc.composite_severity,
            "is_duplicate": True,
            "duplicate_similarity": dup_eval["composite_score"],
            "message": f"Report merged with matching nearby {matched_inc.category} incident (S = {dup_eval['composite_score']:.2f}).",
        }

    # Create New Incident
    cnt = db.query(Incident).count() + 1
    inc_code = f"INC-2026-{cnt:04d}"
    while db.query(Incident).filter(Incident.incident_code == inc_code).first():
        cnt += 1
        inc_code = f"INC-2026-{cnt:04d}"

    new_incident = Incident(
        incident_code=inc_code,
        title=f"{inferred_cat} Emergency near ({latitude:.4f}, {longitude:.4f})",
        disaster_type=nlp_res["disaster_type"],
        category=inferred_cat,
        priority_level=prio_res["priority_level"],
        status="QUEUED",
        latitude=latitude,
        longitude=longitude,
        reporter_name=trimmed_name,
        reporter_phone=trimmed_phone,
        description=clean_desc,
        demands=(demands or "").strip()[:1000],
        needs=(needs or "").strip()[:500],
        image_url=image_url_str,
        video_url=video_url_str,
        composite_severity=composite_sev,
        confidence_score=gate_res["fused_confidence"],
        total_victims=nlp_res.get("extracted_victims", 0),
        ai_analysis_json=json.dumps({
            "nlp": nlp_res,
            "vision": vision_res,
            "speech": speech_res,
            "gate": gate_res,
            "priority": prio_res,
        }),
        created_at=_utc_now(),
        updated_at=_utc_now(),
    )
    db.add(new_incident)
    db.flush()

    db.add(Report(
        ticket_id=str(uuid.uuid4())[:8].upper(),
        incident_id=new_incident.id,
        description=clean_desc,
        transcribed_text=transcribed_text or None,
        disaster_type=nlp_res["disaster_type"],
        photo_url=image_url_str,
        latitude=latitude,
        longitude=longitude,
        is_verified=gate_res["is_verified"],
        verification_confidence=gate_res["fused_confidence"],
        status="verified" if gate_res["is_verified"] else "submitted",
        created_at=_utc_now(),
    ))
    db.flush()

    # G. Proximity-First Geospatial Dispatch (live OSM discovery if no DB unit < 25 km)
    try:
        ensure_local_resources_for_location(latitude, longitude, db, max_acceptable_km=25.0, allow_live=True)
    except Exception as exc:
        logger.warning(f"Live nearby resource discovery skipped: {exc}")

    avail_units = db.query(Unit).filter(Unit.status == "AVAILABLE").all()
    chosen_unit, chosen_dist, chosen_time, rationale = select_best_nearest_unit(
        lat=latitude,
        lon=longitude,
        available_units=avail_units,
        corpus_text=corpus_text,
    )

    nearest_resources = find_nearest_resources(
        lat=latitude,
        lon=longitude,
        db=db,
        limit_per_group=5,
        allow_live=False,
        assigned_unit_code=chosen_unit.unit_code if chosen_unit else None,
    )

    if chosen_unit:
        chosen_dist = round(chosen_dist, 2)
        chosen_time = round(chosen_time, 1)
        new_incident.status = "DISPATCHED"
        new_incident.assigned_unit_code = chosen_unit.unit_code
        chosen_unit.status = "DISPATCHED"
        chosen_unit.last_dispatch_at = _utc_now()

        db.add(DispatchMission(
            incident_id=new_incident.id,
            unit_code=chosen_unit.unit_code,
            status="dispatched",
            distance_km=chosen_dist,
            estimated_time_min=chosen_time,
            supplies_dispatched=chosen_unit.supplies_payload,
            xai_rationale=rationale,
            dispatched_at=_utc_now(),
        ))
        db.commit()
        await _broadcast("dispatched", {"incident_code": inc_code, "unit_code": chosen_unit.unit_code})

        return {
            "status": "success",
            "incident_code": inc_code,
            "category": inferred_cat,
            "severity_level": composite_sev,
            "is_duplicate": False,
            "is_dispatched": True,
            "assigned_unit": chosen_unit.unit_code,
            "unit_type": chosen_unit.type,
            "station_code": chosen_unit.station_code,
            "station_name": chosen_unit.station_name,
            "distance_km": chosen_dist,
            "travel_time_minutes": chosen_time,
            "supplies_dispatched": chosen_unit.supplies_payload,
            "nearest_resources": nearest_resources,
            "ai_engines": {
                "nlp": nlp_res.get("engine"),
                "vision": vision_res.get("engine") if vision_res else "none",
                "speech": speech_res.get("engine") if speech_res else "none",
            },
            "message": f"Disaster verified. Nearest rescue station '{chosen_unit.station_name}' dispatched {chosen_unit.type} ({chosen_unit.unit_code}) ({chosen_dist} km away, ETA: {chosen_time} mins).",
        }

    db.commit()
    await _broadcast("new_incident", {"incident_code": inc_code})
    return {
        "status": "success",
        "incident_code": inc_code,
        "category": inferred_cat,
        "severity_level": composite_sev,
        "is_duplicate": False,
        "is_dispatched": False,
        "nearest_resources": nearest_resources,
        "message": "Incident report verified and logged. All emergency units currently engaged; queued for next returning team.",
    }


# 7. Manual Dispatch Override (Authority RBAC Required!)
@router.post("/incidents/assign-manual")
async def assign_manual(
    payload: AssignManualRequest,
    claims: Dict[str, Any] = Depends(require_authority),
    db: Session = Depends(get_db),
):
    inc = db.query(Incident).filter(Incident.incident_code == payload.incident_code).first()
    if not inc:
        raise HTTPException(status_code=404, detail="Incident not found.")

    unit = db.query(Unit).filter(Unit.unit_code == payload.unit_code).first()
    if not unit:
        raise HTTPException(status_code=404, detail="Unit not found.")

    # Free previously assigned unit if switching units
    if inc.assigned_unit_code and inc.assigned_unit_code != unit.unit_code:
        old_u = db.query(Unit).filter(Unit.unit_code == inc.assigned_unit_code).first()
        if old_u:
            old_u.status = "AVAILABLE"

    dist_km = haversine(unit.latitude, unit.longitude, inc.latitude, inc.longitude)
    time_mins = round((dist_km / max(unit.speed_kmh, 20.0)) * 60.0, 1)
    officer = claims.get("name") or claims.get("sub") or "Authority Commander"
    rationale = f"Manual Override by {officer}: Unit {unit.unit_code} assigned to {inc.incident_code} ({dist_km:.2f} km, Est. {time_mins} mins)."

    inc.status = "DISPATCHED"
    inc.assigned_unit_code = unit.unit_code
    inc.updated_at = _utc_now()
    unit.status = "DISPATCHED"
    unit.last_dispatch_at = _utc_now()

    db.add(DispatchMission(
        incident_id=inc.id,
        unit_code=unit.unit_code,
        status="dispatched",
        distance_km=round(dist_km, 2),
        estimated_time_min=time_mins,
        supplies_dispatched=unit.supplies_payload,
        xai_rationale=rationale,
        dispatched_at=_utc_now(),
    ))
    db.commit()
    await _broadcast("dispatched", {"incident_code": inc.incident_code, "unit_code": unit.unit_code})

    return {
        "status": "success",
        "incident_code": inc.incident_code,
        "unit_code": unit.unit_code,
        "distance_km": round(dist_km, 2),
        "travel_time_minutes": time_mins,
        "rationale": rationale,
    }


# 7b. Incident Lifecycle Status Update (Auto-releases unit when RESOLVED!)
@router.patch("/incidents/{code}/status")
async def update_incident_status(
    code: str,
    payload: UpdateStatusRequest,
    claims: Dict[str, Any] = Depends(require_authority),
    db: Session = Depends(get_db),
):
    inc = db.query(Incident).filter(Incident.incident_code == code).first()
    if not inc:
        raise HTTPException(status_code=404, detail="Incident not found.")

    new_status = payload.status.strip().upper()
    if new_status not in VALID_INCIDENT_STATUSES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid status '{new_status}'. Allowed: {sorted(VALID_INCIDENT_STATUSES)}",
        )

    inc.status = new_status
    inc.updated_at = _utc_now()

    released_unit = None
    if new_status == "RESOLVED" and inc.assigned_unit_code:
        u = db.query(Unit).filter(Unit.unit_code == inc.assigned_unit_code).first()
        if u:
            u.status = "AVAILABLE"
            released_unit = u.unit_code
        active_mission = db.query(DispatchMission).filter(
            DispatchMission.incident_id == inc.id
        ).order_by(DispatchMission.id.desc()).first()
        if active_mission:
            active_mission.status = "completed"
            active_mission.completed_at = _utc_now()

    db.commit()
    await _broadcast("status_updated", {"incident_code": inc.incident_code, "status": new_status})

    return {
        "status": "success",
        "incident_code": inc.incident_code,
        "new_status": new_status,
        "released_unit": released_unit,
    }


# 8. Automated Multi-Incident Resource Allocation Solver (Authority RBAC Required!)
@router.post("/ml/optimize-dispatch")
async def optimize_dispatch(
    claims: Dict[str, Any] = Depends(require_authority),
    db: Session = Depends(get_db),
):
    unassigned = db.query(Incident).filter(Incident.status.in_(["QUEUED", "verifying", "verified", "VERIFIED"])).all()
    if not unassigned:
        return {"dispatch_plan": [], "message": "No unassigned incidents."}

    unassigned.sort(key=lambda x: (x.composite_severity or 3.0), reverse=True)
    assigned_unit_ids = set()
    dispatch_plan = []

    for inc in unassigned:
        try:
            ensure_local_resources_for_location(inc.latitude, inc.longitude, db, max_acceptable_km=25.0, allow_live=True)
        except Exception:
            pass
        available_units = [
            u for u in db.query(Unit).filter(Unit.status == "AVAILABLE").all()
            if u.unit_code not in assigned_unit_ids
        ]
        corpus = f"{inc.category or ''} {inc.disaster_type or ''} {inc.description or ''} {inc.demands or ''} {inc.needs or ''}"
        best_unit, best_dist, min_time, rationale = select_best_nearest_unit(
            lat=inc.latitude,
            lon=inc.longitude,
            available_units=available_units,
            corpus_text=corpus,
        )

        if best_unit:
            assigned_unit_ids.add(best_unit.unit_code)
            min_time = round(min_time, 1)
            best_dist = round(best_dist, 2)
            inc.status = "DISPATCHED"
            inc.assigned_unit_code = best_unit.unit_code
            inc.updated_at = _utc_now()
            best_unit.status = "DISPATCHED"
            best_unit.last_dispatch_at = _utc_now()

            db.add(DispatchMission(
                incident_id=inc.id,
                unit_code=best_unit.unit_code,
                status="dispatched",
                distance_km=best_dist,
                estimated_time_min=min_time,
                supplies_dispatched=best_unit.supplies_payload,
                xai_rationale=rationale,
                dispatched_at=_utc_now(),
            ))
            dispatch_plan.append({
                "unit_code": best_unit.unit_code,
                "incident_code": inc.incident_code,
                "station_code": best_unit.station_code,
                "station_name": best_unit.station_name,
                "distance_km": best_dist,
                "travel_time_minutes": min_time,
                "supplies_payload": best_unit.supplies_payload,
                "xai_rationale": rationale,
            })

    db.commit()
    await _broadcast("batch_dispatched", {"count": len(dispatch_plan)})
    return {"dispatch_plan": dispatch_plan}


# 8b. Re-allocate Nearest Available Resource to an Existing Incident
@router.post("/incidents/{code}/reallocate-nearest")
async def reallocate_nearest(code: str, request: Request, db: Session = Depends(get_db)):
    inc = db.query(Incident).filter(
        (Incident.incident_code == code) | (Incident.id == int(code) if code.isdigit() else False)
    ).first()
    if not inc:
        raise HTTPException(status_code=404, detail="Incident not found.")

    old_unit_code = inc.assigned_unit_code
    if old_unit_code:
        other_active = db.query(Incident).filter(
            Incident.id != inc.id,
            Incident.assigned_unit_code == old_unit_code,
            Incident.status != "RESOLVED",
        ).first()
        if not other_active:
            old_u = db.query(Unit).filter(Unit.unit_code == old_unit_code).first()
            if old_u:
                old_u.status = "AVAILABLE"

    try:
        ensure_local_resources_for_location(inc.latitude, inc.longitude, db, max_acceptable_km=25.0, allow_live=True)
    except Exception as exc:
        logger.warning(f"Live nearby resource discovery skipped during reallocation: {exc}")

    avail_units = db.query(Unit).filter(Unit.status == "AVAILABLE").all()
    corpus = f"{inc.category or ''} {inc.disaster_type or ''} {inc.description or ''} {inc.demands or ''} {inc.needs or ''}"
    best_unit, best_dist, best_time, rationale = select_best_nearest_unit(
        lat=inc.latitude,
        lon=inc.longitude,
        available_units=avail_units,
        corpus_text=corpus,
    )
    if not best_unit:
        raise HTTPException(status_code=400, detail="No emergency units available for reallocation.")

    best_dist = round(best_dist, 2)
    best_time = round(best_time, 1)
    inc.status = "DISPATCHED"
    inc.assigned_unit_code = best_unit.unit_code
    inc.updated_at = _utc_now()
    best_unit.status = "DISPATCHED"
    best_unit.last_dispatch_at = _utc_now()

    db.add(DispatchMission(
        incident_id=inc.id,
        unit_code=best_unit.unit_code,
        status="dispatched",
        distance_km=best_dist,
        estimated_time_min=best_time,
        supplies_dispatched=best_unit.supplies_payload,
        xai_rationale=f"Re-allocated nearest resource: {rationale}",
        dispatched_at=_utc_now(),
    ))
    db.commit()
    await _broadcast("reallocated", {"incident_code": inc.incident_code, "unit_code": best_unit.unit_code})

    is_auth = _is_authority(get_optional_claims(request))
    payload = enrich_incident_payload(inc, db, include_pii=is_auth)
    payload["reallocated_from"] = old_unit_code
    payload["message"] = (
        f"Re-allocated nearest unit {best_unit.unit_code} from '{best_unit.station_name}' "
        f"({best_dist} km away, ETA {best_time} mins)."
    )
    return payload


# 8c. Nearest Resources for an Incident (includes live OpenStreetMap Overpass enrichment)
@router.get("/incidents/{code}/nearby-resources")
def get_incident_nearby_resources(code: str, db: Session = Depends(get_db)):
    inc = db.query(Incident).filter(
        (Incident.incident_code == code) | (Incident.id == int(code) if code.isdigit() else False)
    ).first()
    if not inc:
        raise HTTPException(status_code=404, detail="Incident not found.")

    try:
        ensure_local_resources_for_location(inc.latitude, inc.longitude, db, max_acceptable_km=25.0, allow_live=True)
    except Exception:
        pass

    return find_nearest_resources(
        lat=inc.latitude,
        lon=inc.longitude,
        db=db,
        limit_per_group=6,
        allow_live=True,
        assigned_unit_code=inc.assigned_unit_code,
    )


# 8d. Nearest Resources for Any Coordinates
@router.get("/nearby-resources")
def get_nearby_resources_by_coords(
    lat: float = Query(..., ge=-90.0, le=90.0),
    lon: float = Query(..., ge=-180.0, le=180.0),
    live: bool = Query(True),
    db: Session = Depends(get_db),
):
    return find_nearest_resources(lat=lat, lon=lon, db=db, limit_per_group=6, allow_live=live)


# 9. Response Units
@router.get("/units")
def get_units(db: Session = Depends(get_db)):
    units = db.query(Unit).all()
    return {
        "units": [
            {
                "unit_code": u.unit_code,
                "station_code": u.station_code,
                "station_name": u.station_name,
                "type": u.type,
                "capabilities": u.capabilities,
                "supplies_payload": u.supplies_payload,
                "capacity": u.capacity,
                "speed_kmh": u.speed_kmh,
                "latitude": u.latitude,
                "longitude": u.longitude,
                "status": u.status,
            }
            for u in units
        ]
    }


# 10. Shelters
@router.get("/shelters")
def get_shelters(db: Session = Depends(get_db)):
    shelters = db.query(Shelter).all()
    return {
        "shelters": [
            {
                "shelter_code": s.shelter_code,
                "name": s.name,
                "latitude": s.latitude,
                "longitude": s.longitude,
                "total_capacity": s.total_capacity,
                "occupied_beds": s.occupied_beds,
                "status": s.status,
            }
            for s in shelters
        ]
    }


# 11. Emergency Stations and Attached Fleets
@router.get("/stations")
def get_stations(db: Session = Depends(get_db)):
    stations = db.query(EmergencyStation).filter(EmergencyStation.status == "ACTIVE").all()
    units = db.query(Unit).all()

    enriched = []
    for st in stations:
        fleet = [
            {
                "unit_code": u.unit_code,
                "type": u.type,
                "status": u.status,
                "supplies_payload": u.supplies_payload,
            }
            for u in units if u.station_code == st.station_code
        ]
        enriched.append({
            "station_code": st.station_code,
            "name": st.name,
            "station_type": st.station_type,
            "address": st.address,
            "contact_number": st.contact_number,
            "latitude": st.latitude,
            "longitude": st.longitude,
            "stockpile_supplies": st.stockpile_supplies,
            "status": st.status,
            "fleet": fleet,
        })
    return {"stations": enriched}
