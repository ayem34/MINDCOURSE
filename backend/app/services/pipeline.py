"""Étapes ajoutées au traitement complet d'une séance, dans l'ordre d'exécution.

Importé une fois au démarrage (app/main.py).
"""

from app.services import assistant_service, glossary_service, indexing_service, revision_service, task_suggestion_service
from app.services.processing_service import register_step


def _index(db, lecture, progress) -> None:
    indexing_service.index_lecture(db, lecture)
    indexing_service.index_subject_documents(db, lecture.subject_id)


register_step("Indexation pour l'assistant", _index)
register_step("Explication des passages non compris", lambda db, lecture, progress: assistant_service.explain_confused_markers(db, lecture))
register_step("Repérage des devoirs et examens annoncés", lambda db, lecture, progress: task_suggestion_service.suggest_tasks(db, lecture))
register_step("Mise à jour du glossaire", lambda db, lecture, progress: glossary_service.enrich_from_lecture(db, lecture))
register_step("Préparation des flashcards", lambda db, lecture, progress: revision_service.generate_cards_for_lecture(db, lecture))
