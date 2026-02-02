from pydantic_settings import BaseSettings, SettingsConfigDict
from enum import Enum
from typing import Optional

class Environment(str, Enum):
    DEV = "DEV"
    PROD = "PROD"

class Settings(BaseSettings):
    ENV: Environment = Environment.DEV

    # Database
    DATABASE_URL: str = "sqlite:///./rivasai.db"

    # SMTP
    SMTP_HOSTNAME: str = "localhost"
    SMTP_PORT: int = 10025  # Default to non-privileged for DEV

    # API
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000

    # Domain
    DOMAIN: str = "rivasai.com"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

settings = Settings()
