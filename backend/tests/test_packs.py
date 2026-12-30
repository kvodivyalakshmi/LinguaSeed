from contextlib import nullcontext
import io
import json
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest
from sqlalchemy.orm import Session

from app.knowledge.models import EntryRevision
from app.knowledge.repository import KnowledgeConflict
from app.knowledge.service import KnowledgeService
from app.packs.archive import Options, build
from linguaseed_pack import MAX_UPLOAD, PackError, TABLES, load
from test_knowledge import WORD, registry, teach
from test_languages import client, migrated_database

ROOT = Path(__file__).resolve().parents[2]
SAMPLE = ROOT / "language-packs/fictional-meadow.zip"
OPTIONS = {"licence": "private", "version": "1.0.0"}


def upload(client, data, review=None, trust=False, target=None):
    path = "/api/language-packs/" + ("import" if review else "preview")
    params = {"language_id": target} if target else {}
    if review:
        params.update(review=review, trust=trust)
    return client.post(path, content=data, headers={"Content-Type": "application/zip"}, params=params)


def install(client, data, trust=False, target=None):
    preview = upload(client, data, target=target).json()
    assert not preview["errors"]
    result = upload(client, data, preview["review"], trust, target)
    assert result.status_code == 200, result.text
    return result.json()


def test_export_roundtrip(client, registry):
    path = registry[0]
    word = teach(client, path, "vocabulary", {
        **WORD, "notes": "private-notes", "source": {"source_name": "private-name",
        "contributor_ref": "private-ref", "source_url": "https://private.invalid/", "licence": "Permission"},
        "variants": [{"kind": "spelling", "text": "vaari"}],
        "examples": [{"text": "naavé", "meaning": "wind"}], "attributes": {"number": "singular"},
    })
    for status in ["pending_review", "rejected", "draft"]:
        item = teach(client, path, "vocabulary", {**WORD, "text": status})
        with Session(client.app.state.engine) as session:
            revision = session.get(EntryRevision, item["revision"]["id"])
            revision.status = status
            revision.confirmed_at = None
            session.commit()
    old = teach(client, path, "sentences", {**WORD, "text": "old-sentence"})
    endpoint = path + "/knowledge/sentences/" + old["id"]
    assert client.post(endpoint + "/revisions", json={**WORD, "text": "new-sentence",
                                                       "expected_revision": 1}).status_code == 201
    preview = client.get(path + "/pack").json()
    assert preview["counts"] == dict(vocabulary=1, sentences=1, grammar=0, alternative_forms=1)
    response = client.post(path + "/pack", json=OPTIONS)
    assert response.status_code == 200, response.text
    pack = load(response.content)
    assert pack.lookup("vaari")[0]["text"] == WORD["text"]
    assert pack.vocabulary[0]["licence"] == "Permission"
    assert pack.sentences[0]["text"] == "new-sentence"
    with zipfile.ZipFile(io.BytesIO(response.content)) as zip_file:
        raw = b"".join(zip_file.read(name) for name in zip_file.namelist())
        for marker in ["private-", "private.invalid", word["id"], word["revision"]["id"], "old-sentence",
                       "pending_review", "draft", "rejected", path.split("/")[-1]]:
            assert marker.encode() not in raw
    assert install(client, response.content)["duplicates"] == 2
    assert client.post(path + "/pack", json={**OPTIONS, "author": "Fictional author"}).status_code == 409
    newer = client.post(path + "/pack", json={**OPTIONS, "version": "1.1.0"}).content
    assert load(newer).vocabulary == pack.vocabulary
    assert load(newer).manifest["pack_id"] == pack.manifest["pack_id"]
    assert client.post(path + "/pack", json=OPTIONS).status_code == 409


def test_duplicate_variants_cannot_block_export(client, registry):
    path = registry[0]
    word = {**WORD, "variants": [{"kind": "spelling", "text": "vaari"}]}
    saved = teach(client, path, "vocabulary", word)
    duplicate = {**word, "variants": [*word["variants"], {"kind": "spelling", "text": " VAARI ", "script": "latin"}]}
    endpoint = path + "/knowledge/vocabulary"
    assert client.post(endpoint, json={**duplicate, "text": "another"}).status_code == 422
    assert client.post(endpoint + "/" + saved["id"] + "/revisions",
                       json={**duplicate, "expected_revision": 1}).status_code == 422
    assert load(client.post(path + "/pack", json=OPTIONS).content).manifest["counts"]["alternative_forms"] == 1


