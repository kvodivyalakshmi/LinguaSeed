import json

import groq
import httpx
import pytest

from test_conversation import client, migrated_database, registry, sdk, start, turn, confirm, completion, teach


WORDS = [("veko", "river"), ("sela", "sky"), ("noru", "tree"), ("móva", "food"),
         ("tavin", "sun"), ("zélu", "cloud")]


def seed(client, path, count=6, **rule_fields):
    for text, meaning in WORDS[:count]:
        teach(client, path, "vocabulary", {"text": text, "meaning": meaning, "category": "Noun", "script": "Latin"})
    rule = {"text": "Fictional wishes", "script": "Latin", "category": "Word order",
            "explanation": "Use a noun between the two fixed parts.", "pattern": "ra + [noun] + di",
            "examples": [{"text": "ra veko di", "meaning": "I want river"}]}
    return teach(client, path, "grammar", {**rule, **rule_fields})


def feedback(client, url, state, action, index=0, text=None):
    result = client.post(url + "/feedback", json={"version": state["version"],
                         "prediction_id": state["predictions"][index]["id"], "action": action, "text": text})
    assert result.status_code == 200, result.text
    return result.json()


def test_five_new_sentences_from_existing_knowledge(client, registry, sdk):
    path, _ = registry
    seed(client, path)
    teach(client, path, "sentences", {"text": "ra veko di", "meaning": "I want river", "script": "Latin"})
    url = start(client, path)
    sdk.return_value = completion('{"intent":"generation","count":5}')
    state = turn(client, url, "Can you create new sentences with existing knowledge, at least 5 sentences?")
    assert state["intent"] == "generation"
    assert not state["pending"] and not state["drafts"]
    assert len(state["predictions"]) == 5
    assert {item["content"]["text"] for item in state["predictions"]} == {f"ra {word} di" for word, _ in WORDS[1:]}
    assert all(item["origin"] == "rule" and len(item["references"]) >= 2 for item in state["predictions"])
    assert client.get(path + "/knowledge-stats").json()["sentence_count"] == 1
    assert client.get(url).json() == state
    assert sdk.call_count == 1


def test_correction_with_english_commentary_and_future_lookup(client, registry, sdk):
    path, other = registry
    seed(client, path, pattern="ka + ra + [noun] + di",
         examples=[{"text": "ka ra veko di", "meaning": "I want river"}])
    url = start(client, path)
    sdk.return_value = completion('{"intent":"translation","target_meaning":"I want food"}')
    state = turn(client, url, "Translate I want food")
    assert state["predictions"][0]["content"]["text"] == "ka ra móva di"
    sdk.return_value = completion('{"intent":"feedback","prediction_index":0}')
    corrected = turn(client, url, "ra móva di is correct.. ka wont come.. i want food = english meaning", 1)
    assert corrected["draft"]["content"]["text"] == "ra móva di"
    assert corrected["draft"]["content"]["meaning"] == "i want food"
    assert len(corrected["drafts"]) == 1 and not corrected["pending"]
    assert client.get(path + "/knowledge-stats").json()["sentence_count"] == 0
    assert confirm(client, url, corrected).status_code == 200
    history = client.get(url).json()["predictions"][0]
    assert history["content"]["text"] == "ka ra móva di"
    assert history["feedback"][0]["saved_text"] == "ra móva di"
    next_session = turn(client, start(client, path), "How do you say I want food?")
    assert next_session["predictions"][0]["origin"] == "retrieved"
    assert next_session["predictions"][0]["content"]["text"] == "ra móva di"
    assert sdk.call_count == 2
    sdk.return_value = completion('{"intent":"translation","target_meaning":"I want food"}')
    assert not turn(client, start(client, other), "Translate I want food")["predictions"]
    assert sdk.call_count == 3


def test_human_controls_and_explicit_confirmation(client, registry, sdk):
    path, _ = registry
    seed(client, path)
    url = start(client, path)
    sdk.return_value = completion('{"intent":"generation","count":3}')
    state = turn(client, url, "Make 3 sentences")
    skipped = feedback(client, url, state, "skip")
    assert not skipped["drafts"]
    accepted = feedback(client, url, skipped, "correct", 1)
    assert len(accepted["drafts"]) == 1
    assert client.get(path + "/knowledge-stats").json()["sentence_count"] == 0
    assert confirm(client, url, accepted).status_code == 200
    assert confirm(client, url, accepted).status_code == 409
    assert client.get(path + "/knowledge-stats").json()["sentence_count"] == 1
    focused = feedback(client, url, client.get(url).json(), "correction", 2)
    assert focused["focus"] == state["predictions"][2]["id"]
    sdk.return_value = completion('{"intent":"feedback","prediction_index":2}')
    corrected = turn(client, url, "Remove the first word", focused["version"])
    assert corrected["draft"]["content"]["text"] == state["predictions"][2]["content"]["text"].split(" ", 1)[1]
    assert sdk.call_count == 2


