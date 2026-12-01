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

    database_url: str = "postgresql+psycopg://mindcourse:mindcourse@localhost:5433/mindcourse"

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
    # "fake" : réponses de démonstration, sans clé ni réseau (développement, tests).
    # "groq" / "openai" : API en ligne. "ollama" / "local" : modèles sur ta machine.
    transcription_provider: Literal["fake", "groq", "openai", "local"] = "fake"
    llm_provider: Literal["fake", "groq", "openai", "ollama"] = "fake"
    embedding_provider: Literal["fake", "openai", "ollama"] = "fake"

    groq_api_key: str = ""
    openai_api_key: str = ""
    groq_base_url: str = "https://api.groq.com/openai/v1"
    openai_base_url: str = "https://api.openai.com/v1"
    ollama_base_url: str = "http://localhost:11434/v1"
    # Serveur de transcription local compatible OpenAI (ex. faster-whisper-server).
    local_transcription_url: str = "http://localhost:8001/v1"

    # Modèles : vides = valeur par défaut du fournisseur (voir app/ai/factory.py).
    transcription_model: str = ""
    llm_model: str = ""
    vision_model: str = ""
    embedding_model: str = ""
    transcription_language: str = "fr"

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
