import json
import re
from typing import Literal
from uuid import UUID, uuid4

from pydantic import Field, ValidationError, model_validator

from ..knowledge.schemas import EntryRead, InputModel, Kind, KnowledgeInput, Short, Text
from ..knowledge.service import InvalidContribution, KnowledgeService, fingerprint, normalize
from ..models import Language
from .provider import Extraction, Provider, ProviderError, TurnResult
from .recall import lookup, recall, summary
from .feedback import Action, chosen, correction_target, revised
from .prediction import Feedback, Prediction, Request, direct_request, generate, hypotheses, retrieved, contains_words


class Message(InputModel):
    role: Literal["user", "assistant"]
    text: str


class Draft(InputModel):
    id: UUID = Field(default_factory=uuid4)
    kind: Kind
    content: KnowledgeInput
    entry_id: UUID | None = None
    expected_revision: int | None = None


class Pending(InputModel):
    lesson: Extraction
    field: str
    question: str


class State(InputModel):
    messages: list[Message] = Field(default_factory=list)
    drafts: list[Draft] = Field(default_factory=list)
    pending: list[Pending] = Field(default_factory=list)
    requested_meaning: Short | None = None
    last_word: Text | None = None
    last_question: str | None = None
    intent: str | None = None
    predictions: list[Prediction] = Field(default_factory=list)
    focus: UUID | None = None
    topic: str | None = None
    origin: Literal["llm", "retrieval", "rules", "fallback"] | None = None
    goal: Request | None = None
    objective: str | None = None
    entities: list[str] = Field(default_factory=list)

    @model_validator(mode="before")
    @classmethod
    def previous_state(cls, data):
        # Stage 03B stored a single draft or partial lesson in the same JSON column.
        if isinstance(data, dict) and "draft" in data:
            data = dict(data)
            draft = data.pop("draft")
            partial = data.pop("partial", None)
            missing = data.pop("missing", [])
            if draft and "drafts" not in data:
                data["drafts"] = [{"id": UUID(int=0), **draft}]
            if partial and missing and "pending" not in data:
                question = data["messages"][-1]["text"] if data.get("messages") else ""
                data["pending"] = [{"lesson": partial, "field": missing[0], "question": question}]
        return data

    def public(self):
        payload = self.model_dump(mode="json")
        # Keep the single-card API usable for existing clients.
        return {**payload, "draft": payload["drafts"][0] if self.drafts else None,
                "partial": payload["pending"][0]["lesson"] if self.pending else None,
                "missing": [item.field for item in self.pending]}


def relevant(entries: list[EntryRead], query: str) -> list[EntryRead]:
    words = set(re.findall(r"\w+", normalize(query)))
    ranked = []
    for entry in entries:
        revision = entry.revision
        forms = [revision.text, *(v.text for v in revision.variants)]
        terms = [*forms, revision.meaning, *revision.additional_meanings, revision.category]
        overlap = words.intersection(re.findall(r"\w+", normalize(" ".join(filter(None, terms)))))
        if overlap:
            exact = any(normalize(form) in normalize(query) for form in forms)
            ranked.append((int(exact), len(overlap), entry))
    ranked.sort(key=lambda match: match[:2], reverse=True)
    return [entry for _, _, entry in ranked]


def excerpt(entry: EntryRead) -> dict:
    revision = entry.revision
    return {
        "kind": entry.kind, "text": revision.text[:400], "script": revision.script,
        "meaning": revision.meaning[:300] if revision.meaning else None, "category": revision.category,
        "context": revision.context[:200] if revision.context else None,
        "explanation": revision.explanation[:300] if revision.explanation else None,
        "variants": [v.text[:120] for v in revision.variants[:3]],
        "pattern": revision.pattern, "exceptions": revision.exceptions,
        "attributes": revision.attributes, "meaning_language": revision.meaning_language,
        "formality": revision.formality, "dialect": revision.dialect,
        "examples": [e.model_dump() for e in revision.examples[:3]],
    }