def test_busy_pack_write_is_retryable(client, registry, monkeypatch):
    import sqlite3
    from sqlalchemy.exc import OperationalError
    from sqlalchemy.orm import Session

    original = Session.execute

    def busy(self, statement, *args, **kwargs):
        if str(statement) == "BEGIN IMMEDIATE":
            error = sqlite3.OperationalError("synthetic private diagnostic")
            error.sqlite_errorcode = sqlite3.SQLITE_BUSY
            raise OperationalError(None, None, error)
        return original(self, statement, *args, **kwargs)

    monkeypatch.setattr(Session, "execute", busy)
    response = client.post(registry[0] + "/pack", json=OPTIONS)
    assert response.status_code == 503 and response.headers["Retry-After"] == "2"
    assert "diagnostic" not in response.text


def test_empty_registry_pending_then_trust(client):
    data = SAMPLE.read_bytes()
    preview = upload(client, data).json()
    assert preview["counts"] == {"new": 4, "duplicate": 0, "conflict": 0}
    assert client.get("/api/languages").json() == []
    result = install(client, data)
    path = "/api/languages/" + result["language_id"]
    assert client.get(path).json()["ready_count"] == 0
    assert client.get(path + "/pack").json()["counts"]["vocabulary"] == 0
    assert install(client, data, True)["confirmed"] == 4
    again = install(client, data, True)
    assert (again["imported"], again["duplicates"], again["confirmed"]) == (0, 4, 0)
    assert client.get(path).json()["ready_count"] == 4
    rev = client.get(path + "/knowledge/vocabulary").json()["items"][0]["revision"]
    assert rev["status"] == "self_confirmed"
    assert rev["source"]["dataset_version"] == "1.0.0"
    assert rev["source"]["import_batch_ref"] == preview["manifest"]["pack_id"]
    assert rev["source"]["source_name"]
    exported = load(client.post(path + "/pack", json=OPTIONS).content)
    assert exported.lookup("noru")[0]["text"] == "nóru"
    assert exported.vocabulary[0]["author"] == preview["manifest"]["author"]
    assert exported.vocabulary[0]["attribution"] == preview["manifest"]["attribution"]
    assert exported.grammar[0]["pattern"] == load(data).grammar[0]["pattern"]


def test_conflict_stale_review_and_compatibility(client, registry):
    data = SAMPLE.read_bytes()
    assert upload(client, data, target=registry[0].split("/")[-1]).json()["errors"]
    target = client.post("/api/languages", json=load(data).language).json()["id"]
    path = "/api/languages/" + target
    preview = upload(client, data, target=target).json()
    teach(client, path, "vocabulary", {**WORD, "text": "nóru", "meaning": "different"})
    assert upload(client, data, preview["review"], target=target).status_code == 409
    result = install(client, data, True, target)
    assert (result["conflicts"], result["imported"]) == (1, 3)
    assert client.get(path + "/knowledge/vocabulary", params={"search": "nóru"}).json()["items"][0]["revision"]["meaning"] == "different"


def test_version_conflicts(client):
    pack = load(SAMPLE)
    install(client, SAMPLE.read_bytes(), True)
    tables = {name: getattr(pack, name) for name in TABLES}
    tables["vocabulary"][0]["meaning"] = "different"

    def release(version):
        return build(pack.language, pack.manifest["pack_id"], Options(**{**OPTIONS, "version": version}), tables)[0]

    assert upload(client, release("1.0.0")).json()["errors"]
    assert install(client, release("1.1.1"))["conflicts"] == 1
    assert upload(client, SAMPLE.read_bytes()).json()["errors"]


