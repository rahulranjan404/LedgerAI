"""
Centralized app configuration, loaded from environment variables / .env file.
"""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Server
    backend_base_url: str = "http://localhost:8000"
    frontend_base_url: str = "http://localhost:3000"
    database_url: str = "sqlite:///./meeting_agent.db"

    # LLM
    google_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"

    # Speech-to-text (local Whisper)
    whisper_model_size: str = "base"

    # Email
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_from_name: str = "Meeting Follow-up Agent"

    # Scheduler
    reminder_check_interval_seconds: int = 60

    # Security
    confirm_token_secret: str = "insecure-dev-secret-change-me"


settings = Settings()
