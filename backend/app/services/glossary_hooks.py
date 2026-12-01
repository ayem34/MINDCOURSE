"""Accès au glossaire d'une matière, utilisé par la transcription et la rédaction des notes."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.subject import GlossaryTerm

MAX_TERMS = 60  # Whisper n'accepte qu'un court contexte : on se limite aux termes principaux


def terms_for_subject(db: Session, subject_id: int) -> list[str]:
    return list(
        db.scalars(
            select(GlossaryTerm.term)
            .where(GlossaryTerm.subject_id == subject_id)
            .order_by(GlossaryTerm.added_by_ai, GlossaryTerm.term)
            .limit(MAX_TERMS)
        )
    )


def glossary_text(db: Session, subject_id: int) -> str:
    terms = db.scalars(select(GlossaryTerm).where(GlossaryTerm.subject_id == subject_id).order_by(GlossaryTerm.term))
    return "\n".join(f"- {t.term}" + (f" : {t.definition}" if t.definition else "") for t in terms)
