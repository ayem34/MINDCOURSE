import io

from docx import Document

from app.services import word_export
from tests.helpers import create_lecture, create_subject, upload_chunk

NOTES = """## Stationnarité

> **Définition** — Une série est faiblement stationnaire si $E[X_t] = \\mu$ [[12:34]].

$$\\gamma(h) = \\mathrm{Cov}(X_t, X_{t+h})$$

- point **important** [[photo:2]]
- voir le poly [[doc:5:12]]

> **Complément de l'IA** : intuition ajoutée.

| Test | Hypothèse |
|---|---|
| ADF | racine unitaire |
"""


def test_conversion_markdown_vers_word():
    document = word_export.new_document("Séance 1", "Séries temporelles")
    word_export.add_markdown(document, NOTES)
    reloaded = Document(io.BytesIO(word_export.to_bytes(document)))
    text = "\n".join(p.text for p in reloaded.paragraphs)

    assert "Stationnarité" in text
    assert "(12:34)" in text and "(photo 2)" in text and "(doc. p. 12)" in text
    assert "[[" not in text
    assert len(reloaded.inline_shapes) >= 2  # formules dessinées en images
    assert reloaded.tables[0].cell(1, 0).text == "ADF"


def test_formule_inconnue_gardee_en_texte():
    document = word_export.new_document("x", "y")
    word_export.add_markdown(document, "Formule $\\commandeinexistante{x}$ ici.")
    reloaded = Document(io.BytesIO(word_export.to_bytes(document)))

    assert "commandeinexistante" in reloaded.paragraphs[-1].text


def test_export_word_d_une_seance_et_d_une_matiere(client, auth):
    subject = create_subject(client, auth)
    lecture = create_lecture(client, auth, subject["id"])
    upload_chunk(client, auth, lecture["id"], 0)
    client.post(f"/api/v1/lectures/{lecture['id']}/finish", headers=auth)

    one = client.get(f"/api/v1/lectures/{lecture['id']}/export.docx", headers=auth)
    whole = client.get(f"/api/v1/subjects/{subject['id']}/export.docx", headers=auth)

    assert one.status_code == 200
    assert "seance-1.docx" in one.headers["content-disposition"]
    assert Document(io.BytesIO(one.content)).paragraphs[0].text == "Séance 1"
    assert whole.status_code == 200


def test_export_sans_notes(client, auth):
    subject = create_subject(client, auth)

    assert client.get(f"/api/v1/subjects/{subject['id']}/export.docx", headers=auth).status_code == 404
