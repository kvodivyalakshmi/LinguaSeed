import json
from types import SimpleNamespace
from unittest.mock import MagicMock

import groq
import httpx
import pytest
from fastapi.testclient import TestClient

from app.conversation.provider import DEFAULT_MODEL, Extraction
from app.main import create_app
from test_knowledge import client, migrated_database, registry, teach


@pytest.fixture
def sdk(monkeypatch):
    mock = MagicMock()
    monkeypatch.setattr(groq, "Groq", mock)
    monkeypatch.setattr("app.conversation.provider.dotenv_values", lambda *a, **kw: {"GROQ_API_KEY": "fake"})
    return mock.return_value.__enter__.return_value.chat.completions.create


def lesson(**updates):
    return dict(kind="vocabulary", text="méra", meaning="mist", script="Latin", category=None,
                explanation=None, context=None, formality=None, variants=[], examples=[], attributes=[],
                correction_index=None, follow_up="usage") | updates


def reply(sdk, **updates):
    sdk.return_value = SimpleNamespace(choices=[SimpleNamespace(finish_reason="stop", message=SimpleNamespace(
        content=json.dumps(lesson(**updates))
    ))])


def start(client, path):
    root = path + "/conversations"
    response = client.post(root)
    assert response.status_code == 201
    return root + "/" + response.json()["id"]


def turn(client, url, text, version=0):
    response = client.post(url + "/messages", json={"text": text, "version": version})
    assert response.status_code == 200, response.text
    return response.json()


def confirm(client, url, state):
    return client.post(url + "/confirm", json={"version": state["version"], "content": state["draft"]["content"]})


def test_short_answer_and_confirmation(client, registry, sdk):
    path, other = registry
    url = start(client, path)
    reply(sdk, meaning=None)
    partial = turn(client, url, "We say méra")
    assert partial["missing"] == ["meaning"]
    assert partial["draft"] is None
    reply(sdk, text=None, script=None)
    state = turn(client, url, "mist", 1)
    context = json.loads(sdk.call_args.kwargs["messages"][-1]["content"])
    assert sdk.call_args.kwargs["model"] == DEFAULT_MODEL
    assert sdk.call_args.kwargs["response_format"] == {"type": "json_object"}
    assert context["recent"] == partial["messages"]
    assert state["draft"]["content"]["text"] == "méra"
    assert client.get(path + "/knowledge-stats").json()["ready_count"] == 0
    assert client.get(url.replace(path, other)).status_code == 404
    assert client.get(other + "/conversations").json() == []
    with TestClient(create_app()) as reopened:
        assert reopened.get(url).json() == state
        assert reopened.get(path + "/conversations").json()[0]["title"] == "We say méra"
        state["draft"]["content"]["context"] = "Early mornings"
        response = confirm(reopened, url, state)
        assert response.status_code == 200, response.text
        assert response.json()["draft"] is None
        assert confirm(reopened, url, state).status_code == 409
        saved = reopened.get(path + "/knowledge/vocabulary").json()["items"][0]["revision"]
        assert saved["text"] == "méra"
        assert saved["context"] == "Early mornings"
        assert saved["source"]["source_type"] == "conversation"
        assert saved["status"] == "self_confirmed"
        assert reopened.get(path + "/knowledge-stats").json()["ready_count"] == 1


def test_retrieval_and_duplicate(client, registry, sdk):
    path, other = registry
    teach(client, other, "vocabulary", {"text": "méra", "meaning": "secret", "script": "Latin"})
    teach(client, path, "vocabulary", {"text": "méra", "meaning": "mist", "category": "Noun", "script": "Latin"})
    teach(client, path, "vocabulary", {"text": "noru", "meaning": "tree", "script": "Latin"})
    reply(sdk)
    state = turn(client, start(client, path), "Our word méra means mist")
    context = json.loads(sdk.call_args.kwargs["messages"][-1]["content"])
    assert [k["meaning"] for k in context["known"]] == ["mist", "tree"]
    assert context["known"][0]["explanation"] is None
    assert context["known"][0]["context"] is None
    assert state["draft"] is None
    assert "méra means mist" in state["messages"][-1]["text"]
    assert turn(client, start(client, other), "méra means mist")["draft"]
    assert sdk.call_count == 2


