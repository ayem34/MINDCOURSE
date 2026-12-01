import json
from datetime import date, timedelta

from app.services import task_suggestion_service
from tests.helpers import create_lecture, create_subject, upload_chunk


def test_creer_cocher_une_tache(client, auth):
    subject = create_subject(client, auth)
    task = client.post(
        "/api/v1/tasks",
        json={"title": "Rendre le TP 2", "due_date": str(date.today()), "subject_id": subject["id"], "priority": "high"},
        headers=auth,
    ).json()

    done = client.patch(f"/api/v1/tasks/{task['id']}", json={"status": "done"}, headers=auth).json()
    undone = client.patch(f"/api/v1/tasks/{task['id']}", json={"status": "todo"}, headers=auth).json()

    assert done["completed_at"] is not None
    assert undone["completed_at"] is None


def test_tache_d_un_autre_compte_invisible(client, auth, other_auth):
    task = client.post("/api/v1/tasks", json={"title": "Secret"}, headers=auth).json()

    assert client.patch(f"/api/v1/tasks/{task['id']}", json={"status": "done"}, headers=other_auth).status_code == 404
    assert client.get("/api/v1/tasks", headers=other_auth).json() == []


def test_suggestions_detectees_puis_acceptees(client, auth):
    subject = create_subject(client, auth)
    lecture = create_lecture(client, auth, subject["id"])
    upload_chunk(client, auth, lecture["id"], 0)
    client.post(f"/api/v1/lectures/{lecture['id']}/finish", headers=auth)

    suggestions = client.get(f"/api/v1/tasks/suggestions?lecture_id={lecture['id']}", headers=auth).json()
    assert [s["title"] for s in suggestions] == ["Faire l'exercice 3"]
    assert client.get("/api/v1/tasks", headers=auth).json() == []  # pas encore une vraie tâche

    accepted = client.post(f"/api/v1/tasks/{suggestions[0]['id']}/accept", json={"due_date": "2030-01-10"}, headers=auth).json()

    assert accepted["suggestion_status"] == "accepted"
    assert accepted["due_date"] == "2030-01-10"
    assert [t["title"] for t in client.get("/api/v1/tasks", headers=auth).json()] == ["Faire l'exercice 3"]
    assert client.post(f"/api/v1/tasks/{accepted['id']}/reject", headers=auth).status_code == 422


def test_dates_et_horodatage_des_suggestions(client, auth, monkeypatch):
    class TasksLLM:
        def complete(self, messages, **kwargs):
            return json.dumps({"tasks": [
                {"title": "Partiel de séries temporelles", "kind": "exam", "due_date": "2026-12-15", "quote": "Le partiel aura lieu le 15.", "time": "0:30"},
                {"title": "Date absurde", "kind": "homework", "due_date": "1999-01-01", "quote": "…", "time": "n'importe quoi"},
            ]})

        def read_image(self, *args, **kwargs):
            return ""

    monkeypatch.setattr(task_suggestion_service, "get_llm", lambda: TasksLLM())
    subject = create_subject(client, auth)
    lecture = create_lecture(client, auth, subject["id"])
    client.patch(f"/api/v1/lectures/{lecture['id']}", json={"held_on": "2026-12-01"}, headers=auth)
    upload_chunk(client, auth, lecture["id"], 0)
    client.post(f"/api/v1/lectures/{lecture['id']}/finish", headers=auth)

    suggestions = {s["title"]: s for s in client.get("/api/v1/tasks/suggestions", headers=auth).json()}

    assert suggestions["Partiel de séries temporelles"]["kind"] == "exam"
    assert suggestions["Partiel de séries temporelles"]["due_date"] == "2026-12-15"
    assert suggestions["Partiel de séries temporelles"]["evidence_ms"] == 30_000
    assert suggestions["Date absurde"]["due_date"] is None  # date dans le passé ignorée
    assert suggestions["Date absurde"]["evidence_ms"] is None


def test_ecran_aujourd_hui(client, auth):
    today = date.today()
    subject = create_subject(client, auth)
    client.post(
        "/api/v1/timetable",
        json={"subject_id": subject["id"], "weekday": today.weekday(), "start_time": "08:00", "end_time": "10:00", "room": "Amphi B"},
        headers=auth,
    )
    for title, due in [("En retard", today - timedelta(days=2)), ("Aujourd'hui", today), ("Bientôt", today + timedelta(days=3))]:
        client.post("/api/v1/tasks", json={"title": title, "due_date": str(due)}, headers=auth)
    client.post("/api/v1/tasks", json={"title": "Partiel", "kind": "exam", "due_date": str(today + timedelta(days=10))}, headers=auth)

    data = client.get("/api/v1/today", headers=auth).json()

    assert [s["subject_name"] for s in data["slots"]] == ["Séries temporelles"]
    assert [t["title"] for t in data["overdue"]] == ["En retard"]
    assert [t["title"] for t in data["due_today"]] == ["Aujourd'hui"]
    assert [t["title"] for t in data["upcoming"]] == ["Bientôt"]
    assert [t["title"] for t in data["upcoming_exams"]] == ["Partiel"]


def test_creneau_incoherent_refuse(client, auth):
    subject = create_subject(client, auth)

    response = client.post(
        "/api/v1/timetable",
        json={"subject_id": subject["id"], "weekday": 1, "start_time": "10:00", "end_time": "08:00"},
        headers=auth,
    )

    assert response.status_code == 422
