"""Fictional, disposable checks for the three language tools."""
import io
import json
import zipfile
from types import SimpleNamespace

import pytest
from openpyxl import Workbook

from linguaseed_pack import load
from test_conversation import sdk
from test_hosted import hosted, register
from test_knowledge import client, migrated_database, registry, teach

UPLOAD = {"Content-Type": "application/octet-stream"}
CSV = "Native text,English meaning,Writing script,Entry type,Notes\n"
WORD = {"text": "nóru", "meaning": "tree", "script": "Latin", "category": "Noun",
        "variants": [{"kind": "spelling", "text": "noru"}]}
SENTENCE = {"text": "ra nóru di", "meaning": "I see the tree", "script": "Latin"}


def ask(client, path, text, **options):
    response = client.post(path + "/playground", json={"text": text, **options})
    assert response.status_code == 200, response.text
    return response.json()[0]


def test_playground(client, registry, sdk):
    path, other = registry
    word = teach(client, path, "vocabulary", WORD)
    teach(client, path, "sentences", SENTENCE)
    for query in ("tree", "noru", "What does nóru mean?", "How do you say tree?", "What does it mean?"):
        result = ask(client, path, query, history=["noru"], groq_consent=True)
        assert "tree" in result["text"] and "nóru" in result["text"]
        assert result["references"][0]["entry_id"] == word["id"]
        assert result["origin"] == "retrieved"
    assert ask(client, path, "ra nóru di")["text"] == ask(client, path, "Translate I see the tree")["text"]
    assert ask(client, other, "noru")["origin"] == "insufficient"
    assert ask(client, path, "unknown")["origin"] == "insufficient"
    sdk.assert_not_called()
    teach(client, path, "vocabulary", {**WORD, "text": "sela", "meaning": "sky", "variants": []})
    teach(client, path, "grammar", {"text": "Observation", "category": "Word order", "script": "Latin",
                                     "pattern": "ra [noun] di", "meaning": "I see the [noun]",
                                     "explanation": "A noun goes between the fixed words."})
    assert "between" in ask(client, path, "Explain grammar")["text"]
    item = ask(client, path, "Use it in a sentence", history=["sky"])
    assert item["origin"] == "rule" and "ra sela di" in item["text"]
    assert len(item["references"]) == 2
    assert ask(client, path, "another one", previous=["ra sela di"])["origin"] == "insufficient"


def test_grounded_ai(client, registry, sdk):
    path, _ = registry
    teach(client, path, "sentences", SENTENCE)
    teach(client, path, "vocabulary", {**WORD, "text": "sela", "meaning": "sky", "variants": []})
    def response(text):
        return SimpleNamespace(choices=[SimpleNamespace(finish_reason="stop", message=SimpleNamespace(
            content=json.dumps({"intent": "generation", "predictions": [
                {"text": text, "meaning": "I see the sky", "references": [0, 1]}
            ]})))])
    sdk.side_effect = [response("ra sela di"), response("unknown sela di")]
    assert ask(client, path, "Create a new sentence", groq_consent=True)["origin"] == "llm"
    assert ask(client, path, "Create a new sentence", groq_consent=True)["origin"] == "insufficient"
    assert sdk.call_count == 2
    assert client.get(path + "/knowledge-stats").json()["ready_count"] == 2


def preview(client, path, data, format="csv", **params):
    return client.post(path + "/datasets/preview", content=data, headers=UPLOAD, params={"format": format, **params})


def save(client, path, data, plan, format="csv", confirmed=True):
    return client.post(path + "/datasets/import", content=data, headers=UPLOAD, params={
        "format": format, "mapping": ",".join(map(str, plan["columns"])), "digest": plan["review"],
        "confirmed": confirmed,
    })


@pytest.mark.parametrize("format", ["csv", "xlsx"])
def test_template_import_and_export(client, registry, format):
    path, other = registry
    data = client.get(path + "/datasets/template/" + format).content
    plan = preview(client, path, data, format).json()
    assert [r["status"] for r in plan["rows"]] == ["new", "new"]
    assert ask(client, path, "tree")["origin"] == "insufficient"
    assert save(client, path, data, plan, format, False).status_code == 422
    assert save(client, other, data, plan, format).status_code == 409
    assert save(client, path, data, plan, format).json()["imported"] == 2
    assert save(client, path, data, plan, format).status_code == 409
    assert ask(client, path, "tree")["origin"] == "retrieved"
    lesson = client.get(path + "/knowledge/vocabulary").json()["items"][0]["revision"]
    assert lesson["source"]["source_type"] == "dataset" and lesson["source"]["import_batch_ref"]
    export = client.post(path + "/pack", json={"version": "1.0.0", "licence": "private"})
    assert load(export.content).vocabulary[0]["text"] == "nóru"


