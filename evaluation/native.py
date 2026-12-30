"""Offline native-speaker evaluation. Run with the MCP environment."""
import argparse
import asyncio
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import subprocess
import sys
from uuid import uuid5, NAMESPACE_URL

ROOT = Path(__file__).resolve().parents[1]
PRIVATE = ROOT / "local-data" / "native-evaluation"
MCP = ROOT / "integrations" / "mcp-server"
BACKEND = ROOT / "backend"
GROUPS = {
    "vocabulary": "Vocabulary lookup",
    "reverse": "Reverse vocabulary lookup",
    "sentence": "Confirmed sentence translation",
    "prediction": "Unseen sentence prediction",
    "grammar": "Grammar explanation",
    "missing": "Missing knowledge",
}
RATINGS = ("Correct", "Partially correct", "Incorrect", "Cannot evaluate")


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def private_directory():
    """Check actual Git rules before writing or accepting private artifacts."""
    require(PRIVATE.resolve() == PRIVATE, "Private directory must not redirect outside the checkout.")
    for parent in (PRIVATE.parent, PRIVATE):
        require(not parent.is_symlink() and not getattr(parent, "is_junction", lambda: False)(), "Unexpected directory link.")
    paths = [(PRIVATE / name).relative_to(ROOT).as_posix() for name in
             ("cases.json", "worksheet.html", "ratings.json", "aggregate.json")]
    ignored = subprocess.check_output(["git", "check-ignore", "--", *paths], cwd=ROOT, text=True)
    require(set(ignored.splitlines()) == set(paths), "Git exclusions failed.")
    tracked = subprocess.check_output(["git", "ls-files", "--", "local-data/native-evaluation"], cwd=ROOT)
    require(not tracked, "Private evaluation directory contains tracked files.")
    for name in paths:
        path = ROOT / name
        require(not path.is_symlink() and path.resolve() == path, "Unexpected private file link.")
    return PRIVATE


def predictions(path):
    """Use the backend's pack validation and rule engine entirely in memory."""
    sys.path.insert(0, str(BACKEND))
    from linguaseed_pack import load, KINDS
    from app.packs.service import unpack
    from app.schemas import LanguageCreate
    from app.knowledge.schemas import EntryRead, RevisionRead, SourceRead
    from app.conversation.prediction import Request, generate, key

    pack = load(path)
    language = LanguageCreate.model_validate(pack.language)
    stamp = datetime.fromisoformat(pack.manifest["created_at"])
    namespace = uuid5(NAMESPACE_URL, pack.manifest["pack_id"])
    entries = []
    ids = {}
    for origin, kind, data in unpack(pack, language):
        identity = uuid5(namespace, origin.portable_id)
        ids[identity] = origin.portable_id
        # The constructor consumes a read view. No database or review action is involved.
        revision = RevisionRead(
            **data.model_dump(exclude={"source"}), id=identity, number=1, created_at=stamp,
            previous_revision_id=None, superseded_from_status=None, correction_reason=None,
            status="self_confirmed", confirmed_at=None,
            source=SourceRead(source_type="language_pack", dataset_version=origin.version),
        )
        entries.append(EntryRead(id=identity, language_id=namespace, kind=kind,
                                 created_at=stamp, updated_at=stamp, revision=revision))
    # Match both directions against every saved example, including nested ones.
    saved = set()
    for kind in KINDS:
        for row in getattr(pack, kind):
            for example in [row, *row.get("examples", [])]:
                saved.update(key(example[field]) for field in ("text", "meaning") if example.get(field))
    for form in pack.alternative_forms:
        saved.update(key(form[field]) for field in ("text", "meaning") if form.get(field))
    result = []
    for word in pack.vocabulary:
        proposed, message = generate(Request(words=(word["text"],)), entries, [], [], [])
        for proposal in proposed:
            if proposal.origin != "rule":
                continue
            target, meaning = proposal.content.text, proposal.content.meaning
            if key(target) in saved or key(meaning) in saved:
                continue
            refs = [ids[ref.entry_id] for ref in proposal.references]
            if word["id"] not in refs:
                continue
            result.append(dict(word=word["text"], target=target, meaning=meaning, message=message,
                               source_ids=refs, origin=proposal.origin))
            saved.update((key(target), key(meaning)))
            break
        if len(result) == 3:
            break
    return result


