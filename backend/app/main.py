import os
import json
import logging
from typing import Set
from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, FileResponse
from sqlalchemy import text

from backend.app.core.config import settings
from backend.app.database import engine, Base, SessionLocal
from backend.app.seeder import seed_database

# Real WebSocket Connection Manager for Live Dashboards & Trackers
class ConnectionManager:
    def __init__(self):
        self.active: Set[WebSocket] = set()

    async def connect(self, ws: WebSocket):
        await ws.accept()
        self.active.add(ws)

    def disconnect(self, ws: WebSocket):
        self.active.discard(ws)

    async def broadcast(self, event: str, payload: dict = None):
        if not self.active:
            return
        msg = json.dumps({"event": event, "data": payload or {}})
        dead = []
        for ws in list(self.active):
            try:
                await ws.send_text(msg)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.active.discard(ws)

ws_manager = ConnectionManager()
logger = logging.getLogger("lifeline.main")

# Routers
from backend.app.routers import (
    auth,
    reports,
    incidents,
    dispatch,
    rescuers,
    hospitals,
    volunteers,
    analytics,
    evaluation,
    lifeline_api
)

# Initialize database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="AI-powered, offline-first emergency platform linking citizens, rescuers, hospitals, volunteers and authorities."
)

# CORS (never pair allow_origins=["*"] with allow_credentials=True)
_raw_origins = [o.strip() for o in settings.ALLOWED_ORIGINS.split(",") if o.strip()]
_allow_creds = "*" not in _raw_origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=_raw_origins,
    allow_credentials=_allow_creds,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static and Uploads
static_dir = os.path.join(os.path.dirname(__file__), "static")
uploads_dir = os.path.join(static_dir, "uploads")
templates_dir = os.path.join(os.path.dirname(__file__), "templates")
os.makedirs(static_dir, exist_ok=True)
os.makedirs(uploads_dir, exist_ok=True)
os.makedirs(templates_dir, exist_ok=True)

app.mount("/static", StaticFiles(directory=static_dir), name="static")
app.mount("/uploads", StaticFiles(directory=uploads_dir), name="uploads")
templates = Jinja2Templates(directory=templates_dir)

# Register Unified LifeLine API Router (/api/...)
app.include_router(lifeline_api.router, prefix="/api")

# Register V1 API Routers (/api/v1/...)
app.include_router(auth.router, prefix=settings.API_V1_STR)
app.include_router(reports.router, prefix=settings.API_V1_STR)
app.include_router(incidents.router, prefix=settings.API_V1_STR)
app.include_router(dispatch.router, prefix=settings.API_V1_STR)
app.include_router(rescuers.router, prefix=settings.API_V1_STR)
app.include_router(hospitals.router, prefix=settings.API_V1_STR)
app.include_router(volunteers.router, prefix=settings.API_V1_STR)
app.include_router(analytics.router, prefix=settings.API_V1_STR)
app.include_router(evaluation.router, prefix=settings.API_V1_STR)

@app.on_event("startup")
def on_startup():
    # Automatically seed initial data if needed
    seed_database()

@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await ws_manager.connect(ws)
    try:
        while True:
            # Keep connection alive; ignore client pings gracefully
            await ws.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect(ws)
    except Exception:
        ws_manager.disconnect(ws)


@app.get("/health")
def health_check():
    from backend.app.ai.nlp_classifier import nlp_classifier
    from backend.app.ai.vision_validator import vision_validator
    from backend.app.ai.speech_transcriber import speech_transcriber

    db_ok = False
    try:
        with SessionLocal() as db:
            db.execute(text("SELECT 1"))
            db_ok = True
    except Exception:
        db_ok = False

    nlp_engine = "crisismmd-ensemble" if nlp_classifier.model_loaded else "keyword-fallback"
    vision_engine = "mobilenetv3+opencv" if vision_validator.models_loaded else "opencv-heuristic"
    whisper_engine = "whisper-tiny" if speech_transcriber._is_loaded else "unavailable"

    return {
        "status": "healthy" if db_ok else "degraded",
        "project": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "database": "connected" if db_ok else "error",
        "ws_clients": len(ws_manager.active),
        "ai_models": {
            "nlp": nlp_engine,
            "nlp_weights_loaded": bool(nlp_classifier.model_loaded),
            "whisper": whisper_engine,
            "whisper_loaded": bool(speech_transcriber._is_loaded),
            "vision": vision_engine,
            "vision_weights_loaded": bool(vision_validator.models_loaded),
            "duplicate_detector": "ready (eq 3.1)",
            "safe_routing": "ready (dynamic 9x9)"
        }
    }

# HTML Pages (LifeLine Interface)
@app.get("/", response_class=FileResponse)
def serve_index():
    """Serves the LifeLine Citizen Emergency Reporting & Rescue Platform."""
    index_path = os.path.join(static_dir, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return HTMLResponse("<h1>LifeLine System Initializing...</h1>")

@app.get("/track", response_class=FileResponse)
def serve_track():
    """Serves the Live Dispatch & Rescue Fleet Tracker."""
    return FileResponse(os.path.join(static_dir, "track.html"))

@app.get("/admin", response_class=FileResponse)
def serve_admin():
    """Serves the Emergency Command & Authority Control Center."""
    return FileResponse(os.path.join(static_dir, "admin.html"))

@app.get("/incident", response_class=FileResponse)
@app.get("/admin-incident", response_class=FileResponse)
def serve_incident_detail():
    """Serves the Incident Deep-Dive & Manual Dispatch Workspace."""
    return FileResponse(os.path.join(static_dir, "admin-incident.html"))

@app.get("/evaluation", response_class=FileResponse)
def serve_evaluation():
    """Serves the Academic Research Performance & Evaluation Dashboard."""
    return FileResponse(os.path.join(static_dir, "evaluation.html"))