def test_cancel_and_unsupported_translation(client, registry, sdk):
    path, _ = registry
    url = start(client, path)
    reply(sdk)
    assert turn(client, url, "méra means mist")["draft"]
    assert client.post(url + "/cancel", json={"version": 1}).json()["draft"] is None
    assert client.get(path + "/knowledge-stats").json()["ready_count"] == 0
    assert turn(client, url, "What is mist?", 2)["missing"] == ["text"]
    assert client.post(url + "/confirm", json={"version": 3, "content": {
        "text": "méra", "meaning": "mist", "script": "Latin"
    }}).status_code == 409


def test_revision(client, registry, sdk):
    path, _ = registry
    saved = teach(client, path, "vocabulary", {"text": "méra", "meaning": "mist", "script": "Latin"})
    reply(sdk, correction_index=0, text=None, meaning="fog")
    url = start(client, path)
    state = turn(client, url, "Correct méra to mean fog")
    assert state["draft"]["entry_id"] == saved["id"]
    assert confirm(client, url, state).status_code == 200
    revisions = client.get(path + "/knowledge/vocabulary/" + saved["id"] + "/revisions").json()
    assert [r["meaning"] for r in revisions] == ["fog", "mist"]
    assert revisions[0]["source"]["source_type"] == "conversation"
    assert revisions[1]["status"] == "superseded"


@pytest.mark.parametrize("kind,phrase,fields", [
    ("sentences", "Nela vor means I walk. Nelo vor is the male form.", dict(
        text="Nela vor", meaning="I walk", attributes=[{"key": "speaker_gender", "value": "Female"}],
        variants=[dict(kind="expression", text="Nelo vor", meaning="male form", script=None)])),
    ("grammar", "Word order. The verb comes last.", dict(
        text="Word order", category="Word order", explanation="The verb comes last", meaning=None)),
    ("vocabulary", "méra means mist, also spelled mera. Mera lu means Mist falls.", dict(
        variants=[dict(kind="spelling", text="mera", meaning=None, script=None)],
        examples=[dict(text="Mera lu", meaning="Mist falls", script=None)], formality="Colloquial")),
])
def test_extraction(client, registry, sdk, kind, phrase, fields):
    path, _ = registry
    reply(sdk, kind=kind, **fields)
    url = start(client, path)
    state = turn(client, url, phrase)
    assert state["draft"]["kind"] == kind
    assert confirm(client, url, state).status_code == 200
    assert client.get(path + "/knowledge/" + kind).json()["total"] == 1


@pytest.mark.parametrize("error,status", [
    (groq.AuthenticationError, 503), (groq.RateLimitError, 429),
    (groq.APITimeoutError, 504), (groq.APIConnectionError, 503), (None, 502),
])
def test_provider_failures(client, registry, sdk, error, status):
    path, _ = registry
    url = start(client, path)
    request = httpx.Request("POST", "https://example.invalid")
    if error is None:
        sdk.return_value = SimpleNamespace(choices=[SimpleNamespace(finish_reason="stop", message=SimpleNamespace(content="bad JSON"))])
    elif issubclass(error, groq.APIConnectionError):
        sdk.side_effect = error(request=request)
    else:
        sdk.side_effect = error("private diagnostic", response=httpx.Response(400, request=request), body=None)
    response = client.post(url + "/messages", json={"text": "méra means mist", "version": 0})
    assert response.status_code == status
    assert "private diagnostic" not in response.text
    assert client.get(url).json()["messages"] == []
    teach(client, path, "vocabulary", {"text": "méra", "meaning": "mist", "script": "Latin"})


def test_script_clarification_and_stale_turn(client, registry, sdk):
    path, _ = registry
    url = start(client, path)
    reply(sdk, script=None)
    partial = turn(client, url, "méra means mist")
    assert partial["missing"] == ["script"]
    assert client.post(url + "/messages", json={"text": "Latin", "version": 0}).status_code == 409
    assert sdk.call_count == 1
    reply(sdk, text=None, meaning=None)
    draft = turn(client, url, "Latin", 1)
    assert draft["draft"]["content"]["script"] == "Latin"
    assert draft["draft"]["content"]["text"] == "méra"


def test_reject_unsupported_example_and_missing_key(client, registry, sdk, monkeypatch):
    path, _ = registry
    url = start(client, path)
    reply(sdk, examples=[dict(text="invented", meaning="mist", script=None)])
    result = turn(client, url, "méra means mist")
    assert result["missing"] == ["form"]
    assert result["partial"]["examples"] == []
    monkeypatch.setattr("app.conversation.provider.dotenv_values", lambda *a, **kw: {})
    assert client.post(url + "/messages", json={"text": "Hello", "version": 1}).status_code == 503
    assert client.get(url).json() == result


