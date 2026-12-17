"""Serve the real API with a disposable database for local browser tests."""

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
    with TemporaryDirectory(prefix="linguaseed-browser-") as directory:
        os.environ["LINGUASEED_DB_PATH"] = str(Path(directory) / "e2e.sqlite3")
        command.upgrade(Config(str(BACKEND / "alembic.ini")), "head")
        uvicorn.run("app.main:app", host="127.0.0.1", port=8012)
