"""Public boundary tests use only synthetic data and a mocked Groq SDK."""
import io
import json
import sqlite3
import zipfile
from contextlib import closing
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import groq
import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.hosting import COOKIE
from app.main import create_app
from linguaseed_pack import load

ORIGIN = "https://fictional.example"
HEADERS = {"Origin": ORIGIN, "X-LinguaSeed": "1", "Content-Type": "application/json"}
ZIP = {"Content-Type": "application/zip"}
LANGUAGE = {"name": "Fictional Vale", "scripts": ["Latin"]}
WORD = {"text": "pona", "meaning": "leaf", "script": "Latin"}
SAMPLE = (Path(__file__).parents[2] / "language-packs" / "fictional-meadow.zip").read_bytes()


@pytest.fixture
def hosted(tmp_path, monkeypatch):
    monkeypatch.setenv("LINGUASEED_ORIGIN", ORIGIN)
    monkeypatch.delenv("RENDER_EXTERNAL_URL", raising=False)
    monkeypatch.setenv("LINGUASEED_DB_PATH", str(tmp_path / "must-not-open.sqlite3"))
    monkeypatch.setenv("GROQ_API_KEY", "fictional-test-key")
    monkeypatch.setenv("GROQ_MODEL", "fictional-model")
    monkeypatch.setenv("LINGUASEED_AI_SESSION_LIMIT", "1")
    monkeypatch.setenv("LINGUASEED_AI_HOURLY_LIMIT", "2")
    monkeypatch.setattr("app.conversation.provider.dotenv_values", MagicMock(side_effect=AssertionError))
    sdk = MagicMock()
    monkeypatch.setattr(groq, "Groq", sdk)
    root = tmp_path / "frontend" / "dist"
    (root / "assets").mkdir(parents=True)
    (root / "index.html").write_text("Hosted fixture")
    app = create_app(hosted=True, frontend=root)
    app.state.frontend = root
    with TestClient(app, base_url=ORIGIN, headers=HEADERS) as client:
        yield client, sdk
    assert not (tmp_path / "must-not-open.sqlite3").exists()
    assert not app.state.visitors.directory.exists()


def register(client):
    result = client.post("/api/languages", json=LANGUAGE)
    assert result.status_code == 201, result.text
    return "/api/languages/" + result.json()["id"]


def chat(client, path):
    result = client.post(path + "/conversations")
    assert result.status_code == 201
    return path + "/conversations/" + result.json()["id"]


def turn(client, thread, consent=True, version=0):
    return client.post(thread + "/messages", json={
        "version": version, "text": "pona means leaf and veko means river", "groq_consent": consent,
    })


def test_session_and_origin(hosted):
    client, _ = hosted
    assert client.get("/api/health").json() == {"status": "ok"}
    assert not client.cookies
    assert client.get("/api/languages").status_code == 401
    response = client.get("/languages/new")
    assert response.text == "Hosted fixture"
    cookie = response.headers["set-cookie"]
    assert all(flag in cookie for flag in ("Secure", "HttpOnly", "SameSite=strict", "Path=/"))
    assert "Domain=" not in cookie
    assert client.get("/api/unknown").status_code == 404
    assert client.get("/docs").status_code == 404
    for headers in [{"Origin": "https://other.example"}, {"X-LinguaSeed": ""},
                    {"Host": "other.example"}, {"Sec-Fetch-Site": "cross-site"}]:
        assert client.post("/api/languages", headers=headers, json=LANGUAGE).status_code == 403
    assert client.get("/api/languages").json() == []
    assert client.post("/api/languages", json={"name": "fictional-sensitive"}).status_code == 422
    assert "fictional-sensitive" not in client.post("/api/languages", json={"name": "fictional-sensitive"}).text


