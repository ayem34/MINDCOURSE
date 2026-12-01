"""Export Word des notes : une séance, ou toute une matière (pour réviser)."""

import re
import unicodedata

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import NotFoundError
from app.models.lecture import Lecture
from app.models.notes import LectureNote, NoteLevel
from app.services import word_export
from app.services.lecture_service import get_owned_or_404 as get_lecture_or_404
from app.services.notes_service import get_notes
from app.services.subject_service import get_owned_or_404 as get_subject_or_404

LEVEL_LABEL = {NoteLevel.FAITHFUL: "Fidèle", NoteLevel.HANDOUT: "Polycopié", NoteLevel.SIMPLE: "Simplifié"}


def safe_filename(name: str) -> str:
    ascii_name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return re.sub(r"[^A-Za-z0-9]+", "-", ascii_name).strip("-")[:80] or "notes"


def lecture_docx(db: Session, lecture_id: int, user_id: int, level: NoteLevel) -> tuple[bytes, str]:
    lecture = get_lecture_or_404(db, lecture_id, user_id)
    subject = get_subject_or_404(db, lecture.subject_id, user_id)
    note = get_notes(db, lecture_id, user_id, level)
    document = word_export.new_document(
        lecture.title, f"{subject.name} · séance {lecture.number} du {lecture.held_on:%d/%m/%Y} · notes {LEVEL_LABEL[level]}"
    )
    word_export.add_markdown(document, note.content)
    return word_export.to_bytes(document), f"{safe_filename(subject.name)}-seance-{lecture.number}.docx"


def subject_docx(db: Session, subject_id: int, user_id: int, level: NoteLevel) -> tuple[bytes, str]:
    """Toutes les séances rédigées d'une matière, dans l'ordre, en un seul document."""
    subject = get_subject_or_404(db, subject_id, user_id)
    rows = db.execute(
        select(Lecture, LectureNote)
        .join(LectureNote, LectureNote.lecture_id == Lecture.id)
        .where(Lecture.subject_id == subject_id, LectureNote.level == level)
        .order_by(Lecture.number)
    ).all()
    if not rows:
        raise NotFoundError("Aucune séance de cette matière n'a encore de notes rédigées.")
    document = word_export.new_document(subject.name, f"Cours complet · {len(rows)} séance(s) · notes {LEVEL_LABEL[level]}")
    for index, (lecture, note) in enumerate(rows):
        if index:
            document.add_page_break()
        document.add_heading(f"Séance {lecture.number} — {lecture.title} ({lecture.held_on:%d/%m/%Y})", level=1)
        # Les titres des notes (##) deviennent des sous-titres sous celui de la séance.
        word_export.add_markdown(document, re.sub(r"^(#{1,5}) ", r"#\1 ", note.content, flags=re.MULTILINE))
    return word_export.to_bytes(document), f"{safe_filename(subject.name)}-cours-complet.docx"