def same_lesson(entry: EntryRead, kind: Kind, data: KnowledgeInput) -> bool:
    if entry.kind != kind:
        return False
    previous = entry.revision
    if fingerprint(previous, kind) == fingerprint(data, kind):
        return True
    if kind == Kind.GRAMMAR or previous.script != data.script:
        return False
    forms = [previous.text, *(v.text for v in previous.variants)]
    meanings = [previous.meaning, *previous.additional_meanings]
    return (
        normalize(data.text) in map(normalize, forms)
        and normalize(data.meaning) in map(normalize, meanings)
        and all(not getattr(data, key) or normalize(getattr(data, key)) == normalize(getattr(previous, key))
                for key in ("category", "context", "dialect", "formality"))
        and all(previous.attributes.get(k) == v for k, v in data.attributes.items())
    )


def ask(state: State, question: str):
    state.messages.append(Message(role="assistant", text=question))
    if question.endswith("?"):
        state.last_question = question


def known_pair(language: Language, text: str, entries: list[EntryRead]) -> EntryRead | None:
    """Match complete, simple statements only. Leave qualifications and corrections to extraction."""
    statement = normalize(text).removesuffix(".").strip()
    prefix = f"in {normalize(language.name)}"
    if statement.startswith(prefix + " ") or statement.startswith(prefix + ","):
        statement = statement[len(prefix):].lstrip(", ")
    matches = []
    for entry in entries:
        revision = entry.revision
        if entry.kind != Kind.VOCABULARY or not revision.meaning:
            continue
        word, meaning = normalize(revision.text), normalize(revision.meaning)
        if statement in (f"{word} means {meaning}", f"{word} = {meaning}", f"{word}={meaning}",
                         f"we call {meaning} {word}"):
            matches.append(entry)
    return matches[0] if len(matches) == 1 else None


def acknowledge(state: State, entry: EntryRead):
    if entry.kind == Kind.VOCABULARY:
        state.last_word = entry.revision.text
        revision = entry.revision
        reply = (f"I already know that {revision.text} means {revision.meaning}. "
                 "Would you like to teach me another word?")
        ask(state, reply)
        return
    ask(state, "I already have that lesson in my notes. Is there a different usage you’d like to teach me?")


