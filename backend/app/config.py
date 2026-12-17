import os
from pathlib import Path

from sqlalchemy import URL

DEFAULT_DATABASE = Path(__file__).resolve().parents[2] / "local-data" / "linguaseed.sqlite3"


def database_url() -> URL:
    path = Path(os.environ.get("LINGUASEED_DB_PATH") or DEFAULT_DATABASE).expanduser().resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    return URL.create("sqlite", database=str(path))


def allowed_origins() -> list[str]:
    defaults = (
        "http://localhost:5173,http://127.0.0.1:5173,"
        "http://localhost:4173,http://127.0.0.1:4173"
    )
    return [
        origin.strip()
        for origin in os.environ.get("LINGUASEED_CORS_ORIGINS", defaults).split(",")
        if origin.strip()
    ]
