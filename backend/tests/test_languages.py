from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient

from app.main import create_app

# Fictional language configurations used only with temporary databases.
ALPHA = {"name": "Test Fixture Alpha", "scripts": ["Latin"]}
BETA = {
    "name": "துளிர் Test Fixture Beta",
    "native_name": "துளிர்",
    "country": "Test Country",
    "region": "Test Region",
    "code": "qaa-Latn",
    "scripts": ["Latin", "தமிழ்"],
    "description": "Unicode fixture — café",
}


@pytest.fixture
def migrated_database(tmp_path, monkeypatch):
    monkeypatch.setenv("LINGUASEED_DB_PATH", str(tmp_path / "test.sqlite3"))
    command.upgrade(Config(str(Path(__file__).resolve().parents[1] / "alembic.ini")), "head")


@pytest.fixture
def client(migrated_database):
    with TestClient(create_app()) as client:
        yield client


def test_health(client):
    assert client.get("/api/health").json() == {"status": "ok"}


def test_register_two_languages_and_retrieve_them(client):
    assert client.get("/api/languages").json() == []
    results = [client.post("/api/languages", json=data) for data in [ALPHA, BETA]]
    assert [result.status_code for result in results] == [201, 201]
    alpha, beta = [result.json() for result in results]
    assert alpha["slug"] == "test-fixture-alpha"
    assert alpha["code"] is None
    assert beta["slug"] == "துளிர்-test-fixture-beta"
    assert {key: beta[key] for key in BETA} == BETA
    assert alpha["id"] != beta["id"]
    assert beta["created_at"] == beta["updated_at"]
    assert all(beta[key] == 0 for key in ("vocabulary_count", "sentence_count", "grammar_rule_count"))
    assert client.get(f"/api/languages/{beta['id']}").json() == beta
    assert {row["id"] for row in client.get("/api/languages").json()} == {alpha["id"], beta["id"]}


def test_duplicate_normalized_slug(client):
    assert client.post("/api/languages", json=ALPHA).status_code == 201
    response = client.post("/api/languages", json={**ALPHA, "name": "TEST fixture--alpha"})
    assert response.status_code == 409
    assert "already registered" in response.json()["detail"]
    assert len(client.get("/api/languages").json()) == 1


@pytest.mark.parametrize("payload", [
    {},
    {"scripts": ["Latin"]},
    {"name": "Missing scripts"},
    {**ALPHA, "name": "   "},
    {**ALPHA, "scripts": []},
    {**ALPHA, "scripts": ["Latin", "latin"]},
    {**ALPHA, "scripts": ["Test A", "test  a"]},
    {**ALPHA, "code": "bad code"},
])
def test_invalid_registrations(client, payload):
    response = client.post("/api/languages", json=payload)
    assert response.status_code == 422
    assert response.json()["detail"]


def test_invalid_and_unknown_ids(client):
    assert client.get("/api/languages/invalid").status_code == 422
    response = client.get(f"/api/languages/{uuid4()}")
    assert response.status_code == 404
    assert response.json()["detail"] == "Language not found."


def test_persistence_after_restart(migrated_database):
    with TestClient(create_app()) as first:
        saved = first.post("/api/languages", json=BETA).json()
    with TestClient(create_app()) as restarted:
        assert restarted.get(f"/api/languages/{saved['id']}").json() == saved


def test_local_cors_preflight(client):
    response = client.options("/api/languages", headers={
        "Origin": "http://localhost:5173",
        "Access-Control-Request-Method": "POST",
    })
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"


def test_default_cors_rejects_external_origin(client):
    response = client.options("/api/languages", headers={
        "Origin": "https://fixture.invalid",
        "Access-Control-Request-Method": "POST",
    })
    assert response.status_code == 400
    assert "access-control-allow-origin" not in response.headers