def record(group, question, answer, source_type, expected, references, response, **details):
    return dict(category=group, question=question, answer=answer, source_type=source_type,
                expected=expected, source_ids=references, response=response, **details)


async def collect(path):
    sys.path[:0] = [str(MCP), str(BACKEND)]
    from demo_client import connect, call
    from linguaseed_pack import load, normal

    raw = path.read_bytes()
    pack = load(raw)
    items = []
    async with connect(path) as (session, _):
        info = await call(session, "get_language_info")
        require(info["pack_version"] == pack.manifest["version"] and
                info["counts"] == pack.manifest["counts"] and info["language"] == pack.language["name"],
                "MCP metadata differs from the selected pack.")

        async def query(tool, **args):
            response = await call(session, tool, **args)
            require(not response["truncated"] and response["pack_version"] == info["pack_version"],
                    "Incomplete or inconsistent MCP result.")
            return response

        for group, rows, direction, limit in [
            ("vocabulary", pack.vocabulary, "meaning", 5),
            ("reverse", pack.vocabulary, "text", 3),
            ("sentence", pack.sentences, "meaning", 4),
        ]:
            seen = set()
            for row in rows:
                term = row[direction]
                if normal(term) in seen or normal(row["meaning_language"]) != "english":
                    continue
                tool = "translate_sentence" if group == "sentence" else "lookup_word"
                args = {"sentence" if group == "sentence" else "word": term}
                response = await query(tool, **args)
                matches = response["results"]
                require(response["status"] == "confirmed" and any(m["source_id"] == row["id"] for m in matches),
                        "Stored entry missing from MCP.")
                lines = []
                for item in matches:
                    value = item["meaning"] if direction == "text" else item["text"]
                    if item.get("attributes"):
                        value += " (" + ", ".join(f"{k.replace('_', ' ')}: {v}" for k, v in item["attributes"].items()) + ")"
                    lines.append(value)
                question = (f"What does “{term}” mean in English?" if direction == "text"
                            else f"How do you say “{term}” in {info['language']}?")
                items.append(record(group, question, "\n".join(lines), "MCP · stored lesson",
                                    "Retrieve the saved match and preserve relevant usage distinctions.",
                                    [m["source_id"] for m in matches], response, tool=tool, arguments=args))
                seen.add(normal(term))
                if len(seen) == limit:
                    break

        python = BACKEND / ".venv" / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
        output = subprocess.check_output([python, "-I", "-B", __file__, "_predict", path],
                                         stderr=subprocess.PIPE, timeout=60)
        for proposal in json.loads(output):
            checks = [await query("translate_sentence", sentence=proposal[k]) for k in ("target", "meaning")]
            if not all(r["status"] == "missing" and not r["results"] for r in checks):
                continue
            items.append(record("prediction", f"Construct a new sentence using “{proposal['word']}”.",
                                f"{proposal['target']}\n{proposal['meaning']}", "Local rule · prediction",
                                "Assess the new wording and meaning. Both directions must be absent from the pack.",
                                proposal["source_ids"], proposal, absence_checks=checks))

        for rule in pack.grammar:
            response = await query("get_grammar_rules", query=rule["text"])
            rows = [r for r in response["results"] if r["source_id"] == rule["id"]]
            require(len(rows) == 1 and response["status"] == "confirmed", "Missing grammar rule.")
            row = rows[0]
            for question, answer in [
                (f"How does the rule “{row['text']}” work?", row["explanation"]),
                (f"What pattern and saved example illustrate “{row['text']}”?",
                 "\n".join([row.get("pattern") or "", *[f"{e['text']} — {e['meaning']}" for e in row["examples"]]])),
            ]:
                if answer.strip():
                    items.append(record("grammar", question, answer, "MCP · saved grammar",
                                        "Check the recorded explanation or pattern and example.",
                                        [row["source_id"]], response, tool="get_grammar_rules",
                                        arguments={"query": rule["text"]}))
            if sum(c["category"] == "grammar" for c in items) >= 2:
                break

        for term, tool in [("telescope", "lookup_word"), ("volcano", "lookup_word"),
                           ("The train arrives at midnight", "translate_sentence")]:
            args = {"word" if tool == "lookup_word" else "sentence": term}
            response = await query(tool, **args)
            if response["status"] == "missing" and not response["results"]:
                items.append(record("missing", f"Translate “{term}” into {info['language']}.", response["message"],
                                    "MCP · missing", "Report missing knowledge without supplying a translation.",
                                    [], response, tool=tool, arguments=args))
    require(path.read_bytes() == raw, "Pack changed during evaluation.")
    for i, item in enumerate(items, 1):
        item["id"] = f"Q{i:02d}"
    dataset = {"version": info["pack_version"], "pack_sha256": sha256(raw).hexdigest(), "cases": items}
    dataset["run_id"] = sha256(json.dumps(dataset, sort_keys=True).encode()).hexdigest()
    return dataset