def test_stale_correction(client, registry, sdk):
    path, _ = registry
    word = {"text": "méra", "meaning": "mist", "script": "Latin"}
    original = teach(client, path, "vocabulary", word)
    url = start(client, path)
    reply(sdk, correction_index=0, meaning="fog", text=None)
    draft = turn(client, url, "Correct méra to fog")
    revision_url = path + "/knowledge/vocabulary/" + original["id"] + "/revisions"
    assert client.post(revision_url, json={**word, "meaning": "haze", "expected_revision": 1}).status_code == 201
    assert confirm(client, url, draft).status_code == 409
    assert client.get(url).json() == draft
    assert len(client.get(revision_url).json()) == 2


def completion(content, finish="stop"):
    return SimpleNamespace(choices=[SimpleNamespace(finish_reason=finish, message=SimpleNamespace(content=content))])


def test_omitted_and_blank_optional_fields():
    result = Extraction.model_validate_json(
        '{"kind":"vocabulary","text":"veko","meaning":"river","explanation":"","context":"  ",'
        '"variants":[{"kind":"spelling","text":"vekoo"}]}'
    )
    assert result.explanation is result.context is result.formality is result.script is None
    assert result.correction_index is result.follow_up is None
    assert result.variants[0].meaning is result.variants[0].script is None
    assert result.examples == result.attributes == []
    assert Extraction.model_validate_json('{"kind":null}').variants == []


@pytest.mark.parametrize("message", [
    "In Fictional Willow we call river veko",
    "In Fictional Willow, we call river veko.",
    "Veko means river",
    "veko = river",
    "we call river veko",
])
def test_local_duplicate(client, registry, sdk, message):
    path, _ = registry
    teach(client, path, "vocabulary", {"text": "veko", "meaning": "river", "script": "Latin"})
    url = start(client, path)
    state = turn(client, url, message)
    assert state["draft"] is None
    assert state["messages"][-1]["text"] == "I already know that veko means river. Would you like to teach me another word?"
    assert client.get(url).json() == state
    assert client.get(path + "/knowledge-stats").json()["ready_count"] == 1
    sdk.assert_not_called()


def test_short_teaching_turns_with_sparse_json(client, registry, sdk):
    path, _ = registry
    url = start(client, path)
    sdk.side_effect = [
        completion('{"kind":"vocabulary","text":"veko","explanation":""}'),
        completion('{"kind":"vocabulary","meaning":"river"}'),
        completion('{"kind":"vocabulary","script":"Latin"}'),
    ]
    assert turn(client, url, "veko")["missing"] == ["meaning"]
    assert turn(client, url, "river", 1)["missing"] == ["script"]
    state = turn(client, url, "Latin", 2)
    assert state["draft"]["content"]["text"] == "veko"
    assert state["draft"]["content"]["meaning"] == "river"
    assert client.get(path + "/knowledge-stats").json()["ready_count"] == 0


@pytest.mark.parametrize("response,reason", [
    (SimpleNamespace(choices=[]), "no choices"),
    (completion(None), "empty response"),
    (completion("  "), "empty response"),
    (completion('{"kind":', "length"), "response limit"),
    (completion("not JSON"), "invalid JSON"),
    (completion('{"kind":"unknown"}'), "unsupported lesson label"),
    (completion('{"kind":null,"follow_up":"unknown"}'), "unsupported lesson label"),
    (completion('{"kind":"vocabulary","variants":{}}'), "invalid lesson structure"),
    (completion("{}"), "invalid lesson structure"),
])
def test_bounded_recovery_and_safe_error(client, registry, sdk, response, reason):
    path, _ = registry
    url = start(client, path)
    sdk.return_value = response
    error = client.post(url + "/messages", json={"version": 0, "text": "veko"})
    assert error.status_code == 502
    assert reason in error.json()["detail"]
    assert sdk.call_count == 2
    assert client.get(url).json()["messages"] == []
    assert client.get(path + "/knowledge-stats").json()["ready_count"] == 0


