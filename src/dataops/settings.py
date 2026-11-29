"""Process settings, read from DATAOPS_* environment variables."""

from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

# R1 has no production mode (ADR-0001). Demo-only code paths must never run in a
# real environment, so any other value fails validation at startup.
AppEnv = Literal["dev", "test"]
LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR"]
LogFormat = Literal["json", "console"]


class Settings(BaseSettings):
    """Immutable settings for one process."""

    model_config = SettingsConfigDict(env_prefix="DATAOPS_", frozen=True)

    app_env: AppEnv = "dev"
    log_level: LogLevel = "INFO"
    log_format: LogFormat = "json"
    service_name: str = "dataops"
