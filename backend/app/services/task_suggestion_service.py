"""Détection, dans la parole du professeur, des devoirs, lectures et examens annoncés."""

from datetime import date, timedelta

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.ai.base import Message
from app.ai.factory import get_llm
from app.ai.jsonutil import parse_json
from app.models.lecture import Lecture
from app.models.planning import SuggestionStatus, Task, TaskKind
from app.models.subject import Subject
from app.services.notes_service import PART_CHARS, transcript_lines
from app.services.timecode import format_timecode

WEEKDAYS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]

TASKS_SYSTEM = """\
Tu repères les TÂCHES annoncées par le professeur dans la transcription d'un cours :
devoirs, exercices, TD ou projets à rendre, lectures à faire, examens ou interrogations annoncés.
N'invente rien : uniquement ce qui est explicitement demandé ou annoncé.
Pour chaque tâche, donne :
- "title" : courte et actionnable (ex. « Faire les exercices 2 et 3 du TD 4 »),
- "kind" : "homework", "reading", "exam" ou "other",
- "due_date" : date ISO AAAA-MM-JJ si une échéance est dite (calcule-la à partir de la date du cours), sinon null,
- "quote" : la phrase exacte du professeur,
- "time" : l'horodatage [[mm:ss]] de la ligne où elle est dite (ex. "12:34").
Réponds uniquement en JSON : {"tasks": [...]} (liste vide s'il n'y a rien)."""


def _parse_date(value: object, held_on: date) -> date | None:
    if not isinstance(value, str):
        return None
    try:
        parsed = date.fromisoformat(value[:10])
    except ValueError:
        return None
    # Garde-fou : une échéance dans le passé ou à plus d'un an est sûrement une erreur de calcul.
    return parsed if held_on <= parsed <= held_on + timedelta(days=366) else None


def _parse_time(value: object) -> int | None:
    if not isinstance(value, str):
        return None
    try:
        parts = [int(p) for p in value.strip("[] ").split(":")]
    except ValueError:
        return None
    total = 0
    for part in parts:
        total = total * 60 + part
    return total * 1000


def _int_or_none(value: object) -> int | None:
    return value if isinstance(value, int) and value >= 0 else None


def suggest_tasks(db: Session, lecture: Lecture) -> int:
    """Remplace les suggestions encore en attente de cette séance par une nouvelle détection."""
    subject = db.get(Subject, lecture.subject_id)
    lines = transcript_lines(db, lecture.id)
    if subject is None or not lines:
        return 0
    db.execute(delete(Task).where(Task.lecture_id == lecture.id, Task.suggestion_status == SuggestionStatus.PENDING))
    already = {
        t.title.lower()
        for t in db.scalars(select(Task).where(Task.lecture_id == lecture.id, Task.suggestion_status.is_not(None)))
    }

    parts: list[list] = [[]]
    for line in lines:
        if sum(len(item.text) for item in parts[-1]) + len(line.text) > PART_CHARS and parts[-1]:
            parts.append([])
        parts[-1].append(line)

    header = (
        f"Matière : {subject.name}\nDate du cours : {WEEKDAYS[lecture.held_on.weekday()]} "
        f"{lecture.held_on.isoformat()}\n\nTranscription :\n"
    )
    created = 0
    for part in parts:
        transcript = "\n".join(f"[[{format_timecode(line.start_ms)}]] {line.text}" for line in part)
        data = parse_json(
            get_llm().complete(
                [Message("system", TASKS_SYSTEM), Message("user", header + transcript)], json_mode=True, temperature=0.0, max_tokens=1500
            )
        )
        for item in data.get("tasks") or []:
            title = str(item.get("title") or "").strip()[:255]
            if not title or title.lower() in already:
                continue
            already.add(title.lower())
            kind = item.get("kind") if item.get("kind") in {k.value for k in TaskKind} else TaskKind.OTHER.value
            db.add(
                Task(
                    user_id=subject.user_id,
                    subject_id=subject.id,
                    lecture_id=lecture.id,
                    title=title,
                    notes="",
                    kind=TaskKind(kind),
                    due_date=_parse_date(item.get("due_date"), lecture.held_on),
                    suggestion_status=SuggestionStatus.PENDING,
                    evidence_quote=str(item.get("quote") or "")[:1000] or None,
                    evidence_ms=_parse_time(item.get("time")) if item.get("time") else _int_or_none(item.get("offset_ms")),
                )
            )
            created += 1
    db.commit()
    return created
