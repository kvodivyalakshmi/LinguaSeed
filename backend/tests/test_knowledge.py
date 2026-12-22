import sqlite3
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient

from sqlalchemy.orm import Session
from app.knowledge.models import EntryRevision
from app.knowledge.repository import KnowledgeRepository
from app.knowledge.service import KnowledgeService
from app.main import create_app
from test_languages import client, migrated_database  # Reuse the disposable database fixtures.


@pytest.fixture
def registry(client):
    paths = []
    for name in ("Fictional Willow", "Fictional Juniper"):
        response = client.post("/api/languages", json={"name": name, "scripts": ["Latin", "Cyrillic"]})
        assert response.status_code == 201
        paths.append("/api/languages/" + response.json()["id"])
    return paths


WORD = {"text": "na’vé", "meaning": "breeze", "script": "Latin", "category": "Noun"}


def teach(client, prefix, kind, data):
    response = client.post(f"{prefix}/knowledge/{kind}", json=data)
    assert response.status_code == 201, response.text
    return response.json()


def test_vocabulary_forms_unicode_search_and_statistics(client, registry):
    path, _ = registry
    data = {
        **WORD,
        "text": "  na’ve\u0301  ",
        "additional_meanings": ["gentle wind"],
        "variants": [
            {"kind": "spelling", "text": "naave"},
            {"kind": "transliteration", "text": "навэ", "script": "Cyrillic"},
            {"kind": "synonym", "text": "velu", "meaning": "breeze"},
        ],
        "examples": [{"text": "velu naave", "meaning": "A gentle wind blows."}],
        "source": {"source_name": "Fictional contributor interview"},
    }
    saved = teach(client, path, "vocabulary", data)["revision"]
    assert saved["text"] == data["text"]
    assert saved["additional_meanings"] == ["gentle wind"]
    assert [form["kind"] for form in saved["variants"]] == ["spelling", "transliteration", "synonym"]
    assert saved["meaning"] == "breeze"
    assert saved["meaning_language"] == "English"
    assert saved["source"]["source_type"] == "manual_form"
    assert saved["status"] == "self_confirmed"
    assert saved["confirmed_at"] is not None
    query = {"search": "НАВЭ", "script": "latin", "category": "noun", "status": "self_confirmed", "page_size": 1}
    assert client.get(path + "/knowledge/vocabulary", params=query).json()["total"] == 1
    assert client.get(path + "/knowledge/vocabulary", params={**query, "page": 2}).json()["items"] == []
    assert client.get(path + "/knowledge/vocabulary", params={"status": "approved"}).json()["total"] == 0
    stats = client.get(path + "/knowledge-stats").json()
    assert stats == dict(vocabulary_count=1, sentence_count=0, grammar_rule_count=0, pending_count=0,
                         approved_count=0, ready_count=1, needs_confirmation_count=0)
    assert client.get(path).json()["ready_count"] == 1
    assert sum(language["vocabulary_count"] for language in client.get("/api/languages").json()) == 1


def test_context_gender_and_grammar_examples(client, registry):
    path, _ = registry
    sentence = {"text": "Lera vom te", "meaning": "We arrive now.", "script": "Latin"}
    for gender, context in [("female", "speaking to family"), ("male", "speaking to friends")]:
        saved = teach(client, path, "sentences", {
            **sentence, "context": context,
            "variants": [{"kind": "expression", "text": "Lera te", "meaning": "We're here."}],
            "attributes": {"speaker_gender": "female", "subject_gender": gender, "completion_style": "ongoing"},
        })
        assert saved["revision"]["status"] == "self_confirmed"
        assert saved["revision"]["attributes"]["speaker_gender"] == "female"
        assert saved["revision"]["attributes"]["subject_gender"] == gender
    rule = teach(client, path, "grammar", {
        "text": "Order in a greeting", "script": "Latin", "category": "Word order",
        "explanation": "In a formal greeting, the title precedes the name.",
        "pattern": "[title] + [name]", "exceptions": "Omit titles at home.",
        "examples": [
            {"text": "Tova Lem", "meaning": "Teacher Lem"},
            {"text": "Fira Sol", "meaning": "Captain Sol"},
        ],
    })["revision"]
    assert rule["status"] == "self_confirmed"
    assert rule["pattern"] == "[title] + [name]"
    assert len(rule["examples"]) == 2
    stats = client.get(path + "/knowledge-stats").json()
    assert (stats["sentence_count"], stats["grammar_rule_count"], stats["ready_count"]) == (2, 1, 3)


