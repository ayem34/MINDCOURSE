"""Glossaire d'une matière : saisi à la main ou enrichi par l'IA après chaque séance."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.ai.base import Message
from app.ai.factory import get_llm
from app.ai.jsonutil import parse_json
from app.core.errors import ConflictError, NotFoundError
from app.models.capture import LecturePhoto
from app.models.lecture import Lecture
from app.models.subject import GlossaryTerm, Subject
from app.services.notes_service import PART_CHARS, transcript_lines
from app.services.subject_service import get_owned_or_404 as get_subject_or_404

GLOSSARY_SYSTEM = """\
Tu construis le GLOSSAIRE d'une matière universitaire à partir d'un cours.
Relève les termes techniques importants (notions, noms de tests, de modèles, de théorèmes, sigles),
avec leur orthographe correcte, et une définition courte fidèle au cours (une phrase).
N'inclus pas les mots courants. Maximum 15 termes.
Réponds uniquement en JSON : {"terms": [{"term": "…", "definition": "…"}]}"""


def _find(db: Session, subject_id: int, term: str) -> GlossaryTerm | None:
    return db.scalar(
        select(GlossaryTerm).where(GlossaryTerm.subject_id == subject_id, func.lower(GlossaryTerm.term) == term.lower())
    )


def list_terms(db: Session, subject_id: int, user_id: int) -> list[GlossaryTerm]:
    get_subject_or_404(db, subject_id, user_id)
    return list(db.scalars(select(GlossaryTerm).where(GlossaryTerm.subject_id == subject_id).order_by(func.lower(GlossaryTerm.term))))


def add_term(db: Session, subject_id: int, user_id: int, term: str, definition: str) -> GlossaryTerm:
    get_subject_or_404(db, subject_id, user_id)
    if _find(db, subject_id, term.strip()):
        raise ConflictError("Ce terme est déjà dans le glossaire.")
    entry = GlossaryTerm(subject_id=subject_id, term=term.strip(), definition=definition.strip(), added_by_ai=False)
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry


def _get_owned(db: Session, term_id: int, user_id: int) -> GlossaryTerm:
    entry = db.scalar(
        select(GlossaryTerm).join(Subject, Subject.id == GlossaryTerm.subject_id).where(GlossaryTerm.id == term_id, Subject.user_id == user_id)
    )
    if entry is None:
        raise NotFoundError("Terme introuvable.")
    return entry


def update_term(db: Session, term_id: int, user_id: int, term: str | None, definition: str | None) -> GlossaryTerm:
    entry = _get_owned(db, term_id, user_id)
    if term is not None and term.strip().lower() != entry.term.lower():
        if _find(db, entry.subject_id, term.strip()):
            raise ConflictError("Ce terme est déjà dans le glossaire.")
        entry.term = term.strip()
    if definition is not None:
        entry.definition = definition.strip()
    entry.added_by_ai = False  # corrigé par l'étudiante : il fait désormais foi
    db.commit()
    db.refresh(entry)
    return entry


def delete_term(db: Session, term_id: int, user_id: int) -> None:
    db.delete(_get_owned(db, term_id, user_id))
    db.commit()


def enrich_from_lecture(db: Session, lecture: Lecture) -> int:
    """Étape du traitement : ajoute les nouveaux termes du cours. Ne modifie jamais un terme existant."""
    subject = db.get(Subject, lecture.subject_id)
    text = " ".join(line.text for line in transcript_lines(db, lecture.id))[: PART_CHARS]
    photos = " ".join(p.extracted_text or "" for p in db.scalars(select(LecturePhoto).where(LecturePhoto.lecture_id == lecture.id)))
    if subject is None or not (text or photos):
        return 0
    data = parse_json(
        get_llm().complete(
            [Message("system", GLOSSARY_SYSTEM), Message("user", f"Matière : {subject.name}\n\nCours :\n{text}\n\nTableau :\n{photos}")],
            json_mode=True,
            temperature=0.0,
            max_tokens=1500,
        )
    )
    added = 0
    for item in data.get("terms") or []:
        term = str(item.get("term") or "").strip()[:120]
        if len(term) < 2 or _find(db, subject.id, term):
            continue
        db.add(GlossaryTerm(subject_id=subject.id, term=term, definition=str(item.get("definition") or "")[:1000], added_by_ai=True))
        db.flush()
        added += 1
    db.commit()
    return added
