import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    PROJECT_NAME: str = "ReleasePilot & WorkHub QA Platform"
    VERSION: str = "2.4.0"
    API_V1_STR: str = "/api"
    
    # Secret Key for JWT
    SECRET_KEY: str = os.getenv("SECRET_KEY", "releasepilot-super-secret-key-qa-engineering-2026")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours
    
    # Database (SQLite by default with fallback, MySQL compatible)
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL", 
        "sqlite:///./releasepilot.db"
    )
    
    # Gemini AI API Key (Optional with deterministic fallback)
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")

    # CORS
    BACKEND_CORS_ORIGINS: list[str] = ["*"]

    class Config:
        case_sensitive = True

settings = Settings()