def test_malformed_json_retry_recovers(client, registry, sdk):
    path, _ = registry
    url = start(client, path)
    sdk.side_effect = [completion("{"), completion('{"kind":"vocabulary","text":"veko"}')]
    state = turn(client, url, "veko")
    assert state["missing"] == ["meaning"]
    assert sdk.call_count == 2
    assert len(state["messages"]) == 2
    assert sdk.call_args.kwargs["max_completion_tokens"] == 2000


def test_nonrecoverable_finish_does_not_retry(client, registry, sdk):
    path, _ = registry
    url = start(client, path)
    sdk.return_value = completion(None, "content_filter")
    response = client.post(url + "/messages", json={"version": 0, "text": "veko"})
    assert response.status_code == 502
    assert sdk.call_count == 1
    assert client.get(url).json()["messages"] == []


def test_duplicate_without_script_after_extraction(client, registry, sdk):
    path, _ = registry
    teach(client, path, "vocabulary", {"text": "veko", "meaning": "river", "script": "Latin"})
    sdk.return_value = completion('{"kind":"vocabulary","text":"veko","meaning":"river","explanation":""}')
    result = turn(client, start(client, path), "My word for river is veko")
    assert result["draft"] is None and result["missing"] == []
    assert "veko means river" in result["messages"][-1]["text"]


def test_ambiguous_pair_does_not_bypass_extraction(client, registry, sdk):
    path, _ = registry
    for script in ("Latin", "Cyrillic"):
        teach(client, path, "vocabulary", {"text": "veko", "meaning": "river", "script": script})
    sdk.return_value = completion('{"kind":"vocabulary","text":"veko","meaning":"river"}')
    result = turn(client, start(client, path), "veko means river")
    assert result["missing"] == ["script"]
    assert sdk.call_count == 1


def batch(sdk, candidates, **fields):
    sdk.return_value = completion(json.dumps({"intent": "multiple", "candidates": candidates, **fields}))


def word(text, meaning, **fields):
    return {"kind": "vocabulary", "text": text, "meaning": meaning, "script": "Latin", **fields}


def test_three_words_and_confirm_all(client, registry, sdk):
    path, _ = registry
    url = start(client, path)
    batch(sdk, [word("veko", "river"), word("noru", "tree"), word("sela", "sky")],
          reply="I like how these words all describe the outdoors.")
    state = turn(client, url, "veko means river, noru means tree and sela means sky")
    assert len(state["drafts"]) == 3
    assert "outdoors" in state["messages"][-1]["text"]
    assert client.get(path + "/knowledge-stats").json()["ready_count"] == 0
    result = client.post(url + "/confirm-all", json={"version": state["version"]})
    assert result.status_code == 200
    assert "3 saved" in result.json()["messages"][-1]["text"]
    assert result.json()["drafts"] == []
    assert client.post(url + "/confirm-all", json={"version": state["version"]}).status_code == 409
    saved = client.get(path + "/knowledge/vocabulary").json()["items"]
    assert {s["revision"]["text"] for s in saved} == {"veko", "noru", "sela"}
    assert all(s["revision"]["status"] == "self_confirmed" for s in saved)
    assert all(s["revision"]["source"]["source_type"] == "conversation" for s in saved)


def test_consecutive_turns_and_individual_review(client, registry, sdk):
    path, _ = registry
    url = start(client, path)
    for version, (text, meaning) in enumerate([("veko", "river"), ("noru", "tree"), ("sela", "sky")]):
        reply(sdk, text=text, meaning=meaning)
        state = turn(client, url, f"{text} means {meaning}", version)
        assert len(state["drafts"]) == version + 1
    assert len(json.loads(sdk.call_args.kwargs["messages"][-1]["content"])["drafts"]) == 2
    first, second, third = state["drafts"]
    with TestClient(create_app()) as reopened:
        assert reopened.get(url).json() == state
        edited = {**second["content"], "meaning": "a tree"}
        saved = reopened.post(url + "/confirm", json={"version": 3, "draft_id": second["id"], "content": edited})
        assert saved.status_code == 200
        assert saved.json()["drafts"] == [first, third]
        cancelled = reopened.post(url + "/cancel", json={"version": 4, "draft_id": first["id"]})
        assert cancelled.json()["drafts"] == [third]
        assert reopened.post(url + "/confirm-all", json={"version": 5}).status_code == 200
        items = reopened.get(path + "/knowledge/vocabulary").json()["items"]
        assert {i["revision"]["meaning"] for i in items} == {"sky", "a tree"}


