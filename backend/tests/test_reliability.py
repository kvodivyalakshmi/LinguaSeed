from datetime import UTC, datetime, timedelta
from email.utils import format_datetime
from types import SimpleNamespace

import groq
import httpx
import pytest

from app.conversation.provider import retry_seconds
from test_conversation import client, completion, migrated_database, registry, sdk, start, teach, turn
from test_active_learning import seed


def test_local_questions_need_no_provider(client, registry, sdk):
    path, other = registry
    teach(client, path, "vocabulary", {"text": "nóru", "meaning": "tree", "script": "Latin",
                                      "variants": [{"kind": "spelling", "text": "noru"}]})
    teach(client, path, "sentences", {"text": "Nóru ve", "meaning": "A tree grows", "script": "Latin"})
    teach(client, path, "grammar", {"text": "Order", "script": "Latin", "category": "Word order",
                                   "explanation": "The verb is last."})
    teach(client, other, "vocabulary", {"text": "noru", "meaning": "other", "script": "Latin"})
    url = start(client, path)
    questions = [
        ("How many words are available in the knowledge base now?", "1 word"),
        ("  HOW many   words are available? ", "1 word"),
        ("How many sentences have I taught you?", "1 sentence"),
        ("How many grammar rules do we have in our database?", "1 grammar rule"),
        ("Show me my knowledge base.", "A tree grows"),
        ("What have you learned so far?", "nóru — tree"),
        ("Could you please list all grammar rules?", "The verb is last."),
        ("Have you saved this word?", "Which word"),
        ("What is the meaning of the saved word NORU?", "nóru means tree"),
        ("Have you saved this word?", "Yes"),
        ("How many words are currently available in my knowledge base?", "1 word"),
        ("Did you save nóru?", "Yes"),
        ("Is missing saved?", "don’t have"),
        ("How many entries are there?", "3 confirmed entries"),
    ]
    for version, (text, expected) in enumerate(questions):
        response = turn(client, url, text, version)
        assert response["origin"] == "retrieval"
        assert expected in response["messages"][-1]["text"]
        assert "other" not in response["messages"][-1]["text"]
    assert "0 sentences" in turn(client, start(client, other), "How many sentences have I taught you?")["messages"][-1]["text"]
    sdk.assert_not_called()


def test_variant_gloss_and_follow_up(client, registry, sdk):
    path = registry[0]
    teach(client, path, "vocabulary", {"text": "mavi", "meaning": "sand", "script": "Latin",
                                      "variants": [{"kind": "spelling", "text": "mave", "meaning": "dust"}]})
    url = start(client, path)
    for version, question in enumerate(["What does MAVE mean?", "What does it mean?"]):
        assert turn(client, url, question, version)["messages"][-1]["text"] == "mave means dust."
    sdk.assert_not_called()


def test_contextual_questions_still_use_semantics(client, registry, sdk):
    path, _ = registry
    sdk.return_value = completion('{"intent":"discussion","reply":"Let’s compare the examples."}')
    for query in ["How many words are available for greetings?", "What does this mean in the last sentence?",
                  "Show me my knowledge base and make a new sentence", "Have you saved this word as a noun?"]:
        state = turn(client, start(client, path), query)
        assert state["intent"] == "discussion"
    assert sdk.call_count == 4


def throttle(header=None):
    request = httpx.Request("POST", "https://example.invalid")
    headers = {"Retry-After": header} if header is not None else {}
    return groq.RateLimitError("private", response=httpx.Response(429, headers=headers, request=request), body=None)


def test_retry_after_and_local_availability(client, registry, sdk, monkeypatch):
    path, _ = registry
    seed(client, path, 2)
    url = start(client, path)
    clock = SimpleNamespace(monotonic=lambda: 100)
    monkeypatch.setattr("app.conversation.provider.time", clock)
    sdk.side_effect = throttle("15")
    body = {"version": 0, "text": "A lesson to retry"}
    result = client.post(url + "/messages", json=body, headers={"Origin": "http://localhost:5173"})
    assert result.status_code == 429 and result.headers["Retry-After"] == "15"
    assert "retry-after" in result.headers["Access-Control-Expose-Headers"].lower()
    assert "private" not in result.text
    assert client.get(url).json()["messages"] == []
    clock.monotonic = lambda: 105
    blocked = client.post(url + "/messages", json=body)
    assert blocked.status_code == 429 and blocked.headers["Retry-After"] == "10"
    assert "2 words" in turn(client, url, "How many words are available?", 0)["messages"][-1]["text"]
    assert turn(client, url, "Create a new sentence using what I taught you.", 1)["predictions"][0]["origin"] == "rule"
    teach(client, path, "vocabulary", {"text": "vilo", "meaning": "wind", "script": "Latin"})
    assert sdk.call_count == 1
    clock.monotonic = lambda: 115
    sdk.side_effect = None
    sdk.return_value = completion('{"intent":"conversation","reply":"I’m ready."}')
    assert turn(client, url, body["text"], 2)["version"] == 3
    assert sdk.call_count == 2


@pytest.mark.parametrize("value", [None, "invalid", "0", "-1", "1.5", "Sun, 06 Nov 1994 08:49:37 GMT"])
def test_no_unreliable_countdown(client, registry, sdk, value):
    path, _ = registry
    sdk.side_effect = throttle(value)
    response = client.post(start(client, path) + "/messages", json={"version": 0, "text": "Hello"})
    assert response.status_code == 429 and "Retry-After" not in response.headers
    assert sdk.call_count == 1


def test_http_date():
    future = datetime.now(UTC) + timedelta(seconds=60)
    assert 58 <= retry_seconds(format_datetime(future, usegmt=True)) <= 60


def test_provider_blocks_overlap_without_blocking_local_questions(client, registry, sdk):
    path, _ = registry
    url = start(client, path)
    provider = client.app.state.provider
    with provider._lock:
        assert client.post(url + "/messages", json={"version": 0, "text": "Hello"}).status_code == 409
        assert turn(client, url, "Show me my knowledge base.")["origin"] == "retrieval"
    sdk.assert_not_called()


def test_specific_word_shortfall(client, registry, sdk):
    path, _ = registry
    teach(client, path, "vocabulary", {"text": "noru", "meaning": "tree", "script": "Latin"})
    sdk.return_value = completion('{"intent":"generation","requested_words":["noru"],"question":"What is your name?"}')
    result = turn(client, start(client, path), "Could you put noru in a sentence?")
    reply = result["messages"][-1]["text"]
    assert "I know “noru”" in reply and "example" in reply and "0 of" not in reply
    assert "name" not in reply and reply.count("?") == 1
    assert not result["drafts"]