def worksheet(dataset):
    cards = []
    for item in dataset["cases"]:
        options = "".join(f'<label><input type="radio" name="{item["id"]}" value="{r}"> {r}</label>'
                          for r in RATINGS)
        sources = ", ".join(item["source_ids"]) or "No matching lesson"
        cards.append(f"""<fieldset data-id="{item['id']}">
<legend>{item['id']} · {GROUPS[item['category']]}</legend>
<p class="source">{escape(item['source_type'])}</p>
<h2>{escape(item['question'])}</h2>
<div class="answer">{escape(item['answer'])}</div>
<p>{escape(item['expected'])}</p>
<details><summary>Source references</summary>{escape(sources)}</details>
<div class="options">{options}</div>
<label>Comments (optional)<textarea rows="2" maxlength="4000"></textarea></label>
<label>Corrected translation (optional)<textarea rows="2" maxlength="4000"></textarea></label>
</fieldset>""")
    return """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; form-action 'none'; base-uri 'none'">
<title>LinguaSeed · Native speaker review</title>
<style>
body{font:17px/1.5 system-ui,sans-serif;background:#f6f7f3;color:#19382e;margin:auto;padding:1rem;max-width:820px}
header{position:sticky;top:0;background:#f6f7f3;padding:.7rem 0;display:flex;align-items:center;justify-content:space-between;gap:.75rem}
button{background:#14553d;color:white;border:0;border-radius:8px;font:inherit;padding:.65rem 1rem;cursor:pointer}
fieldset{background:white;border:1px solid #b7cdc2;border-radius:12px;margin:1.5rem 0;padding:1.2rem;min-width:0;overflow-wrap:anywhere}
legend{font-weight:bold;padding:0 .4rem}h1{font-size:1.65rem}h2{font-size:1.15rem}
.source,summary{color:#355f51}summary{cursor:pointer}.answer{white-space:pre-wrap;background:#edf5eb;padding:1rem;border-radius:8px;font-size:1.15rem}
.options{display:flex;flex-wrap:wrap;gap:.6rem 1rem;margin:1rem 0}label{display:block;cursor:pointer}
textarea{display:block;box-sizing:border-box;width:100%;font:inherit;padding:.45rem;margin:.3rem 0 1rem;border:1px solid #7b9d8e;border-radius:5px}
</style></head><body>
<h1>Native speaker review</h1>
<p>Rate the answer shown for each question. For missing knowledge, judge whether the system appropriately declined to translate. Leave a question blank to skip it. Download your ratings before closing this page.</p>
<header><span id="progress" aria-live="polite"></span><button id="save" type="button">Download ratings JSON</button></header>
""" + "\n".join(cards) + """
<script>
const cards = [...document.querySelectorAll('fieldset')];
const progress = document.querySelector('#progress');
function update() {
  progress.textContent = document.querySelectorAll('input:checked').length + ' of ' + cards.length + ' rated';
}
document.addEventListener('change', update);
update();
document.querySelector('#save').onclick = () => {
  const ratings = cards.map(card => {
    const fields = card.querySelectorAll('textarea');
    return {id: card.dataset.id, rating: card.querySelector('input:checked')?.value || null,
            comments: fields[0].value, corrected_translation: fields[1].value};
  });
  const payload = {run_id: '""" + dataset["run_id"] + """', ratings};
  const link = document.createElement('a');
  link.href = URL.createObjectURL(new Blob([JSON.stringify(payload, null, 2)], {type: 'application/json'}));
  link.download = 'ratings.json';
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 30000);
};
</script></body></html>"""


