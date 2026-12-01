def test_inscription_puis_profil(client, auth):
    response = client.get("/api/v1/auth/me", headers=auth)

    assert response.status_code == 200
    assert response.json()["email"] == "awa@test.ci"


def test_email_deja_utilise(client, auth):
    response = client.post(
        "/api/v1/auth/register",
        json={"email": "AWA@test.ci", "full_name": "Autre", "password": "motdepasse123"},
    )

    assert response.status_code == 409


def test_connexion_mauvais_mot_de_passe(client, auth):
    response = client.post(
        "/api/v1/auth/login", json={"email": "awa@test.ci", "password": "faux-mot-de-passe"}
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Email ou mot de passe incorrect."


def test_rafraichissement_avec_rotation(client):
    tokens = client.post(
        "/api/v1/auth/register",
        json={"email": "awa@test.ci", "full_name": "Awa", "password": "motdepasse123"},
    ).json()

    first = client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    reused = client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})

    assert first.status_code == 200
    assert reused.status_code == 401  # un jeton de rafraîchissement ne sert qu'une fois


def test_jeton_de_rafraichissement_refuse_comme_jeton_d_acces(client):
    tokens = client.post(
        "/api/v1/auth/register",
        json={"email": "awa@test.ci", "full_name": "Awa", "password": "motdepasse123"},
    ).json()

    response = client.get(
        "/api/v1/auth/me", headers={"Authorization": f"Bearer {tokens['refresh_token']}"}
    )

    assert response.status_code == 401


def test_deconnexion_revoque_le_jeton(client):
    tokens = client.post(
        "/api/v1/auth/register",
        json={"email": "awa@test.ci", "full_name": "Awa", "password": "motdepasse123"},
    ).json()

    client.post("/api/v1/auth/logout", json={"refresh_token": tokens["refresh_token"]})
    response = client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})

    assert response.status_code == 401


def test_route_protegee_sans_jeton(client):
    assert client.get("/api/v1/subjects").status_code == 401