def test_mapping_invalid_rows_and_duplicates(client, registry):
    path, _ = registry
    data = ("Kind,Form,Gloss,Alphabet\nword,лэ,leaf,Cyrillic\nword,лэ,leaf,Cyrillic\n"
            "sentence,ra,hello,Other\nword,na,,Latin\nword,veko,river,Latin").encode()
    assert preview(client, path, data).json()["review"] is None
    plan = preview(client, path, data, mapping="1,2,3,0,-1").json()
    assert [r["status"] for r in plan["rows"]] == ["new", "duplicate", "invalid", "invalid", "new"]
    assert save(client, path, data + b"\n", plan).status_code == 409
    assert save(client, path, data, plan).json() == {"imported": 2, "invalid": 2, "duplicates": 1}
    assert "leaf" in ask(client, path, "лэ")["text"]


def test_unsafe_files(client, registry):
    path, _ = registry
    for data in (b"\xff", b"\x00", b"x" * 262145, (CSV + "a,b,Latin,word,=1+1").encode(),
                 (CSV + "a,b,Latin,word,\n" * 151).encode()):
        assert preview(client, path, data).status_code in (413, 422)
    book = Workbook()
    book.active.append(["a", "b"])
    book.active.append(["=1+1", "leaf"])
    stream = io.BytesIO()
    book.save(stream)
    assert preview(client, path, stream.getvalue(), "xlsx").status_code == 422
    for unsafe in ("xl/vbaProject.bin", "../outside.xml", "xl/massive.xml"):
        stream = io.BytesIO()
        with zipfile.ZipFile(stream, "w", zipfile.ZIP_DEFLATED) as archive:
            archive.writestr(unsafe, b"x" * (524289 if "massive" in unsafe else 8))
        assert preview(client, path, stream.getvalue(), "xlsx").status_code == 422
    assert preview(client, path, b"invalid", "xlsx").status_code == 422


def test_discovery_requires_evidence_and_confirmation(client, registry):
    path, other = registry
    endpoint = path + "/discovery"
    teach(client, path, "sentences", SENTENCE)
    assert client.get(endpoint).json() == []
    teach(client, path, "sentences", {**SENTENCE, "text": "ra sela di", "meaning": "I see the sky"})
    assert client.get(other + "/discovery").json() == []
    item = client.get(endpoint).json()[0]
    assert item["pattern"] == "ra [term] di" and len(item["examples"]) == 2
    payload = {k: item[k] for k in ("id", "pattern", "meaning", "explanation")}
    payload.update(title="Observation", confirmed=False)
    assert client.post(endpoint, json=payload).status_code == 422
    assert client.get(path + "/knowledge-stats").json()["grammar_rule_count"] == 0
    payload.update(confirmed=True, explanation="The changing word sits between the fixed words.")
    assert client.post(other + "/discovery", json=payload).status_code == 409
    saved = client.post(endpoint, json=payload).json()["revision"]
    assert saved["status"] == "self_confirmed" and len(saved["examples"]) == 2
    assert client.post(endpoint, json=payload).status_code == 409
    assert client.get(endpoint).json() == []


def test_hosted_tool_isolation(hosted):
    client, sdk = hosted
    client.get("/")
    path = register(client)
    data = client.get(path + "/datasets/template/csv").content
    plan = preview(client, path, data).json()
    assert save(client, path, data, plan).status_code == 200
    assert ask(client, path, "tree", groq_consent=True)["origin"] == "retrieved"
    assert ask(client, path, "unknown")["origin"] == "insufficient"
    sdk.assert_not_called()
    client.cookies.clear()
    client.get("/")
    assert client.get(path + "/discovery").status_code == 404
    assert client.get(path + "/datasets/template/csv").status_code == 404
    assert preview(client, path, data).status_code == 404
    assert save(client, path, data, plan).status_code == 404
    assert client.post(path + "/playground", json={"text": "tree"}).status_code == 404
    assert client.post(path + "/discovery", json={"id": "a" * 64, "title": "Example", "pattern": "test",
                        "explanation": "test", "meaning": "test", "confirmed": True}).status_code == 404
