import os
from typing import List
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    PROJECT_NAME: str = "PropNexus"
    PROJECT_VERSION: str = "2.0.0"
    API_V1_STR: str = "/api/v1"
    SECRET_KEY: str = "propnexus-enterprise-super-secret-key-2026-production-grade"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours
    
    # Database
    DATABASE_URL: str = "sqlite:///./propnexus.db"
    
    # Inventory Hold Lock Settings
    INVENTORY_HOLD_TIMEOUT_MINUTES: int = 30
    
    # Multi-tenant Default
    DEFAULT_TENANT_ID: str = "org-apex-realty"
    DEFAULT_CURRENCY: str = "INR"  # INR, USD, AED, EUR
    
    # CORS
    BACKEND_CORS_ORIGINS: List[str] = ["*"]

    class Config:
        case_sensitive = True

settings = Settings()
