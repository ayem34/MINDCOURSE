"""Accès au glossaire d'une matière.

Le glossaire arrive au lot 7 ; ce module isole la dépendance pour que la
transcription et les notes puissent déjà s'en servir.
"""

from sqlalchemy.orm import Session


def terms_for_subject(db: Session, subject_id: int) -> list[str]:
    return []


def glossary_text(db: Session, subject_id: int) -> str:
    return ""
