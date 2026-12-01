"""Choix des fournisseurs d'IA selon le .env."""

from functools import lru_cache

from app.ai.base import EmbeddingProvider, LLMProvider, TranscriptionProvider
from app.ai.fake import FakeEmbedder, FakeLLM, FakeTranscriber
from app.ai.openai_compatible import (
    OpenAICompatibleEmbedder,
    OpenAICompatibleLLM,
    OpenAICompatibleTranscriber,
)
from app.core.config import get_settings
from app.core.errors import ServiceUnavailable

# Modèles par défaut, modifiables dans le .env (TRANSCRIPTION_MODEL, LLM_MODEL…).
DEFAULTS = {
    "groq": {
        "transcription": "whisper-large-v3-turbo",
        "llm": "llama-3.3-70b-versatile",
        "vision": "meta-llama/llama-4-scout-17b-16e-instruct",
    },
    "openai": {
        "transcription": "gpt-4o-mini-transcribe",
        "llm": "gpt-4o-mini",
        "vision": "gpt-4o-mini",
        "embedding": "text-embedding-3-small",
    },
    "ollama": {"llm": "qwen2.5:7b", "vision": "llava", "embedding": "nomic-embed-text"},
    "local": {"transcription": "Systran/faster-whisper-large-v3"},
}


def _key(provider: str) -> str:
    settings = get_settings()
    key = {"groq": settings.groq_api_key, "openai": settings.openai_api_key}.get(provider, "")
    if provider in ("groq", "openai") and not key:
        raise ServiceUnavailable(f"Clé API manquante : ajoute {provider.upper()}_API_KEY dans le .env.")
    return key


def _url(provider: str) -> str:
    settings = get_settings()
    return {
        "groq": settings.groq_base_url,
        "openai": settings.openai_base_url,
        "ollama": settings.ollama_base_url,
        "local": settings.local_transcription_url,
    }[provider]


@lru_cache
def get_transcriber() -> TranscriptionProvider:
    settings = get_settings()
    provider = settings.transcription_provider
    if provider == "fake":
        return FakeTranscriber()
    model = settings.transcription_model or DEFAULTS[provider]["transcription"]
    return OpenAICompatibleTranscriber(_url(provider), _key(provider), model, settings.transcription_language)


@lru_cache
def get_llm() -> LLMProvider:
    settings = get_settings()
    provider = settings.llm_provider
    if provider == "fake":
        return FakeLLM()
    model = settings.llm_model or DEFAULTS[provider]["llm"]
    vision = settings.vision_model or DEFAULTS[provider]["vision"]
    return OpenAICompatibleLLM(_url(provider), _key(provider), model, vision)


@lru_cache
def get_embedder() -> EmbeddingProvider:
    settings = get_settings()
    provider = settings.embedding_provider
    if provider == "fake":
        return FakeEmbedder()
    model = settings.embedding_model or DEFAULTS[provider]["embedding"]
    # OpenAI sait réduire ses vecteurs à 768 dimensions ; nomic-embed-text fait déjà 768.
    return OpenAICompatibleEmbedder(_url(provider), _key(provider), model, send_dimensions=provider == "openai")
