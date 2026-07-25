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

    # Email (Brevo HTTP API — not raw SMTP, since most free-tier hosts
    # including Render block outbound SMTP ports 25/465/587 entirely)
    brevo_api_key: str = ""
    brevo_sender_email: str = ""
    brevo_sender_name: str = "Meeting Follow-up Agent"

    # Scheduler
    reminder_check_interval_seconds: int = 60

    # Security
    confirm_token_secret: str = "insecure-dev-secret-change-me"


settings = Settings()