def test_gender_and_alternative_revision(client, registry, sdk):
    path, _ = registry
    old = teach(client, path, "sentences", {"text": "ne vo", "meaning": "I walk", "script": "Latin"})
    url = start(client, path)
    turn(client, url, "Translate I walk")
    sdk.return_value = completion('{"intent":"feedback","prediction_index":0}')
    state = turn(client, url, "This is used only by female speakers", 1)
    assert state["draft"]["content"]["attributes"]["speaker_gender"] == "Female"
    assert confirm(client, url, state).status_code == 200
    sdk.return_value = completion('{"intent":"translation","target_meaning":"I walk","speaker_gender":"Female"}')
    new = turn(client, start(client, path), "Translate I walk for female speakers")
    assert new["predictions"][0]["content"]["attributes"]["speaker_gender"] == "Female"
    sdk.return_value = completion('{"intent":"translation","target_meaning":"I walk","speaker_gender":"Male"}')
    assert not turn(client, start(client, path), "Translate I walk for male speakers")["predictions"]
    alt_url = start(client, path)
    turn(client, alt_url, "Translate I walk")
    sdk.return_value = completion('{"intent":"feedback","feedback_action":"alternative","prediction_index":0}')
    ask = turn(client, alt_url, "Both spellings are correct", 1)
    assert ask["focus"] and not ask["drafts"]
    sdk.return_value = completion('{"intent":"feedback","feedback_action":"alternative","prediction_index":0,"replacement":"né vo"}')
    variant = turn(client, alt_url, "né vo", 2)
    assert variant["draft"]["content"]["variants"][0]["text"] == "né vo"
    assert confirm(client, alt_url, variant).status_code == 200
    history = client.get(path + "/knowledge/sentences/" + old["id"] + "/revisions").json()
    assert len(history) == 3 and history[0]["variants"][0]["text"] == "né vo"


def test_provider_predictions_are_grounded_and_distinct(client, registry, sdk):
    path, _ = registry
    for text, meaning in WORDS[:2]:
        teach(client, path, "vocabulary", {"text": text, "meaning": meaning, "script": "Latin"})
    teach(client, path, "sentences", {"text": "veko lu", "meaning": "river flows", "script": "Latin"})
    valid = {"text": "sela lu", "meaning": "sky flows", "references": [0, 1, 2]}
    sdk.return_value = completion(json.dumps({"predictions": [valid, valid, {**valid, "text": "novel"},
                                      {**valid, "references": [88]}, {**valid, "meaning": "invented"}]}))
    answer = turn(client, start(client, path), "Generate 5 sentences")
    assert len(answer["predictions"]) == 2 and answer["predictions"][0]["origin"] == "llm"
    assert answer["predictions"][1]["origin"] == "retrieved"
    assert "1 of the 5" in answer["messages"][-1]["text"]
    assert not answer["drafts"]
    assert sdk.call_count == 1


@pytest.mark.parametrize("error", [groq.RateLimitError, groq.APIConnectionError])
def test_local_results_survive_provider_outage(client, registry, sdk, error, caplog):
    path, _ = registry
    seed(client, path, 2)
    request = httpx.Request("POST", "https://example.invalid")
    if error == groq.RateLimitError:
        sdk.side_effect = error("private diagnostic", response=httpx.Response(429, request=request), body=None)
    else:
        sdk.side_effect = error(request=request)
    state = turn(client, start(client, path), "Create 5 sentences")
    assert len(state["predictions"]) == 2
    assert "2 of the 5" in state["messages"][-1]["text"]
    assert "private diagnostic" not in caplog.text
    assert state["origin"] == "fallback"
    assert sdk.call_count == 1


def test_hypotheses_require_aligned_examples(client, registry, sdk):
    path, _ = registry
    for word, meaning in WORDS[:2]:
        teach(client, path, "vocabulary", {"text": word, "meaning": meaning, "category": "Noun", "script": "Latin"})
    url = start(client, path)
    for index, (word, meaning) in enumerate(WORDS[:2]):
        teach(client, path, "sentences", {"text": "ra " + word + " di", "meaning": "I want " + meaning, "script": "Latin"})
        state = turn(client, url, "Find grammar patterns", index)
        assert len(state["predictions"]) == index
    assert state["predictions"][0]["origin"] == "hypothesis"
    assert not state["drafts"]
    reviewed = feedback(client, url, state, "correct")
    assert reviewed["draft"]["content"]["pattern"] == "ra [noun] di"
    assert confirm(client, url, reviewed).status_code == 200
    assert client.get(path + "/knowledge-stats").json()["grammar_rule_count"] == 1
    assert sdk.call_count == 0


