import json
from datetime import date, timedelta

import pytest

from app.services import revision_service
from app.services.spaced_repetition import CardState, review
from tests.helpers import create_lecture, create_subject, upload_chunk


@pytest.fixture
def ready_subject(client, auth):
    """Une matière avec deux séances traitées (notes rédigées, flashcards créées)."""
    subject = create_subject(client, auth)
    lectures = []
    for _ in range(2):
        lecture = create_lecture(client, auth, subject["id"])
        upload_chunk(client, auth, lecture["id"], 0)
        client.post(f"/api/v1/lectures/{lecture['id']}/finish", headers=auth)
        lectures.append(lecture)
    return {"subject": subject, "lectures": lectures}


def test_repetition_espacee():
    today = date(2026, 12, 1)
    state = CardState(2.5, 0, 0, 0)

    state, first = review(state, "good", today)
    state, second = review(state, "good", first)
    state, third = review(state, "good", second)
    forgotten, again = review(state, "again", third)

    assert (first - today).days == 1
    assert (second - first).days == 3
    assert (third - second).days == 8  # 3 × 2,5 arrondi
    assert (again - third).days == 1 and forgotten.repetitions == 0 and forgotten.ease < state.ease


def test_flashcards_creees_apres_le_cours_puis_revues(client, auth, ready_subject):
    subject_id = ready_subject["subject"]["id"]
    due = client.get(f"/api/v1/flashcards/due?subject_id={subject_id}", headers=auth).json()
    assert len(due) == 1  # même carte proposée pour les 2 séances : pas de doublon

    reviewed = client.post(f"/api/v1/flashcards/{due[0]['id']}/review", json={"grade": "good"}, headers=auth).json()

    assert reviewed["due_on"] == str(date.today() + timedelta(days=1))
    assert client.get(f"/api/v1/flashcards/due?subject_id={subject_id}", headers=auth).json() == []


def test_carte_d_un_autre_compte(client, auth, other_auth, ready_subject):
    card = client.get(f"/api/v1/subjects/{ready_subject['subject']['id']}/flashcards", headers=auth).json()[0]

    assert client.post(f"/api/v1/flashcards/{card['id']}/review", json={"grade": "easy"}, headers=other_auth).status_code == 404


def test_quiz_score_et_notions_difficiles(client, auth, ready_subject, monkeypatch):
    class QuizLLM:
        def complete(self, messages, **kwargs):
            return json.dumps({"questions": [
                {"question": "Q1", "choices": ["a", "b", "c", "d"], "answer_index": 0, "explanation": "", "notion": "stationnarité"},
                {"question": "Q2", "choices": ["a", "b", "c", "d"], "answer_index": 2, "explanation": "", "notion": "test ADF"},
                {"question": "Mal formée", "choices": ["a"], "answer_index": 5},
            ]})

        def read_image(self, *args, **kwargs):
            return ""

    monkeypatch.setattr(revision_service, "get_llm", lambda: QuizLLM())
    subject_id = ready_subject["subject"]["id"]

    quiz = client.post(f"/api/v1/subjects/{subject_id}/quiz", json={"count": 5}, headers=auth).json()["questions"]
    answers = [dict(q, chosen_index=0) for q in quiz]  # Q1 juste, Q2 fausse
    attempt = client.post(f"/api/v1/subjects/{subject_id}/quiz/attempts", json={"questions": answers}, headers=auth).json()
    progress = client.get(f"/api/v1/subjects/{subject_id}/progress", headers=auth).json()

    assert len(quiz) == 2  # la question mal formée est écartée
    assert (attempt["score"], attempt["total"]) == (1, 2)
    assert progress["average_percent"] == 50
    assert progress["weak_notions"] == [{"notion": "Test adf", "misses": 1}]


def test_quiz_sans_notes(client, auth):
    subject = create_subject(client, auth)

    assert client.post(f"/api/v1/subjects/{subject['id']}/quiz", json={}, headers=auth).status_code == 422


def test_fiche_de_synthese(client, auth, ready_subject):
    subject_id = ready_subject["subject"]["id"]
    assert client.get(f"/api/v1/subjects/{subject_id}/sheet", headers=auth).status_code == 404

    sheet = client.post(f"/api/v1/subjects/{subject_id}/sheet", headers=auth).json()

    assert sheet["lecture_count"] == 2
    assert client.get(f"/api/v1/subjects/{subject_id}/sheet", headers=auth).json()["content"] == sheet["content"]


def test_plan_de_revision_avant_examen(client, auth, ready_subject):
    subject_id = ready_subject["subject"]["id"]
    exam = date.today() + timedelta(days=10)

    tasks = client.post(f"/api/v1/subjects/{subject_id}/revision-plan", json={"exam_date": str(exam), "exam_title": "Partiel"}, headers=auth).json()
    again = client.post(f"/api/v1/subjects/{subject_id}/revision-plan", json={"exam_date": str(exam), "exam_title": "Partiel"}, headers=auth).json()
    all_tasks = client.get(f"/api/v1/tasks?subject_id={subject_id}", headers=auth).json()

    titles = [t["title"] for t in tasks]
    assert sum(t.startswith("Réviser la séance") for t in titles) == 2
    assert any(t["title"].startswith("Quiz complet") and t["due_date"] == str(exam - timedelta(days=1)) for t in tasks)
    assert all(t["due_date"] < str(exam) for t in tasks if t["kind"] != "exam")
    assert "Partiel" in titles
    # Refaire le plan remplace l'ancien au lieu de le dupliquer ; l'examen n'est pas recréé.
    assert len(again) == 3
    assert len(all_tasks) == 4


def test_plan_examen_passe_refuse(client, auth, ready_subject):
    response = client.post(
        f"/api/v1/subjects/{ready_subject['subject']['id']}/revision-plan", json={"exam_date": str(date.today())}, headers=auth
    )

    assert response.status_code == 422