def candidate(language: Language, text: str, lesson: Extraction, previous: Extraction | None,
              entries: list[EntryRead], known: list[EntryRead], requested_meaning: str | None = None):
    def clarify(field: str, question: str):
        return Pending(lesson=lesson, field=field, question=question)

    if previous:
        # A short answer may contain only the missing field.
        for key in ("text", "meaning", "script", "category", "explanation", "context", "formality",
                    "variants", "examples", "attributes"):
            if not getattr(lesson, key):
                setattr(lesson, key, getattr(previous, key))

    target = None
    if lesson.correction_index is not None:
        index = lesson.correction_index
        if not 0 <= index < len(known) or known[index].kind != lesson.kind:
            return clarify("entry", "Which saved entry would you like to correct?")
        target = known[index]

    # Only accept exact speaker excerpts, including combining characters and case.
    # Previously saved material can be retained when revising that particular entry.
    evidence = [text]
    if requested_meaning:
        evidence.append(requested_meaning)
    if target:
        evidence.extend([target.revision.text, target.revision.meaning or ""])
        evidence.extend(form.text for form in [*target.revision.variants, *target.revision.examples])
        evidence.extend(form.meaning or "" for form in [*target.revision.variants, *target.revision.examples])
    if previous and previous.kind == lesson.kind:
        evidence.extend([previous.text or "", previous.meaning or ""])
        evidence.extend(form.text for form in [*previous.variants, *previous.examples])
        evidence.extend(form.meaning or "" for form in [*previous.variants, *previous.examples])
    for field in ("text", "meaning"):
        value = getattr(lesson, field)
        if value and not any(value in message for message in evidence):
            setattr(lesson, field, None)

    for form in [*lesson.variants, *lesson.examples]:
        if form.meaning and not any(form.meaning in message for message in evidence):
            form.meaning = None
    invalid_form = any(
        not any(form.text in message for message in evidence)
        for form in [*lesson.variants, *lesson.examples]
    )
    if invalid_form:
        lesson.variants = []
        lesson.examples = []
    if target and not any([lesson.text, lesson.meaning, lesson.category, lesson.explanation,
                           lesson.context, lesson.formality, lesson.variants, lesson.examples, lesson.attributes]):
        return clarify("correction", "What would you like to change in that entry?")
    if not (lesson.text or target):
        question = "What title would you give this rule?" if lesson.kind == Kind.GRAMMAR else (
            "How do you write that in your language?"
        )
        return clarify("text", question)
    if not target:
        if lesson.kind == Kind.GRAMMAR:
            if not lesson.explanation:
                return clarify("explanation", "How would you explain this rule?")
            if not lesson.category:
                return clarify("category", "Which grammar topic does this rule cover?")
        elif not lesson.meaning:
            return clarify("meaning", "What does that mean in English?")
        if not lesson.script and len(language.scripts) == 1:
            lesson.script = language.scripts[0]
        if not lesson.script and lesson.kind == Kind.VOCABULARY and not (
            lesson.category or lesson.context or lesson.formality or lesson.attributes
            or lesson.variants or lesson.examples or lesson.explanation
        ):
            matches = [entry for entry in entries if entry.kind == Kind.VOCABULARY
                       and normalize(entry.revision.text) == normalize(lesson.text)
                       and normalize(entry.revision.meaning) == normalize(lesson.meaning)]
            if len(matches) == 1:
                return matches[0]
        if normalize(lesson.script) not in map(normalize, language.scripts):
            return clarify("script", "Which writing script did you use? " + ", ".join(language.scripts))

    if invalid_form:
        return clarify("form", "Could you write the alternative or example exactly as you use it?")
    if any(not ex.meaning or not any(ex.meaning in message for message in evidence) for ex in lesson.examples):
        return clarify("example_meaning", "What does the example mean in English?")

    fields = lesson.model_dump(exclude_none=True, exclude={"kind", "correction_index", "follow_up", "attributes"})
    attributes = {item.key: item.value for item in lesson.attributes}
    if len(attributes) != len(lesson.attributes):
        raise ProviderError(502, "The response repeated a grammar attribute. Please try again.")
    if target:
        old = target.revision.model_dump(include=set(KnowledgeInput.model_fields) - {"source"})
        for key in ("variants", "examples"):
            fields[key] = old[key] + [item for item in fields[key] if item not in old[key]]
        attributes = {**old.pop("attributes"), **attributes}
        fields = {**old, **fields}
    try:
        data = KnowledgeService.validate(language, lesson.kind, KnowledgeInput(**fields, attributes=attributes))
    except ValidationError:
        raise ProviderError(502, "The lesson could not be read. Please try again.") from None
    except InvalidContribution as error:
        return clarify("form", f"{error} Could you clarify the form?")

    if target and data.model_dump(exclude={"source"}) == target.revision.model_dump(
        include=set(KnowledgeInput.model_fields) - {"source"}
    ):
        return target
    if not target:
        match = next((entry for entry in entries if same_lesson(entry, lesson.kind, data)), None)
        if match:
            return match
    return Draft(
        kind=lesson.kind, content=data, entry_id=target.id if target else None,
        expected_revision=target.revision.number if target else None,
    )


def safe_reply(result: TurnResult, state: State) -> str | None:
    reply = result.reply
    if not reply or reply.count("?") > 1:
        return None
    # Translation claims and save receipts come from confirmed records or writes only.
    if re.search(r"\b(?:means|translates? to|equivalent to|(?:i|we)(?: have|’ve|'ve)? (?:saved|confirmed|deleted))\b|[=→]", reply, re.I):
        return None
    if reply.endswith("?") and normalize(reply) == normalize(state.last_question):
        return None
    if any(item.meaning for item in result.candidates) and re.search(
        r"what (?:does .* mean|is (?:the|its) meaning)|in english\?", reply, re.I
    ):
        return None
    return reply


