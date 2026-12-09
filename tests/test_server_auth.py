from fastapi.testclient import TestClient
import server

client = TestClient(server.app)


def test_health_and_optional_api_key(monkeypatch):
    monkeypatch.delenv("REMI_API_KEY", raising=False)
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["auth_enabled"] is False

    monkeypatch.setenv("REMI_API_KEY", "test-secret-token")
    r_auth = client.get("/health")
    assert r_auth.json()["auth_enabled"] is True

    r_denied = client.post("/api/remi", json={"message": "hola"})
    assert r_denied.status_code == 401

    monkeypatch.setattr(
        server,
        "consultar_remi",
        lambda msg, prompt, mode="": ("ok", "mock-engine"),
    )
    r_ok = client.post(
        "/api/remi",
        json={"message": "hola"},
        headers={"X-REMI-Token": "test-secret-token"},
    )
    assert r_ok.status_code == 200
    assert r_ok.json()["response"] == "ok"
