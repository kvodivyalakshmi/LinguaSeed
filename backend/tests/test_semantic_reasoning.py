"""Fictional, disposable language records only."""
import json

import pytest

from test_active_learning import seed
from test_conversation import client, completion, migrated_database, registry, sdk, start, teach, turn


def respond(sdk, **fields):
    sdk.return_value = completion(json.dumps(fields))


@pytest.mark.parametrize("phrase", [
    "Can you frame sentence with noru and with existing db?",
    "Could you put noru into an example from our notes?",
    "one line using noru pls",
])
def test_requested_word_and_relevant_shortfall(client, registry, sdk, phrase):
    path, _ = registry
    teach(client, path, "vocabulary", {"text": "noru", "meaning": "tree", "script": "Latin"})
    teach(client, path, "sentences", {"text": "veko lu", "meaning": "The river flows", "script": "Latin"})
    respond(sdk, intent="generation", count=1, requested_words=["noru"], objective="Practice a word",
            predictions=[{"text": "veko lu", "meaning": "The river flows", "references": [0]}])
    state = turn(client, start(client, path), phrase)
    assert state["goal"]["words"] == ["noru"]
    assert state["origin"] == "fallback"
    assert not state["predictions"] and not state["drafts"]
    assert "noru" in state["messages"][-1]["text"] and state["messages"][-1]["text"].count("?") == 1
    assert sdk.call_count == 1


def test_follow_up_reuses_specific_goal_and_same_sentence(client, registry, sdk):
    path, _ = registry
    seed(client, path)
    url = start(client, path)
    respond(sdk, intent="generation", requested_words=["noru"], objective="Practice a word")
    state = turn(client, url, "Can you frame sentence with noru and with existing db?")
    first = state["predictions"][0]
    assert first["origin"] == "rule" and "noru" in first["content"]["text"]
    respond(sdk, intent="follow_up", continuation="repeat", prediction_index=0)
    repeated = turn(client, url, "I wanted to learn one sentence", 1)
    assert repeated["predictions"][-1]["content"] == first["content"]
    context = json.loads(sdk.call_args.kwargs["messages"][-1]["content"])
    assert context["goal"]["words"] == ["noru"]
    assert context["recent_predictions"][0]["references"]
    assert context["objective"] == "Practice a word"
    assert sdk.call_count == 2


def test_continuation_after_shortfall_preserves_word(client, registry, sdk):
    path, _ = registry
    url = start(client, path)
    respond(sdk, intent="generation", requested_words=["noru"])
    initial = turn(client, url, "Can you frame sentence with noru and with existing db?")
    assert not initial["predictions"]
    seed(client, path)
    respond(sdk, intent="follow_up", continuation="another")
    state = turn(client, url, "I wanted to learn one sentence", 1)
    assert "noru" in state["predictions"][0]["content"]["text"]
    assert not state["drafts"]


@pytest.mark.parametrize("phrase", [
    "how to i say I want milk in fictional willow",
    "what's the way to ask for milk? I want milk",
    "I want milk — how would I put that?",
])
def test_informal_translation(client, registry, sdk, phrase):
    path, _ = registry
    teach(client, path, "sentences", {"text": "ra míva di", "meaning": "I want milk", "script": "Latin"})
    respond(sdk, intent="translation", target_meaning="I want milk")
    state = turn(client, start(client, path), phrase)
    assert state["intent"] == "translation" and state["origin"] == "retrieval"
    assert state["predictions"][0]["content"]["text"] == "ra míva di"
    assert not state["drafts"] and sdk.call_count == 1


@pytest.mark.parametrize("phrase", [
    "why did you use ra instead of ka in the previous sentence",
    "What made you choose ra rather than ka?",
    "Why that wording?",
])
def test_explanation_is_not_feedback(client, registry, sdk, phrase):
    path, _ = registry
    seed(client, path)
    url = start(client, path)
    respond(sdk, intent="generation", requested_words=["noru"])
    state = turn(client, url, "Give me an example with noru")
    respond(sdk, intent="explanation", prediction_index=0, entities=["ra", "ka"], support=[999],
            reply="An unsupported claim", candidates=[{"kind": "vocabulary", "text": "ka"}])
    explained = turn(client, url, phrase, 1)
    assert explained["intent"] == "explanation" and explained["predictions"] == state["predictions"]
    assert not explained["drafts"] and not explained["pending"]
    answer = explained["messages"][-1]["text"]
    assert "Fictional wishes" in answer and "ra + [noun] + di" in answer
    assert "unsupported claim" not in answer
    if "ka" in phrase:
        assert "ka" in answer and answer.count("?") == 1


