"""Interfaces des fournisseurs d'IA.

Le code métier ne connaît que ces trois interfaces. Passer de Groq à OpenAI,
ou à des modèles locaux, se fait dans le .env, sans toucher aux services.
"""

from dataclasses import dataclass
from typing import Literal, Protocol

EMBEDDING_DIM = 768


class AIError(Exception):
    """Le fournisseur d'IA a échoué (réseau, quota, réponse invalide)."""


@dataclass
class TranscriptPiece:
    start_ms: int  # relatif au début du fichier audio envoyé
    end_ms: int
    text: str


@dataclass
class Message:
    role: Literal["system", "user", "assistant"]
    content: str


class TranscriptionProvider(Protocol):
    def transcribe(
        self, audio: bytes, filename: str, mime_type: str, prompt: str = ""
    ) -> list[TranscriptPiece]: ...


class LLMProvider(Protocol):
    def complete(
        self, messages: list[Message], *, json_mode: bool = False, temperature: float = 0.2, max_tokens: int = 4096
    ) -> str: ...

    def read_image(self, image: bytes, mime_type: str, instruction: str) -> str: ...


class EmbeddingProvider(Protocol):
    def embed(self, texts: list[str]) -> list[list[float]]: ...
