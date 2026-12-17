import pytest

from app import app


@pytest.fixture
def client():
    app.config["TESTING"] = True
    return app.test_client()


def test_health_returns_ok(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.get_json()["status"] == "ok"


def test_create_and_get_note(client):
    created = client.post("/notes", json={"text": "hello"})
    assert created.status_code == 201
    note_id = created.get_json()["id"]

    fetched = client.get(f"/notes/{note_id}")
    assert fetched.status_code == 200
    assert fetched.get_json()["text"] == "hello"


def test_empty_note_is_rejected(client):
    assert client.post("/notes", json={"text": "  "}).status_code == 400


def test_missing_note_returns_404(client):
    assert client.get("/notes/999999").status_code == 404


def test_metrics_endpoint_exposes_counter(client):
    client.get("/health")
    body = client.get("/metrics").get_data(as_text=True)
    assert "http_requests_total" in body
