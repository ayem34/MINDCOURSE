"""Traitements en arrière-plan d'une séance.

Le traitement complet enchaîne des étapes (transcription, photos, notes…).
Les lots suivants ajoutent leurs étapes avec `register_step` (indexation pour
l'assistant, suggestion de tâches) sans modifier ce fichier.
"""

import logging
from collections.abc import Callable
from datetime import datetime, timezone

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.ai.base import AIError
from app.core.errors import AppError, ValidationFailed
from app.db.session import SessionLocal
from app.models.capture import AudioChunk
from app.models.lecture import Lecture, LectureStatus
from app.models.notes import JobStatus, NoteLevel, ProcessingJob
from app.services import notes_service, transcription_service
from app.services.lecture_service import get_owned_or_404 as get_lecture_or_404

logger = logging.getLogger(__name__)

StepFunction = Callable[[Session, Lecture, Callable[[int, int], None]], None]
_extra_steps: list[tuple[str, StepFunction]] = []


def register_step(label: str, function: StepFunction) -> None:
    """Ajoute une étape à la fin du traitement complet d'une séance."""
    if label not in [existing for existing, _ in _extra_steps]:
        _extra_steps.append((label, function))


def _base_steps() -> list[tuple[str, StepFunction]]:
    return [
        ("Transcription", lambda db, lecture, progress: transcription_service.transcribe_lecture(db, lecture, progress)),
        ("Lecture des photos", lambda db, lecture, progress: transcription_service.read_images(db, lecture)),
        ("Rédaction des notes", lambda db, lecture, progress: notes_service.generate_notes(db, lecture, NoteLevel.HANDOUT)),
    ]


def _active_job(db: Session, lecture_id: int) -> ProcessingJob | None:
    return db.scalar(
        select(ProcessingJob).where(
            ProcessingJob.lecture_id == lecture_id,
            ProcessingJob.status.in_([JobStatus.QUEUED, JobStatus.RUNNING]),
        )
    )


def latest_job(db: Session, lecture_id: int, user_id: int) -> ProcessingJob | None:
    get_lecture_or_404(db, lecture_id, user_id)
    return db.scalar(
        select(ProcessingJob).where(ProcessingJob.lecture_id == lecture_id).order_by(ProcessingJob.id.desc()).limit(1)
    )


def create_job(db: Session, lecture_id: int, user_id: int, kind: str = "lecture") -> tuple[ProcessingJob, bool]:
    """Crée un traitement. Renvoie (traitement, nouveau ?) : un seul traitement actif par séance."""
    lecture = get_lecture_or_404(db, lecture_id, user_id)
    active = _active_job(db, lecture_id)
    if active is not None:
        return active, False
    if kind == "lecture":
        has_audio = db.scalar(select(AudioChunk.id).where(AudioChunk.lecture_id == lecture_id).limit(1))
        if not has_audio:
            raise ValidationFailed("Aucun audio à traiter pour cette séance.")
        lecture.status = LectureStatus.PROCESSING
    job = ProcessingJob(lecture_id=lecture_id, kind=kind, step="En attente")
    db.add(job)
    db.commit()
    db.refresh(job)
    return job, True


def _friendly_error(exc: Exception) -> str:
    if isinstance(exc, (AIError, AppError)):
        return str(exc)
    return "Erreur inattendue pendant le traitement. Réessaie ; si cela continue, vérifie la configuration IA."


def run_job(job_id: int) -> None:
    """Exécute un traitement. Appelé en arrière-plan, avec sa propre connexion à la base."""
    with SessionLocal() as db:
        job = db.get(ProcessingJob, job_id)
        if job is None:
            return
        lecture = db.get(Lecture, job.lecture_id)
        job.status = JobStatus.RUNNING
        db.commit()

        if job.kind.startswith("notes:"):
            steps = [("Rédaction des notes", lambda d, lec, p, lvl=NoteLevel(job.kind.split(":", 1)[1]): notes_service.generate_notes(d, lec, lvl))]
        else:
            steps = _base_steps() + _extra_steps

        try:
            for index, (label, step) in enumerate(steps):
                base = index * 100 // len(steps)
                span = 100 // len(steps)

                def progress(done: int, total: int, base=base, span=span, label=label) -> None:
                    job.step = f"{label} ({done}/{total})" if total else label
                    job.progress = base + (span * done // total if total else 0)
                    db.commit()

                job.step, job.progress = label, base
                db.commit()
                step(db, lecture, progress)
            job.status, job.progress, job.step = JobStatus.DONE, 100, "Terminé"
            if job.kind == "lecture":
                lecture.status = LectureStatus.READY
        except Exception as exc:  # noqa: BLE001 — toute erreur doit être visible dans l'interface
            logger.exception("Traitement %s en échec", job_id)
            db.rollback()
            job = db.get(ProcessingJob, job_id)
            lecture = db.get(Lecture, job.lecture_id)
            job.status, job.error = JobStatus.FAILED, _friendly_error(exc)
            if job.kind == "lecture":
                lecture.status = LectureStatus.FAILED
        job.finished_at = datetime.now(timezone.utc)
        db.commit()


def fail_interrupted_jobs() -> None:
    """Au démarrage du serveur : un traitement resté « en cours » a été interrompu."""
    with SessionLocal() as db:
        interrupted = list(db.scalars(select(ProcessingJob).where(ProcessingJob.status.in_([JobStatus.QUEUED, JobStatus.RUNNING]))))
        for job in interrupted:
            job.status = JobStatus.FAILED
            job.error = "Interrompu par un redémarrage du serveur. Relance le traitement."
            job.finished_at = datetime.now(timezone.utc)
            db.execute(
                update(Lecture)
                .where(Lecture.id == job.lecture_id, Lecture.status == LectureStatus.PROCESSING)
                .values(status=LectureStatus.FAILED)
            )
        db.commit()
