"""Fournisseurs utilisant l'API « compatible OpenAI ».

Groq, OpenAI, Ollama et les serveurs Whisper locaux parlent tous ce même
format : une seule implémentation suffit, seule l'adresse change.
"""

import base64

import httpx

from app.ai.base import EMBEDDING_DIM, AIError, Message, TranscriptPiece

TIMEOUT = httpx.Timeout(180.0, connect=15.0)


class _Client:
    def __init__(self, base_url: str, api_key: str):
        self.base_url = base_url.rstrip("/")
        self.headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}

    def post(self, path: str, **kwargs) -> dict:
        try:
            response = httpx.post(f"{self.base_url}{path}", headers=self.headers, timeout=TIMEOUT, **kwargs)
        except httpx.HTTPError as exc:
            raise AIError(f"Service IA injoignable : {exc}") from exc
        if response.status_code >= 400:
            raise AIError(f"Service IA en erreur {response.status_code} : {response.text[:300]}")
        return response.json()


class OpenAICompatibleTranscriber:
    def __init__(self, base_url: str, api_key: str, model: str, language: str):
        self.client = _Client(base_url, api_key)
        self.model = model
        self.language = language

    def transcribe(self, audio: bytes, filename: str, mime_type: str, prompt: str = "") -> list[TranscriptPiece]:
        # Les modèles Whisper donnent des segments horodatés (verbose_json) ;
        # les modèles gpt-4o-*-transcribe ne renvoient que le texte.
        verbose = "whisper" in self.model
        data = {
            "model": self.model,
            "language": self.language,
            "response_format": "verbose_json" if verbose else "json",
            "temperature": "0",
        }
        if prompt:
            data["prompt"] = prompt[-800:]
        body = self.client.post(
            "/audio/transcriptions", data=data, files={"file": (filename, audio, mime_type)}
        )
        segments = body.get("segments") or []
        if segments:
            return [
                TranscriptPiece(int(s["start"] * 1000), int(s["end"] * 1000), s["text"].strip())
                for s in segments
                if s.get("text", "").strip()
            ]
        text = (body.get("text") or "").strip()
        duration_ms = int(float(body.get("duration") or 0) * 1000)
        return [TranscriptPiece(0, duration_ms, text)] if text else []


class OpenAICompatibleLLM:
    def __init__(self, base_url: str, api_key: str, model: str, vision_model: str):
        self.client = _Client(base_url, api_key)
        self.model = model
        self.vision_model = vision_model

    def _chat(self, model: str, messages: list[dict], *, json_mode: bool, temperature: float, max_tokens: int) -> str:
        payload: dict = {"model": model, "messages": messages, "temperature": temperature, "max_tokens": max_tokens}
        if json_mode:
            payload["response_format"] = {"type": "json_object"}
        body = self.client.post("/chat/completions", json=payload)
        try:
            return body["choices"][0]["message"]["content"] or ""
        except (KeyError, IndexError) as exc:
            raise AIError("Réponse du modèle inattendue.") from exc

    def complete(self, messages: list[Message], *, json_mode: bool = False, temperature: float = 0.2, max_tokens: int = 4096) -> str:
        return self._chat(
            self.model,
            [{"role": m.role, "content": m.content} for m in messages],
            json_mode=json_mode,
            temperature=temperature,
            max_tokens=max_tokens,
        )

    def read_image(self, image: bytes, mime_type: str, instruction: str) -> str:
        data_url = f"data:{mime_type};base64,{base64.b64encode(image).decode()}"
        messages = [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": instruction},
                    {"type": "image_url", "image_url": {"url": data_url}},
                ],
            }
        ]
        return self._chat(self.vision_model, messages, json_mode=False, temperature=0.0, max_tokens=2048)


class OpenAICompatibleEmbedder:
    def __init__(self, base_url: str, api_key: str, model: str, send_dimensions: bool):
        self.client = _Client(base_url, api_key)
        self.model = model
        self.send_dimensions = send_dimensions

    def embed(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        payload: dict = {"model": self.model, "input": texts}
        if self.send_dimensions:
            payload["dimensions"] = EMBEDDING_DIM
        body = self.client.post("/embeddings", json=payload)
        vectors = [item["embedding"] for item in sorted(body["data"], key=lambda d: d["index"])]
        if any(len(v) != EMBEDDING_DIM for v in vectors):
            raise AIError(f"Le modèle d'embedding doit produire des vecteurs de {EMBEDDING_DIM} dimensions.")
        return vectors
