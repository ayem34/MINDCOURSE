"""Flashcards, quiz, progression, fiche de synthèse et plan de révision avant un examen."""

from collections import Counter
from datetime import date, timedelta

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.ai.base import Message
from app.ai.factory import get_llm
from app.ai.jsonutil import parse_json
from app.core.errors import NotFoundError, ValidationFailed
from app.models.lecture import Lecture, LectureStatus
from app.models.notes import LectureNote, NoteLevel
from app.models.planning import Task, TaskKind, TaskPriority, TaskStatus
from app.models.revision import Flashcard, QuizAttempt, RevisionSheet
from app.models.subject import Subject
from app.schemas.revision import AttemptCreate, FlashcardInput, ProgressResponse, QuizQuestion, RevisionPlanRequest, WeakNotion
from app.services import spaced_repetition
from app.services.lecture_service import get_owned_or_404 as get_lecture_or_404
from app.services.subject_service import get_owned_or_404 as get_subject_or_404

NOTES_CHARS = 30_000
MASTERED_DAYS = 21

FLASHCARDS_SYSTEM = """\
Tu crées des FLASHCARDS de révision à partir des notes d'un cours universitaire.
Une carte = une notion : définition, formule, condition d'application, différence entre deux notions.
Recto : une question courte. Verso : la réponse exacte selon le cours (LaTeX entre $...$ si besoin).
N'utilise que le contenu des notes ; ignore les encadrés « Complément de l'IA ».
Réponds uniquement en JSON : {"cards": [{"front": "…", "back": "…"}]}"""

QUIZ_SYSTEM = """\
Tu crées un QUIZ à choix multiples à partir des notes d'un cours universitaire.
Chaque question a 4 choix plausibles et une seule bonne réponse, tirée du cours.
Varie les notions et les niveaux (définition, application, calcul simple, piège classique).
Pour chaque question : "question", "choices" (4 textes), "answer_index" (0 à 3),
"explanation" (pourquoi, selon le cours) et "notion" (la notion testée, en 2 à 5 mots).
Formules en LaTeX ($...$). Réponds uniquement en JSON : {"questions": [ … ]}"""

SHEET_SYSTEM = """\
Tu rédiges une FICHE DE SYNTHÈSE d'une matière universitaire pour réviser un examen, à partir des notes
de toutes les séances. Organise-la par grandes parties ; pour chacune : définitions clés, formules
(LaTeX), méthodes et résultats à retenir, pièges fréquents. Sois concis : l'essentiel tient en
quelques pages. N'ajoute rien qui ne soit pas dans les notes. Termine chaque point par la séance
d'origine entre parenthèses, ex. « (séance 3) ». Réponds en Markdown, sans introduction."""


def _notes_of(db: Session, subject_id: int, lecture_ids: list[int] | None = None) -> list[tuple[Lecture, str]]:
    statement = (
        select(Lecture, LectureNote.content)
        .join(LectureNote, LectureNote.lecture_id == Lecture.id)
        .where(Lecture.subject_id == subject_id, LectureNote.level == NoteLevel.HANDOUT)
        .order_by(Lecture.number)
    )
    if lecture_ids:
        statement = statement.where(Lecture.id.in_(lecture_ids))
    return [(lecture, content) for lecture, content in db.execute(statement).all()]


def _notes_text(notes: list[tuple[Lecture, str]]) -> str:
    text = "\n\n".join(f"# Séance {lecture.number} — {lecture.title}\n{content}" for lecture, content in notes)
    return text[:NOTES_CHARS]


def _llm_json(system: str, user: str, max_tokens: int = 4000) -> dict:
    return parse_json(get_llm().complete([Message("system", system), Message("user", user)], json_mode=True, temperature=0.4, max_tokens=max_tokens))


# --- Flashcards ---

