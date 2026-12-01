import json

from app.services import import_service, transcription_service
from tests.helpers import create_lecture, create_subject, upload_chunk


class JsonLLM:
    def __init__(self, answer: dict):
        self.answer = answer

    def complete(self, messages, **kwargs):
        return json.dumps(self.answer)

    def read_image(self, image, mime_type, instruction):
        return "Texte lu sur la photo"


def test_glossaire_manuel_sans_doublon(client, auth, other_auth):
    subject = create_subject(client, auth)
    url = f"/api/v1/subjects/{subject['id']}/glossary"

    created = client.post(url, json={"term": "Dickey-Fuller", "definition": "Test de racine unitaire."}, headers=auth)
    duplicate = client.post(url, json={"term": "dickey-fuller"}, headers=auth)

    assert created.status_code == 201
    assert duplicate.status_code == 409
    assert client.get(url, headers=other_auth).status_code == 404


def test_glossaire_enrichi_par_le_cours_puis_donne_a_la_transcription(client, auth, monkeypatch):
    subject = create_subject(client, auth)
    client.post(f"/api/v1/subjects/{subject['id']}/glossary", json={"term": "Stationnarité", "definition": "Ma définition."}, headers=auth)
    first = create_lecture(client, auth, subject["id"])
    upload_chunk(client, auth, first["id"], 0)
    client.post(f"/api/v1/lectures/{first['id']}/finish", headers=auth)

    terms = {t["term"]: t for t in client.get(f"/api/v1/subjects/{subject['id']}/glossary", headers=auth).json()}
    # Le terme saisi à la main n'est pas écrasé par la version de l'IA.
    assert terms["Stationnarité"]["definition"] == "Ma définition."
    assert terms["Stationnarité"]["added_by_ai"] is False

    prompts: list[str] = []

    class SpyTranscriber:
        def transcribe(self, audio, filename, mime_type, prompt=""):
            prompts.append(prompt)
            return []

    monkeypatch.setattr(transcription_service, "get_transcriber", lambda: SpyTranscriber())
    second = create_lecture(client, auth, subject["id"])
    upload_chunk(client, auth, second["id"], 0)
    client.post(f"/api/v1/lectures/{second['id']}/finish", headers=auth)

    assert "Stationnarité" in prompts[0]


def test_plan_propose_depuis_un_texte(client, auth, monkeypatch):
    monkeypatch.setattr(import_service, "get_llm", lambda: JsonLLM({"chapters": ["1. Introduction", "Chapitre 2 : Stationnarité", "III) Modèles ARIMA"]}))
    subject = create_subject(client, auth)

    response = client.post(f"/api/v1/subjects/{subject['id']}/chapters/extract", data={"text": "Plan : intro, stationnarité, ARIMA"}, headers=auth)

    assert response.json()["chapters"] == ["Introduction", "Stationnarité", "Modèles ARIMA"]
    # Rien n'est enregistré tant que l'étudiante n'a pas validé.
    assert client.get(f"/api/v1/subjects/{subject['id']}", headers=auth).json()["chapters"] == []


def test_plan_depuis_une_photo(client, auth, monkeypatch):
    monkeypatch.setattr(import_service, "get_llm", lambda: JsonLLM({"chapters": ["Gradient", "Newton"]}))
    subject = create_subject(client, auth, "Optimisation")

    response = client.post(
        f"/api/v1/subjects/{subject['id']}/chapters/extract",
        files={"file": ("syllabus.jpg", b"\xff\xd8\xff", "image/jpeg")},
        headers=auth,
    )

    assert response.json()["chapters"] == ["Gradient", "Newton"]


def test_emploi_du_temps_depuis_une_photo(client, auth, monkeypatch):
    create_subject(client, auth, "Séries temporelles")
    monkeypatch.setattr(import_service, "get_llm", lambda: JsonLLM({"slots": [
        {"subject": "SERIES TEMPORELLES", "weekday": 0, "start": "8h", "end": "10:00", "room": "Amphi B"},
        {"subject": "Big Data", "weekday": 2, "start": "14:00", "end": "16:30", "room": ""},
        {"subject": "Créneau illisible", "weekday": 9, "start": "??", "end": "10:00"},
    ]}))

    slots = client.post("/api/v1/timetable/extract", files={"file": ("edt.png", b"\x89PNG", "image/png")}, headers=auth).json()

    assert len(slots) == 2
    assert slots[0]["subject_id"] is not None  # rapproché de « Séries temporelles »
    assert slots[0]["start_time"] == "08:00:00"
    assert slots[1]["subject_id"] is None  # matière à créer


def test_fichier_illisible_pour_le_plan(client, auth):
    subject = create_subject(client, auth)

    response = client.post(
        f"/api/v1/subjects/{subject['id']}/chapters/extract",
        files={"file": ("plan.exe", b"MZ", "application/octet-stream")},
        headers=auth,
    )

    assert response.status_code == 422
