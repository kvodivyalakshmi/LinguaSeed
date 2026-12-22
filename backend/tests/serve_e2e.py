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
        uvicorn.run("app.main:app", host="127.0.0.1", port=options.port)
