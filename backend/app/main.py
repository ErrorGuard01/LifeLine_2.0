import os
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse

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
    evaluation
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

# Static and Templates
static_dir = os.path.join(os.path.dirname(__file__), "static")
templates_dir = os.path.join(os.path.dirname(__file__), "templates")
os.makedirs(static_dir, exist_ok=True)
os.makedirs(templates_dir, exist_ok=True)

app.mount("/static", StaticFiles(directory=static_dir), name="static")
templates = Jinja2Templates(directory=templates_dir)

# Register API Routers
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

@app.get("/", response_class=HTMLResponse)
def serve_portal(request: Request):
    """Serves the complete multi-stakeholder Life Line interactive hub."""
    return templates.TemplateResponse("index.html", {"request": request, "project_name": settings.PROJECT_NAME})
