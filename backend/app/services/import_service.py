"""Import par photo ou fichier : plan du cours et emploi du temps.

L'IA propose, l'étudiante valide : rien n'est enregistré tant qu'elle n'a pas confirmé
dans l'interface.
"""

import re
import unicodedata
from datetime import time

from sqlalchemy.orm import Session

from app.ai.base import Message
from app.ai.factory import get_llm
from app.ai.jsonutil import parse_json
from app.core.errors import ValidationFailed
from app.services import document_text, subject_service
from app.services.subject_service import get_owned_or_404 as get_subject_or_404

PLAN_SYSTEM = """\
Tu extrais le PLAN d'un cours universitaire (chapitres, dans l'ordre) à partir d'un syllabus,
d'une table des matières ou d'une photo. Garde les titres tels qu'écrits, sans numéro.
Ignore les informations administratives (horaires, évaluation, bibliographie).
Réponds uniquement en JSON : {"chapters": ["titre 1", "titre 2", …]}"""

TIMETABLE_SYSTEM = """\
Tu lis un EMPLOI DU TEMPS universitaire (photo ou document) et tu relèves chaque créneau de cours hebdomadaire.
Pour chacun : "subject" (nom de la matière tel qu'écrit), "weekday" (0 = lundi … 6 = dimanche),
"start" et "end" au format HH:MM, "room" (salle, ou "" si absente).
Réponds uniquement en JSON : {"slots": [ … ]}"""

TEXT_LIMIT = 15_000


def _text_from_file(data: bytes, extension: str, mime_type: str, instruction: str) -> str:
    kind = document_text.detect_kind(extension)
    if kind == "image":
        return get_llm().read_image(data, mime_type or "image/jpeg", instruction)
    if kind is None:
        raise ValidationFailed("Format non pris en charge : photo, PDF, Word, PowerPoint ou texte.")
    try:
        text = "\n".join(document_text.extract_pages(kind, data))
    except Exception as exc:  # noqa: BLE001
        raise ValidationFailed("Le fichier n'a pas pu être lu.") from exc
    if not text.strip():
        raise ValidationFailed("Aucun texte trouvé dans ce fichier : essaie avec une photo.")
    return text[:TEXT_LIMIT]


def _ask_json(system: str, content: str) -> dict:
    return parse_json(get_llm().complete([Message("system", system), Message("user", content)], json_mode=True, temperature=0.0, max_tokens=2000))


def extract_plan(db: Session, subject_id: int, user_id: int, *, text: str | None, data: bytes | None, extension: str, mime_type: str) -> list[str]:
    subject = get_subject_or_404(db, subject_id, user_id)
    if data is not None:
        source = _text_from_file(data, extension, mime_type, "Recopie fidèlement le plan ou la table des matières visible sur cette image.")
    elif text and text.strip():
        source = text[:TEXT_LIMIT]
    else:
        raise ValidationFailed("Envoie une photo, un fichier ou colle le texte du plan.")
    result = _ask_json(PLAN_SYSTEM, f"Matière : {subject.name}\n\n{source}")
    # Retire une numérotation en tête (« 2. », « III) », « Chapitre 2 : ») : la position fait foi.
    numbering = re.compile(r"^\s*(chapitre\s*)?[\dIVXivx]+\s*[.)\-–:]\s*", re.IGNORECASE)
    chapters = [numbering.sub("", str(c)).strip() for c in result.get("chapters") or []]
    return [c[:255] for c in chapters if c][:60]


def _normalize(name: str) -> str:
    ascii_name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", ascii_name).strip()


def _parse_time(value: object) -> time | None:
    match = re.fullmatch(r"(\d{1,2})[:hH](\d{2})?", str(value or "").strip())
    if not match:
        return None
    hours, minutes = int(match.group(1)), int(match.group(2) or 0)
    return time(hours, minutes) if hours < 24 and minutes < 60 else None


def extract_timetable(db: Session, user_id: int, *, data: bytes, extension: str, mime_type: str) -> list[dict]:
    """Créneaux lus sur l'emploi du temps, rapprochés des matières existantes quand c'est possible."""
    source = _text_from_file(data, extension, mime_type, "Recopie cet emploi du temps : pour chaque jour, les cours avec horaires et salles.")
    result = _ask_json(TIMETABLE_SYSTEM, source)
    subjects = {_normalize(s.name): s for s in (row for row in subject_service.list_subjects(db, user_id))}
    slots = []
    for item in result.get("slots") or []:
        start, end = _parse_time(item.get("start")), _parse_time(item.get("end"))
        weekday = item.get("weekday")
        name = str(item.get("subject") or "").strip()
        if not name or start is None or end is None or end <= start or not isinstance(weekday, int) or not 0 <= weekday <= 6:
            continue
        key = _normalize(name)
        match = subjects.get(key) or next((s for k, s in subjects.items() if key and (key in k or k in key)), None)
        slots.append(
            {
                "subject_name": name[:120],
                "subject_id": match.id if match else None,
                "weekday": weekday,
                "start_time": start,
                "end_time": end,
                "room": str(item.get("room") or "")[:80],
            }
        )
    return slots
