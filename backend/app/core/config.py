from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "EuroBonus Tropical Finder"
    database_url: str = "sqlite:///./eurobonus_tropical_finder.db"
    frontend_origin: str = "http://localhost:3000"
    enable_scheduler: bool = True
    mock_emails: bool = True

    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_username: str | None = None
    smtp_password: str | None = None
    smtp_from: str = "alerts@example.local"
    alert_email_to: str = "you@example.local"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


@lru_cache
def get_settings() -> Settings:
    return Settings()