def test_isolation_and_packs(hosted):
    client, _ = hosted
    client.get("/")
    first = client.cookies[COOKIE]
    path = register(client)
    lesson = client.post(path + "/knowledge/vocabulary", json=WORD).json()
    entry = path + "/knowledge/vocabulary/" + lesson["id"]
    assert client.post(entry + "/revisions", json={**WORD, "meaning": "green leaf", "expected_revision": 1}).status_code == 201
    assert len(client.get(entry + "/revisions").json()) == 2
    thread = chat(client, path)
    assert client.post(thread + "/messages", json={"text": "What have I taught you so far?", "version": 0}).status_code == 200
    export = {"version": "1.0.0", "licence": "private"}
    result = client.post(path + "/pack", json=export)
    assert load(result.content).vocabulary[0]["meaning"] == "green leaf"
    preview = client.post("/api/language-packs/preview", headers=ZIP, content=SAMPLE).json()
    client.cookies.clear()
    client.get("/")
    assert client.cookies[COOKIE] != first
    assert client.get("/api/languages").json() == []
    own = register(client)
    for url in (path, path + "/knowledge-stats", entry, entry + "/revisions", thread,
                path + "/conversations", path + "/pack", entry.replace(path, own), thread.replace(path, own)):
        assert client.get(url).status_code == 404, url
    assert client.post(path + "/pack", json=export).status_code == 404
    assert client.post(path + "/knowledge/vocabulary", json=WORD).status_code == 404
    assert turn(client, thread).status_code == 404
    assert client.post(entry + "/revisions", json={**WORD, "expected_revision": 2}).status_code == 404
    route = "/api/language-packs/import"
    assert client.post(route, headers=ZIP, content=SAMPLE, params={"review": preview["review"]}).status_code == 409
    foreign = client.post("/api/language-packs/preview", headers=ZIP, content=SAMPLE, params={"language_id": path.split("/")[-1]})
    assert foreign.json()["errors"]
    second = client.post("/api/language-packs/preview", headers=ZIP, content=SAMPLE).json()
    imported = client.post(route, headers=ZIP, content=SAMPLE, params={"review": second["review"], "trust": True}).json()
    assert imported["imported"] == 4
    assert client.get("/api/languages/" + imported["language_id"] + "/knowledge-stats").json()["ready_count"] == 4
    assert len(client.get("/api/languages").json()) == 2
    client.cookies.clear()
    client.cookies.set(COOKIE, first)
    assert len(client.get("/api/languages").json()) == 1
    assert client.get(thread).json()["version"] == 1


def test_consent_and_budgets(hosted, monkeypatch):
    client, sdk = hosted
    client.get("/")
    path = register(client)
    thread = chat(client, path)
    assert turn(client, thread, False).status_code == 403
    assert turn(client, thread, "true").status_code == 422
    sdk.assert_not_called()
    monkeypatch.delenv("GROQ_API_KEY")
    assert turn(client, thread).status_code == 503
    sdk.assert_not_called()
    monkeypatch.setenv("GROQ_API_KEY", "fictional-test-key")
    response = {"intent": "multiple", "candidates": [
        {"kind": "vocabulary", **WORD}, {"kind": "vocabulary", **WORD, "text": "veko", "meaning": "river"},
    ]}
    complete = sdk.return_value.__enter__.return_value.chat.completions.create
    complete.return_value = SimpleNamespace(choices=[SimpleNamespace(finish_reason="stop",
                                                    message=SimpleNamespace(content=json.dumps(response)))])
    result = turn(client, thread)
    assert result.status_code == 200, result.text
    assert len(result.json()["drafts"]) == 2
    assert client.get(path + "/knowledge-stats").json()["ready_count"] == 0
    assert client.post(thread + "/confirm-all", json={"version": 1}).status_code == 200
    assert turn(client, thread, version=2).status_code == 429
    assert client.post(thread + "/messages", json={"text": "What have I taught you so far?", "version": 2}).status_code == 200
    assert client.post(path + "/pack", json={"version": "1.0.0", "licence": "private"}).status_code == 200
    for expected in (200, 429):
        client.cookies.clear()
        client.get("/")
        assert turn(client, chat(client, register(client))).status_code == expected
    assert complete.call_count == 2
    assert sdk.call_args.kwargs["max_retries"] == 0
    assert complete.call_args.kwargs["model"] == "fictional-model"


