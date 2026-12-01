import pytest

from app.ai.base import AIError, TranscriptPiece
from app.services import transcription_service
from tests.helpers import create_lecture, create_subject, upload_chunk


@pytest.fixture
def recorded_lecture(client, auth):
    subject = create_subject(client, auth)
    lecture = create_lecture(client, auth, subject["id"])
    upload_chunk(client, auth, lecture["id"], 0)
    upload_chunk(client, auth, lecture["id"], 1)
    return lecture


def test_terminer_le_cours_lance_transcription_et_notes(client, auth, recorded_lecture):
    lecture_id = recorded_lecture["id"]

    finished = client.post(f"/api/v1/lectures/{lecture_id}/finish", headers=auth)
    # Le traitement tourne en arrière-plan ; le client de test l'exécute juste après la réponse.
    job = client.get(f"/api/v1/lectures/{lecture_id}/processing", headers=auth).json()
    lecture = client.get(f"/api/v1/lectures/{lecture_id}", headers=auth).json()
    transcript = client.get(f"/api/v1/lectures/{lecture_id}/transcript", headers=auth).json()
    notes = client.get(f"/api/v1/lectures/{lecture_id}/notes", headers=auth)

    assert finished.status_code == 200
    assert job["status"] == "done", job
    assert lecture["status"] == "ready"
    # 2 tranches × 2 passages ; ceux de la 2e tranche sont décalés d'une minute.
    assert len(transcript) == 4
    assert transcript[2]["start_ms"] == 60_000
    assert notes.status_code == 200
    assert notes.json()["level"] == "handout"


def test_relancer_ne_retranscrit_pas_ce_qui_est_fait(client, auth, recorded_lecture):
    lecture_id = recorded_lecture["id"]
    client.post(f"/api/v1/lectures/{lecture_id}/finish", headers=auth)

    client.post(f"/api/v1/lectures/{lecture_id}/process", headers=auth)
    transcript = client.get(f"/api/v1/lectures/{lecture_id}/transcript", headers=auth).json()

    assert len(transcript) == 4


def test_echec_du_fournisseur_visible_et_relancable(client, auth, recorded_lecture, monkeypatch):
    class BrokenTranscriber:
        def transcribe(self, *args, **kwargs):
            raise AIError("Service IA en erreur 429 : quota dépassé")

    monkeypatch.setattr(transcription_service, "get_transcriber", lambda: BrokenTranscriber())
    lecture_id = recorded_lecture["id"]

    client.post(f"/api/v1/lectures/{lecture_id}/finish", headers=auth)
    job = client.get(f"/api/v1/lectures/{lecture_id}/processing", headers=auth).json()
    lecture = client.get(f"/api/v1/lectures/{lecture_id}", headers=auth).json()

    assert job["status"] == "failed"
    assert "quota" in job["error"]
    assert lecture["status"] == "failed"

    monkeypatch.undo()
    client.post(f"/api/v1/lectures/{lecture_id}/process", headers=auth)
    assert client.get(f"/api/v1/lectures/{lecture_id}", headers=auth).json()["status"] == "ready"


def test_horodatage_borne_a_la_duree_de_la_tranche(client, auth, recorded_lecture, monkeypatch):
    class LongTranscriber:
        def transcribe(self, *args, **kwargs):
            return [TranscriptPiece(55_000, 75_000, "phrase qui déborde")]

    monkeypatch.setattr(transcription_service, "get_transcriber", lambda: LongTranscriber())
    lecture_id = recorded_lecture["id"]
    client.post(f"/api/v1/lectures/{lecture_id}/finish", headers=auth)

    transcript = client.get(f"/api/v1/lectures/{lecture_id}/transcript", headers=auth).json()

    assert transcript[0]["end_ms"] == 60_000


def test_notes_a_un_autre_niveau(client, auth, recorded_lecture):
    lecture_id = recorded_lecture["id"]
    client.post(f"/api/v1/lectures/{lecture_id}/finish", headers=auth)

    job = client.post(f"/api/v1/lectures/{lecture_id}/notes", json={"level": "simple"}, headers=auth)
    levels = client.get(f"/api/v1/lectures/{lecture_id}/notes/levels", headers=auth).json()

    assert job.status_code == 202
    assert sorted(levels) == ["handout", "simple"]


def test_traiter_sans_audio_refuse(client, auth):
    subject = create_subject(client, auth)
    lecture = create_lecture(client, auth, subject["id"])

    response = client.post(f"/api/v1/lectures/{lecture['id']}/process", headers=auth)

    assert response.status_code == 422


def test_photos_lues_pendant_le_traitement(client, auth, recorded_lecture):
    lecture_id = recorded_lecture["id"]
    client.post(
        f"/api/v1/lectures/{lecture_id}/photos",
        data={"offset_ms": "30000"},
        files={"file": ("tableau.jpg", b"\xff\xd8\xff", "image/jpeg")},
        headers=auth,
    )

    client.post(f"/api/v1/lectures/{lecture_id}/finish", headers=auth)
    photos = client.get(f"/api/v1/lectures/{lecture_id}/photos", headers=auth).json()

    assert "Texte lu sur l'image" in photos[0]["extracted_text"]
