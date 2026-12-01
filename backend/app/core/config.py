"""Configuration de l'application.

Toutes les valeurs viennent du fichier .env (ou des variables d'environnement
du serveur). Aucune clé secrète ne doit être écrite dans le code.
"""

from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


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

    transcription_provider: Literal["local", "groq", "openai"] = "local"
    llm_provider: Literal["local", "groq", "openai"] = "local"
    groq_api_key: str = ""
    openai_api_key: str = ""

    @property
    def cors_origin_list(self) -> list[str]:
        """Transforme "http://a, http://b" en ["http://a", "http://b"]."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    """Lit la configuration une seule fois, puis la réutilise."""
    return Settings()