def test_batch_duplicate_and_clarification(client, registry, sdk):
    path, _ = registry
    url = start(client, path)
    teach(client, path, "vocabulary", {"text": "veko", "meaning": "river", "script": "Latin"})
    batch(sdk, [word("veko", "river"), word("noru", "tree"), word("sela", None), word("noru", "tree")])
    state = turn(client, url, "veko means river, noru means tree, and sela")
    assert len(state["drafts"]) == 1
    assert state["missing"] == ["meaning"]
    assert "1 already known" in state["messages"][-1]["text"]
    assert state["messages"][-1]["text"].count("?") == 1
    sdk.return_value = completion('{"intent":"answer","candidates":[{"kind":"vocabulary","meaning":"sky"}]}')
    answer = turn(client, url, "sky", 1)
    assert len(answer["drafts"]) == 2
    assert answer["drafts"][1]["content"]["text"] == "sela"
    assert answer["missing"] == []
    assert client.post(url + "/confirm-all", json={"version": 2}).status_code == 200
    assert client.get(path + "/knowledge-stats").json()["ready_count"] == 3


def test_atomic_batch_rejects_invalid_editor_content(client, registry, sdk):
    path, _ = registry
    url = start(client, path)
    batch(sdk, [word("veko", "river"), word("noru", "tree")])
    state = turn(client, url, "veko means river, noru means tree")
    reviews = [{"draft_id": draft["id"], "content": draft["content"]} for draft in state["drafts"]]
    reviews[1]["content"]["script"] = "Unregistered"
    error = client.post(url + "/confirm-all", json={"version": 1, "reviews": reviews})
    assert error.status_code == 422
    assert client.get(path + "/knowledge-stats").json()["ready_count"] == 0
    assert len(client.get(url).json()["drafts"]) == 2


def test_session_start_short_answer_and_general_conversation(client, registry, sdk):
    path, _ = registry
    url = start(client, path)
    sdk.return_value = completion('{"intent":"greeting","reply":"Good morning! I’m glad you’re here."}')
    assert "Good morning" in turn(client, url, "Hello")["messages"][-1]["text"]
    sdk.return_value = completion('{"intent":"start","reply":"How do you say food in your language?","requested_meaning":"food"}')
    assert turn(client, url, "I want to teach you a new word", 1)["requested_meaning"] == "food"
    state = turn(client, url, "móva", 2)
    assert state["missing"] == ["script"]
    assert state["partial"]["meaning"] == "food"
    assert "English" not in state["messages"][-1]["text"]
    state = turn(client, url, "Latin", 3)
    assert state["draft"]["content"]["meaning"] == "food"
    assert state["draft"]["content"]["text"] == "móva"
    assert sdk.call_count == 2
    sdk.return_value = completion('{"intent":"conversation","reply":"I enjoy learning about everyday life."}')
    continued = turn(client, url, "I like teaching you", 4)
    assert continued["drafts"] == state["drafts"]
    assert "everyday life" in continued["messages"][-1]["text"]


def test_scoped_recall_and_unknown_word(client, registry, sdk):
    path, other = registry
    teach(client, path, "vocabulary", {"text": "veko", "meaning": "river", "script": "Latin"})
    teach(client, path, "sentences", {"text": "Veko lu", "meaning": "The river flows", "script": "Latin"})
    teach(client, path, "grammar", {"text": "Order", "category": "Word order",
          "explanation": "The verb comes last", "script": "Latin"})
    teach(client, other, "vocabulary", {"text": "veko", "meaning": "tree", "script": "Latin"})
    url = start(client, path)
    questions = [
        ("What have I taught you so far?", "The verb comes last"),
        ("What words do you know?", "veko — river"),
        ("Show me all the sentences.", "Veko lu — The river flows"),
        ("How many words have you learned?", "1 word"),
        ("What does veko mean?", "veko means river"),
        ("What grammar rules do you know?", "Order — The verb comes last"),
        ("What does unlisted mean?", "don’t have a confirmed meaning"),
    ]
    for index, (question, expected) in enumerate(questions):
        state = turn(client, url, question, index)
        assert state["intent"] == "recall"
        assert expected in state["messages"][-1]["text"]
        assert "tree" not in state["messages"][-1]["text"]
    assert "veko means tree" in turn(client, start(client, other), "What does veko mean?")["messages"][-1]["text"]
    sdk.assert_not_called()


