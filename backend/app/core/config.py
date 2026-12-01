"""Configuration de l'application.

Toutes les valeurs viennent du fichier .env (ou des variables d'environnement
du serveur). Aucune clé secrète ne doit être écrite dans le code.
"""

from functools import lru_cache
from typing import Literal

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEV_JWT_SECRET = "dev-secret-a-changer-en-production"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "MindCourse"
    app_env: Literal["development", "test", "production"] = "development"

    database_url: str = "postgresql+psycopg://mindcourse:mindcourse@localhost:5432/mindcourse"

    # Écrit dans .env sous la forme : CORS_ORIGINS=http://a,http://b
    cors_origins: str = "http://localhost:5173"

    # --- Authentification ---
    jwt_secret: str = DEV_JWT_SECRET
    access_token_minutes: int = 30
    refresh_token_days: int = 30

    # --- Fichiers (audio, photos, documents) ---
    storage_dir: str = "storage"
    max_chunk_mb: int = 10
    max_photo_mb: int = 15
    max_document_mb: int = 40
    max_audio_import_mb: int = 400

    # --- Fournisseurs IA ---
    transcription_provider: Literal["local", "groq", "openai"] = "local"
    llm_provider: Literal["local", "groq", "openai"] = "local"
    groq_api_key: str = ""
    openai_api_key: str = ""

    @property
    def cors_origin_list(self) -> list[str]:
        """Transforme "http://a, http://b" en ["http://a", "http://b"]."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @model_validator(mode="after")
    def refuse_dev_secret_in_production(self) -> "Settings":
        if self.app_env == "production" and self.jwt_secret == DEV_JWT_SECRET:
            raise ValueError("JWT_SECRET doit être défini dans .env en production.")
        return self


@lru_cache
def get_settings() -> Settings:
    """Lit la configuration une seule fois, puis la réutilise."""
    return Settings()