def _get_card(db: Session, card_id: int, user_id: int) -> Flashcard:
    card = db.scalar(select(Flashcard).join(Subject, Subject.id == Flashcard.subject_id).where(Flashcard.id == card_id, Subject.user_id == user_id))
    if card is None:
        raise NotFoundError("Carte introuvable.")
    return card


def list_cards(db: Session, subject_id: int, user_id: int) -> list[Flashcard]:
    get_subject_or_404(db, subject_id, user_id)
    return list(db.scalars(select(Flashcard).where(Flashcard.subject_id == subject_id).order_by(Flashcard.due_on, Flashcard.id)))


def due_cards(db: Session, user_id: int, subject_id: int | None = None, limit: int = 50) -> list[Flashcard]:
    statement = (
        select(Flashcard)
        .join(Subject, Subject.id == Flashcard.subject_id)
        .where(Subject.user_id == user_id, Flashcard.due_on <= date.today())
    )
    if subject_id is not None:
        statement = statement.where(Flashcard.subject_id == subject_id)
    return list(db.scalars(statement.order_by(Flashcard.due_on, Flashcard.id).limit(limit)))


def create_card(db: Session, subject_id: int, user_id: int, data: FlashcardInput) -> Flashcard:
    get_subject_or_404(db, subject_id, user_id)
    if data.lecture_id is not None and get_lecture_or_404(db, data.lecture_id, user_id).subject_id != subject_id:
        raise ValidationFailed("Cette séance n'appartient pas à la matière.")
    card = Flashcard(subject_id=subject_id, lecture_id=data.lecture_id, front=data.front.strip(), back=data.back.strip(), due_on=date.today())
    db.add(card)
    db.commit()
    db.refresh(card)
    return card


def update_card(db: Session, card_id: int, user_id: int, data: FlashcardInput) -> Flashcard:
    card = _get_card(db, card_id, user_id)
    card.front, card.back = data.front.strip(), data.back.strip()
    db.commit()
    db.refresh(card)
    return card


def delete_card(db: Session, card_id: int, user_id: int) -> None:
    db.delete(_get_card(db, card_id, user_id))
    db.commit()


def review_card(db: Session, card_id: int, user_id: int, grade: str) -> Flashcard:
    card = _get_card(db, card_id, user_id)
    state, due_on = spaced_repetition.review(
        spaced_repetition.CardState(card.ease, card.interval_days, card.repetitions, card.lapses), grade, date.today()
    )
    card.ease, card.interval_days, card.repetitions, card.lapses, card.due_on = (
        state.ease, state.interval_days, state.repetitions, state.lapses, due_on
    )
    db.commit()
    db.refresh(card)
    return card


def generate_cards_for_lecture(db: Session, lecture: Lecture, count: int = 8) -> int:
    """Crée des cartes à partir des notes d'une séance, sans doublon avec l'existant."""
    notes = _notes_of(db, lecture.subject_id, [lecture.id])
    if not notes:
        return 0
    data = _llm_json(FLASHCARDS_SYSTEM, f"Crée au plus {count} cartes.\n\n{_notes_text(notes)}", max_tokens=3000)
    existing = {front.strip().lower() for front in db.scalars(select(Flashcard.front).where(Flashcard.subject_id == lecture.subject_id))}
    created = 0
    for item in (data.get("cards") or [])[:count]:
        front, back = str(item.get("front") or "").strip(), str(item.get("back") or "").strip()
        if not front or not back or front.lower() in existing:
            continue
        existing.add(front.lower())
        db.add(Flashcard(subject_id=lecture.subject_id, lecture_id=lecture.id, front=front[:2000], back=back[:4000], due_on=date.today()))
        created += 1
    db.commit()
    return created


def generate_cards(db: Session, lecture_id: int, user_id: int) -> int:
    lecture = get_lecture_or_404(db, lecture_id, user_id)
    if not _notes_of(db, lecture.subject_id, [lecture.id]):
        raise ValidationFailed("Cette séance n'a pas encore de notes rédigées.")
    return generate_cards_for_lecture(db, lecture)


