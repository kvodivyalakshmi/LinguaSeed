# LinguaSeed AI

[![LinguaSeed CI](https://github.com/kvodivyalakshmi/LinguaSeed/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/kvodivyalakshmi/LinguaSeed/actions/workflows/ci.yml)

**Every language deserves a place in AI.**

LinguaSeed AI is a personal, human-teachable language extension platform for underrepresented languages. A native speaker can teach vocabulary, sentences, and grammar through structured forms, confirm the material, and correct it over time. Speakers can also teach through conversation with a Groq-powered learner. Sourashtra is the first proof of concept, and additional languages are configured at runtime.

Review and save a word, sentence, or rule to make it immediately ready for personal use. Older unconfirmed entries can be confirmed explicitly. Browse your knowledge, correct entries, and inspect earlier revisions.

**Stage 08A.2** adds a translation playground, CSV and XLSX import, and grammar discovery to each language dashboard. These changes await redeployment. The project owner reports that the [Stage 08A.1 application](https://linguaseed-ai.onrender.com/) is live. See the [redeployment guide](docs/render-full-deployment.md) and [Stage 08A.2 evidence](evidence/stage-08a2-complete-product.md).

**Stage 08A** provides an optional [static fallback](docs/render-deployment.md) with Fictional Meadow, a scripted conversation and simulated MCP examples. Refresh or reset clears its browser memory. See the [static demo evidence](evidence/stage-08a-public-demo.md).

**Stage 06B is complete.** The native Sourashtra speaker who contributed the lessons rated all 18 offline responses Correct. The review included one unseen prediction. The [evaluation report](docs/evaluation-report.md) and [evidence record](evidence/stage-06b-native-evaluation.md) describe the results and limits.

**Stage 06A** verified the local release on Python 3.13.17 and Node 24.15.0. Keep the existing Git history private. Review the [release record](evidence/stage-06a-release-readiness.md) and [public hosting requirements](docs/stage-08a-hosting.md) before distribution.

**Stage 06** verified the local workflow with 43 fictional cases. Run the evaluation from the repository root after installing the three Python environments. It creates disposable databases and uses a fictional ZIP with offline consumers. See the [evaluation report](docs/evaluation-report.md), [code review](docs/code-review.md) and [competition checklist](evidence/stage-06-evaluation-review.md#competition-lifecycle). Resolve the remaining dependency and evidence issues before publishing.

```cmd
backend\.venv\Scripts\python.exe -X utf8 evaluation\run.py
```

| Path | Purpose |
| --- | --- |
| [AGENTS.md](AGENTS.md) | Contributor and agent instructions |
| [Architecture](docs/architecture.md) | Components, data flow, translation, and deployment |
| [Database design](docs/database-design.md) | Proposed SQLite schema and integrity constraints |
| [Roadmap](docs/roadmap.md) | Development stages and submission requirements |
| [Evidence pack](evidence/README.md) | Stage records and model usage |
| backend/ | FastAPI application and tests |
| frontend/ | React and TypeScript application and tests |
| [MCP integration](integrations/mcp-server/README.md) | Read-only stdio server and demonstration client |
| [Language pack specification](docs/language-pack-specification.md) | Portable ZIP format and standalone reader |
| [Independent playground](examples/language-playground/README.md) | Gradio chat for uploaded packs on port 7860 |
| [Fictional sample](language-packs/fictional-meadow.zip) | Demonstration data for import and reader tests |
| evaluation/ | Fictional lessons, held-out cases and offline round-trip runner |

Use the local single-speaker setup on loopback. For a fresh demo, leave provider credentials unset, start the backend and frontend below, then import the fictional sample from the registry. Review and explicitly trust the sample to enable retrieval. Search for “tree” or inspect the saved sentence. The independent reader and MCP demo also work without a key. The API has no authentication. The backend can send conversational context to Groq when configured. The independent playground starts offline, and an MCP client can pass returned lessons to its model.

## Teach, discover and translate

Open a language to teach through conversation or forms. **Import Dataset** accepts a UTF-8 CSV or a single-sheet XLSX. Download the fictional template, map the four required fields and optional notes, then review the rows. Confirm new lessons explicitly. Duplicates and invalid rows are skipped.

**AI Grammar Discovery** compares confirmed sentence pairs to find a variable word in a recurring frame. Check the supporting pairs, edit or reject the suggestion, and confirm only rules that match your usage. **Translation Playground** looks up words, alternative spellings and exact sentences, explains rules and offers labeled predictions. Expand the supporting references to inspect the lesson revisions. Groq is optional and requires consent. Clear the conversation to discard its in-memory context.

On the hosted site, the information icon near the registry and export button explains temporary storage. Export confirmed lessons before leaving.

## Portable language packs

Open a language and select **Export Language Pack**. Check the confirmed lesson counts, choose a version, add any public credits and select sharing permissions. Private use is the default. Increase the version whenever lessons or sharing terms change. Keep personal downloads outside the repository.

Select **Import Language Pack** in the registry and drop a ZIP onto the dialog. Review the destination, credits, lessons and conflicts. Choose **Confirm Import** to add new entries. Leave trust unchecked to review each lesson later, or explicitly trust the reviewed pack for personal use. Conflicts are skipped. The registry refreshes after import.

The pack workflow runs locally without an AI provider. From the project root, inspect the fictional sample with Python 3.11 or newer.

```cmd
python -I -S -X utf8 backend\linguaseed_pack.py language-packs\fictional-meadow.zip --word noru
```

See the [format and reader examples](docs/language-pack-specification.md) and [Stage 04 evidence](evidence/stage-04-language-packs.md).

## Independent language playground

Use the [playground setup](examples/language-playground/README.md) to explore a ZIP while the main application is stopped. The Gradio example keeps each pack in session memory and answers exact questions locally. Enable AI-assisted conversation for a reviewed pack to try grounded suggestions and follow-ups. The [Stage 04A.2 gallery](evidence/stage-04a-playground.md#stage-04a2-gallery) shows the fictional demonstration.

## Read-only MCP server

An external assistant can use a validated ZIP through six local tools for language information, lookup, sentence translation, search, grammar and examples. The [independent setup and Codex CLI guide](integrations/mcp-server/README.md) covers Windows CMD, portable installation and optional registration. The [Stage 05 record](evidence/stage-05-mcp-integration.md) includes the fictional demonstration and test results.

## Run locally on Windows PowerShell

For a disposable demo choose a new empty directory and set the database path in the backend terminal before migrating. Keep both services on loopback. The playground also checks the backend configuration when its own file is absent. Leave both files absent and clear any inherited Groq key for an offline demo.

Before upgrading an existing database, stop the backend and back up the configured SQLite database. The default location is `local-data/linguaseed.sqlite3`.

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

## Teach through Conversation

Open a language profile and choose **Teach through Conversation**. Share one or more words, sentences or rules. Reply to the learner’s question, then check the drafts. You can keep teaching before confirming. **Edit** opens the teaching form in the chat. **Confirm and Save** makes the entry self-confirmed. **Cancel** discards the selected draft. For multiple lessons, choose **Confirm individually** or **Confirm All** to save all ready cards. Ask “What have I taught you so far?” to see confirmed lessons across conversations. Use **New conversation** to start another lesson. History belongs to the selected language.

Ask for a sentence using a particular word, then ask for another example or why the learner used a form. The learner uses the previous goal and supporting revisions. Ask **Create five new sentences from my lessons** or **Translate** followed by an English phrase. The learner labels confirmed matches, rule-based predictions and AI predictions separately. Expand **Supporting knowledge** to see the source revisions. If there are too few new sentences, the learner reports the shortfall and may include confirmed examples.

Use **Correct**, **Needs correction**, **Alternative expression** or **Skip**. Review the proposed wording and meaning before choosing **Confirm and Save**. A confirmed correction is available in a new conversation. You can also ask **Find grammar patterns** to review hypotheses from comparable examples.

For local construction, save a grammar rule with a single slot such as `[noun]`, `[verb]` or `[adjective]`. Supply a matching English pattern or a bilingual example with a confirmed word in that slot. The vocabulary category and script must match. The learner treats the pattern as plain text.

Adding a backend key enables external processing for eligible chat turns. For chat, copy `backend/.env.example` to `backend/.env` if the file is absent. Set `GROQ_API_KEY` there and optionally set `GROQ_MODEL`. The default is `openai/gpt-oss-120b`. The backend reads the file on each turn. Keep it private. Forms work without a Groq account.

Conversation history and drafts stay in local SQLite. Common recall questions use local confirmed knowledge. Exact matches and supported rules work locally. For provider turns, Groq receives the language name, scripts, message, up to ten recent messages, the active topic and clarification, up to four draft summaries, five recent predictions and a bounded selection of confirmed entries. Use the form for material you want to keep entirely local. Only share material you have permission to process.

## Verification

The [GitHub Actions workflow](.github/workflows/ci.yml) checks pushes and pull requests targeting `main` and supports manual runs. It uses fictional data, disposable SQLite and Chromium on Ubuntu. See the [automation record](evidence/stage-07-automation.md) for the first remote run, job summaries and troubleshooting. The [dependency review](docs/code-review.md#stage-06a-disposition) tracks outstanding advisories separately from CI.

From `backend/`, run `& .\.venv\Scripts\python.exe -m pytest -q`. From `frontend/`, run `npm.cmd run typecheck`, `npm.cmd run build`, and `npm.cmd test`. Run `npm.cmd run test:e2e` from `frontend/` for Edge browser tests. The runner starts isolated servers on ports 5193 and 8093 using a disposable SQLite database. The permanent development servers can continue running. Run `npm.cmd run evidence:capture` to capture the competition gallery. See the [evidence capture instructions](evidence/README.md#automated-evidence-capture).

Run `npm.cmd run evidence:capture -- stage-03c1.spec.ts` for the [semantic reasoning gallery](evidence/stage-03c1-semantic-reasoning.md#automated-gallery). Run `npm.cmd run evidence:capture -- stage-03c.spec.ts` for the [Stage 03C prediction and feedback gallery](evidence/stage-03c-active-learning.md#automated-gallery). Run `npm.cmd run evidence:capture -- stage-03b1.spec.ts` for the multi-lesson gallery. See the [Stage 03B.1 report](evidence/stage-03b1-conversation-improvements.md). The isolated Edge runner uses a fictional provider and a temporary database. See the [Stage 03B report](evidence/stage-03b-conversational-ai.md).

## Structured teaching and knowledge API

On a language profile, choose **Teach through Forms** or open **Vocabulary**, **Sentences**, or **Grammar Rules**. Choose **Review and Save**, then **Confirm and Save** to make an entry self-confirmed. Open an existing entry and choose **Confirm Entry** if it needs confirmation, or **Correct entry** to make a new active revision.

The base route is `/api/languages/{language_id}`. Use GET and POST on `/knowledge/{kind}`, where kind is `vocabulary`, `sentences`, or `grammar`. GET `/knowledge/{kind}/{entry_id}` returns the current entry. GET and POST on its `/revisions` route list history and create a correction. POST to the entry’s `/confirm` route with `expected_revision` to self-confirm an existing pending entry. GET `/knowledge-stats` returns current counts, including `ready_count` and `needs_confirmation_count`.

The list accepts `page`, `page_size`, `search`, `script`, `status`, and `category`. Status filters include `self_confirmed`, `approved`, `ready`, and `needs_confirmation`. Corrections and legacy confirmations include `expected_revision` to protect against changes to a newer revision. The reusable `KnowledgeService.eligible_for_ai(language_id, kind=None)` selects current confirmed knowledge for conversation retrieval. Keep the local single-user prototype bound to loopback and upgrade the SQLite database to Alembic head before starting the API. An authenticated access model is future work.

### Windows Command Prompt

Backend, from the repository root with the virtual environment already created. Run `python -m venv .venv` in backend for a fresh installation.

```bat
cd backend
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.venv\Scripts\python.exe -m alembic upgrade head
.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Frontend, from the repository root in another terminal

```bat
cd frontend
npm.cmd ci
npm.cmd run dev -- --host 127.0.0.1
```
