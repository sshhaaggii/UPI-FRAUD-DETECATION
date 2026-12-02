import os
from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DEFAULT_SQLITE_PATH = (BASE_DIR / "upi_fraud_detection.db").as_posix()


class Settings(BaseSettings):
    PROJECT_NAME: str = "UPI Fraud Detection & Risk Scoring API"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"
    
    # Database URL: defaults to absolute SQLite file path for stable multi-directory resolution,
    # or can be set to PostgreSQL via DATABASE_URL environment variable
    DATABASE_URL: str = os.getenv("DATABASE_URL", f"sqlite:///{DEFAULT_SQLITE_PATH}")
    
    # Environment mode: 'development', 'staging', 'production', 'test'
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")

    # CORS Origins: Strictly whitelist allowed frontend origins (no wildcard with credentials)
    CORS_ORIGINS: List[str] = [
        origin.strip()
        for origin in os.getenv(
            "CORS_ORIGINS",
            "http://localhost:5173,http://localhost:3000,http://127.0.0.1:5173,http://127.0.0.1:3000"
        ).split(",")
        if origin.strip() and origin.strip() != "*"
    ]
    
    # Upload limits
    MAX_CSV_UPLOAD_SIZE: int = 10 * 1024 * 1024  # 10 MB maximum for CSV batch files
    
    # Risk scoring thresholds
    THRESHOLD_ALLOW: float = 30.0      # Score < 30 => ALLOW (Low Risk)
    THRESHOLD_CHALLENGE: float = 70.0  # 30 <= Score < 70 => CHALLENGE_OTP (Medium/Elevated Risk)
                                       # Score >= 70 => BLOCK (High/Critical Risk)

    model_config = SettingsConfigDict(case_sensitive=True, env_file=".env", extra="ignore")


settings = Settings()