def test_provider_cooldown_and_concurrency(hosted):
    client, sdk = hosted
    client.get("/")
    thread = chat(client, register(client))
    provider = client.app.state.provider
    with provider._lock:
        assert turn(client, thread).status_code == 409
    response = httpx.Response(429, headers={"Retry-After": "30"}, request=httpx.Request("POST", ORIGIN))
    sdk.return_value.__enter__.return_value.chat.completions.create.side_effect = groq.RateLimitError(
        "fictional error", response=response, body=None)
    assert client.post(thread + "/messages", json={"text": "a fictional lesson", "version": 0,
                                                    "groq_consent": True}).headers["Retry-After"] == "30"
    assert turn(client, thread).status_code == 429
    assert sdk.call_count == 1


def test_expiry_cleanup_and_restart(hosted):
    client, _ = hosted
    client.get("/")
    register(client)
    visitors = client.app.state.visitors
    visitor = visitors.sessions[client.cookies[COOKIE]]
    with visitor.engine.connect() as connection:
        assert connection.scalar(text("SELECT version_num FROM alembic_version")).startswith("0005")
        assert connection.scalar(text("PRAGMA max_page_count")) == 512
    visitor.expires = 0
    assert client.get("/api/languages").status_code == 401
    visitors.cleanup()
    assert not visitor.path.exists()
    client.get("/")
    assert client.get("/api/languages").json() == []
    with TestClient(create_app(hosted=True, frontend=client.app.state.frontend),
                    base_url=ORIGIN, headers=HEADERS) as restarted:
        restarted.cookies.set(COOKIE, client.cookies[COOKIE])
        assert restarted.get("/api/languages").status_code == 401
        restarted.get("/")
        assert restarted.get("/api/languages").json() == []


def test_upload_bounds_and_invalid_data(hosted):
    client, _ = hosted
    client.get("/")
    url = "/api/language-packs/preview"
    assert client.post(url, headers=ZIP, content=b"x" * 262145).status_code == 413
    assert client.post(url, headers=ZIP, content=b"invalid").status_code == 422
    assert client.post(url, content=SAMPLE).status_code == 415
    assert client.post("/api/languages", content=b"x" * 65537).status_code == 413
    buffer = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(SAMPLE)) as original, zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for name in original.namelist():
            archive.writestr(name, b"x" * 524289 if name == "README.md" else original.read(name))
    assert client.post(url, headers=ZIP, content=buffer.getvalue()).status_code == 422


def test_storage_and_admission_limits(hosted, monkeypatch):
    client, _ = hosted
    with closing(sqlite3.connect(client.app.state.visitors.template)) as template:
        pages = template.execute("PRAGMA page_count").fetchone()[0]
    monkeypatch.setattr("app.hosting.PAGE_LIMIT", pages + 10)
    client.get("/")
    path = register(client)
    monkeypatch.setattr("app.hosting.MAX_SESSIONS", 1)
    monkeypatch.setattr("app.hosting.MAX_POSTS", 2)
    assert client.post(path + "/knowledge/vocabulary", json=WORD).status_code == 201
    assert client.post(path + "/knowledge/vocabulary", json=WORD).status_code == 429
    assert client.post(path + "/pack", json={"version": "1.0.0", "licence": "private"}).status_code == 200
    monkeypatch.setattr("app.hosting.MAX_POSTS", 200)
    large = {**WORD, "text": "veko", "notes": "x" * 2000, "examples": [
        {"text": "y" * 1200, "meaning": "z" * 1200} for _ in range(20)
    ]}
    assert client.post(path + "/knowledge/vocabulary", json=large).status_code == 507
    assert client.get(path + "/knowledge-stats").json()["ready_count"] == 1
    client.cookies.clear()
    assert client.get("/").status_code == 503


def test_context_and_invalid_response_are_bounded(hosted):
    client, sdk = hosted
    client.get("/")
    thread = chat(client, register(client))
    provider = client.app.state.provider
    visitor = client.app.state.visitors.sessions[client.cookies[COOKIE]]
    from app.conversation.provider import ProviderError
    with pytest.raises(ProviderError) as error:
        provider.extract({"message": "a" * 32768}, visitor=visitor, consent=True)
    assert error.value.status == 413
    sdk.assert_not_called()
    complete = sdk.return_value.__enter__.return_value.chat.completions.create
    complete.return_value = SimpleNamespace(choices=[SimpleNamespace(finish_reason="length", message=None)])
    assert turn(client, thread).status_code == 502
    assert complete.call_count == 1
    assert visitor.ai_calls == 1