def test_duplicates_and_language_isolation(client, registry):
    path, other = registry
    entry = teach(client, path, "vocabulary", WORD)
    assert client.post(path + "/knowledge/vocabulary", json={**WORD, "text": "NA’VE\u0301"}).status_code == 409
    teach(client, path, "vocabulary", {**WORD, "meaning": "airflow"})
    teach(client, path, "vocabulary", {**WORD, "text": "lemu"})
    entry_path = other + "/knowledge/vocabulary/" + entry["id"]
    assert client.get(entry_path).status_code == 404
    assert client.get(entry_path + "/revisions").status_code == 404
    assert client.post(entry_path + "/revisions", json={**WORD, "expected_revision": 1}).status_code == 404
    assert client.get(other + "/knowledge/vocabulary").json()["items"] == []
    teach(client, other, "vocabulary", WORD)


def test_correction_history_and_unauthorized_approval(client, registry):
    path, _ = registry
    created = teach(client, path, "vocabulary", WORD)
    entry_path = path + "/knowledge/vocabulary/" + created["id"]
    changes = {**WORD, "meaning": "a light breeze", "correction_reason": "Clarify the sense", "expected_revision": 1}
    assert client.post(entry_path + "/revisions", json={**changes, "status": "approved"}).status_code == 422
    assert client.post(entry_path + "/approve", json={}).status_code == 404
    assert client.post(path + "/knowledge/vocabulary", json={**WORD, "status": "approved"}).status_code == 422
    assert client.post(entry_path + "/confirm", json={"expected_revision": 1, "status": "approved"}).status_code == 422
    corrected = client.post(entry_path + "/revisions", json=changes)
    assert corrected.status_code == 201, corrected.text
    new, old = client.get(entry_path + "/revisions").json()
    assert new["previous_revision_id"] == old["id"]
    assert new["correction_reason"] == "Clarify the sense"
    assert new["status"] == "self_confirmed" and old["status"] == "superseded"
    assert old["superseded_from_status"] == "self_confirmed"
    assert old["confirmed_at"] == created["revision"]["confirmed_at"]
    assert new["confirmed_at"] is not None
    assert old["meaning"] == WORD["meaning"]
    assert client.get(entry_path).json()["revision"]["number"] == 2
    assert client.post(entry_path + "/revisions", json=changes).status_code == 409
    stats = client.get(path + "/knowledge-stats").json()
    assert stats["ready_count"] == stats["vocabulary_count"] == 1
    assert stats["needs_confirmation_count"] == 0


@pytest.mark.parametrize("kind, data", [
    ("vocabulary", {}),
    ("vocabulary", {**WORD, "meaning": None}),
    ("vocabulary", {**WORD, "script": "Unknown"}),
    ("vocabulary", {**WORD, "variants": [{"kind": "transliteration", "text": "nave"}]}),
    ("vocabulary", {**WORD, "variants": [{"kind": "spelling", "text": "навэ", "script": "Cyrillic"}]}),
    ("sentences", {**WORD, "source": {"source_type": "imported_dataset"}}),
    ("grammar", {**WORD, "explanation": None}),
])
def test_invalid_contributions(client, registry, kind, data):
    assert client.post(registry[0] + "/knowledge/" + kind, json=data).status_code == 422


def test_migration_preserves_stage_02_record(tmp_path, monkeypatch):
    db = tmp_path / "preservation.sqlite3"
    monkeypatch.setenv("LINGUASEED_DB_PATH", str(db))
    config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    command.upgrade(config, "0001")
    with TestClient(create_app()) as app:
        before = app.post("/api/languages", json={"name": "Fictional existing language", "scripts": ["Latin", "Cyrillic"]}).json()
    command.upgrade(config, "head")
    with sqlite3.connect(db) as connection:
        assert connection.execute("PRAGMA integrity_check").fetchone() == ("ok",)
        assert connection.execute("PRAGMA foreign_key_check").fetchall() == []
    with TestClient(create_app()) as app:
        assert app.get("/api/languages/" + before["id"]).json() == before