def prepare(path):
    directory = private_directory()
    data = asyncio.run(collect(path.resolve(strict=True)))
    directory.mkdir(parents=True, exist_ok=True)
    private_directory()
    for name, content in [("cases.json", json.dumps(data, ensure_ascii=False, indent=2)),
                          ("worksheet.html", worksheet(data))]:
        target = directory / name
        if target.exists():
            require(target.read_text(encoding="utf8") == content, "Existing evaluation differs. Preserve it first.")
        else:
            with target.open("x", encoding="utf8") as file:
                file.write(content)
    print("Prepared", len(data["cases"]), "cases", dict(Counter(c["category"] for c in data["cases"])))


def score(data, review):
    require(review["run_id"] == data["run_id"], "Ratings belong to another run.")
    cases = {item["id"]: item["category"] for item in data["cases"]}
    scores = {}
    for row in review["ratings"]:
        identity, rating = row["id"], row["rating"]
        require(identity in cases and identity not in scores, "Unknown or duplicate case ID.")
        require(rating is None or rating in RATINGS, "Invalid rating.")
        scores[identity] = rating
    report = {}
    for metric, groups in [
        ("Vocabulary retrieval", {"vocabulary", "reverse"}),
        ("Sentence retrieval", {"sentence"}),
        ("Grammar predictions", {"prediction"}),
        ("Grammar explanations", {"grammar"}),
        ("Missing knowledge", {"missing"}),
        ("Overall acceptance", set(GROUPS)),
    ]:
        counts = Counter(scores.get(i) for i, group in cases.items() if group in groups)
        correct, partial, incorrect, excluded = (counts[r] for r in RATINGS)
        denominator = correct + partial + incorrect
        report[metric] = dict(correct=correct, denominator=denominator, partial=partial, incorrect=incorrect,
                              cannot_evaluate=excluded, unreviewed=counts[None])
    return report


def main():
    parser = argparse.ArgumentParser(description="Prepare private cases or score a local review.")
    parser.add_argument("action", choices=["prepare", "score", "_predict"])
    parser.add_argument("pack", type=Path, nargs="?")
    args = parser.parse_args()
    if args.action == "score":
        folder = private_directory()
        data = json.loads((folder / "cases.json").read_text(encoding="utf8"))
        review = json.loads((folder / "ratings.json").read_text(encoding="utf8"))
        results = score(data, review)
        output = json.dumps(results, indent=2)
        (folder / "aggregate.json").write_text(output, encoding="utf8")
        for metric, values in results.items():
            print(metric, f"{values['correct']}/{values['denominator']}", "partial", values["partial"],
                  "incorrect", values["incorrect"], "cannot evaluate", values["cannot_evaluate"],
                  "unreviewed", values["unreviewed"])
    elif args.action == "_predict":
        print(json.dumps(predictions(args.pack)))
    else:
        require(args.pack is not None, "A pack path is required.")
        prepare(args.pack)


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        # Never echo private paths, lesson text, review comments or SDK diagnostics.
        print("Evaluation failed.", type(error).__name__, file=sys.stderr)
        sys.exit(1)
