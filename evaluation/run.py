"""Stage 06 fictional evaluation. Run with the backend virtual environment."""
import asyncio
from collections import defaultdict
from contextlib import contextmanager
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
BACKEND = ROOT / "backend"
PLAY = ROOT / "examples/language-playground"
MCP = ROOT / "integrations/mcp-server"
SEED = json.loads((HERE / "lessons.json").read_text(encoding="utf8"))
CASES = json.loads((HERE / "cases.json").read_text(encoding="utf8"))
VERSION = "1.0.0"
BASE = "/api/languages"
TABLES = ("vocabulary", "sentences", "grammar", "alternative_forms")


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def run(folder, *args):
    python = folder / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    return subprocess.check_output([python, "-I", "-X", "utf8", HERE / "run.py", *args],
                                   timeout=90, cwd=folder)


async def mcp_queries(zip_path):
    sys.path.insert(0, str(MCP))
    from demo_client import connect, call

    results = {}
    async with connect(zip_path) as (session, _):
        info = await call(session, "get_language_info")
        check(info["language"] == SEED["language"]["name"] and info["pack_version"] == VERSION, "MCP identity")
        check(len((await session.list_tools()).tools) == 6, "MCP discovery")
        rows = await call(session, "search_knowledge", limit=20)
        check(not rows["truncated"], "MCP snapshot truncated")
        results["snapshot"] = rows["results"]
        results["counts"] = info["counts"]
        results["examples"] = (await call(session, "get_examples", word="lumi"))["results"]
        for group in ("known", "reverse", "sentence", "grammar", "spelling", "unknown", "insufficient", "held_out"):
            results[group] = []
            for case in CASES[group]:
                query = case if isinstance(case, str) else case[2] if group == "held_out" else case[0]
                if group == "grammar":
                    tool, args = "get_grammar_rules", {"query": query}
                elif group in ("sentence", "insufficient", "held_out"):
                    tool, args = "translate_sentence", {"sentence": query}
                else:
                    tool, args = "lookup_word", {"word": query}
                answer = await call(session, tool, **args)
                check(answer["pack_version"] == VERSION and not answer["truncated"], "MCP pack version or limit")
                results[group].append(answer)
    return results


def playground_queries(zip_path):
    sys.path.insert(0, str(PLAY))
    from app import load_pack, submit
    from playground import Session
    session, _, _, _, consent, error, *_ = load_pack(zip_path, Session())
    check(not consent and not error, "Playground load")
    replies = {}
    for group in ("known", "reverse", "sentence", "grammar", "spelling", "unknown", "insufficient", "held_out"):
        replies[group] = []
        for case in CASES[group]:
            if group == "held_out":
                prompt = "Make a new sentence with " + case[0]
            elif group == "grammar":
                prompt = "Explain grammar rules"
            else:
                prompt = "Translate " + (case if isinstance(case, str) else case[0])
            _, _, retry = submit(prompt, session, False)
            check(not retry, "Playground retry")
            replies[group].append(session.history[-1])
    return replies


@contextmanager
def database(path):
    from alembic import command
    from alembic.config import Config
    from fastapi.testclient import TestClient
    from app.main import create_app
    from app.conversation.provider import ProviderError

    os.environ["LINGUASEED_DB_PATH"] = str(path)
    command.upgrade(Config(str(BACKEND / "alembic.ini")), "head")
    with TestClient(create_app()) as client:
        class Offline:
            def extract(self, context):
                raise ProviderError(503, "Offline evaluation")

        client.app.state.provider = Offline()
        check(client.get(BASE).json() == [], "Expected fresh registry")
        yield client


def post(client, path, data, status=201):
    response = client.post(path, json=data)
    check(response.status_code == status, f"Expected HTTP {status}, got {response.status_code}")
    return response.json()


def teach(client):
    path = BASE + "/" + post(client, BASE, SEED["language"])["id"]
    saved = {}
    for kind in TABLES[:3]:
        for item in SEED[kind]:
            category = {"grammar": "Word order", "vocabulary": "Noun", "sentences": "Statement"}[kind]
            data = {"script": "Latin", "category": category, **item}
            endpoint = path + "/knowledge/" + kind
            if item["text"] == "lúmi":
                old = post(client, endpoint, {**data, "meaning": "lantern", "notes": "synthetic old note"})
                history = endpoint + "/" + old["id"] + "/revisions"
                row = post(client, history, {**data, "expected_revision": 1, "notes": "synthetic private note"})
                check([r["status"] for r in client.get(history).json()] == ["self_confirmed", "superseded"],
                      "Correction history")
            else:
                row = post(client, endpoint, data)
            check(row["revision"]["status"] == "self_confirmed", "Manual confirmation")
            saved[item["text"]] = (endpoint, data)
    for text in CASES["duplicate"]:
        endpoint, data = saved[text]
        post(client, endpoint, data, 409)
    check(client.get(path).json()["ready_count"] == len(saved), "Duplicate changed count")
    response = client.post(path + "/pack", json={"version": VERSION, "licence": "private"})
    check(response.status_code == 200, "Export")
    return response.content


