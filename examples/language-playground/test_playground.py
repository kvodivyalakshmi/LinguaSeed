import hashlib
import io
import json
import os
import tempfile
import unittest
import zipfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import httpx
from groq import APIConnectionError, APIStatusError, APITimeoutError, RateLimitError

from app import clear, load_pack, status, submit, suggestions
from linguaseed_pack import load
from playground import Session, answer, settings, interpret, retrieve

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
SAMPLE = ROOT / "language-packs/fictional-meadow.zip"


def second_pack():
    """Derive another fictional pack with several scripts and a distinct word."""
    with zipfile.ZipFile(SAMPLE) as original:
        files = {name: original.read(name) for name in original.namelist()}
    manifest = json.loads(files["manifest.json"])
    manifest["language"] = {"name": "Fictional <River>", "scripts": ["Latin", "Tamil"]}
    manifest["version"] = "1.1.0"
    entry = {"id": "water-1", "text": "ளீ", "meaning": "stream", "script": "Tamil",
             "meaning_language": "English", "additional_meanings": ["brook"]}
    files["vocabulary.json"] = json.dumps([entry]).encode()
    files["alternative_forms.json"] = json.dumps([
        {"entry_id": "water-1", "text": "li", "script": "Latin", "kind": "transliteration"}
    ]).encode()
    manifest["counts"]["vocabulary"] = 1
    for member in manifest["checksums"]:
        manifest["checksums"][member] = hashlib.sha256(files[member]).hexdigest()
    files["manifest.json"] = json.dumps(manifest).encode()
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as archive:
        for member, content in files.items():
            archive.writestr(member, content)
    return output.getvalue()


def completion(**fields):
    return SimpleNamespace(choices=[SimpleNamespace(finish_reason="stop", message=SimpleNamespace(
        content=json.dumps(fields)))])


