"""Rédaction des notes de cours à partir de la transcription, des photos et des documents."""

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai import prompts
from app.ai.base import Message
from app.ai.factory import get_llm
from app.core.errors import NotFoundError
from app.models.capture import LecturePhoto, Marker, MarkerKind
from app.models.document import Document
from app.models.lecture import Lecture
from app.models.notes import LectureNote, NoteLevel, TranscriptSegment
from app.models.subject import Chapter, Subject
from app.services import glossary_hooks
from app.services.lecture_service import get_owned_or_404 as get_lecture_or_404
from app.services.timecode import format_timecode

PART_CHARS = 24_000  # taille d'une partie de transcription envoyée au modèle
DOCUMENT_CHARS = 8_000  # extrait des documents joint à chaque partie
LINE_MS = 30_000  # regroupe la transcription en lignes d'environ 30 s


@dataclass
class TimedLine:
    start_ms: int
    end_ms: int
    text: str


def transcript_lines(db: Session, lecture_id: int) -> list[TimedLine]:
    segments = db.scalars(
        select(TranscriptSegment).where(TranscriptSegment.lecture_id == lecture_id).order_by(TranscriptSegment.start_ms)
    )
    lines: list[TimedLine] = []
    for segment in segments:
        if lines and segment.start_ms - lines[-1].start_ms < LINE_MS:
            lines[-1].text += " " + segment.text
            lines[-1].end_ms = segment.end_ms
        else:
            lines.append(TimedLine(segment.start_ms, segment.end_ms, segment.text))
    return lines


def _split_parts(lines: list[TimedLine]) -> list[list[TimedLine]]:
    parts: list[list[TimedLine]] = [[]]
    size = 0
    for line in lines:
        if size + len(line.text) > PART_CHARS and parts[-1]:
            parts.append([])
            size = 0
        parts[-1].append(line)
        size += len(line.text)
    return parts


def _documents_text(db: Session, lecture: Lecture) -> str:
    documents = db.scalars(select(Document).where(Document.lecture_id == lecture.id).order_by(Document.id))
    blocks: list[str] = []
    size = 0
    for document in documents:
        for page in document.pages:
            if not page.text.strip() or size > DOCUMENT_CHARS:
                continue
            excerpt = page.text.strip()[: DOCUMENT_CHARS - size]
            blocks.append(f"[[doc:{document.id}:{page.number}]] {document.filename}, page {page.number} :\n{excerpt}")
            size += len(excerpt)
    return "\n\n".join(blocks)


def generate_notes(db: Session, lecture: Lecture, level: NoteLevel) -> LectureNote:
    """Génère (ou régénère) les notes d'un niveau donné."""
    subject = db.get(Subject, lecture.subject_id)
    chapter = db.get(Chapter, lecture.chapter_id) if lecture.chapter_id else None
    lines = transcript_lines(db, lecture.id)
    photos = list(db.scalars(select(LecturePhoto).where(LecturePhoto.lecture_id == lecture.id).order_by(LecturePhoto.id)))
    markers = list(db.scalars(select(Marker).where(Marker.lecture_id == lecture.id).order_by(Marker.offset_ms)))
    documents = _documents_text(db, lecture)
    glossary = glossary_hooks.glossary_text(db, lecture.subject_id)

    parts = _split_parts(lines) if lines else [[]]
    llm = get_llm()
    written: list[str] = []
    for number, part in enumerate(parts, start=1):
        start = part[0].start_ms if part else 0
        end = part[-1].end_ms if part else 10**12
        last = number == len(parts)

        def in_part(offset: int | None) -> bool:
            if offset is None:
                return number == 1  # photo sans horodatage : jointe à la première partie
            return start <= offset < end or (last and offset >= start)

        photo_text = "\n".join(
            f"[[photo:{i}]] ({format_timecode(p.offset_ms) if p.offset_ms is not None else 'sans horaire'}) {p.extracted_text}"
            for i, p in enumerate(photos, start=1)
            if p.extracted_text and in_part(p.offset_ms)
        )
        marker_text = "\n".join(
            f"[[{format_timecode(m.offset_ms)}]] {'★ Important' if m.kind == MarkerKind.IMPORTANT else '? Pas compris'}"
            for m in markers
            if in_part(m.offset_ms)
        )
        transcript = "\n".join(f"[[{format_timecode(line.start_ms)}]] {line.text}" for line in part)
        user = prompts.notes_user_prompt(
            subject=subject.name if subject else "",
            lecture=lecture.title,
            chapter=chapter.title if chapter else None,
            glossary=glossary,
            part=number,
            parts=len(parts),
            transcript=transcript or "(aucune transcription : utilise les photos et documents)",
            photos=photo_text,
            documents=documents,
            markers=marker_text,
            personal_notes=lecture.personal_notes if number == 1 else "",
        )
        written.append(
            llm.complete(
                [Message("system", prompts.notes_system_prompt(level)), Message("user", user)],
                temperature=0.2,
                max_tokens=6000,
            ).strip()
        )

    content = "\n\n".join(written)
    note = db.scalar(select(LectureNote).where(LectureNote.lecture_id == lecture.id, LectureNote.level == level))
    if note is None:
        note = LectureNote(lecture_id=lecture.id, level=level, content=content)
        db.add(note)
    else:
        note.content = content
    db.commit()
    db.refresh(note)
    return note


def get_notes(db: Session, lecture_id: int, user_id: int, level: NoteLevel) -> LectureNote:
    get_lecture_or_404(db, lecture_id, user_id)
    note = db.scalar(select(LectureNote).where(LectureNote.lecture_id == lecture_id, LectureNote.level == level))
    if note is None:
        raise NotFoundError("Ces notes n'ont pas encore été rédigées.")
    return note


def available_levels(db: Session, lecture_id: int, user_id: int) -> list[NoteLevel]:
    get_lecture_or_404(db, lecture_id, user_id)
    return list(db.scalars(select(LectureNote.level).where(LectureNote.lecture_id == lecture_id)))


def get_transcript(db: Session, lecture_id: int, user_id: int) -> list[TranscriptSegment]:
    get_lecture_or_404(db, lecture_id, user_id)
    return list(
        db.scalars(select(TranscriptSegment).where(TranscriptSegment.lecture_id == lecture_id).order_by(TranscriptSegment.start_ms))
    )
