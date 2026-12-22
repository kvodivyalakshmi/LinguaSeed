# LinguaSeed AI

**Every language deserves a place in AI.**

LinguaSeed AI is a personal, human-teachable language extension platform for underrepresented languages. A native speaker can teach vocabulary, sentences, and grammar through structured forms, confirm the material, and correct it over time. Natural conversation is planned. Sourashtra is the first proof of concept, and additional languages are configured at runtime.

Stage 03A.1 simplifies the local structured teaching workflow. Review and save a word, sentence, or rule to make it immediately ready for personal use. Older unconfirmed entries can be confirmed explicitly. Browse your knowledge, correct entries, and inspect earlier revisions.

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

From `backend/`, run `& .\.venv\Scripts\python.exe -m pytest -q`. From `frontend/`, run `npm.cmd run typecheck`, `npm.cmd run build`, and `npm.cmd test`. Run `npm.cmd run test:e2e` from `frontend/` for Edge browser tests. The runner starts isolated servers on ports 5193 and 8093 using a disposable SQLite database. The permanent development servers can continue running. Run `npm.cmd run evidence:capture` to capture the competition gallery. See the [evidence capture instructions](evidence/README.md#automated-evidence-capture).

## Structured teaching and knowledge API

On a language profile, choose **Teach through Forms** or open **Vocabulary**, **Sentences**, or **Grammar Rules**. Choose **Review and Save**, then **Confirm and Save** to make an entry self-confirmed. Open an existing entry and choose **Confirm Entry** if it needs confirmation, or **Correct entry** to make a new active revision.

The base route is `/api/languages/{language_id}`. Use GET and POST on `/knowledge/{kind}`, where kind is `vocabulary`, `sentences`, or `grammar`. GET `/knowledge/{kind}/{entry_id}` returns the current entry. GET and POST on its `/revisions` route list history and create a correction. POST to the entry’s `/confirm` route with `expected_revision` to self-confirm an existing pending entry. GET `/knowledge-stats` returns current counts, including `ready_count` and `needs_confirmation_count`.

The list accepts `page`, `page_size`, `search`, `script`, `status`, and `category`. Status filters include `self_confirmed`, `approved`, `ready`, and `needs_confirmation`. Corrections and legacy confirmations include `expected_revision` to protect against changes to a newer revision. The reusable `KnowledgeService.eligible_for_ai(language_id, kind=None)` selects current confirmed knowledge for future AI integrations. Keep the local single-user prototype bound to loopback and upgrade the SQLite database to Alembic head before starting the API. An authenticated access model is future work.

### Windows Command Prompt

Backend, from the repository root

```bat
cd backend
.venv\Scripts\python.exe -m alembic upgrade head
.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Frontend, from the repository root in another terminal

```bat
cd frontend
npm.cmd run dev -- --host 127.0.0.1
```
