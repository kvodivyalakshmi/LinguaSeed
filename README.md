# LinguaSeed AI

**Every language deserves a place in AI.**

LinguaSeed AI is a human-teachable language extension platform for underrepresented languages. Native speakers will contribute vocabulary, sentences, and grammar through conversations and structured forms, then validate and correct the material. Sourashtra is the first proof of concept. Additional languages will be registered and configured at runtime.

Stage 02 delivers the local language registry. Register a language, search the registry, or open a language profile. Teaching and knowledge features are marked Coming Soon.

| Path | Purpose |
| --- | --- |
| [AGENTS.md](AGENTS.md) | Contributor and agent instructions |
| [Architecture](docs/architecture.md) | Components, data flow, translation, and deployment |
| [Database design](docs/database-design.md) | Proposed SQLite schema and integrity constraints |
| [Roadmap](docs/roadmap.md) | Development stages and submission requirements |
| [Evidence pack](evidence/README.md) | Stage records and model usage |
| backend/ | FastAPI application and tests |
| frontend/ | React and TypeScript application and tests |
| mcp-server/ | MCP transport adapter |
| language-packs/ | Public language pack exports |
| deployment/ | Google Cloud deployment configuration |

Empty implementation directories use .gitkeep files so they can be tracked when Git is initialized.

## Run locally on Windows PowerShell

Use Python 3.11+ and Node.js 20.19+ or 22.12+. Open two PowerShell terminals at the repository root.

Backend

```powershell
Set-Location backend
python -m venv .venv
& .\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
& .\.venv\Scripts\python.exe -m alembic upgrade head
& .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Frontend

```powershell
Set-Location frontend
npm.cmd ci
npm.cmd run dev -- --host 127.0.0.1
```

Open the [local website](http://127.0.0.1:5173) and [Swagger UI](http://127.0.0.1:8000/docs). SQLite defaults to `local-data/linguaseed.sqlite3`. Set `LINGUASEED_DB_PATH` before running both Alembic and Uvicorn to use another database. The API accepts the localhost Vite development and preview origins by default. Customize them with comma-separated `LINGUASEED_CORS_ORIGINS`. Set `VITE_API_URL` before running Vite to point the UI at a different API origin.

## Verification

From `backend/`, run `& .\.venv\Scripts\python.exe -m pytest -q`. From `frontend/`, run `npm.cmd run typecheck`, `npm.cmd run build`, and `npm.cmd test`. To run the Edge browser test, stop the Vite dev server and run `npm.cmd run test:e2e` from `frontend/`. It starts its own Vite server on port 5173 and its own API with a disposable SQLite database on port 8012. It requires Microsoft Edge.