def follow_up(state: State, reply: str | None, new_count: int, duplicates: int):
    parts = []
    if duplicates:
        parts.append(f"{duplicates} already known.")
    if len(state.pending) > 1 or (state.pending and new_count):
        parts.append(f"{len(state.pending)} need clarification.")
    if state.pending:
        active = state.pending[0]
        question = active.question
        if active.lesson.text and active.field in ("meaning", "script", "explanation", "category"):
            question = f"For “{active.lesson.text}” — {question}"
        if reply and reply.endswith("?") and active.field in normalize(reply) and not new_count:
            question = reply
        elif reply and "?" not in reply:
            parts.append(reply)
        parts.append(question)
    elif reply:
        parts.append(reply)
    elif new_count:
        parts.append("Thanks for the lesson. Please check the drafts before saving." if len(state.drafts) > 1
                     else "Thanks for the lesson. Please check the draft before saving.")
    else:
        parts.append("I’m listening. Tell me a little more about what you’d like to share.")
    ask(state, " ".join(parts))


def short_answer(state: State, text: str, language: Language) -> TurnResult | None:
    """Bind a bare answer to an explicit open question, preserving the speaker's exact text."""
    answer = text.strip()
    if (state.requested_meaning and re.fullmatch(r"[^\s,;:=?!]+", answer)
            and normalize(answer).rstrip(".") not in {"hi", "hello", "hey", "yes", "no", "thanks", "cancel",
                                                      "confirm", "save", "stop", "okay", "ok", "bye"}):
        return TurnResult(intent="answer", candidates=[
            Extraction(kind=Kind.VOCABULARY, text=answer, meaning=state.requested_meaning)
        ])
    if state.pending and state.pending[0].field == "script":
        script = next((item for item in language.scripts if normalize(item) == normalize(answer)), None)
        if script:
            return TurnResult(intent="answer", candidates=[Extraction(kind=state.pending[0].lesson.kind, script=script)])
    return None


def apply_feedback(state: State, prediction: Prediction, action: Action, note: str | None,
                   entries: list[EntryRead]):
    state.intent = "feedback"
    state.origin = "rules"
    state.focus = None
    event = Feedback(action=action, note=note)
    prediction.feedback.append(event)
    if action == "skip":
        ask(state, "I’ll skip this one.")
        return
    data = revised(prediction, action, note)
    if not data:
        state.focus = prediction.id
        if action == "alternative":
            ask(state, "What other spelling or expression would you use?")
        else:
            ask(state, "How would you write the corrected version?")
        return
    target = correction_target(prediction, entries)
    if prediction.origin == "retrieved" and not target:
        ask(state, "This entry has changed. Please look it up again before correcting it.")
        return
    if target and data == prediction.content:
        ask(state, "This version is already in your confirmed lessons.")
        return
    if any(f.draft_id and any(d.id == f.draft_id for d in state.drafts) for f in prediction.feedback):
        ask(state, "There’s already a review card for this suggestion. You can edit it there.")
        return
    draft = Draft(kind=prediction.kind, content=data, entry_id=target.id if target else None,
                  expected_revision=target.revision.number if target else None)
    state.drafts.append(draft)
    event.draft_id = draft.id
    ask(state, "Thanks for checking. Review the wording and meaning before saving.")


def present(state: State, predictions: list[Prediction], reply: str):
    state.focus = None
    if predictions:
        state.origin = {"rule": "rules", "retrieved": "retrieval", "llm": "llm",
                        "hypothesis": "rules"}[predictions[0].origin]
    else:
        state.origin = "fallback"
    for prediction in predictions:
        prediction.message_index = len(state.messages)
    state.predictions.extend(predictions)
    ask(state, reply)


