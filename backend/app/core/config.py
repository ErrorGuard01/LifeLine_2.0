import os
from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    PROJECT_NAME: str = "Life Line: Smart Disaster Response and Resource Allocation System"
    VERSION: str = "2.0.0"
    API_V1_STR: str = "/api"
    
    # Database
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./lifeline.db")
    
    # Redis Cache & Queue
    REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    USE_IN_MEMORY_REDIS_FALLBACK: bool = True
    
    # Security / Auth
    SECRET_KEY: str = os.getenv("SECRET_KEY", "lifeline-secret-key-super-secure-disaster-system-2026")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days
    ALGORITHM: str = "HS256"
    
    # Multimodal Duplicate Detection Weights (Equation 3.1: S = alpha*T + beta*I + gamma*G)
    ALPHA_TEXT: float = 0.35
    BETA_IMAGE: float = 0.25
    GAMMA_GEO: float = 0.40
    DUPLICATE_SIMILARITY_THRESHOLD: float = 0.65
    GEO_MAX_RADIUS_KM: float = 5.0  # Neighborhood search radius
    
    # Multimodal Verification Gate
    VERIFICATION_CONFIDENCE_THRESHOLD: float = 0.60
    
    # Upload Directories
    UPLOAD_DIR: str = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static", "uploads")
    
    # Map & Routing
    MAPBOX_ACCESS_TOKEN: Optional[str] = os.getenv("MAPBOX_ACCESS_TOKEN", "pk.mock_lifeline_mapbox_token")
    
    class Config:
        case_sensitive = True

settings = Settings()

# Ensure uploads directory exists
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
