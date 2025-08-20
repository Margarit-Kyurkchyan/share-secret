from functools import lru_cache

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PORT: int = 8000
    DATABASE_URL: str = ""
    APP_NAME: str = "Secure Share"
    APP_DESCRIPTION: str = "Secure file and text sharing service"
    TRUSTED_HOSTS: str | None = None
    DEBUG: bool = False
    MAX_FILE_SIZE_MB: int = 10
    DEFAULT_EXPIRES_IN: int = 86400  # 24 hours
    CRON_HOUR: int = 3
    CRON_MINUTE: int = 0
    AUTO_DELETE_EXPIRED_SHARES: bool = False

    IP_HASH_SALT: str = ""
    CORS_ORIGINS: str | None = None

    MGMT_CLIENT_ID: str = ""
    MGMT_CLIENT_SECRET: str = ""
    AUTH0_DOMAIN: str = ""
    API_AUDIENCE: str = ""
    AUTH0_AUDIENCE: str = ""
    ALGORITHM: str = "RS256"
    CLIENT_ID: str = ""
    CLIENT_SECRET: str = ""
    REALM: str = ""

    ADMIN_EMAIL: str = ""
    ADMIN_PASSWORD: str = ""
    ADMIN_ID: str = ""

    model_config = SettingsConfigDict(env_file="app/.env", env_file_encoding="utf-8", case_sensitive=True)

    @property
    def MAX_FILE_SIZE(self) -> int:
        """Return max file size in bytes."""
        return self.MAX_FILE_SIZE_MB * 1024 * 1024

    @model_validator(mode="after")
    def split_cors_origins(cls, values):
        if isinstance(values.CORS_ORIGINS, str):
            values.CORS_ORIGINS = values.CORS_ORIGINS.split(",")
        return values

    @model_validator(mode="after")
    def split_trusted_hosts(cls, values):
        if isinstance(values.TRUSTED_HOSTS, str):
            values.TRUSTED_HOSTS = values.TRUSTED_HOSTS.split(",")
        return values


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
