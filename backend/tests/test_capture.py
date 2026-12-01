import io
import shutil
import subprocess

import pytest
from docx import Document as DocxDocument
from pptx import Presentation
from pptx.util import Inches

from tests.helpers import create_lecture, create_subject, upload_chunk


@pytest.fixture
def lecture(client, auth):
    subject = create_subject(client, auth)
    return create_lecture(client, auth, subject["id"])


def test_tranches_audio_et_resume(client, auth, lecture):
    assert upload_chunk(client, auth, lecture["id"], 0).status_code == 201
    assert upload_chunk(client, auth, lecture["id"], 1, duration_ms=42_000).status_code == 201

    summary = client.get(f"/api/v1/lectures/{lecture['id']}/recording", headers=auth).json()
    status = client.get(f"/api/v1/lectures/{lecture['id']}", headers=auth).json()["status"]

    assert summary["chunk_count"] == 2
    assert summary["total_duration_ms"] == 102_000
    assert summary["next_sequence"] == 2
    assert status == "recording"


def test_renvoyer_la_meme_tranche_ne_cree_pas_de_doublon(client, auth, lecture):
    first = upload_chunk(client, auth, lecture["id"], 0)
    again = upload_chunk(client, auth, lecture["id"], 0)

    summary = client.get(f"/api/v1/lectures/{lecture['id']}/recording", headers=auth).json()

    assert (first.status_code, again.status_code) == (201, 200)
    assert again.json()["id"] == first.json()["id"]
    assert summary["chunk_count"] == 1


def test_tranche_refusee_si_ce_n_est_pas_de_l_audio(client, auth, lecture):
    response = client.post(
        f"/api/v1/lectures/{lecture['id']}/chunks",
        data={"sequence": "0", "started_at_ms": "0", "duration_ms": "60000"},
        files={"file": ("x.txt", b"bonjour", "text/plain")},
        headers=auth,
    )

    assert response.status_code == 422


def test_audio_d_une_seance_d_un_autre_compte_inaccessible(client, auth, other_auth, lecture):
    chunk = upload_chunk(client, auth, lecture["id"], 0).json()

    assert client.get(f"/api/v1/chunks/{chunk['id']}/audio", headers=auth).content == b"audio"
    assert client.get(f"/api/v1/chunks/{chunk['id']}/audio", headers=other_auth).status_code == 404
    assert upload_chunk(client, other_auth, lecture["id"], 1).status_code == 404


def test_terminer_sans_audio_refuse(client, auth, lecture):
    response = client.post(f"/api/v1/lectures/{lecture['id']}/finish", headers=auth)

    assert response.status_code == 422


def test_marqueurs(client, auth, lecture):
    url = f"/api/v1/lectures/{lecture['id']}/markers"
    client.post(url, json={"kind": "confused", "offset_ms": 2_820_000}, headers=auth)
    client.post(url, json={"kind": "important", "offset_ms": 600_000}, headers=auth)

    markers = client.get(url, headers=auth).json()

    assert [m["kind"] for m in markers] == ["important", "confused"]  # triés par moment


def test_photo_du_tableau(client, auth, lecture):
    response = client.post(
        f"/api/v1/lectures/{lecture['id']}/photos",
        data={"offset_ms": "1500000"},
        files={"file": ("tableau.jpg", b"\xff\xd8\xff photo", "image/jpeg")},
        headers=auth,
    )
    photo = response.json()

    assert response.status_code == 201
    assert photo["offset_ms"] == 1_500_000
    assert client.get(f"/api/v1/photos/{photo['id']}/file", headers=auth).status_code == 200


def _docx_bytes() -> bytes:
    document = DocxDocument()
    document.add_heading("Stationnarité", 1)
    document.add_paragraph("Une série est faiblement stationnaire si sa moyenne est constante.")
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def _pptx_bytes() -> bytes:
    presentation = Presentation()
    for title in ["Le test ADF", "Modèles ARIMA"]:
        slide = presentation.slides.add_slide(presentation.slide_layouts[5])
        slide.shapes.title.text = title
        slide.shapes.add_textbox(Inches(1), Inches(2), Inches(4), Inches(1)).text_frame.text = f"Contenu : {title}"
    buffer = io.BytesIO()
    presentation.save(buffer)
    return buffer.getvalue()


def test_document_word_texte_extrait(client, auth, lecture):
    response = client.post(
        f"/api/v1/subjects/{lecture['subject_id']}/documents",
        data={"lecture_id": str(lecture["id"])},
        files={"file": ("poly.docx", _docx_bytes(), "application/octet-stream")},
        headers=auth,
    )
    document = response.json()
    pages = client.get(f"/api/v1/documents/{document['id']}/pages", headers=auth).json()

    assert response.status_code == 201
    assert (document["kind"], document["status"], document["page_count"]) == ("docx", "ready", 1)
    assert "faiblement stationnaire" in pages[0]["text"]


def test_document_powerpoint_une_page_par_diapo(client, auth, lecture):
    document = client.post(
        f"/api/v1/subjects/{lecture['subject_id']}/documents",
        files={"file": ("cours.pptx", _pptx_bytes(), "application/octet-stream")},
        headers=auth,
    ).json()
    pages = client.get(f"/api/v1/documents/{document['id']}/pages", headers=auth).json()

    assert [p["number"] for p in pages] == [1, 2]
    assert "ADF" in pages[0]["text"]
    assert document["lecture_id"] is None  # rattaché à toute la matière


def test_format_de_document_refuse(client, auth, lecture):
    response = client.post(
        f"/api/v1/subjects/{lecture['subject_id']}/documents",
        files={"file": ("virus.exe", b"MZ", "application/octet-stream")},
        headers=auth,
    )

    assert response.status_code == 422


def test_suppression_de_la_seance_supprime_les_fichiers(client, auth, lecture):
    from app.core import storage

    upload_chunk(client, auth, lecture["id"], 0)
    folder = storage.path(storage.lecture_folder(lecture["id"]))
    assert folder.exists()

    client.delete(f"/api/v1/lectures/{lecture['id']}", headers=auth)

    assert not folder.exists()


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg absent")
def test_import_audio_decoupe_en_tranches_d_une_minute(client, auth, lecture, tmp_path):
    source = tmp_path / "cours.mp3"
    subprocess.run(
        ["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "sine=frequency=440:duration=130", str(source)],
        check=True,
    )

    response = client.post(
        f"/api/v1/lectures/{lecture['id']}/audio-import",
        files={"file": ("cours.mp3", source.read_bytes(), "audio/mpeg")},
        headers=auth,
    )
    summary = response.json()

    assert response.status_code == 200, response.text
    assert summary["chunk_count"] == 3
    assert 129_000 <= summary["total_duration_ms"] <= 131_000
    assert summary["chunks"][1]["started_at_ms"] == summary["chunks"][0]["duration_ms"]
