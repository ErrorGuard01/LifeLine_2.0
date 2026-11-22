import os
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, FileResponse

from backend.app.core.config import settings
from backend.app.database import engine, Base
from backend.app.seeder import seed_database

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

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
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

@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "project": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "ai_models": {
            "nlp": "ready",
            "whisper": "ready",
            "yolo_vision": "ready",
            "duplicate_detector": "ready",
            "safe_routing": "ready"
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

