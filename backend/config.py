"""
Configuration settings for the Financial Analyst API
"""

import os
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings"""

    # API metadata
    app_title: str = "Financial Analyst API"
    app_description: str = "Backend API for financial data analysis with LLM and ML"
    app_version: str = "1.0.0"

    # Server settings
    host: str = "0.0.0.0"
    port: int = 8000

    # CORS settings
    cors_origins: List[str] = ["http://localhost:3000"]
    cors_allow_credentials: bool = True
    cors_allow_methods: List[str] = ["*"]
    cors_allow_headers: List[str] = ["*"]

    # Directory paths
    backend_dir: Path = Path(__file__).parent
    upload_dir: Path = backend_dir / "uploads"
    output_dir: Path = backend_dir / "outputs"
    ml_dir: Path = backend_dir.parent / "machine_learning"

    # Database settings
    database_url: str = f"sqlite:///{backend_dir / 'files.db'}"
    database_path: Path = backend_dir / "files.db"

    # File upload settings
    allowed_extensions: List[str] = [".csv"]
    max_file_size: int = 100 * 1024 * 1024  # 100MB

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


# Create singleton instance
settings = Settings()

# Ensure directories exist
settings.upload_dir.mkdir(parents=True, exist_ok=True)
settings.output_dir.mkdir(parents=True, exist_ok=True)

# Set environment variable for ML agents
os.environ["OUTPUT_DIR"] = str(settings.output_dir)
