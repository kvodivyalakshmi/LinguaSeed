"""A read-only conversation over the current confirmed lessons of one language."""
import re

from fastapi import APIRouter, HTTPException, Request as HttpRequest
from pydantic import Field, StrictBool

from .conversation.prediction import Request, direct_request, generate, key, ref
from .conversation.provider import ProviderError
from .conversation.recall import describe, matching_words, recall
from .conversation.service import Message, State, context_for
from .knowledge.api import Workspace
from .knowledge.schemas import InputModel, Kind, Text
from .knowledge.service import KnowledgeService, normalize

router = APIRouter(prefix="/api/languages/{language_id}/playground", tags=["Translation playground"])


class Question(InputModel):
    text: Text
    history: list[Text] = Field(default_factory=list, max_length=4)
    previous: list[Text] = Field(default_factory=list, max_length=10)
    groq_consent: StrictBool = False


def answer(text, references=(), origin="retrieved"):
    return {"text": text, "references": references, "origin": origin}


def lookup(entries, term):
    words = [e for e in matching_words(entries, term) if normalize(e.revision.meaning_language) == "english"]
    if words:
        return [answer(describe([word], term), [ref(word)]) for word in words[:10]]
    results = []
    for entry in entries:
        if entry.kind == Kind.GRAMMAR:
            continue
        revision = entry.revision
        if normalize(revision.meaning_language) != "english":
            continue
        forms = [(revision.text, revision.meaning), *((v.text, v.meaning or revision.meaning) for v in revision.variants)]
        for native, english in forms:
            if key(term) in (key(native), key(english)) or (
                native == revision.text and key(term) in map(key, revision.additional_meanings)
            ):
                results.append(answer(f"{native} — {english}", [ref(entry)]))
    return results[:10]


def prompt(text, name):
    query = key(text)
    query = re.sub(r"^(?:please |(?:could|can|would) you (?:please )?)", "", query)
    query = re.sub(r"^(?:translate |how (?:do|can) (?:i|you) say |what does |what is the meaning of |"
                   r"what is the word for |what's the word for )", "", query)
    query = re.sub(r"^(?:the )?(?:word|sentence|phrase) ", "", query)
    query = re.sub(r" (?:mean|(?:in|into) (?:english|" + re.escape(normalize(name)) + r"))$", "", query)
    return query.strip(" '“”\"")


def generation(query, name):
    direct = direct_request(query, name)
    if direct and not direct.meaning:
        return direct
    match = re.fullmatch(r"(?:make|create|generate|give me|write|show me) (?:a |one |another )?"
                         r"(?:new |sample |example )?sentence (?:with|using|for) (.+)", query)
    if match:
        return Request(words=(match[1].strip(" '“”\""),))
    return None


def predictions(items):
    results = []
    for item in items:
        result = answer(f"{item.content.text} — {item.content.meaning}", item.references, item.origin)
        if item.origin in ("rule", "llm"):
            result["generated"] = item.content.text
        results.append(result)
    return results


def explore(language, entries, data, provider):
    query = key(data.text)
    term = prompt(data.text, language.name)
    previous = prompt(data.history[-1], language.name) if data.history else ""
    follow = term in {"it", "this", "that", "that word", "this word", "that sentence"}
    if follow and previous:
        term = previous
    exact = lookup(entries, term)
    if exact:
        return exact
    if query in {"explain that", "why", "why that wording", "how does that work"} and previous:
        prior = lookup(entries, previous)
        if prior:
            return [answer("This wording comes from a confirmed lesson. " + item["text"], item["references"])
                    for item in prior]
    if re.search(r"\b(?:grammar|rules?|patterns?)\b", query):
        rules = [e for e in entries if e.kind == Kind.GRAMMAR]
        relevant = [e for e in rules if normalize(e.revision.text) in query or
                    (e.revision.pattern and normalize(e.revision.pattern) in query)]
        if relevant or rules:
            return [answer(f"{e.revision.pattern or e.revision.text}\n{e.revision.explanation}", [ref(e)])
                    for e in (relevant or rules)[:10]]
    recalled = recall(data.text, entries, None)
    if recalled and not recalled.word and entries:
        return [answer(recalled.reply[:4000], [ref(e) for e in entries[:10]])]
    goal = generation(query, language.name)
    another = query in {"another", "another one", "another sentence", "one more", "give me another example",
                        "show another example", "give me another one"}
    if another:
        goal = next((g for text in reversed(data.history) if (g := generation(key(text), language.name))), Request())
    if query in {"use it in a sentence", "use that word in a sentence", "give me an example"} and previous:
        match = lookup(entries, previous)
        if match and match[0]["references"][0].kind == Kind.VOCABULARY:
            goal = Request(words=(match[0]["references"][0].text,))
    goal = goal or Request(meaning=term)
    if not entries:
        return [answer("Confirm a word, sentence or grammar rule first.", origin="insufficient")]
    excluded = tuple(data.previous) if another else ()
    local, _ = generate(goal, entries, [], [], [], excluded=excluded)
    if local and (goal.meaning or any(item.origin == "rule" for item in local)):
        return predictions(local)
    if data.groq_consent:
        state = State(messages=[Message(role="user", text=text) for text in [*data.history, data.text]])
        known, context = context_for(state, language, entries, data.text)
        context["task"] = "Translation playground. Return only supported predictions and their reference indexes."
        result = provider.extract(context)
        items, _ = generate(goal, entries, known, result.predictions, [], excluded=excluded)
        if any(item.origin == "llm" for item in items):
            return predictions(items)
    message = "There is not enough confirmed knowledge for that request. Add a matching lesson or a bilingual pattern."
    if local:
        message = "I couldn’t form a new sentence. Here is a confirmed example instead."
    return [answer(message, origin="insufficient"), *predictions(local)]


@router.post("")
def ask(workspace: Workspace, data: Question, request: HttpRequest):
    language, repository = workspace
    entries = KnowledgeService(repository).eligible_for_ai(language.id)
    repository.session.expunge(language)
    repository.session.commit()
    provider = request.app.state.provider
    if request.app.state.hosted:
        provider = provider.for_visitor(request.state.visitor, data.groq_consent)
    try:
        return explore(language, entries, data, provider)
    except ProviderError as error:
        headers = {"Retry-After": str(error.retry_after)} if error.retry_after else None
        raise HTTPException(error.status, str(error), headers=headers) from None