def context_for(state: State, language: Language, entries: list[EntryRead], text: str):
    earlier = state.messages[:-1]
    query = " ".join([text, state.topic or "", *(m.text[:250] for m in earlier[-6:] if m.role == "user")])
    ranked = relevant(entries, query)
    known, excerpts = [], []
    budget = 12000
    for entry in [*ranked, *(item for item in entries if item not in ranked)]:
        item = excerpt(entry)
        size = len(json.dumps(item, ensure_ascii=False).encode("utf8"))
        if size <= budget:
            known.append(entry)
            excerpts.append(item)
            budget -= size
    active = state.pending[0] if state.pending else None
    recent = [{"role": m.role, "text": m.text[:500]} for m in earlier[-10:]]
    partial = active.lesson.model_dump(mode="json") if active else None
    if partial and len(json.dumps(partial, ensure_ascii=False).encode("utf8")) > 3000:
        partial = {k: partial[k] for k in ("kind", "text", "meaning", "script")}
    recent_predictions = []
    for prediction in state.predictions[-5:]:
        event = next((f for f in reversed(prediction.feedback) if f.saved_entry), None)
        recent_predictions.append({
            "text": prediction.content.text[:200], "meaning": (prediction.content.meaning or "")[:200],
            "origin": prediction.origin, "attributes": {k: v for k, v in list(prediction.content.attributes.items())[:6]},
            "references": [known.index(e) for e in known for ref in prediction.references
                           if e.id == ref.entry_id and e.revision.number == ref.revision],
            "feedback": prediction.feedback[-1].action if prediction.feedback else None,
            "confirmed_correction": event.saved_text[:200] if event and event.saved_text else None,
            "focused": prediction.id == state.focus,
        })
    context = {
        "language": language.name, "scripts": language.scripts, "known": excerpts, "recent": recent,
        "topic": state.topic, "active_draft": partial,
        "missing_field": active.field if active else None,
        "last_question": (state.last_question or "")[:500], "requested_meaning": state.requested_meaning,
        "drafts": [{"kind": d.kind, "text": d.content.text[:200], "meaning": (d.content.meaning or "")[:200]}
                   for d in state.drafts[-4:]],
        "recent_predictions": recent_predictions,
        "goal": state.model_dump(include={"goal"}, mode="json")["goal"],
        "objective": state.objective, "entities": state.entities,
        "last_word": (state.last_word or "")[:200],
        "message": text,
    }
    return known, context


def explain(state: State, result: TurnResult, known: list[EntryRead], text: str):
    """Explain from the selected card's immutable references, never from uncited prose."""
    recent = state.predictions[-5:]
    index = result.prediction_index
    if index is None and recent:
        index = len(recent) - 1
    if index is None or not 0 <= index < len(recent):
        state.origin = "fallback"
        ask(state, "Which sentence would you like me to explain?")
        return
    prediction = recent[index]
    cited = {(known[i].id, known[i].revision.number) for i in result.support if 0 <= i < len(known)}
    refs = sorted(prediction.references, key=lambda ref: (ref.entry_id, ref.revision) not in cited)
    if prediction.origin == "retrieved":
        reason = "I used the wording from your confirmed lesson."
    elif prediction.origin == "rule":
        reason = "I filled a slot in your confirmed pattern."
    elif prediction.origin == "hypothesis":
        reason = "I noticed a similarity between examples. This is only a hypothesis."
    else:
        reason = "I inferred a possible combination from your lessons. The construction is still a guess."
    evidence = [f"{ref.text} — {ref.detail}" if ref.detail else ref.text for ref in refs]
    parts = [f"“{prediction.content.text}”", reason, *evidence]
    for ref in refs:
        if ref.kind == Kind.GRAMMAR:
            rule = next((e.revision for e in known if e.id == ref.entry_id and e.revision.number == ref.revision), None)
            if rule and rule.explanation and rule.explanation != ref.detail:
                parts.append(rule.explanation)
    alternatives = [word for word in result.entities if contains_words(text, (word,))
                    and not contains_words(prediction.content.text, (word,))]
    if alternatives:
        alternative = alternatives[-1]
        parts.append(f"Those sources don’t establish whether “{alternative}” would work instead.")
        parts.append(result.question if result.question and result.question.count("?") == 1
                     else f"When would you use “{alternative}”?")
    elif prediction.origin in ("llm", "hypothesis"):
        parts.append("Does that fit how you use it?")
    state.origin = "retrieval"
    ask(state, "\n".join(parts))