def test_explicit_confirmation_and_ai_eligibility(client, registry):
    path, other = registry
    pending = teach(client, path, "vocabulary", WORD)
    draft = teach(client, path, "vocabulary", {**WORD, "text": "draft form"})
    rejected = teach(client, path, "vocabulary", {**WORD, "text": "rejected form"})
    ready = teach(client, path, "vocabulary", {**WORD, "text": "ready form"})
    independent = teach(client, path, "vocabulary", {**WORD, "text": "reviewed form"})
    teach(client, other, "vocabulary", WORD)
    with Session(client.app.state.engine) as session:
        for record, state, source_type in (
            (pending, "pending_review", "imported_dataset"),
            (draft, "draft", "ai_suggestion"),
            (rejected, "rejected", "manual_form"),
            (independent, "approved", "manual_form"),
        ):
            row = session.get(EntryRevision, record["revision"]["id"])
            row.status = state
            row.confirmed_at = None
            row.contribution.source_type = source_type
        session.commit()
        service = KnowledgeService(KnowledgeRepository(session))
        assert {entry.id.hex for entry in service.eligible_for_ai(path.rsplit("/", 1)[-1])} == {
            ready["id"].replace("-", ""), independent["id"].replace("-", ""),
        }
    stats = client.get(path + "/knowledge-stats").json()
    assert (stats["ready_count"], stats["needs_confirmation_count"], stats["approved_count"]) == (2, 2, 1)
    endpoint = path + "/knowledge/vocabulary/" + pending["id"] + "/confirm"
    assert client.post(endpoint, json={"expected_revision": 2}).status_code == 409
    assert client.post(other + "/knowledge/vocabulary/" + pending["id"] + "/confirm",
                       json={"expected_revision": 1}).status_code == 404
    assert client.post(endpoint, json={"expected_revision": 1, "status": "approved"}).status_code == 422
    assert client.get(path + "/knowledge/vocabulary", params={"status": "pending_review"}).json()["total"] == 1
    assert client.get(path + "/knowledge/vocabulary", params={"status": "needs_confirmation"}).json()["total"] == 2
    assert client.get(path + "/knowledge/vocabulary", params={"status": "ready"}).json()["total"] == 2
    response = client.post(endpoint, json={"expected_revision": 1})
    assert response.status_code == 200, response.text
    assert response.json()["revision"]["id"] == pending["revision"]["id"]
    assert response.json()["revision"]["status"] == "self_confirmed"
    assert response.json()["revision"]["confirmed_at"]
    assert response.json()["revision"]["source"]["source_type"] == "imported_dataset"
    assert client.post(endpoint, json={"expected_revision": 1}).status_code == 409
    assert client.post(path + "/knowledge/vocabulary/" + rejected["id"] + "/confirm",
                       json={"expected_revision": 1}).status_code == 409
    stats = client.get(path).json()
    assert (stats["vocabulary_count"], stats["ready_count"], stats["needs_confirmation_count"]) == (5, 3, 1)
    with Session(client.app.state.engine) as session:
        eligible = KnowledgeService(KnowledgeRepository(session)).eligible_for_ai(path.rsplit("/", 1)[-1])
        assert {str(entry.id) for entry in eligible} == {pending["id"], ready["id"], independent["id"]}


def test_correction_only_returns_current_revision_and_retains_approval_provenance(client, registry):
    path, _ = registry
    entry = teach(client, path, "vocabulary", WORD)
    with Session(client.app.state.engine) as session:
        approved = session.get(EntryRevision, entry["revision"]["id"])
        approved.status = "approved"
        approved.confirmed_at = None
        session.commit()
    endpoint = path + "/knowledge/vocabulary/" + entry["id"]
    result = client.post(endpoint + "/revisions", json={**WORD, "meaning": "gentle air", "expected_revision": 1})
    assert result.status_code == 201, result.text
    new, previous = client.get(endpoint + "/revisions").json()
    assert previous["status"] == "superseded"
    assert previous["superseded_from_status"] == "approved"
    assert new["status"] == "self_confirmed"
    assert client.post(endpoint + "/confirm", json={"expected_revision": 1}).status_code == 409
    with Session(client.app.state.engine) as session:
        eligible = KnowledgeService(KnowledgeRepository(session)).eligible_for_ai(path.rsplit("/", 1)[-1])
        assert len(eligible) == 1
        assert eligible[0].revision.number == 2
        assert eligible[0].revision.meaning == "gentle air"