def test_import_into_compatible_language_and_second_version(client):
    pack = load(SAMPLE)
    target = client.post("/api/languages", json={**pack.language, "name": "Fictional Meadow North",
                                                   "scripts": ["Latin", "Cyrillic"]}).json()["id"]
    original = install(client, SAMPLE.read_bytes(), True, target)
    assert original["imported"] == 4
    tables = {name: getattr(pack, name) for name in TABLES}
    tables["vocabulary"].append({**pack.vocabulary[1], "id": "word-3", "text": "selae"})
    newer, _ = build(pack.language, pack.manifest["pack_id"], Options(version="1.1.0", licence="private"), tables)
    update = install(client, newer, True, target)
    assert (update["duplicates"], update["imported"], update["conflicts"]) == (4, 1, 0)
    assert client.get("/api/languages/" + target).json()["ready_count"] == 5
    assert len(client.get("/api/languages").json()) == 1


def test_export_excludes_private_conversation_metadata(client, registry):
    path = registry[0]
    word = teach(client, path, "vocabulary", WORD)
    with Session(client.app.state.engine) as session:
        entry = session.get(EntryRevision, word["revision"]["id"])
        entry.contribution.source_type = "conversation"
        entry.contribution.contributor_ref = "secret-private-conversation"
        session.commit()
    result = client.post(path + "/pack", json=OPTIONS)
    assert result.status_code == 200
    assert "source" not in load(result.content).vocabulary[0]
    assert "secret-private-conversation" not in str(load(result.content).vocabulary)


def test_rollback(client, monkeypatch):
    original = KnowledgeService.create
    calls = []

    def fail_second(*args, **kwargs):
        if calls:
            raise KnowledgeConflict("Simulated conflict")
        calls.append(original(*args, **kwargs))
        return calls[-1]

    monkeypatch.setattr(KnowledgeService, "create", fail_second)
    data = SAMPLE.read_bytes()
    assert upload(client, data, upload(client, data).json()["review"]).status_code == 409
    assert len(calls) == 1
    assert client.get("/api/languages").json() == []


def modified(name, value, extra=False):
    buffer = io.BytesIO()
    with zipfile.ZipFile(SAMPLE) as source, zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for key in source.namelist():
            if extra or key != name:
                archive.writestr(key, source.read(key))
        archive.writestr(name, value)
    return buffer.getvalue()


@pytest.mark.parametrize("name,value,extra", [
    ("../private", b"x", True), ("payload.py", b"x", True), ("manifest.json", b"x", True),
    ("manifest.json", b"{", False), ("manifest.json", b'{"a":1,"a":2}', False),
    ("README.md", b"\xff", False), ("README.md", b"bomb", False),
    ("vocabulary.json", b"[]", False), ("alternative_forms.json", b"[]", False),
    ("README.md", b"Modified", False),
])
def test_invalid_archive(client, name, value, extra):
    with pytest.warns(UserWarning) if name == "manifest.json" and extra else nullcontext():
        data = modified(name, b"x" * 200000 if value == b"bomb" else value, extra)
    assert upload(client, data).status_code == 422
    assert client.get("/api/languages").json() == []


def test_schema_and_relationships():
    manifest = load(SAMPLE).manifest
    for change in [{"schema_version": "2.0.0"}, {"version": "01.0.0"}, {"counts": {}}, {"licence": "unknown"}]:
        with pytest.raises(PackError):
            load(modified("manifest.json", json.dumps({**manifest, **change})))
    word = load(SAMPLE).vocabulary
    word[0]["text"] = "\ud800"
    with pytest.raises(PackError, match="Unicode"):
        load(modified("vocabulary.json", json.dumps(word)))
    forms = load(SAMPLE).alternative_forms
    forms[0]["entry_id"] = "missing"
    with pytest.raises(PackError, match="unknown entry"):
        load(modified("alternative_forms.json", json.dumps(forms)))


def test_upload_limit_and_explicit_review(client):
    assert upload(client, b"x" * (MAX_UPLOAD + 1)).status_code == 413
    assert client.post("/api/language-packs/import", content=SAMPLE.read_bytes(),
                       headers={"Content-Type": "application/zip"}).status_code == 422
    assert client.get("/api/languages").json() == []


def test_independent_reader():
    result = subprocess.check_output([sys.executable, "-I", "-S", "-X", "utf8", ROOT / "backend/linguaseed_pack.py",
                                      SAMPLE, "--word", "nóru"])
    data = json.loads(result)
    assert data["vocabulary"][0]["meaning"] == "tree"
    assert data["sentences"] and data["grammar"]