def test_reasoning_never_forces_teaching(client, registry, sdk):
    path, _ = registry
    sdk.return_value = completion('{"intent":"discussion","reply":"Could we compare the two translations?",'
                                  '"candidates":[{"kind":"vocabulary","text":"compare"}]}')
    state = turn(client, start(client, path), "How can we compare these?")
    assert not state["drafts"] and not state["pending"]
    assert "translations" in state["messages"][-1]["text"]


def test_batch_correction_selects_by_gloss_without_misreading_explanation(client, registry, sdk):
    path, _ = registry
    seed(client, path, pattern="ka + ra + [noun] + di",
         examples=[{"text": "ka ra veko di", "meaning": "I want river"}])
    url = start(client, path)
    sdk.return_value = completion('{"intent":"generation","count":6}')
    state = turn(client, url, "Generate six sentences")
    assert len(state["predictions"]) == 6
    sdk.return_value = completion('{"intent":"feedback","prediction_index":null}')
    result = turn(client, url, "ra móva di is correct.. ka wont come.. i want food = english meaning", 1)
    assert [d["content"]["text"] for d in result["drafts"]] == ["ra móva di"]
    assert not result["pending"]
    assert [p["content"]["meaning"] for p in result["predictions"] if p["feedback"]] == ["I want food"]
    assert sdk.call_count == 2


def test_unsupported_templates_and_unknown_translation(client, registry, sdk):
    path, _ = registry
    seed(client, path, pattern="ra + [noun] + [noun]", meaning="I want [noun]")
    sdk.return_value = completion('{"intent":"generation","count":5,"predictions":[]}')
    result = turn(client, start(client, path), "Generate five new sentences")
    assert not result["predictions"] and not result["drafts"]
    assert "0 of" not in result["messages"][-1]["text"]
    assert "bilingual example" in result["messages"][-1]["text"]
    sdk.return_value = completion('{"intent":"translation","target_meaning":"unfamiliar phrase"}')
    result = turn(client, start(client, path), "Translate unfamiliar phrase")
    assert not result["predictions"] and "enough confirmed" in result["messages"][-1]["text"]


def test_extended_context_and_natural_response(client, registry, sdk):
    path, other = registry
    seed(client, path)
    teach(client, other, "vocabulary", {"text": "private", "meaning": "secret", "script": "Latin"})
    url = start(client, path)
    sdk.return_value = completion('{"intent":"generation","count":2}')
    turn(client, url, "Make 2 sentences")
    sdk.return_value = completion('{"intent":"conversation","reply":"I enjoy learning with you."}')
    for i in range(1, 8):
        turn(client, url, "Let's talk about everyday speech.", i)
    context = json.loads(sdk.call_args.kwargs["messages"][-1]["content"])
    assert len(context["recent"]) == 10
    assert len(context["recent_predictions"]) == 2
    assert len(context["known"]) == 7
    assert "secret" not in json.dumps(context)
    assert not any("source" in entry for entry in context["known"])
    assert not client.get(url).json()["drafts"]


def test_unexpected_processing_failure_uses_safe_diagnostic(client, registry, sdk, caplog):
    path, _ = registry
    url = start(client, path)
    sdk.side_effect = RuntimeError("sensitive test message")
    response = client.post(url + "/messages", json={"text": "Hello", "version": 0})
    assert response.status_code == 500
    assert "processing failure type=RuntimeError" in caplog.text
    assert "sensitive test message" not in caplog.text + response.text
    assert not client.get(url).json()["messages"]


def test_feedback_is_language_and_version_scoped(client, registry, sdk):
    path, other = registry
    seed(client, path)
    url = start(client, path)
    sdk.return_value = completion('{"intent":"generation","count":1}')
    state = turn(client, url, "Make a new sentence")
    data = {"version": 1, "prediction_id": state["predictions"][0]["id"], "action": "correct"}
    assert client.post(url.replace(path, other) + "/feedback", json=data).status_code == 404
    assert client.post(url + "/feedback", json=data).status_code == 200
    assert client.post(url + "/feedback", json=data).status_code == 409
    assert len(client.get(url).json()["drafts"]) == 1
    assert client.get(path + "/knowledge-stats").json()["sentence_count"] == 0