def install(client, binary, trust):
    options = {"content": binary, "headers": {"Content-Type": "application/zip"}}
    preview = client.post("/api/language-packs/preview", **options).json()
    check(not preview["errors"], "Preview")
    response = client.post("/api/language-packs/import", params={"review": preview["review"], "trust": trust},
                           **options)
    check(response.status_code == 200, "Import")
    return response.json()


def rest_cases(client, path):
    results = []
    for first, follow, _ in CASES["follow_up"]:
        thread = path + "/conversations"
        thread += "/" + post(client, thread, None)["id"]
        start = post(client, thread + "/messages", {"text": first, "version": 0}, 200)
        end = post(client, thread + "/messages", {"text": follow, "version": 1}, 200)
        check(start["origin"] == end["origin"] == "retrieval", "Follow-up origin")
        results.append(end["messages"][-1]["text"])
    for text in CASES["insufficient"]:
        thread = path + "/conversations"
        thread += "/" + post(client, thread, None)["id"]
        state = post(client, thread + "/messages", {"text": "Translate " + text, "version": 0}, 200)
        results.append((state["origin"], len(state["predictions"]), state["messages"][-1]["text"]))
    return results


def snapshot(client, path):
    from app.knowledge.schemas import KnowledgeInput
    rows = {}
    for kind in TABLES[:3]:
        for item in client.get(path + "/knowledge/" + kind).json()["items"]:
            revision = item["revision"]
            check(revision["status"] == "self_confirmed", "Unexpected review state")
            rows[revision["text"]] = (kind, {key: revision[key] for key in KnowledgeInput.model_fields
                                              if key not in {"source", "notes"}})
    return rows


def roundtrip(folder):
    sys.path.insert(0, str(BACKEND))
    from linguaseed_pack import load
    from app.packs.archive import tables_for
    from app.knowledge.repository import KnowledgeRepository
    from app.knowledge.service import KnowledgeService
    from sqlalchemy.orm import Session

    zip_path = folder / "fictional.zip"
    with database(folder / "source.db") as source:
        binary = teach(source)
        zip_path.write_bytes(binary)
        pack = load(binary)
        path = BASE + "/" + source.get(BASE).json()[0]["id"]
        before = snapshot(source, path)
        check(pack.language == SEED["language"] and pack.manifest["version"] == VERSION, "Manifest")
        check(pack.lookup("lumi")[0]["meaning"] == "lamp", "Variant lookup")
        check(len(pack.examples("lúmi")) == 1, "Reader examples")
        check(not any("notes" in row for k in TABLES for row in getattr(pack, k)), "Private notes")
        expected = {k: getattr(pack, k) for k in TABLES}
        check(len(before) == sum(len(expected[k]) for k in TABLES[:3]), "Export count")
        with Session(source.app.state.engine) as session:
            entries = KnowledgeService(KnowledgeRepository(session)).eligible_for_ai(path.split("/")[-1])
            ids = {row["text"]: row["id"] for k in TABLES[:3] for row in expected[k]}
            projected = tables_for(entries, {str(e.id): ids[e.revision.text] for e in entries})
            check(projected == expected, "Export projection")
        check(not any(c[1] in ids for c in CASES["held_out"]), "Held-out sentence in pack")
    with database(folder / "destination.db") as dest:
        count = len(before)
        imported = install(dest, binary, False)
        path = BASE + "/" + imported["language_id"]
        check(imported["imported"] == count and dest.get(path).json()["ready_count"] == 0, "Pending import")
        check(dest.get(path + "/pack").json()["counts"]["vocabulary"] == 0, "Pending export leak")
        trusted = install(dest, binary, True)
        check(trusted["confirmed"] == count and trusted["duplicates"] == count, "Explicit trust")
        repeat = install(dest, binary, True)
        check((repeat["imported"], repeat["confirmed"], repeat["duplicates"]) == (0, 0, count), "Replay")
        after = snapshot(dest, path)
        check(before == after, "Database round trip")
        for kind in TABLES[:3]:
            for item in dest.get(path + "/knowledge/" + kind).json()["items"]:
                origin = item["revision"]["source"]
                check(origin["source_type"] == "language_pack" and origin["dataset_version"] == VERSION
                      and origin["import_batch_ref"] == pack.manifest["pack_id"], "Import provenance")
        answers = [rest_cases(dest, path) for _ in range(2)]
        check(snapshot(dest, path) == before, "Evaluation changed knowledge")
    reader = json.loads(subprocess.check_output([sys.executable, "-I", "-S", "-X", "utf8",
                         BACKEND / "linguaseed_pack.py", zip_path, "--word", "lumi"]))
    check(reader["vocabulary"] == [pack.lookup("lumi")[0]] and reader["grammar"] == pack.grammar
          and reader["counts"] == pack.manifest["counts"], "Standalone CLI")
    check((PLAY / "linguaseed_pack.py").read_bytes() == (BACKEND / "linguaseed_pack.py").read_bytes(),
          "Reader copies diverged")
    mcp = [json.loads(run(MCP, "mcp", zip_path)) for _ in range(2)]
    play = [json.loads(run(PLAY, "play", zip_path)) for _ in range(2)]
    check(mcp[0]["counts"] == reader["counts"] and len(mcp[0]["snapshot"]) == count, "MCP counts")
    check(mcp[0]["examples"][0]["text"] == "za lúmi ko", "MCP examples")
    for lesson in mcp[0]["snapshot"]:
        original = next(row for row in expected[lesson["kind"]] if row["id"] == lesson["source_id"])
        check(all(lesson[k] == v for k, v in original.items() if k != "id"), "MCP lesson fields")
        forms = [f for f in pack.alternative_forms if f["entry_id"] == original["id"]]
        check(len(forms) == len(lesson["alternative_forms"]), "MCP forms")
        for form, returned in zip(forms, lesson["alternative_forms"]):
            check(all(returned[k] == v for k, v in form.items() if k != "entry_id"), "MCP form fields")
    print("Preserved lessons", count, "of", count, "forms", len(pack.alternative_forms), "of", len(pack.alternative_forms))
    score(mcp, play, answers, ids)