def test_legacy_stored_draft_is_readable():
    from app.conversation.service import State
    old = {"messages": [], "draft": {"kind": "vocabulary", "content": {
        "text": "veko", "meaning": "river", "script": "Latin"}}, "partial": lesson(), "missing": []}
    state = State.model_validate(old)
    assert state.drafts[0].content.text == "veko"
    assert state.public()["draft"] == State.model_validate(old).public()["draft"]


def test_multiple_sentences_and_rules(client, registry, sdk):
    path, _ = registry
    url = start(client, path)
    batch(sdk, [
        {"kind": "sentences", "text": "Veko lu", "meaning": "The river flows", "script": "Latin"},
        {"kind": "sentences", "text": "Sela ven", "meaning": "The sky is bright", "script": "Latin"},
        {"kind": "grammar", "text": "Verb order", "category": "Word order", "explanation": "The verb comes last", "script": "Latin"},
        {"kind": "grammar", "text": "Plural suffix", "category": "Plural", "explanation": "Add a suffix", "script": "Latin"},
    ])
    state = turn(client, url, "Veko lu means The river flows. Sela ven means The sky is bright. "
                 "Verb order: The verb comes last. Plural suffix: Add a suffix.")
    assert len(state["drafts"]) == 4
    assert client.post(url + "/confirm-all", json={"version": 1}).status_code == 200
    counts = client.get(path + "/knowledge-stats").json()
    assert counts["sentence_count"] == counts["grammar_rule_count"] == 2


def test_greeting_during_open_question_and_review_commands(client, registry, sdk):
    path, _ = registry
    url = start(client, path)
    sdk.return_value = completion('{"intent":"start","reply":"How do you say food?","requested_meaning":"food"}')
    turn(client, url, "I have a word to teach you")
    sdk.return_value = completion('{"intent":"greeting","reply":"Welcome back!"}')
    greeting = turn(client, url, "Hello", 1)
    assert greeting["drafts"] == []
    assert greeting["requested_meaning"] == "food"
    turn(client, url, "móva", 2)
    state = turn(client, url, "Latin", 3)
    assert state["draft"]["content"]["meaning"] == "food"
    assert turn(client, url, "confirm all", 4)["intent"] == "confirmation"
    assert turn(client, url, "cancel", 5)["intent"] == "cancellation"
    assert sdk.call_count == 2
    assert client.get(path + "/knowledge-stats").json()["ready_count"] == 0


def test_repeated_prompt_and_ungrounded_translation_are_suppressed(client, registry, sdk):
    path, _ = registry
    url = start(client, path)
    sdk.return_value = completion('{"intent":"conversation","reply":"What would you enjoy teaching me?"}')
    first = turn(client, url, "Hello")
    second = turn(client, url, "Hi again", 1)
    assert first["messages"][-1] != second["messages"][-1]
    sdk.return_value = completion('{"intent":"conversation","reply":"Madeup means rain."}')
    response = turn(client, url, "Can you help?", 2)
    assert "Madeup" not in response["messages"][-1]["text"]
    assert response["drafts"] == []


def test_recall_does_not_discard_active_draft_or_partial(client, registry, sdk):
    path, _ = registry
    url = start(client, path)
    batch(sdk, [word("veko", "river"), word("noru", None)])
    previous = turn(client, url, "veko means river, and noru")
    recalled = turn(client, url, "What words do you know?", 1)
    assert recalled["drafts"] == previous["drafts"]
    assert recalled["pending"] == previous["pending"]
    assert "veko" not in recalled["messages"][-1]["text"]
    assert sdk.call_count == 1
    sdk.return_value = completion('{"intent":"answer","candidates":[{"kind":"vocabulary","meaning":"tree"}]}')
    complete = turn(client, url, "tree", 2)
    assert len(complete["drafts"]) == 2
    assert not complete["missing"]


def test_recheck_duplicates_on_batch_commit(client, registry, sdk):
    path, _ = registry
    url = start(client, path)
    batch(sdk, [word("veko", "river"), word("noru", "tree")])
    turn(client, url, "veko means river, noru means tree")
    teach(client, path, "vocabulary", {"text":"veko", "meaning":"river", "script":"Latin"})
    saved = client.post(url + "/confirm-all", json={"version": 1})
    assert saved.status_code == 200
    assert "1 saved, 1 already existed" in saved.json()["messages"][-1]["text"]
    assert client.get(path + "/knowledge-stats").json()["ready_count"] == 2
