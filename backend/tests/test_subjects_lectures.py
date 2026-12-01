def create_subject(client, auth, name="Séries temporelles"):
    response = client.post(
        "/api/v1/subjects", json={"name": name, "teacher": "Pr Kouassi"}, headers=auth
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_creer_et_lister_les_matieres(client, auth):
    create_subject(client, auth)

    subjects = client.get("/api/v1/subjects", headers=auth).json()

    assert [s["name"] for s in subjects] == ["Séries temporelles"]
    assert subjects[0]["lecture_count"] == 0


def test_une_matiere_d_un_autre_compte_est_invisible(client, auth, other_auth):
    subject = create_subject(client, auth)

    response = client.get(f"/api/v1/subjects/{subject['id']}", headers=other_auth)

    assert response.status_code == 404


def test_plan_du_cours_reordonne_en_gardant_les_ids(client, auth):
    subject = create_subject(client, auth)
    url = f"/api/v1/subjects/{subject['id']}/chapters"
    plan = client.put(
        url,
        json=[{"title": "Stationnarité"}, {"title": "ARIMA"}, {"title": "GARCH"}],
        headers=auth,
    ).json()
    stationnarite, arima, garch = plan

    new_plan = client.put(
        url,
        json=[
            {"id": arima["id"], "title": "Modèles ARIMA"},
            {"id": stationnarite["id"], "title": "Stationnarité"},
            {"title": "Prévision"},
        ],
        headers=auth,
    ).json()

    assert [c["title"] for c in new_plan] == ["Modèles ARIMA", "Stationnarité", "Prévision"]
    assert new_plan[0]["id"] == arima["id"]
    assert garch["id"] not in [c["id"] for c in new_plan]


def test_seances_numerotees_automatiquement(client, auth):
    subject = create_subject(client, auth)
    url = f"/api/v1/subjects/{subject['id']}/lectures"

    first = client.post(url, json={}, headers=auth).json()
    second = client.post(url, json={"title": "Test ADF"}, headers=auth).json()

    assert (first["number"], first["title"]) == (1, "Séance 1")
    assert (second["number"], second["title"]) == (2, "Test ADF")
    assert first["status"] == "draft"


def test_chapitre_d_une_autre_matiere_refuse(client, auth):
    subject = create_subject(client, auth)
    other = create_subject(client, auth, "Optimisation")
    chapter = client.put(
        f"/api/v1/subjects/{other['id']}/chapters", json=[{"title": "Gradient"}], headers=auth
    ).json()[0]

    response = client.post(
        f"/api/v1/subjects/{subject['id']}/lectures",
        json={"chapter_id": chapter["id"]},
        headers=auth,
    )

    assert response.status_code == 422


def test_modifier_et_supprimer_une_seance(client, auth, other_auth):
    subject = create_subject(client, auth)
    lecture = client.post(
        f"/api/v1/subjects/{subject['id']}/lectures", json={}, headers=auth
    ).json()
    url = f"/api/v1/lectures/{lecture['id']}"

    updated = client.patch(url, json={"personal_notes": "Revoir la minute 47"}, headers=auth)
    stolen = client.delete(url, headers=other_auth)
    deleted = client.delete(url, headers=auth)

    assert updated.json()["personal_notes"] == "Revoir la minute 47"
    assert stolen.status_code == 404
    assert deleted.status_code == 204
