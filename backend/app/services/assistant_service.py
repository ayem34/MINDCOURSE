"""L'agent qui répond aux questions à partir des cours, et le bouton « Explique-moi »."""

import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai import agent_prompts
from app.ai.base import Message
from app.ai.factory import get_llm
from app.ai.jsonutil import parse_json
from app.models.capture import Marker, MarkerKind
from app.models.document import Document
from app.models.knowledge import Explanation, KnowledgeChunk, SourceType
from app.models.lecture import Lecture
from app.models.notes import TranscriptSegment
from app.models.subject import Subject
from app.schemas.assistant import AskRequest, AskResponse, Citation
from app.services import indexing_service
from app.services.lecture_service import get_owned_or_404 as get_lecture_or_404
from app.services.subject_service import get_owned_or_404 as get_subject_or_404
from app.services.timecode import format_timecode

SEARCH_LIMIT = 10
REF_PATTERN = re.compile(r"\[\[S(\d+)\]\]")
VALID_CASES = {"covered", "partial", "planned", "not_in_course"}


def _citations(db: Session, chunks: list[KnowledgeChunk]) -> list[tuple[Citation, str]]:
    """Numérote les passages trouvés (S1, S2…) et prépare leur description pour le modèle."""
    lectures = {lec.id: lec for lec in db.scalars(select(Lecture).where(Lecture.id.in_({c.lecture_id for c in chunks if c.lecture_id})))}
    documents = {d.id: d for d in db.scalars(select(Document).where(Document.id.in_({c.document_id for c in chunks if c.document_id})))}
    result = []
    for number, chunk in enumerate(chunks, start=1):
        lecture = lectures.get(chunk.lecture_id) if chunk.lecture_id else None
        document = documents.get(chunk.document_id) if chunk.document_id else None
        citation = Citation(
            ref=f"S{number}",
            source_type=chunk.source_type.value,
            lecture_id=lecture.id if lecture else None,
            lecture_number=lecture.number if lecture else None,
            lecture_title=lecture.title if lecture else None,
            start_ms=chunk.start_ms,
            document_id=chunk.document_id,
            document_name=document.filename if document else None,
            page=chunk.page,
            photo_id=chunk.photo_id,
            excerpt=chunk.text[:400],
        )
        if chunk.source_type == SourceType.DOCUMENT:
            origin = f"document « {citation.document_name} », page {chunk.page}"
        else:
            kind = "tableau (photo)" if chunk.source_type == SourceType.PHOTO else "oral du professeur"
            moment = f", à {format_timecode(chunk.start_ms)}" if chunk.start_ms is not None else ""
            origin = f"séance {citation.lecture_number} « {citation.lecture_title} », {kind}{moment}"
        result.append((citation, f"[S{number}] ({origin}) {chunk.text}"))
    return result


def _plan(db: Session, subject: Subject) -> str:
    """Plan du cours avec, pour chaque chapitre, s'il a déjà été vu en séance."""
    if not subject.chapters:
        return "Aucun plan du cours n'a été saisi."
    transcribed_chapters = set(
        db.scalars(
            select(Lecture.chapter_id)
            .join(TranscriptSegment, TranscriptSegment.lecture_id == Lecture.id)
            .where(Lecture.subject_id == subject.id, Lecture.chapter_id.is_not(None))
        )
    )
    any_linked = bool(transcribed_chapters)
    lines = []
    for chapter in subject.chapters:
        if chapter.id in transcribed_chapters:
            state = "déjà vu"
        elif any_linked and chapter.position > max(c.position for c in subject.chapters if c.id in transcribed_chapters):
            state = "pas encore vu"
        else:
            state = "statut inconnu"
        lines.append(f"{chapter.position}. {chapter.title} — {state}")
    return "\n".join(lines)


def _lectures_overview(db: Session, subject_id: int) -> str:
    lectures = db.scalars(select(Lecture).where(Lecture.subject_id == subject_id).order_by(Lecture.number))
    return "\n".join(f"Séance {lec.number} : {lec.title} ({lec.held_on:%d/%m/%Y})" for lec in lectures) or "Aucune séance."