# --- Quiz et progression ---

def _weak_notions(db: Session, subject_id: int, limit: int = 5) -> list[WeakNotion]:
    misses: Counter[str] = Counter()
    attempts = db.scalars(select(QuizAttempt).where(QuizAttempt.subject_id == subject_id).order_by(QuizAttempt.id.desc()).limit(20))
    for attempt in attempts:
        for question in attempt.questions:
            if question.get("chosen_index") != question.get("answer_index") and question.get("notion"):
                misses[question["notion"].strip().capitalize()] += 1
    return [WeakNotion(notion=n, misses=c) for n, c in misses.most_common(limit)]


def generate_quiz(db: Session, subject_id: int, user_id: int, lecture_ids: list[int], count: int, focus_weak: bool) -> list[QuizQuestion]:
    subject = get_subject_or_404(db, subject_id, user_id)
    notes = _notes_of(db, subject_id, lecture_ids or None)
    if not notes:
        raise ValidationFailed("Aucune note rédigée pour ce choix de séances : enregistre d'abord un cours.")
    focus = ""
    if focus_weak and (weak := _weak_notions(db, subject_id)):
        focus = "Insiste sur ces notions ratées précédemment : " + ", ".join(w.notion for w in weak) + ".\n"
    data = _llm_json(QUIZ_SYSTEM, f"Matière : {subject.name}\n{focus}Crée exactement {count} questions.\n\n{_notes_text(notes)}", max_tokens=5000)
    questions = []
    for item in data.get("questions") or []:
        choices = [str(c) for c in item.get("choices") or []]
        answer = item.get("answer_index")
        if len(choices) < 2 or not isinstance(answer, int) or not 0 <= answer < len(choices) or not item.get("question"):
            continue  # question mal formée : écartée plutôt que de fausser le score
        questions.append(
            QuizQuestion(
                question=str(item["question"]),
                choices=choices,
                answer_index=answer,
                explanation=str(item.get("explanation") or ""),
                notion=str(item.get("notion") or "")[:80],
            )
        )
    if not questions:
        raise ValidationFailed("Le quiz n'a pas pu être préparé. Réessaie.")
    return questions[:count]


def save_attempt(db: Session, subject_id: int, user_id: int, data: AttemptCreate) -> QuizAttempt:
    get_subject_or_404(db, subject_id, user_id)
    questions = [q.model_dump() for q in data.questions]
    score = sum(1 for q in data.questions if q.chosen_index == q.answer_index)
    attempt = QuizAttempt(subject_id=subject_id, score=score, total=len(questions), questions=questions)
    db.add(attempt)
    db.commit()
    db.refresh(attempt)
    return attempt


def progress(db: Session, subject_id: int, user_id: int) -> ProgressResponse:
    get_subject_or_404(db, subject_id, user_id)
    attempts = list(db.scalars(select(QuizAttempt).where(QuizAttempt.subject_id == subject_id).order_by(QuizAttempt.id)))
    percents = [round(100 * a.score / a.total) for a in attempts if a.total]
    cards = db.execute(
        select(
            func.count(Flashcard.id),
            func.count(Flashcard.id).filter(Flashcard.due_on <= date.today()),
            func.count(Flashcard.id).filter(Flashcard.interval_days >= MASTERED_DAYS),
        ).where(Flashcard.subject_id == subject_id)
    ).one()
    return ProgressResponse(
        quiz_count=len(attempts),
        average_percent=round(sum(percents) / len(percents)) if percents else None,
        recent_scores=percents[-10:],
        weak_notions=_weak_notions(db, subject_id),
        cards_total=cards[0],
        cards_due=cards[1],
        cards_mastered=cards[2],
    )


# --- Fiche de synthèse ---

