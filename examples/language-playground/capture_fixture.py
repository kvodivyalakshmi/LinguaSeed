"""Run the browser gallery with a synthetic Groq response and no credentials."""
import json
from types import SimpleNamespace
from unittest.mock import patch
import httpx
from groq import RateLimitError

from app import launch


def completion(**kwargs):
    payload = json.loads(kwargs["messages"][1]["content"])
    if payload["question"] == "Give me another example.":
        request = httpx.Request("POST", "https://example.invalid")
        raise RateLimitError("fixture", response=httpx.Response(
            429, request=request, headers={"Retry-After": "15"}), body=None)
    lessons = payload["lessons"]
    assert {entry["id"] for entry in lessons} >= {"word-2", "rule-1"}
    data = {"target": "ra sela di", "meaning": "I see the sky",
            "explanation": "The noun for sky fills the slot in the observation pattern.",
            "references": ["rule-1", "word-2"]}
    return SimpleNamespace(choices=[SimpleNamespace(finish_reason="stop",
                           message=SimpleNamespace(content=json.dumps(data)))])


if __name__ == "__main__":
    with patch("playground.settings", return_value=("fixture", "fixture")), patch("playground.Groq") as provider:
        provider.return_value.__enter__.return_value.chat.completions.create.side_effect = completion
        launch(port=7861)
