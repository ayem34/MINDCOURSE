"""Fonctions utilitaires partagées par les tests."""


def create_subject(client, auth, name="Séries temporelles"):
    response = client.post("/api/v1/subjects", json={"name": name}, headers=auth)
    assert response.status_code == 201, response.text
    return response.json()


def create_lecture(client, auth, subject_id):
    response = client.post(f"/api/v1/subjects/{subject_id}/lectures", json={}, headers=auth)
    assert response.status_code == 201, response.text
    return response.json()


def upload_chunk(client, auth, lecture_id, sequence, started_at_ms=None, duration_ms=60_000, data=b"audio"):
    return client.post(
        f"/api/v1/lectures/{lecture_id}/chunks",
        data={
            "sequence": str(sequence),
            "started_at_ms": str(sequence * 60_000 if started_at_ms is None else started_at_ms),
            "duration_ms": str(duration_ms),
        },
        files={"file": (f"tranche-{sequence}.webm", data, "audio/webm")},
        headers=auth,
    )
