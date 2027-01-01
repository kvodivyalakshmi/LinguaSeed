"""Propose aligned sentence frames without assigning an unverified word class."""
import hashlib
from collections import defaultdict

from fastapi import APIRouter, HTTPException
from pydantic import Field, StrictBool

from .conversation.prediction import ref
from .knowledge.api import Workspace
from .knowledge.repository import KnowledgeConflict
from .knowledge.schemas import InputModel, Kind, KnowledgeInput, Short, Text
from .knowledge.service import InvalidContribution, KnowledgeService, normalize
from .packs.api import begin_write

router = APIRouter(prefix="/api/languages/{language_id}/discovery", tags=["Grammar discovery"])


def frames(text):
    words = text.split()
    if len(text) > 256 or not 2 <= len(words) <= 16 or any("[" in word or "]" in word for word in words):
        return
    for i, word in enumerate(words):
        yield " ".join([*words[:i], "[term]", *words[i + 1:]]), word


def canonical(pattern):
    return normalize(pattern.replace("+", " "))


def discover(entries):
    groups = defaultdict(list)
    saved = {(e.revision.script, canonical(e.revision.pattern)) for e in entries
             if e.kind == Kind.GRAMMAR and e.revision.pattern}
    words = {(e.revision.script, normalize(e.revision.text), normalize(e.revision.meaning)):
             normalize(e.revision.category) for e in entries if e.kind == Kind.VOCABULARY
             and normalize(e.revision.meaning_language) == "english"}
    sentences = [e for e in entries if e.kind == Kind.SENTENCES and
                 normalize(e.revision.meaning_language) == "english"]
    # Limit candidate expansion and keep each group within one script and usage context.
    for entry in sentences[:150]:
        r = entry.revision
        scope = (r.script, r.context, r.dialect, r.formality, tuple(sorted(r.attributes.items())))
        glosses = list(frames(r.meaning))
        for pattern, native in frames(r.text):
            for gloss, english in glosses:
                groups[scope, normalize(pattern), normalize(gloss)].append(
                    (entry, pattern, gloss, native, english))
    result = []
    for (scope, _, _), matches in groups.items():
        if len(matches) < 2:
            continue
        pairs = {(normalize(native), normalize(english)) for _, _, _, native, english in matches}
        if len({a for a, _ in pairs}) < 2 or len({b for _, b in pairs}) < 2:
            continue
        if len(pairs) != len({a for a, _ in pairs}) or len(pairs) != len({b for _, b in pairs}):
            continue
        script = scope[0]
        categories = {words.get((script, a, b)) for a, b in pairs}
        slot = next(iter(categories)) if len(categories) == 1 else None
        if slot not in ("noun", "verb", "adjective"):
            slot = "term"
        pattern = matches[0][1].replace("[term]", f"[{slot}]")
        gloss = matches[0][2].replace("[term]", f"[{slot}]")
        if (script, canonical(pattern)) in saved:
            continue
        refs = [ref(item[0]) for item in matches]
        evidence = "|".join(f"{r.entry_id}:{r.revision}" for r in refs)
        digest = hashlib.sha256(f"{pattern}|{gloss}|{evidence}".encode()).hexdigest()
        result.append({
            "id": digest, "script": script, "pattern": pattern, "meaning": gloss, "slot": slot,
            "explanation": f"These examples keep the same wording around the changing {slot}. "
                           f"The corresponding English word changes in the same set of examples.",
            "examples": [{"reference": source, "native": item[3], "english": item[4]}
                         for source, item in zip(refs, matches)],
        })
        if len(result) == 10:
            break
    return result


@router.get("")
def suggestions(workspace: Workspace):
    language, repository = workspace
    return discover(KnowledgeService(repository).eligible_for_ai(language.id))


class Review(InputModel):
    id: str = Field(pattern=r"^[a-f0-9]{64}$")
    title: Short
    pattern: Text
    meaning: Text
    explanation: Text
    confirmed: StrictBool


@router.post("", status_code=201)
def accept(workspace: Workspace, review: Review):
    if not review.confirmed:
        raise HTTPException(422, "Confirm the rule as a speaker before saving.")
    language, repository = workspace
    begin_write(repository.session)
    entries = KnowledgeService(repository).eligible_for_ai(language.id)
    candidate = next((item for item in discover(entries) if item["id"] == review.id), None)
    if not candidate:
        raise HTTPException(409, "The supporting lessons changed or the rule already exists. Review again.")
    script = candidate["script"]
    if any(entry.kind == Kind.GRAMMAR and entry.revision.script == script and
           canonical(entry.revision.pattern or "") == canonical(review.pattern)
           for entry in entries):
        raise HTTPException(409, "This pattern is already saved.")
    source = candidate["examples"][0]["reference"]
    original = next(e.revision for e in entries if e.id == source.entry_id)
    data = KnowledgeInput(text=review.title, pattern=review.pattern, meaning=review.meaning,
                          explanation=review.explanation, category="Word order", script=script,
                          context=original.context, dialect=original.dialect, formality=original.formality,
                          attributes=original.attributes, source={"source_name": "Grammar discovery"},
                          examples=[{"text": item["reference"].text, "meaning": item["reference"].detail,
                                     "script": script} for item in candidate["examples"][:20]])
    try:
        return KnowledgeService(repository, source_type="grammar_discovery").create(language, Kind.GRAMMAR, data)
    except (KnowledgeConflict, InvalidContribution):
        raise HTTPException(409, "The rule could not be saved. Review its wording and existing rules.") from None