def get_sheet(db: Session, subject_id: int, user_id: int) -> RevisionSheet:
    get_subject_or_404(db, subject_id, user_id)
    sheet = db.scalar(select(RevisionSheet).where(RevisionSheet.subject_id == subject_id))
    if sheet is None:
        raise NotFoundError("Pas encore de fiche de synthèse.")
    return sheet


def generate_sheet(db: Session, subject_id: int, user_id: int) -> RevisionSheet:
    subject = get_subject_or_404(db, subject_id, user_id)
    notes = _notes_of(db, subject_id)
    if not notes:
        raise ValidationFailed("Aucune séance rédigée dans cette matière.")
    content = get_llm().complete(
        [Message("system", SHEET_SYSTEM), Message("user", f"Matière : {subject.name}\n\n{_notes_text(notes)}")],
        temperature=0.2,
        max_tokens=6000,
    ).strip()
    sheet = db.scalar(select(RevisionSheet).where(RevisionSheet.subject_id == subject_id))
    if sheet is None:
        sheet = RevisionSheet(subject_id=subject_id, content=content, lecture_count=len(notes), title=subject.name)
        db.add(sheet)
    else:
        sheet.content, sheet.lecture_count = content, len(notes)
    db.commit()
    db.refresh(sheet)
    return sheet


# --- Plan de révision ---

def revision_plan(db: Session, subject_id: int, user_id: int, data: RevisionPlanRequest, today: date | None = None) -> list[Task]:
    """Répartit les séances à revoir, dans l'ordre du cours, entre aujourd'hui et
    l'avant-veille de l'examen ; la veille est gardée pour un quiz complet.

    Refaire le plan remplace les tâches non faites du plan précédent pour ce même examen.
    """
    subject = get_subject_or_404(db, subject_id, user_id)
    today = today or date.today()
    if data.exam_date <= today:
        raise ValidationFailed("La date de l'examen doit être dans le futur.")
    lectures = list(
        db.scalars(
            select(Lecture).where(Lecture.subject_id == subject_id, Lecture.status == LectureStatus.READY).order_by(Lecture.number)
        )
    )
    if not lectures:
        raise ValidationFailed("Aucune séance prête à réviser dans cette matière.")

    marker = f"plan-revision:{subject_id}:{data.exam_date.isoformat()}"
    db.execute(delete(Task).where(Task.user_id == user_id, Task.notes == marker, Task.status == TaskStatus.TODO))

    days = (data.exam_date - today).days  # jours disponibles, la veille comprise
    study_days = max(1, days - 1)  # la veille est réservée au quiz final
    tasks: list[Task] = []
    for index, lecture in enumerate(lectures):
        offset = (index * study_days) // len(lectures)
        tasks.append(
            Task(
                user_id=user_id,
                subject_id=subject_id,
                lecture_id=lecture.id,
                title=f"Réviser la séance {lecture.number} : {lecture.title} (notes + flashcards)",
                notes=marker,
                kind=TaskKind.READING,
                priority=TaskPriority.NORMAL,
                due_date=today + timedelta(days=offset),
            )
        )
    tasks.append(
        Task(
            user_id=user_id,
            subject_id=subject_id,
            title=f"Quiz complet de {subject.name} avant « {data.exam_title} »",
            notes=marker,
            kind=TaskKind.READING,
            priority=TaskPriority.HIGH,
            due_date=data.exam_date - timedelta(days=1) if days > 1 else today,
        )
    )
    exam_exists = db.scalar(
        select(Task.id).where(Task.user_id == user_id, Task.subject_id == subject_id, Task.kind == TaskKind.EXAM, Task.due_date == data.exam_date)
    )
    if not exam_exists:
        tasks.append(Task(user_id=user_id, subject_id=subject_id, title=data.exam_title, notes="", kind=TaskKind.EXAM, priority=TaskPriority.HIGH, due_date=data.exam_date))
    db.add_all(tasks)
    db.commit()
    return tasks