def test_migration_preserves_existing_pending_history_and_children(tmp_path, monkeypatch):
    from uuid import uuid4
    db = tmp_path / "legacy.sqlite3"
    monkeypatch.setenv("LINGUASEED_DB_PATH", str(db))
    config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    command.upgrade(config, "0002")
    language, entry, previous, current, source1, source2 = (str(uuid4()) for _ in range(6))
    now = "2026-01-01T00:00:00+00:00"
    with sqlite3.connect(db) as connection:
        connection.execute("PRAGMA foreign_keys=ON")
        connection.execute(
            "INSERT INTO languages(id, slug, name, scripts, created_at, updated_at) VALUES (?,?,?,?,?,?)",
            (language, "legacy-fixture", "Legacy fictional", '["Latin"]', now, now),
        )
        connection.executemany(
            "INSERT INTO knowledge_contributions(id,source_type,source_name,created_at) VALUES (?,?,?,?)",
            [(source1, "manual_form", "fixture source", now), (source2, "manual_form", "fixture source 2", now)],
        )
        connection.execute(
            "INSERT INTO knowledge_entries(id,language_id,kind,fingerprint,current_revision,created_at,updated_at) VALUES (?,?,?,?,?,?,?)",
            (entry, language, "vocabulary", "fixture-key", 2, now, now),
        )
        connection.executemany(
            """INSERT INTO knowledge_revisions(id,entry_id,contribution_id,previous_revision_id,number,status,
                created_at,text,search_text,script,meaning,meaning_language) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
            [
                (previous, entry, source1, None, 1, "superseded", now, "méra", "méra", "Latin", "mist", "English"),
                (current, entry, source2, previous, 2, "pending_review", now, "méra", "méra", "Latin", "haze", "English"),
            ],
        )
        connection.execute(
            "INSERT INTO knowledge_forms(revision_id,kind,text,script) VALUES (?,?,?,?)",
            (current, "spelling", "meera", "Latin"),
        )
        connection.execute(
            "INSERT INTO knowledge_attributes(revision_id,key,value) VALUES (?,?,?)",
            (current, "custom_context", "fixture"),
        )
        tables = ("languages", "knowledge_entries", "knowledge_revisions", "knowledge_contributions", "knowledge_forms", "knowledge_attributes")
        columns = {table: ",".join(row[1] for row in connection.execute(f"PRAGMA table_info({table})")) for table in tables}
        original = {table: connection.execute(f"SELECT {columns[table]} FROM {table} ORDER BY id").fetchall() for table in tables}

    command.upgrade(config, "head")
    command.check(config)
    with sqlite3.connect(db) as connection:
        for table in tables:
            assert connection.execute(f"SELECT {columns[table]} FROM {table} ORDER BY id").fetchall() == original[table]
        assert connection.execute("PRAGMA foreign_key_check").fetchall() == []
        assert connection.execute("PRAGMA integrity_check").fetchone() == ("ok",)
    with TestClient(create_app()) as app:
        path = f"/api/languages/{language}/knowledge/vocabulary/{entry}"
        legacy = app.get(path).json()["revision"]
        assert legacy["status"] == "pending_review"
        assert legacy["confirmed_at"] is None
        assert legacy["variants"][0]["text"] == "meera"
        assert legacy["attributes"] == {"custom_context": "fixture"}
        assert app.get(f"/api/languages/{language}/knowledge-stats").json()["needs_confirmation_count"] == 1
        with Session(app.app.state.engine) as session:
            assert KnowledgeService(KnowledgeRepository(session)).eligible_for_ai(language) == []
        assert app.post(path + "/confirm", json={"expected_revision": 2}).status_code == 200
        new, old = app.get(path + "/revisions").json()
        assert new["previous_revision_id"] == old["id"]
        assert old["status"] == "superseded"
        assert new["source"]["source_name"] == "fixture source 2"

