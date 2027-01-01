"""Read-only construction from confirmed, language-scoped records."""
import re
from dataclasses import dataclass
from typing import Literal
from uuid import UUID, uuid4

from pydantic import Field

from ..knowledge.schemas import EntryRead, InputModel, Kind, KnowledgeInput, Text
from ..knowledge.service import normalize
from .provider import Proposal
from .recall import matching_words


class Reference(InputModel):
    entry_id: UUID
    revision: int
    kind: Kind
    text: Text
    detail: str | None = None


class Feedback(InputModel):
    action: Literal["correct", "correction", "alternative", "skip"]
    note: str | None = None
    draft_id: UUID | None = None
    saved_entry: UUID | None = None
    saved_revision: int | None = None
    saved_text: str | None = None


class Prediction(InputModel):
    id: UUID = Field(default_factory=uuid4)
    origin: Literal["retrieved", "rule", "llm", "hypothesis"]
    kind: Kind = Kind.SENTENCES
    content: KnowledgeInput
    references: list[Reference]
    message_index: int = 0
    feedback: list[Feedback] = Field(default_factory=list)


@dataclass(frozen=True)
class Request:
    count: int = 1
    meaning: str | None = None
    gender: str | None = None
    subject: str | None = None
    words: tuple[str, ...] = ()
    context: str | None = None


