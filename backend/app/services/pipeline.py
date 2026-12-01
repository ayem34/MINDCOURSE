"""Étapes ajoutées au traitement complet d'une séance, dans l'ordre d'exécution.

Importé une fois au démarrage (app/main.py).
"""

from app.services import assistant_service, indexing_service
from app.services.processing_service import register_step


def _index(db, lecture, progress) -> None:
    indexing_service.index_lecture(db, lecture)
    indexing_service.index_subject_documents(db, lecture.subject_id)


register_step("Indexation pour l'assistant", _index)
register_step("Explication des passages non compris", lambda db, lecture, progress: assistant_service.explain_confused_markers(db, lecture))