class PlaygroundTests(unittest.TestCase):
    def setUp(self):
        self.session = Session(load(SAMPLE))

    def reply(self, *args):
        result = answer(*args)
        return " ".join([result.text, result.origin, *result.sources])

    def test_portable_reader_matches_upstream(self):
        self.assertEqual((HERE / "linguaseed_pack.py").read_bytes(),
                         (ROOT / "backend/linguaseed_pack.py").read_bytes())

    def test_upload_unloaded_and_invalid(self):
        empty = Session()
        self.assertIn("No pack loaded", self.reply(empty, "tree"))
        self.assertIn("valid ZIP", load_pack(b"broken", empty)[5])
        loaded, details, *rest = load_pack(SAMPLE, empty)
        self.assertIn("Fictional Meadow", details)
        self.assertIn("1.0.0", details)
        self.assertIn("Translate tree", rest)
        self.assertIs(load_pack(b"bad", loaded)[0], loaded)
        self.assertIsNone(empty.pack)

    def test_local_operations_offline(self):
        with patch("playground.Groq") as provider, patch("socket.socket.connect") as network:
            for question, expected in [
                ("Translate tree", "nóru"), ("What does nóru mean?", "tree"),
                ("Translate noru", "word-1"), ("Translate no\u0301ru", "tree"),
                ("Translate I see the tree", "ra nóru di"), ("ra nóru di", "sentence-1"),
                ("What languages are available?", "Fictional Meadow"),
                ("How many words do you know?", "2 words"),
                ("Explain a grammar rule", "rule-1"), ("Generate a new sentence", "word-2"),
            ]:
                with self.subTest(question=question):
                    self.assertIn(expected, self.reply(self.session, question, True))
            provider.assert_not_called()
            network.assert_not_called()

    def test_local_rule_does_not_mix_gloss_languages(self):
        for kind in ("grammar", "vocabulary"):
            pack = load(SAMPLE)
            getattr(pack, kind)[-1]["meaning_language"] = "Fictional Other"
            result = answer(Session(pack), "Generate a new sentence with sela")
            self.assertEqual(result.origin, "")
            self.assertFalse(result.sources)

    def test_local_rule_and_insufficient(self):
        result = self.reply(self.session, "Generate a new sentence using sky")
        self.assertIn("Rule-based prediction", result)
        self.assertIn("rule-1", result)
        self.assertIn("word-2", result)
        self.assertIn("matching lesson", self.reply(self.session, "Translate a missing phrase"))
        self.assertIn("matching lesson", self.reply(self.session, "Generate a sentence with unknown"))

    def test_session_isolation_and_replacement(self):
        other = load_pack(second_pack(), Session())[0]
        self.assertIn("Tamil", status(other.pack))
        self.assertIn("&lt;River&gt;", status(other.pack))
        self.assertIn("ளீ", self.reply(other, "Translate brook"))
        self.assertIn("stream", self.reply(other, "li"))
        self.assertIn("matching lesson", self.reply(other, "tree"))
        submit("tree", self.session, False)
        self.assertFalse(other.history)
        replaced = load_pack(second_pack(), self.session)[0]
        self.assertFalse(replaced.history)
        self.assertIn("matching lesson", self.reply(replaced, "tree"))
        self.assertIn("nóru", self.reply(self.session, "tree"))
        self.assertIsNone(load_pack(None, replaced)[0].pack)
        self.assertEqual(clear(self.session)[1], [])
        self.assertIsNotNone(self.session.pack)

    def test_missing_credentials(self):
        with patch.dict(os.environ, {"GROQ_API_KEY": ""}):
            self.assertFalse(settings()[0])
            self.assertIn("not configured", self.reply(self.session, "Suggest a sentence", True))

    @patch("playground.settings", return_value=("fixture", "fictional-model"))
    @patch("playground.Groq")
    def test_rate_limit(self, provider, _):
        request = httpx.Request("POST", "https://example.invalid")
        provider.return_value.__enter__.return_value.chat.completions.create.side_effect = RateLimitError(
            "fixture", response=httpx.Response(429, request=request, headers={"Retry-After": "12"}), body=None)
        _, messages, saved = submit("Suggest a sentence", self.session, True)
        self.assertIn("12 seconds", messages[-1]["content"])
        self.assertEqual(saved, "Suggest a sentence")
        self.assertIn("nóru", self.reply(self.session, "tree", True))
        provider.assert_called_once()

    @patch("playground.settings", return_value=("fixture", "fictional-model"))
    @patch("playground.Groq")
    def test_references_and_followup(self, provider, _):
        call = provider.return_value.__enter__.return_value.chat.completions.create
        call.side_effect = [
            completion(target="ra sela di", meaning="I see the sky", explanation="Uses a noun.",
                       references=["word-2", "rule-1"]),
            completion(target="", meaning="", explanation="The noun goes between fixed words.", references=["rule-1"]),
            completion(target="unknown", meaning="unknown", explanation="", references=["word-2"]),
            completion(target="sela", meaning="sky", explanation="", references=["missing"]),
        ]
        messages = submit("Suggest a new sentence using sky", self.session, True)[1]
        first = messages[1]["content"]
        self.assertIn("AI-generated prediction", messages[2]["metadata"]["title"])
        self.assertIn("word-2", messages[2]["content"])
        self.assertIn("rule-1", messages[2]["content"])
        submit("Why did you use that?", self.session, True)
        payload = json.loads(call.call_args.kwargs["messages"][1]["content"])
        self.assertEqual(payload["recent_turns"][-1]["content"], first)
        self.assertIn("more examples", self.reply(self.session, "Another phrase", True))
        self.assertIn("verify the sources", self.reply(self.session, "One more", True))

    def test_response_diagnostics(self):
        selected = retrieve(self.session, "tree")
        for content, reason, category in [
            ("", "stop", "empty_content"), ("{", "stop", "invalid_json"),
            ("{}", "stop", "missing_fields"), ("{}", "length", "truncated"),
            ('{"explanation":"{}","references":["word-1"]}', "stop", "nested_json"), ("{}", "content_filter", "interrupted"),
            ('{"target":"abc"}', "stop", "missing_fields"),
            ('{"references":"word-1"}', "stop", "schema"),
            ('{"explanation":"ignored","references":["invalid"]}', "stop", "references"),
        ]:
            result = SimpleNamespace(choices=[SimpleNamespace(finish_reason=reason,
                                      message=SimpleNamespace(content=content))])
            with self.assertLogs("playground.groq") as log:
                reply = interpret(self.session, selected, result)
            self.assertTrue(reply.failed)
            self.assertIn(category, log.output[-1])
            if len(content) > 1:
                self.assertNotIn(content, reply.text)
                self.assertNotIn(content, " ".join(log.output))

    def test_optional_fields_and_insufficient_evidence(self):
        selected = retrieve(self.session, "tree")
        reply = interpret(self.session, selected, completion(explanation="An example.", references=["word-1"]))
        self.assertEqual(reply.text, "An example.")
        self.assertFalse(reply.failed)
        self.assertFalse(interpret(self.session, selected, completion(insufficient=True)).failed)
        self.assertIn("enough examples", interpret(self.session, selected, completion(insufficient=True)).text)

    @patch("playground.settings", return_value=("fixture", "openai/gpt-oss-120b"))
    @patch("playground.Groq")
    def test_semantic_grammar_followup_and_budget(self, provider, _):
        call = provider.return_value.__enter__.return_value.chat.completions.create
        call.return_value = completion(explanation="The noun goes between the fixed words.", references=["rule-1"])
        submit("Translate I see the tree", self.session, True)
        self.assertEqual(call.call_count, 0)
        submit("Explain the grammar behind this sentence.", self.session, True)
        self.assertEqual(call.call_count, 1)
        request = call.call_args.kwargs
        self.assertEqual(request["reasoning_effort"], "low")
        self.assertEqual(request["max_completion_tokens"], 1600)
        payload = json.loads(request["messages"][1]["content"])
        self.assertIn("ra nóru di", payload["recent_turns"][-1]["content"])
        self.assertEqual(len(payload["lessons"]), 4)

    @patch("playground.settings", return_value=("fixture", "fictional-model"))
    @patch("playground.Groq")
    def test_api_failures_are_distinct_and_private(self, provider, _):
        request = httpx.Request("POST", "https://example.invalid")
        call = provider.return_value.__enter__.return_value.chat.completions.create
        for error, expected in [
            (APITimeoutError(request=request), "too long"),
            (APIConnectionError(request=request), "internet connection"),
            (APIStatusError("private", response=httpx.Response(401, request=request), body=None), "API key"),
            (APIStatusError("private", response=httpx.Response(404, request=request), body=None), "GROQ_MODEL"),
            (APIStatusError("private", response=httpx.Response(503, request=request), body=None), "unavailable"),
        ]:
            call.side_effect = error
            with self.assertLogs("playground.groq") as log:
                _, messages, retry = submit("Private question", self.session, True)
            self.assertEqual(retry, "Private question")
            self.assertIn(expected, messages[-1]["content"])
            self.assertNotIn("private", " ".join(log.output).lower())

    def test_unicode_prediction_checks_include_marks(self):
        other = Session(load(second_pack()))
        selected = retrieve(other, "stream")
        self.assertIn("more examples", interpret(other, selected, completion(
            target="ளா", meaning="stream", references=["water-1"])).text)

    def test_untrusted_pattern_stays_data(self):
        rule = self.session.pack.grammar[0]
        rule["pattern"] = "__import__('os').system('command') + [noun]"
        with patch("os.system") as command:
            answer(self.session, "Generate a new sentence")
            command.assert_not_called()


if __name__ == "__main__":
    unittest.main()
