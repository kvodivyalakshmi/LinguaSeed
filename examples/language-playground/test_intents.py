"""Exercise the playground with fictional lessons and no live provider."""
import unittest
from unittest.mock import patch

from app import submit
from linguaseed_pack import load
from playground import Session, answer, summary
from test_playground import SAMPLE, completion, second_pack


# Includes held-out conversational phrasing and the original report.
SUMMARIES = (
    "What languages do you know?", "Which language can you speak?",
    "What language have you learnt?", "Which languages are available?",
    "Tell me about your language knowledge.", "WHAT LANGUAGES DO YOU KNOW?!",
    "Hey, which languages are you familiar with?", "What’s the current language pack?",
    "Could you tell me what you've learned so far?", "What have I taught you?",
    "Please describe the loaded pack.", "What do you know about this language?",
    "Which language am I learning here?", "Give me an overview of your knowledge.",
    "What can you speak at the moment?", "Is there a language loaded?",
    "What language are we working with today?", "Summarise the pack for me!",
)
LOCAL = (
    ("How many words are in the pack?", "2 words"),
    ("What’s the total number of vocabulary entries?", "2 words"),
    ("Count the words, please.", "2 words"),
    ("How many sentences have you learned?", "1 sentence"),
    ("Could you count the grammar rules?", "1 grammar rule"),
    ("How many words and sentences do you have?", "2 words and 1 sentence"),
    ("Which words have you picked up?", "nóru"),
    ("Show me your vocabulary.", "sela"),
    ("List every sentence in the pack", "ra nóru di"),
    ("What sentences are available?", "I see the tree"),
    ("Can you show me the grammar rules?", "Put a noun"),
    ("Explain a grammar rule!", "ra + [noun] + di"),
    ("Which version of the pack is loaded?", "1.0.0"),
    ("What writing scripts does the language use?", "Latin"),
    ("Good afternoon!", "Hello"),
    ("What can you do for me?", "look up words"),
    ("How can you help me?", "translate saved sentences"),
    ("Could you translate TREE, please?", "nóru"),
    ("What is the meaning of noru?", "tree"),
    ("How do you say ‘sky’ in Fictional Meadow?", "sela"),
    ("Translate the sentence I see the tree.", "ra nóru di"),
    ("What does ra nóru di mean?", "I see the tree"),
    ("Can you make a sentence using sky?", "ra sela di"),
    ("Write a new sentence with sela!", "ra sela di"),
    ("What’s the word for tree?", "nóru"),
    ("How many languages do you know?", "one language"),
    ("What languages can you translate?", "Fictional Meadow"),
    ("Could you show me your words, please?", "nóru"),
    ("What have you learned in this pack?", "2 words"),
    ("Which grammar patterns have you learned?", "Put a noun"),
    ("Please tell me the number of sentences.", "1 sentence"),
    ("What's the language of the uploaded pack?", "Fictional Meadow"),
    ("How to say sky?", "sela"),
)


class IntentTests(unittest.TestCase):
    def test_local_paraphrases_both_modes(self):
        pack = load(SAMPLE)
        with patch("playground.predict") as provider:
            for prompt, expected in [(q, summary(pack)) for q in SUMMARIES] + list(LOCAL):
                with self.subTest(prompt=prompt):
                    offline = answer(Session(pack), prompt, False)
                    enabled = answer(Session(pack), prompt, True)
                    self.assertEqual(offline, enabled)
                    self.assertIn(expected, offline.text)
                    self.assertNotIn("word-1", offline.text)
                    self.assertNotIn("rule-1", offline.text)
            provider.assert_not_called()

    def test_metadata_changes_with_pack(self):
        session = Session(load(second_pack()))
        reply = answer(session, "Which languages are available?", True)
        self.assertIn("Fictional <River>", reply.text)
        self.assertIn("1 word", reply.text)
        self.assertNotIn("Meadow", reply.text)

    def test_translation_object_not_confused_with_metadata(self):
        session = Session(load(SAMPLE))
        with patch("playground.predict") as provider:
            for question in ("Translate language", "What does pack mean?", "How do you say word?"):
                self.assertIn("matching lesson", answer(session, question).text)
                answer(session, question, True)
            self.assertEqual(provider.call_count, 3)

    @patch("playground.settings", return_value=("fixture", "fictional-model"))
    @patch("playground.Groq")
    def test_semantic_fallback_and_unrelated_questions(self, provider, _):
        session = Session(load(SAMPLE))
        call = provider.return_value.__enter__.return_value.chat.completions.create
        call.side_effect = [
            completion(intent="ambiguous"), completion(intent="unrelated"), completion(insufficient=True),
            completion(explanation="That pattern puts the noun in the middle.", references=["rule-1"]),
        ]
        for question, expected in [
            ("Do that again?", "Which word"), ("What is the weather today?", "help with the language"),
            ("Translate the word mountain", "enough examples"),
            ("Explain the grammar behind this sentence.", "noun in the middle"),
        ]:
            with self.subTest(question=question):
                submit("Translate I see the tree", session, True)
                self.assertIn(expected, answer(session, question, True).text)
        self.assertEqual(call.call_count, 4)
        self.assertIn("not sure", answer(session, "What is the weather today?").text)


if __name__ == "__main__":
    unittest.main()
