import json

import pytest

from app.ai.base import Message
from app.services import assistant_service, indexing_service
from tests.helpers import create_lecture, create_subject, upload_chunk


class ScriptedLLM:
    """Modèle factice qui renvoie une réponse choisie par le test et garde le dernier message."""

    def __init__(self, answer: dict | str):
        self.answer = answer
        self.last_user_message = ""

    def complete(self, messages: list[Message], **kwargs) -> str:
        self.last_user_message = messages[-1].content
        return self.answer if isinstance(self.answer, str) else json.dumps(self.answer)

    def read_image(self, *args, **kwargs) -> str:
        return ""


@pytest.fixture
def course(client, auth):
    """Une matière avec un plan de 3 chapitres et une séance traitée, rattachée au chapitre 1."""
    subject = create_subject(client, auth)
    chapters = client.put(
        f"/api/v1/subjects/{subject['id']}/chapters",
        json=[{"title": "Stationnarité"}, {"title": "ARIMA"}, {"title": "GARCH"}],
        headers=auth,
    ).json()
    lecture = create_lecture(client, auth, subject["id"])
    client.patch(f"/api/v1/lectures/{lecture['id']}", json={"chapter_id": chapters[0]["id"]}, headers=auth)
    upload_chunk(client, auth, lecture["id"], 0)
    client.post(f"/api/v1/lectures/{lecture['id']}/finish", headers=auth)
    return {"subject": subject, "lecture": lecture, "chapters": chapters}


def ask(client, auth, subject_id, question="C'est quoi la stationnarité faible ?"):
    response = client.post(f"/api/v1/subjects/{subject_id}/ask", json={"question": question}, headers=auth)
    assert response.status_code == 200, response.text
    return response.json()


def test_reponse_citee_avec_sa_seance_et_son_moment(client, auth, course, monkeypatch):
    llm = ScriptedLLM({"case": "covered", "answer": "Moyenne et variance constantes [[S1]]. Source inventée [[S99]].", "complement": ""})
    monkeypatch.setattr(assistant_service, "get_llm", lambda: llm)

    answer = ask(client, auth, course["subject"]["id"])

    assert answer["case"] == "covered"
    assert [c["ref"] for c in answer["citations"]] == ["S1"]
    assert answer["citations"][0]["lecture_id"] == course["lecture"]["id"]
    assert answer["citations"][0]["start_ms"] is not None
    assert "[[S99]]" not in answer["answer"]  # référence inventée retirée


def test_reponse_sans_source_jamais_presentee_comme_vue_en_cours(client, auth, course, monkeypatch):
    llm = ScriptedLLM({"case": "covered", "answer": "Une explication sans citer le cours.", "complement": ""})
    monkeypatch.setattr(assistant_service, "get_llm", lambda: llm)

    answer = ask(client, auth, course["subject"]["id"])

    assert answer["case"] == "not_in_course"
    assert "pas trouvé" in answer["answer"]
    assert "sans citer le cours" in answer["complement"]


def test_notion_prevue_dans_le_plan(client, auth, course, monkeypatch):
    llm = ScriptedLLM({"case": "planned", "answer": "Pas encore vu en cours : prévu au chapitre 3.", "complement": "Un GARCH modélise la volatilité.", "planned_chapter": "GARCH"})
    monkeypatch.setattr(assistant_service, "get_llm", lambda: llm)

    answer = ask(client, auth, course["subject"]["id"], "C'est quoi un GARCH ?")

    assert answer["case"] == "planned"
    assert answer["planned_chapter"] == "GARCH"
    # Le modèle a bien reçu l'état du plan : chapitre 1 vu, chapitres suivants pas encore vus.
    assert "1. Stationnarité — déjà vu" in llm.last_user_message
    assert "3. GARCH — pas encore vu" in llm.last_user_message


def test_json_invalide_du_modele(client, auth, course, monkeypatch):
    monkeypatch.setattr(assistant_service, "get_llm", lambda: ScriptedLLM("pas du json"))

    response = client.post(f"/api/v1/subjects/{course['subject']['id']}/ask", json={"question": "Bonjour ?"}, headers=auth)

    assert response.status_code == 502
    assert "service d'IA" in response.json()["detail"]


def test_recherche_trouve_le_bon_document(client, auth, course, db_session):
    client.post(
        f"/api/v1/subjects/{course['subject']['id']}/documents",
        files={"file": ("garch.txt", "Le modèle GARCH décrit la volatilité conditionnelle des rendements.".encode(), "text/plain")},
        headers=auth,
    )

    results = indexing_service.search(db_session, course["subject"]["id"], "volatilité GARCH rendements", limit=3)

    assert results[0].source_type.value == "document"
    assert results[0].page == 1


def test_passages_pas_compris_expliques_automatiquement(client, auth):
    subject = create_subject(client, auth)
    lecture = create_lecture(client, auth, subject["id"])
    upload_chunk(client, auth, lecture["id"], 0)
    client.post(f"/api/v1/lectures/{lecture['id']}/markers", json={"kind": "confused", "offset_ms": 20_000}, headers=auth)

    client.post(f"/api/v1/lectures/{lecture['id']}/finish", headers=auth)
    explanations = client.get(f"/api/v1/lectures/{lecture['id']}/explanations", headers=auth).json()

    assert len(explanations) == 1
    assert explanations[0]["mode"] == "confused"
    assert explanations[0]["marker_id"] is not None


def test_explique_moi(client, auth, course):
    response = client.post(
        f"/api/v1/lectures/{course['lecture']['id']}/explain",
        json={"excerpt": "Une série est faiblement stationnaire si…", "mode": "example"},
        headers=auth,
    )

    assert response.status_code == 201
    assert response.json()["mode"] == "example"
    assert response.json()["content"]
