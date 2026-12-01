"""Lecture tolérante du JSON renvoyé par un modèle de langage."""

import json
import re

from app.ai.base import AIError


def parse_json(text: str) -> dict:
    """Accepte un JSON nu, entouré de ```json … ```, ou précédé de texte."""
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip())
    try:
        value = json.loads(cleaned)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", cleaned, re.DOTALL)
        if not match:
            raise AIError("Le modèle n'a pas renvoyé de JSON.") from None
        try:
            value = json.loads(match.group(0))
        except json.JSONDecodeError as exc:
            raise AIError("Le modèle a renvoyé un JSON invalide.") from exc
    if not isinstance(value, dict):
        raise AIError("Le modèle a renvoyé un JSON inattendu.")
    return value