def test_diversity_across_confirmed_patterns(client, registry, sdk):
    path, _ = registry
    seed(client, path)
    for index, (pattern, meaning) in enumerate([("no [noun]", "See the [noun]"), ("li [noun]", "Find the [noun]")]):
        teach(client, path, "grammar", {"text": f"Fictional rule {index}", "pattern": pattern,
              "meaning": meaning, "script": "Latin", "category": "Word order", "explanation": "Place a noun last."})
    respond(sdk, intent="generation", count=5)
    result = turn(client, start(client, path), "Could I get five different sentences?")
    cards = result["predictions"]
    assert len(cards) == 5 and len({p["content"]["text"] for p in cards}) == 5
    assert len({p["references"][0]["entry_id"] for p in cards[:3]}) == 3
    assert sdk.call_count == 1


def test_gender_and_context_follow_up(client, registry, sdk):
    path, _ = registry
    for text, gender in [("ne vo", "Female"), ("na vo", "Male")]:
        teach(client, path, "sentences", {"text": text, "meaning": "I walk", "script": "Latin",
              "attributes": {"speaker_gender": gender}, "context": "At home"})
    url = start(client, path)
    state = turn(client, url, "Translate I walk")
    assert len(state["predictions"]) == 2
    sdk.assert_not_called()
    respond(sdk, intent="follow_up", continuation="adapt", speaker_gender="Female", usage_context="At home")
    state = turn(client, url, "what about female speakers at home", 1)
    assert len(state["predictions"]) == 3
    assert state["predictions"][-1]["content"]["text"] == "ne vo"
    assert not state["drafts"]


def test_discussion_and_generation_are_distinct(client, registry, sdk):
    path, _ = registry
    seed(client, path)
    respond(sdk, intent="discussion", reply="The order in your example is interesting. Does it change in questions?")
    result = turn(client, start(client, path), "What makes a new sentence sound natural?")
    assert result["origin"] == "llm" and result["intent"] == "discussion"
    assert not result["predictions"] and not result["drafts"]
    assert sdk.call_count == 1


def test_reject_words_without_sentence_evidence(client, registry, sdk):
    path, _ = registry
    for text, meaning in (("veko", "river"), ("noru", "tree")):
        teach(client, path, "vocabulary", {"text": text, "meaning": meaning, "script": "Latin"})
    respond(sdk, intent="generation", requested_words=["noru"], predictions=[
        {"text": "noru veko", "meaning": "tree river", "references": [0, 1]},
    ])
    state = turn(client, start(client, path), "Use noru in a line")
    assert not state["predictions"] and state["origin"] == "fallback"
    assert "noru" in state["messages"][-1]["text"]


def test_requested_word_and_alternative_must_be_grounded(client, registry, sdk):
    path, _ = registry
    seed(client, path)
    respond(sdk, intent="generation", requested_words=["noru"], predictions=[
        {"text": "ra sela di", "meaning": "I want sky", "references": [0, 1]},
    ])
    state = turn(client, start(client, path), "Make an example with noru")
    assert len(state["predictions"]) == 1
    assert state["predictions"][0]["content"]["text"] == "ra noru di"


def test_follow_up_gets_another_example_without_repeating(client, registry, sdk):
    path, _ = registry
    seed(client, path)
    url = start(client, path)
    respond(sdk, intent="generation", count=1)
    initial = turn(client, url, "Show me a sample")
    respond(sdk, intent="follow_up", continuation="another")
    result = turn(client, url, "another example", 1)
    assert result["predictions"][-1]["content"] != initial["predictions"][0]["content"]
    assert result["origin"] == "rules" and not result["drafts"]


def test_explanation_does_not_mutate_a_focused_card(client, registry, sdk):
    path, _ = registry
    seed(client, path)
    url = start(client, path)
    respond(sdk, intent="generation", requested_words=["noru"])
    prediction = turn(client, url, "Use noru in one sentence")["predictions"][0]
    focused = client.post(url + "/feedback", json={"version": 1, "action": "correction",
                          "prediction_id": prediction["id"]}).json()
    respond(sdk, intent="explanation", prediction_index=0, entities=["ra", "ka"])
    state = turn(client, url, "Why did you use ra instead of ka?", 2)
    assert state["focus"] == focused["focus"]
    assert state["predictions"] == focused["predictions"]
    assert not state["drafts"]


def test_translation_with_incorrect_intent_but_explicit_gloss(client, registry, sdk):
    path, _ = registry
    seed(client, path)
    respond(sdk, intent="generation", target_meaning="I want food")
    state = turn(client, start(client, path), "how to i say I want food in fictional willow")
    assert state["intent"] == "translation"
    assert state["predictions"][0]["content"]["meaning"] == "I want food"