def respond_to_request(state: State, result: TurnResult, entries: list[EntryRead],
                       known: list[EntryRead], text: str):
    recent = state.predictions[-5:]
    index = result.prediction_index if result.prediction_index is not None else len(recent) - 1
    previous = recent[index] if 0 <= index < len(recent) else None
    if result.continuation == "repeat" and previous:
        copy = previous.model_copy(deep=True, update={"id": uuid4(), "feedback": []})
        present(state, [copy], "Here’s the same sentence again.")
        return
    goal = state.goal if result.intent == "follow_up" or result.continuation else None
    meaning = result.target_meaning or (goal.meaning if goal else None)
    if result.continuation == "adapt" and previous:
        meaning = previous.content.meaning
    words = tuple(w for w in result.requested_words if contains_words(text, (w,)))
    if not words and goal and result.continuation != "adapt":
        words = goal.words
    request = Request(result.count, meaning, result.speaker_gender or (goal.gender if goal else None),
                      result.subject_gender or (goal.subject if goal else None), words,
                      result.usage_context or (goal.context if goal else None))
    if result.intent == "translation" and not meaning:
        ask(state, result.question or "What would you like me to translate?")
        return
    state.goal = request
    state.intent = "translation" if meaning else "generation"
    if words:
        state.last_word = words[0]
    present(state, *generate(request, entries, known, result.predictions, state.predictions, result.question))


