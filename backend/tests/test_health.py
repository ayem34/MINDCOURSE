from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_repond_ok():
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["app"] == "MindCourse"
    # La base peut être arrêtée pendant les tests : on vérifie juste
    # que l'API le signale proprement au lieu de planter.
    assert body["database"] in {"ok", "indisponible"}


def test_cors_origins_lues_depuis_une_chaine():
    from app.core.config import Settings

    settings = Settings(cors_origins="http://a.test, http://b.test")

    assert settings.cors_origin_list == ["http://a.test", "http://b.test"]
