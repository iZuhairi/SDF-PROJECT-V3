import os
from functools import lru_cache
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "Sabah Digital Force Platform"
    APP_ENV: str = "development"
    DEBUG: bool = True
    SECRET_KEY: str = "dev-insecure-secret-key-change-in-production-sdf-2026"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480

    DATABASE_URL: str = "postgresql+psycopg2://sdf_user:sdf_password@localhost:5432/sdf_platform"
    ALLOWED_ORIGINS: str = "http://localhost:8000,http://127.0.0.1:8000,http://localhost:3000"
    PUBLIC_BASE_URL: str = "http://localhost:8000"

    BILLPLZ_API_KEY: str = ""
    BILLPLZ_COLLECTION_ID: str = ""
    BILLPLZ_X_SIGNATURE_KEY: str = ""
    BILLPLZ_SANDBOX: bool = True

    INITIAL_ADMIN_EMAIL: str = "admin@sabahdigitalforce.my"
    INITIAL_ADMIN_PASSWORD: str = "ChangeMe@SDF2026!"
    INITIAL_ADMIN_NAME: str = "SDF Super Admin"

    SDF_WHATSAPP_NUMBER: str = "60100000000"
    SDF_CONTACT_EMAIL: str = "hello@sabahdigitalforce.my"

    UPLOAD_DIR: str = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "uploads")
    MAX_UPLOAD_BYTES: int = 5 * 1024 * 1024

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.ALLOWED_ORIGINS.split(",") if o.strip()]

    @property
    def billplz_base_url(self) -> str:
        return "https://www.billplz-sandbox.com/api/v3" if self.BILLPLZ_SANDBOX else "https://www.billplz.com/api/v3"

    @property
    def billplz_configured(self) -> bool:
        return bool(
            self.BILLPLZ_API_KEY
            and self.BILLPLZ_COLLECTION_ID
            and not self.BILLPLZ_API_KEY.startswith("your_")
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
