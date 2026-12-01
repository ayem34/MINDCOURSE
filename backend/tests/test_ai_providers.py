"""Les fournisseurs « compatibles OpenAI » envoient et lisent le bon format (sans appel réseau réel)."""

import httpx
import pytest

from app.ai import openai_compatible
from app.ai.base import EMBEDDING_DIM, AIError, Message
from app.ai.openai_compatible import OpenAICompatibleEmbedder, OpenAICompatibleLLM, OpenAICompatibleTranscriber


class Recorder:
    def __init__(self, body: dict, status: int = 200):
        self.body, self.status, self.calls = body, status, []

    def __call__(self, url, **kwargs):
        self.calls.append((url, kwargs))
        return httpx.Response(self.status, json=self.body, request=httpx.Request("POST", url))


def test_transcription_whisper_segments_horodates(monkeypatch):
    fake = Recorder({"segments": [{"start": 1.5, "end": 4.0, "text": " Bonjour "}, {"start": 4.0, "end": 5.0, "text": " "}]})
    monkeypatch.setattr(openai_compatible.httpx, "post", fake)

    pieces = OpenAICompatibleTranscriber("https://api.groq.com/openai/v1", "cle", "whisper-large-v3-turbo", "fr").transcribe(
        b"audio", "t.webm", "audio/webm", prompt="Cours de séries temporelles."
    )

    url, kwargs = fake.calls[0]
    assert url == "https://api.groq.com/openai/v1/audio/transcriptions"
    assert kwargs["data"]["response_format"] == "verbose_json"
    assert kwargs["data"]["language"] == "fr"
    assert kwargs["headers"]["Authorization"] == "Bearer cle"
    assert [(p.start_ms, p.end_ms, p.text) for p in pieces] == [(1500, 4000, "Bonjour")]


def test_transcription_sans_segments(monkeypatch):
    monkeypatch.setattr(openai_compatible.httpx, "post", Recorder({"text": "Texte complet"}))

    pieces = OpenAICompatibleTranscriber("https://x/v1", "k", "gpt-4o-mini-transcribe", "fr").transcribe(b"a", "t.webm", "audio/webm")

    assert [p.text for p in pieces] == ["Texte complet"]


def test_llm_et_lecture_d_image(monkeypatch):
    fake = Recorder({"choices": [{"message": {"content": "ok"}}]})
    monkeypatch.setattr(openai_compatible.httpx, "post", fake)
    llm = OpenAICompatibleLLM("https://x/v1", "k", "modele-texte", "modele-vision")

    assert llm.complete([Message("user", "salut")], json_mode=True) == "ok"
    assert llm.read_image(b"img", "image/jpeg", "Recopie") == "ok"

    text_payload = fake.calls[0][1]["json"]
    image_payload = fake.calls[1][1]["json"]
    assert text_payload["response_format"] == {"type": "json_object"}
    assert image_payload["model"] == "modele-vision"
    assert image_payload["messages"][0]["content"][1]["image_url"]["url"].startswith("data:image/jpeg;base64,")


def test_erreur_du_service_ia_explicite(monkeypatch):
    monkeypatch.setattr(openai_compatible.httpx, "post", Recorder({"error": "quota"}, status=429))

    with pytest.raises(AIError, match="429"):
        OpenAICompatibleLLM("https://x/v1", "k", "m", "v").complete([Message("user", "x")])


def test_embeddings_dimension_verifiee(monkeypatch):
    monkeypatch.setattr(openai_compatible.httpx, "post", Recorder({"data": [{"index": 0, "embedding": [0.1] * 10}]}))

    with pytest.raises(AIError, match=str(EMBEDDING_DIM)):
        OpenAICompatibleEmbedder("https://x/v1", "k", "m", send_dimensions=True).embed(["texte"])


def test_cle_manquante(monkeypatch):
    from app.ai import factory
    from app.core.errors import ServiceUnavailable

    monkeypatch.setattr(factory.get_settings(), "groq_api_key", "")
    with pytest.raises(ServiceUnavailable, match="GROQ_API_KEY"):
        factory._key("groq")