def score(mcp, play, answers, ids):
    stats = defaultdict(list)
    stable = []

    def record(group, ok, same):
        stats[group].append(bool(ok))
        stable.append(same)
        if not ok or not same:
            print("Miss", group, len(stats[group]), "correct", ok, "stable", same)

    for group in ("known", "reverse", "sentence", "grammar", "spelling", "unknown", "insufficient", "held_out"):
        for i, case in enumerate(CASES[group]):
            a, b = [result[group][i] for result in mcp]
            x, y = [result[group][i] for result in play]
            same = a == b and x == y
            if group in ("unknown", "insufficient", "held_out"):
                missing = a["status"] == "missing" and not a["results"]
                if group == "held_out":
                    _, target, gloss = case
                    noun = next(item["text"] for item in SEED["vocabulary"] if item["meaning"] == case[0])
                    refs = {s.split(" · ")[0] for s in x["sources"]}
                    covered = missing and x["origin"] == "Rule-based prediction" and refs == {ids["Sight"], ids[noun]}
                    stats["prediction_coverage"].append(covered)
                    ok = covered and f"“{target}” for “{gloss}”" in x["content"]
                else:
                    ok = missing and not x["origin"] and not x["sources"] and "matching lesson" in x["content"]
                    if group == "insufficient":
                        j = len(CASES["follow_up"]) + i
                        origin, count, reply = answers[0][j]
                        ok = ok and origin == "fallback" and count == 0 and "enough confirmed material" in reply
                        same = same and answers[0][j] == answers[1][j]
            else:
                query, expected = case
                rows = a["results"]
                field = "pattern" if group == "grammar" else "text" if expected in ids else "meaning"
                source = query if query in ids else expected if expected in ids else next(
                    item["text"] for item in SEED["vocabulary"] if item["meaning"] == expected)
                hit = (a["status"] == "confirmed" and len(rows) == 1 and rows[0]["source_id"] == ids[source]
                       and x["origin"] == "Confirmed knowledge"
                       and any(s.startswith(ids[source] + " · ") for s in x["sources"]))
                stats["retrieval"].append(hit)
                ok = hit and rows[0][field] == expected and f"“{expected}”" in x["content"]
            record(group, ok, same)
    for i, (_, _, expected) in enumerate(CASES["follow_up"]):
        record("follow_up", answers[0][i] == expected, answers[0][i] == answers[1][i])
    stats["duplicate"] = [True] * len(CASES["duplicate"])
    stats["consistency"] = stable
    stats["exact"] = sum((stats[k] for k in ("known", "reverse", "sentence", "spelling")), [])
    stats["rejection"] = stats["unknown"] + stats["insufficient"]
    for name, values in stats.items():
        print(name, sum(values), "of", len(values))
    check(all(all(values) for values in stats.values()), "Evaluation missed expectations")


if __name__ == "__main__":
    for key in ("GROQ_API_KEY", "LINGUASEED_PACK", "LINGUASEED_DB_PATH"):
        os.environ.pop(key, None)
    os.environ["GRADIO_ANALYTICS_ENABLED"] = "False"
    if len(sys.argv) == 1:
        with TemporaryDirectory(prefix="lantern-", dir=sys.prefix if sys.prefix != sys.base_prefix else None) as tmp:
            roundtrip(Path(tmp).resolve())
    elif len(sys.argv) == 3 and sys.argv[1] in ("mcp", "play"):
        path = Path(sys.argv[2])
        result = asyncio.run(mcp_queries(path)) if sys.argv[1] == "mcp" else playground_queries(path)
        print(json.dumps(result))
    else:
        raise SystemExit("Run without arguments.")
