"""Serve the real API with a disposable database for local browser tests."""

import argparse
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import uvicorn
from alembic import command
from alembic.config import Config

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8012)
    parser.add_argument("--frontend-origin")
    options = parser.parse_args()

    with TemporaryDirectory(prefix="linguaseed-browser-") as directory:
        os.environ["LINGUASEED_DB_PATH"] = str(Path(directory) / "e2e.sqlite3")
        if options.frontend_origin:
            os.environ["LINGUASEED_CORS_ORIGINS"] = options.frontend_origin
        command.upgrade(Config(str(BACKEND / "alembic.ini")), "head")
        from app.conversation.provider import Extraction, Proposal, TurnResult
        from app.main import create_app

        class FictionalProvider:
            def extract(self, context):
                message = context["message"]
                if context.get("task") and message == "Create a new sentence":
                    known = {entry["text"]: index for index, entry in enumerate(context["known"])}
                    return TurnResult(intent="generation", predictions=[
                        Proposal(text="ra veko di", meaning="I see the river",
                                 references=[known["ra nóru di"], known["veko"]])
                    ])
                if message in ("Create 5 new sentences from my lessons.", "Create a new sentence"):
                    return TurnResult(intent="generation", count=5 if "5" in message else 1)
                if message == "Can you frame a sentence with noru?":
                    return TurnResult(intent="generation", requested_words=["noru"], objective="Practice a word")
                if message == "Why did you use ra instead of ka?":
                    return TurnResult(intent="explanation", entities=["ra", "ka"], prediction_index=0)
                if message == "I wanted to learn one sentence":
                    return TurnResult(intent="follow_up", count=1, continuation="repeat", prediction_index=0)
                if message == "how to i say the sky is bright in fictional meadow context":
                    return TurnResult(intent="translation", target_meaning="the sky is bright")
                if message == "I want to teach you a word":
                    return TurnResult(intent="start", requested_meaning="food",
                                      reply="How do you say food in your language?")
                if message == "veko means river, noru means tree and sela means sky":
                    return TurnResult(
                        intent="multiple", reply="I like how these words describe the outdoors.",
                        candidates=[Extraction(kind="vocabulary", text=word, meaning=meaning, script="Latin")
                                    for word, meaning in [("veko", "river"), ("noru", "tree"), ("sela", "sky")]],
                    )
                return Extraction(
                    kind="vocabulary", text="zélu" if "zélu" in message else None,
                    meaning="cloud" if "cloud" in message else None, script="Latin",
                    category=None, explanation=None, context=None, formality=None,
                    variants=[], examples=[], attributes=[], correction_index=None, follow_up="usage",
                )

        app = create_app()
        app.state.provider = FictionalProvider()
        uvicorn.run(app, host="127.0.0.1", port=options.port)