def ask(db: Session, subject_id: int, user_id: int, request: AskRequest) -> AskResponse:
    subject = get_subject_or_404(db, subject_id, user_id)
    if request.lecture_id is not None and get_lecture_or_404(db, request.lecture_id, user_id).subject_id != subject_id:
        request.lecture_id = None
    chunks = indexing_service.search(db, subject_id, request.question, limit=SEARCH_LIMIT, lecture_id=request.lecture_id)
    context = _citations(db, chunks)

    user_prompt = "\n\n".join(
        [
            f"Matière : {subject.name}",
            f"Plan du cours :\n{_plan(db, subject)}",
            f"Séances enregistrées :\n{_lectures_overview(db, subject_id)}",
            "Passages trouvés dans les cours :\n" + ("\n\n".join(text for _, text in context) or "(aucun)"),
            f"Question : {request.question}",
        ]
    )
    messages = [Message("system", agent_prompts.AGENT_SYSTEM)]
    messages += [Message(m.role, m.content) for m in request.history[-6:]]
    messages.append(Message("user", user_prompt))
    data = parse_json(get_llm().complete(messages, json_mode=True, temperature=0.1, max_tokens=3000))

    case = data.get("case") if data.get("case") in VALID_CASES else "not_in_course"
    answer = str(data.get("answer") or "").strip()
    complement = str(data.get("complement") or "").strip()
    planned = data.get("planned_chapter") or None

    by_ref = {citation.ref: citation for citation, _ in context}
    used = [by_ref[f"S{n}"] for n in dict.fromkeys(REF_PATTERN.findall(answer + complement)) if f"S{n}" in by_ref]
    # Fidélité : une réponse « vue en cours » sans aucune source vérifiable n'est pas présentée comme telle.
    if case in ("covered", "partial") and not used:
        complement = "\n\n".join(part for part in (answer, complement) if part)
        answer = "Je n'ai pas trouvé ce passage dans tes cours enregistrés."
        case = "not_in_course"
    # Une référence inventée ([[S99]]) est retirée du texte.
    answer = REF_PATTERN.sub(lambda m: m.group(0) if f"S{m.group(1)}" in by_ref else "", answer)
    complement = REF_PATTERN.sub(lambda m: m.group(0) if f"S{m.group(1)}" in by_ref else "", complement)
    return AskResponse(case=case, answer=answer, complement=complement, planned_chapter=planned if case == "planned" else None, citations=used)


def _explain(db: Session, lecture: Lecture, excerpt: str, mode: str, marker_id: int | None = None) -> Explanation:
    chunks = indexing_service.search(db, lecture.subject_id, excerpt, limit=6, lecture_id=lecture.id)
    context = _citations(db, chunks)
    prompt = "\n\n".join(
        [
            agent_prompts.EXPLAIN_MODES[mode],
            f"Passage :\n{excerpt}",
            "Contexte du cours :\n" + ("\n\n".join(text for _, text in context) or "(aucun)"),
        ]
    )
    content = get_llm().complete(
        [Message("system", agent_prompts.EXPLAIN_SYSTEM), Message("user", prompt)], temperature=0.3, max_tokens=2500
    ).strip()
    by_ref = {citation.ref: citation for citation, _ in context}
    used = [by_ref[f"S{n}"].model_dump() for n in dict.fromkeys(REF_PATTERN.findall(content)) if f"S{n}" in by_ref]
    explanation = Explanation(lecture_id=lecture.id, marker_id=marker_id, mode=mode, excerpt=excerpt[:4000], content=content, citations=used)
    db.add(explanation)
    db.commit()
    db.refresh(explanation)
    return explanation


def explain(db: Session, lecture_id: int, user_id: int, excerpt: str, mode: str) -> Explanation:
    return _explain(db, get_lecture_or_404(db, lecture_id, user_id), excerpt, mode)


def list_explanations(db: Session, lecture_id: int, user_id: int) -> list[Explanation]:
    get_lecture_or_404(db, lecture_id, user_id)
    return list(db.scalars(select(Explanation).where(Explanation.lecture_id == lecture_id).order_by(Explanation.created_at.desc())))


def delete_explanation(db: Session, explanation_id: int, user_id: int) -> None:
    explanation = db.get(Explanation, explanation_id)
    if explanation is not None:
        get_lecture_or_404(db, explanation.lecture_id, user_id)
        db.delete(explanation)
        db.commit()


def explain_confused_markers(db: Session, lecture: Lecture) -> None:
    """Étape du traitement : chaque « Pas compris » reçoit une explication automatique."""
    explained = set(db.scalars(select(Explanation.marker_id).where(Explanation.lecture_id == lecture.id, Explanation.marker_id.is_not(None))))
    markers = db.scalars(
        select(Marker).where(Marker.lecture_id == lecture.id, Marker.kind == MarkerKind.CONFUSED).order_by(Marker.offset_ms)
    )
    for marker in markers:
        if marker.id in explained:
            continue
        segments = db.scalars(
            select(TranscriptSegment)
            .where(
                TranscriptSegment.lecture_id == lecture.id,
                TranscriptSegment.end_ms >= marker.offset_ms - 90_000,
                TranscriptSegment.start_ms <= marker.offset_ms + 30_000,
            )
            .order_by(TranscriptSegment.start_ms)
        )
        excerpt = " ".join(s.text for s in segments).strip()
        if excerpt:
            _explain(db, lecture, f"(vers {format_timecode(marker.offset_ms)}) {excerpt}", "confused", marker_id=marker.id)