def direct_request(text: str, language_name: str) -> Request | None:
    """Only literal commands qualify for an offline shortcut."""
    query = normalize(text).rstrip("?.!")
    match = re.fullmatch(r"(?:translate|how do you say) (.+)", query)
    if match:
        meaning = match[1].removesuffix(" in " + normalize(language_name)).strip(" '“”\"")
        if meaning:
            return Request(meaning=meaning)
    match = re.fullmatch(r"(?:create|generate|make) (\d{1,3}|a|one|two|three|four|five|six|seven|eight|nine|ten) "
                         r"(?:new )?sentences?(?: using what i taught you| from my lessons)?", query)
    if match:
        numbers = ("a", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten")
        return Request(count=max(1, int(match[1]) if match[1].isdigit() else numbers.index(match[1])))
    return None


def ref(entry: EntryRead) -> Reference:
    r = entry.revision
    return Reference(entry_id=entry.id, revision=r.number, kind=entry.kind, text=r.text,
                     detail=r.pattern or r.explanation if entry.kind == Kind.GRAMMAR else r.meaning)


def key(text: str) -> str:
    return normalize(text).rstrip("?.!")


def matches_gender(data: KnowledgeInput, request: Request) -> bool:
    if request.context and normalize(request.context) != normalize(data.context):
        return False
    return all(not value or normalize(data.attributes.get(field)) == normalize(value)
               for field, value in (("speaker_gender", request.gender), ("subject_gender", request.subject)))


def contains_words(text: str, words: tuple[str, ...]) -> bool:
    return all(re.search(r"(?<!\w)" + re.escape(normalize(word)) + r"(?!\w)", normalize(text)) for word in words)


def retrieved(entries: list[EntryRead], request: Request) -> list[Prediction]:
    results = []
    for entry in entries:
        r = entry.revision
        if entry.kind == Kind.GRAMMAR or normalize(r.meaning_language) != "english":
            continue
        if not request.meaning and entry.kind != Kind.SENTENCES:
            continue
        if not matches_gender(r, request) or not contains_words(r.text, request.words):
            continue
        if request.meaning and key(request.meaning) not in map(key, [r.meaning, *r.additional_meanings]):
            continue
        content = KnowledgeInput.model_validate(r.model_dump(include=set(KnowledgeInput.model_fields) - {"source"}))
        results.append(Prediction(origin="retrieved", kind=entry.kind, content=content, references=[ref(entry)]))
    return results


def split_pattern(pattern: str) -> tuple[str, str, str] | None:
    """Recognize exactly one typed slot, with plain literal text either side."""
    plain = re.sub(r"\s*\+\s*", " ", pattern.strip())
    match = re.fullmatch(r"([^{}\[\]]*)\[(noun|verb|adjective)\]([^{}\[\]]*)", plain, re.I)
    if not match or not (match[1].strip() or match[3].strip()):
        return None
    return match[1], match[2].lower(), match[3]


def replace_word(sentence: str, word: str, slot: str) -> str | None:
    matches = list(re.finditer(r"(?<!\w)" + re.escape(word.strip()) + r"(?!\w)", sentence, re.I))
    if len(matches) == 1:
        start, end = matches[0].span()
        return sentence[:start] + f"[{slot}]" + sentence[end:]
    return None


def template(rule: EntryRead, entries: list[EntryRead]):
    r = rule.revision
    if not r.pattern or r.exceptions or normalize(r.meaning_language) != "english":
        return
    parts = split_pattern(r.pattern)
    if not parts:
        return
    left, slot, right = parts
    words = [e for e in entries if e.kind == Kind.VOCABULARY and e.revision.script == r.script
             and normalize(e.revision.category) == slot and normalize(e.revision.meaning_language) == "english"
             and not e.revision.dialect and not e.revision.attributes and not e.revision.context]
    if r.meaning:
        english = split_pattern(r.meaning)
        if english and english[1] == slot:
            return left, right, slot, english[0] + f"[{slot}]" + english[2], words, [ref(rule)]
    # A bilingual anchor is usable only if its target exactly matches the confirmed pattern.
    anchors = [(e.text, e.meaning, rule) for e in r.examples if e.script == r.script]
    anchors.extend((e.revision.text, e.revision.meaning, e) for e in entries
                   if e.kind == Kind.SENTENCES and e.revision.script == r.script
                   and normalize(e.revision.meaning_language) == "english" and not e.revision.context
                   and not e.revision.dialect and not e.revision.formality
                   and all(r.attributes.get(k) == v for k, v in e.revision.attributes.items()))
    for target, gloss, source in anchors:
        for word in words:
            if key(left + word.revision.text + right) != key(target):
                continue
            english = replace_word(gloss, word.revision.meaning, slot)
            if english:
                refs = [ref(rule)] if source == rule else [ref(rule), ref(source)]
                refs[0].detail = f"{r.pattern} · {target} — {gloss}"
                return left, right, slot, english, words, [*refs, ref(word)]


def construct(entries: list[EntryRead], request: Request) -> list[Prediction]:
    results = []
    for rule in entries:
        if rule.kind != Kind.GRAMMAR or not matches_gender(rule.revision, request):
            continue
        parts = template(rule, entries)
        if not parts:
            continue
        left, right, slot, english, words, refs = parts
        for word in words:
            w = word.revision
            meaning = re.sub(r"\[" + slot + r"\]", lambda _: w.meaning, english, flags=re.I)
            target = (left + w.text + right).strip()
            if not contains_words(target, request.words):
                continue
            if request.meaning and key(request.meaning) != key(meaning):
                continue
            if len(meaning) > 2000 or len(target) > 2000:
                continue
            content = KnowledgeInput(text=target, meaning=meaning, script=w.script,
                                     attributes=rule.revision.attributes, context=rule.revision.context,
                                     dialect=rule.revision.dialect, formality=rule.revision.formality)
            supporting = refs if any(item.entry_id == word.id for item in refs) else [*refs, ref(word)]
            results.append(Prediction(origin="rule", content=content, references=supporting))
    return results


def tokens(text: str) -> set[str]:
    return set(re.findall(r"[^\s.,!?;:+\[\]()]+", normalize(text)))


def grounded(proposal: Proposal, known: list[EntryRead], request: Request) -> Prediction | None:
    if any(i < 0 or i >= len(known) for i in proposal.references):
        return None
    sources = [known[i] for i in dict.fromkeys(proposal.references)]
    scripts = {e.revision.script for e in sources}
    if len(scripts) != 1 or any(e.revision.exceptions for e in sources):
        return None
    if not any(e.kind == Kind.SENTENCES or (e.kind == Kind.GRAMMAR and
               (e.revision.pattern or e.revision.examples)) for e in sources):
        return None
    if not contains_words(proposal.text, request.words):
        return None
    if request.meaning and key(request.meaning) != key(proposal.meaning):
        return None
    target, gloss, attributes, contexts = set(), set(), {}, set()
    for entry in sources:
        r = entry.revision
        if normalize(r.meaning_language) != "english" or r.dialect:
            return None
        if r.context:
            contexts.add(r.context)
        if len(contexts) > 1:
            return None
        for field, value in r.attributes.items():
            if field in attributes and attributes[field] != value:
                return None
            attributes[field] = value
        target.update(tokens(re.sub(r"\[[^\]]+\]", "", r.pattern or "") if entry.kind == Kind.GRAMMAR else r.text))
        gloss.update(tokens(re.sub(r"\[[^\]]+\]", "", r.meaning or "")))
        for example in r.examples:
            if example.script == r.script:
                target.update(tokens(example.text))
                gloss.update(tokens(example.meaning))
    target_words, gloss_words = tokens(proposal.text), tokens(proposal.meaning)
    if not target_words or not gloss_words or not target_words <= target or not gloss_words <= gloss:
        return None
    content = KnowledgeInput(text=proposal.text, meaning=proposal.meaning, script=scripts.pop(),
                             attributes=attributes, context=next(iter(contexts), None))
    if not matches_gender(content, request):
        return None
    return Prediction(origin="llm", content=content, references=[ref(entry) for entry in sources])


def generate(request: Request, entries: list[EntryRead], known: list[EntryRead],
             proposals: list[Proposal], previous: list[Prediction], question: str | None = None,
             *, excluded: tuple[str, ...] = ()):
    limit = min(request.count, 20)
    exact = retrieved(entries, request)
    if request.meaning and exact:
        return exact, "I found this in your confirmed lessons."
    results = []
    seen = {key(e.revision.text) for e in entries if e.kind == Kind.SENTENCES}
    meanings = {key(e.revision.meaning) for e in entries if e.kind == Kind.SENTENCES}
    if not request.meaning:
        seen.update(key(p.content.text) for p in previous)
        seen.update(key(text) for text in excluded)
    candidates = [grounded(p, known, request) for p in proposals]
    candidates.extend(construct(entries, request))

    # Prefer a different construction before reusing any template. The model's
    # proposed order breaks ties, while the server verifies every constraint.
    families = {}
    for item in candidates:
        if not item or key(item.content.text) in seen or key(item.content.meaning) in meanings:
            continue
        grammar = next((s.entry_id for s in item.references if s.kind == Kind.GRAMMAR), None)
        family = grammar or tuple(s.entry_id for s in item.references if s.kind == Kind.SENTENCES)
        families.setdefault(family, []).append(item)
    while families and len(results) < limit:
        for family, group in list(families.items()):
            while group:
                item = group.pop(0)
                if key(item.content.text) not in seen and key(item.content.meaning) not in meanings:
                    results.append(item)
                    seen.add(key(item.content.text))
                    meanings.add(key(item.content.meaning))
                    break
            if not group:
                del families[family]
            if len(results) >= limit:
                break
    new = len(results)
    for item in exact:
        if len(results) >= limit:
            break
        if not any(key(p.content.text) == key(item.content.text) for p in results):
            results.append(item)
    if request.meaning:
        message = "Here’s a possible translation for you to check." if results else (
            "I don’t have enough confirmed material for that translation. Could you teach me a matching example?"
        )
    elif new >= request.count:
        message = f"Here are {len(results)} new sentences to check." if len(results) > 1 else "Here’s a sentence to check."
    else:
        message = f"I found {new} of the {request.count} new sentences you asked for." if new else ""
        if request.words:
            words = ", ".join(request.words)
            known_word = len(request.words) == 1 and bool(matching_words(entries, words))
            if not new:
                message = (f"I know “{words}”, but I need an example to understand how to use it in a sentence."
                           if known_word else f"I need a confirmed example showing how to use “{words}”.")
            if not results:
                relevant = (question and question.endswith("?") and question.count("?") == 1
                            and contains_words(question, request.words))
                message += " " + (question if relevant else f"Could you share a sentence with “{words}” and its meaning?")
        elif not new:
            message = "I need a confirmed pattern with a bilingual example to build a new sentence."
        else:
            message += " More matching words or another confirmed pattern would help."
        if len(results) > new:
            message += " I’ve included confirmed examples from your lessons."
    if request.count > 20:
        message += " I can show up to 20 results per turn."
    return results, message


def hypotheses(entries: list[EntryRead]) -> list[Prediction]:
    """Suggest a slot only when two separate confirmed sentences align on both sides."""
    sentences = [e for e in entries if e.kind == Kind.SENTENCES and normalize(e.revision.meaning_language) == "english"]
    patterns = {}
    for sentence in sentences:
        r = sentence.revision
        for word in entries:
            w = word.revision
            if (word.kind != Kind.VOCABULARY or normalize(w.category) != "noun" or w.script != r.script
                    or normalize(w.meaning_language) != "english"):
                continue
            target = replace_word(r.text, w.text, "noun")
            gloss = replace_word(r.meaning, w.meaning, "noun")
            if not target or not gloss or not split_pattern(target):
                continue
            identity = (key(target), key(gloss), r.script, tuple(sorted(r.attributes.items())), r.context)
            patterns.setdefault(identity, []).append((sentence, word, target, gloss))
    result = []
    for examples in patterns.values():
        first, noun, target, gloss = examples[0]
        second = next((item for item in examples if item[0].id != first.id and item[1].id != noun.id), None)
        if not second:
            continue
        if any(e.kind == Kind.GRAMMAR and e.revision.pattern and
               key(re.sub(r"\s*\+\s*", " ", e.revision.pattern)) == key(target) for e in entries):
            continue
        content = KnowledgeInput(text="Possible noun pattern", script=first.revision.script, pattern=target,
                                 meaning=gloss, explanation="A noun may fit in this position.", category="Word order",
                                 attributes=first.revision.attributes, context=first.revision.context)
        result.append(Prediction(origin="hypothesis", kind=Kind.GRAMMAR, content=content,
                                 references=[ref(first), ref(noun), ref(second[0]), ref(second[1])]))
    return result[:5]
