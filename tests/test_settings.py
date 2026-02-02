import os
from src.settings import Settings, Environment

def test_settings_defaults():
    settings = Settings()
    assert settings.ENV == Environment.DEV
    assert settings.SMTP_PORT == 10025
    assert settings.DATABASE_URL == "sqlite:///./rivasai.db"

def test_settings_override_env():
    # Simulate ENV variables
    os.environ["ENV"] = "PROD"
    os.environ["SMTP_PORT"] = "25"

    settings = Settings()
    assert settings.ENV == Environment.PROD
    assert settings.SMTP_PORT == 25

    # Cleanup
    del os.environ["ENV"]
    del os.environ["SMTP_PORT"]
