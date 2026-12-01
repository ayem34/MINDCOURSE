"""Fournisseurs de démonstration : aucune clé, aucun réseau.

Utilisés par défaut en développement et dans les tests. Les réponses sont
volontairement reconnaissables pour ne jamais être confondues avec un vrai cours.
"""

import hashlib
import json
import math
import re

from app.ai.base import EMBEDDING_DIM, Message, TranscriptPiece

DEMO_SENTENCE = (
    "[Démonstration] Le professeur explique qu'une série est faiblement stationnaire "
    "si sa moyenne et sa variance sont constantes dans le temps. Pour jeudi, faites l'exercice 3."
)


class FakeTranscriber:
    def transcribe(self, audio: bytes, filename: str, mime_type: str, prompt: str = "") -> list[TranscriptPiece]:
        return [TranscriptPiece(0, 30_000, DEMO_SENTENCE), TranscriptPiece(30_000, 60_000, "[Démonstration] Suite de l'explication.")]


class FakeLLM:
    """Renvoie une réponse plausible selon le type de demande (repérée dans le message système)."""

    def complete(self, messages: list[Message], *, json_mode: bool = False, temperature: float = 0.2, max_tokens: int = 4096) -> str:
        system = messages[0].content if messages else ""
        user = messages[-1].content if messages else ""
        if json_mode:
            return json.dumps(self._json_answer(system, user), ensure_ascii=False)
        minute = re.search(r"\[\[(\d+:\d{2})\]\]", user)
        source = f" [[{minute.group(1)}]]" if minute else ""
        return (
            "## Notes de démonstration\n\n"
            "Ces notes sont générées sans IA réelle (fournisseur « fake »). "
            "Configure LLM_PROVIDER dans le .env pour de vraies notes." + source
        )

    @staticmethod
    def _json_answer(system: str, user: str) -> dict:
        if "TÂCHES" in system:
            return {"tasks": [{"title": "Faire l'exercice 3", "due_hint": "jeudi", "quote": "Pour jeudi, faites l'exercice 3.", "offset_ms": 0}]}
        if "AGENT" in system:
            return {"case": "covered", "answer": "Réponse de démonstration fondée sur tes cours.", "citations": [], "complement": ""}
        if "QUIZ" in system:
            return {"questions": [{"question": "Une série faiblement stationnaire a…", "choices": ["une moyenne constante", "une tendance", "une saison", "aucune variance"], "answer_index": 0, "explanation": "Définition vue en cours."}]}
        if "FLASHCARDS" in system:
            return {"cards": [{"front": "Stationnarité faible", "back": "Moyenne et variance constantes, covariance ne dépendant que du décalage."}]}
        if "GLOSSAIRE" in system:
            return {"terms": [{"term": "Stationnarité", "definition": "Propriétés statistiques constantes dans le temps."}]}
        if "EMPLOI DU TEMPS" in system:
            return {"slots": []}
        if "PLAN" in system:
            return {"chapters": ["Introduction", "Stationnarité"]}
        return {}

    def read_image(self, image: bytes, mime_type: str, instruction: str) -> str:
        return "[Démonstration] Texte lu sur l'image : $X_t = \\mu + \\varepsilon_t$"


class FakeEmbedder:
    """Vecteur déterministe : sac de mots haché. Assez pour tester la recherche."""

    def embed(self, texts: list[str]) -> list[list[float]]:
        vectors = []
        for text in texts:
            vector = [0.0] * EMBEDDING_DIM
            for word in re.findall(r"\w{3,}", text.lower()):
                index = int(hashlib.md5(word.encode()).hexdigest(), 16) % EMBEDDING_DIM
                vector[index] += 1.0
            norm = math.sqrt(sum(v * v for v in vector)) or 1.0
            vectors.append([v / norm for v in vector])
        return vectors