def teach(language: Language, state: State, text: str, entries: list[EntryRead], provider: Provider):
    state.messages.append(Message(role="user", text=text))
    state.origin = "retrieval"
    recalled = recall(text, entries, state.last_word)
    if recalled is not None:
        state.intent = "recall"
        if recalled.word:
            state.last_word = recalled.word[:2000]
        ask(state, recalled.reply)
        return
    command = normalize(text).rstrip(".!")
    if command in {"confirm", "confirm all", "save", "save all", "cancel", "cancel all", "cancel draft"}:
        state.intent = "cancellation" if command.startswith("cancel") else "confirmation"
        ask(state, "Use the review cards to confirm or cancel the lessons you choose." if state.drafts
            else "There are no review cards waiting for you.")
        return
    match = known_pair(language, text, entries)
    if match:
        state.intent = "vocabulary"
        acknowledge(state, match)
        return

    direct = direct_request(text, language.name)
    if direct and direct.meaning and retrieved(entries, direct):
        state.intent = "translation"
        state.goal = direct
        present(state, *generate(direct, entries, [], [], state.predictions))
        return
    if command == "find grammar patterns":
        state.intent = "discussion"
        patterns = hypotheses(entries)
        present(state, patterns, "Could this pattern fit your examples?" if patterns else
                "I need at least two comparable, confirmed examples before suggesting a pattern.")
        return
    known, context = context_for(state, language, entries, text)
    active = state.pending[0] if state.pending else None
    result = short_answer(state, text, language)
    state.origin = "rules" if result else "llm"
    if not result:
        try:
            result = provider.extract(context)
        except ProviderError as error:
            if not direct or error.status == 409:
                raise
            state.goal = direct
            state.intent = "translation" if direct.meaning else "generation"
            predictions, reply = generate(direct, entries, [], [], state.predictions)
            if error.status == 429 and not predictions:
                raise
            present(state, predictions, reply + " " + str(error))
            state.origin = "fallback"
            return
    if isinstance(result, Extraction):
        result = TurnResult(intent=result.kind or "conversation", candidates=[result])
    state.intent = result.intent
    if result.objective:
        state.objective = result.objective
    if result.entities:
        state.entities = result.entities
    if result.intent == "explanation":
        explain(state, result, known, text)
        return
    if result.intent in ("generation", "translation", "follow_up"):
        if result.intent == "generation" and result.target_meaning and contains_words(text, (result.target_meaning,)):
            result.intent = "translation"
        if direct and not direct.meaning and "count" not in result.model_fields_set:
            result.count = direct.count
        respond_to_request(state, result, entries, known, text)
        return
    if result.intent == "feedback" or (result.intent == "correction" and result.prediction_index is not None):
        recent = state.predictions[-5:]
        index = result.prediction_index
        prediction = recent[index] if index is not None and 0 <= index < len(recent) else chosen(
            state.predictions, text, state.focus
        )
        if not prediction:
            ask(state, "Which prediction would you like to change?")
            return
        action = result.feedback_action or (prediction.feedback[-1].action if state.focus and prediction.feedback
                                            else "correction")
        replacement = result.replacement if result.replacement and result.replacement in text else None
        apply_feedback(state, prediction, action, replacement or text, entries)
        return
    if result.intent == "recall":
        state.origin = "retrieval"
        word = result.recall_word
        if word and not contains_words(text, (word,)) and state.last_word:
            word = state.last_word
        ask(state, lookup(entries, word) if word else summary(entries, result.recall_kind, result.count_only))
        return
    if result.intent in ("confirmation", "cancellation"):
        ask(state, "Use the review cards to confirm or cancel the lessons you choose." if state.drafts
            else "There are no review cards waiting for you.")
        return
    reply = safe_reply(result, state)
    if result.intent == "start" and not result.candidates and result.requested_meaning and reply:
        if reply.endswith("?") and normalize(result.requested_meaning) in normalize(reply):
            state.requested_meaning = result.requested_meaning
            ask(state, reply)
            return
    teaching = result.intent in ("vocabulary", "sentences", "grammar", "multiple", "correction", "answer", "teaching")
    lessons = [item for item in result.candidates if item.kind] if teaching else []
    if not lessons:
        if not reply and not result.question:
            state.origin = "fallback"
        ask(state, reply or result.question or "I’m listening. Tell me a little more about what you’d like to share.")
        return

    duplicates = []
    new_count = 0
    for index, lesson in enumerate(lessons):
        previous = None
        if index == 0 and active and active.lesson.kind == lesson.kind:
            answering = result.intent == "answer" or (
                active.field == "meaning" and not lesson.text and lesson.meaning
                or active.field == "script" and lesson.script and not lesson.text
                or active.field == "text" and lesson.text and not lesson.meaning
                or active.field == "example_meaning" and lesson.examples
                or active.field in ("category", "explanation") and not lesson.text
            )
            if answering:
                previous = state.pending.pop(0).lesson
        requested = state.requested_meaning if result.intent == "answer" and index == 0 else None
        if requested and not lesson.meaning:
            lesson.meaning = requested
        outcome = candidate(language, text, lesson, previous, entries, known, requested)
        if isinstance(outcome, Pending):
            if previous:
                state.pending.insert(0, outcome)
            elif not any(p.lesson == outcome.lesson for p in state.pending):
                state.pending.append(outcome)
        elif isinstance(outcome, EntryRead):
            duplicates.append(outcome)
        elif not any(d.kind == outcome.kind and d.entry_id == outcome.entry_id and
                     fingerprint(d.content, d.kind) == fingerprint(outcome.content, outcome.kind)
                     for d in state.drafts):
            state.drafts.append(outcome)
            new_count += 1
        if lesson.text:
            state.topic = lesson.text[:200]
        if lesson.kind == Kind.VOCABULARY and lesson.text:
            state.last_word = lesson.text
    state.requested_meaning = None
    if len(lessons) == 1 and duplicates and not state.pending:
        acknowledge(state, duplicates[0])
        return
    follow_up(state, reply, new_count, len(duplicates))
