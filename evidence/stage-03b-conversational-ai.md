# Stage 03B Conversational AI Teaching

**Run date** 2026-12-26

For the subsequent multi-lesson and recall changes, see [Stage 03B.1](stage-03b1-conversation-improvements.md).

## Understand

The existing personal teaching workflow already supports Unicode, registered scripts, validated alternatives, examples, grammatical attributes, self-confirmation and revision history. The speaker needs to be able to teach in their own words and decide what becomes personal knowledge. Git started clean on `main`. The previous stage records and model attribution are preserved.

## Plan

The initial design used one provider request per turn. The live teaching fix adds local matching and one bounded retry for recoverable response failures. Keep the local conversation separate from the confirmed knowledge base until the speaker selects **Confirm and Save**. Reuse the existing service, revision checks and review form. Test with fictional languages and a disposable database.

## Build

- `backend/app/conversation/` contains the scoped API, SQLite model, learner logic and provider protocol. The Groq adapter reads `backend/.env` on demand, requests JSON and validates it with Pydantic. The SDK timeout is 25 seconds with zero automatic retries.
- The service selects current eligible knowledge and ranks lexical matches. The request includes at most four excerpts, six recent messages, the active extraction, the current message, language name and scripts. The learner uses controlled questions and checks proposed target forms and meanings against speaker material.
- The existing knowledge service and repository support a server-selected `conversation` source and a shared transaction. A confirmed correction keeps the prior revision. Cancelling clears the draft. An outdated conversation or revision returns a conflict.
- `frontend/src/Conversation.tsx` and `conversation.css` provide the chat, history, mobile controls, starters, privacy notice and retry feedback. The existing teaching and summary components supply the inline review and editor. Language details and the dashboard fetch updated counts.
- `backend/requirements.txt` adds Groq 1.7.0 and python-dotenv 1.2.5. The placeholder file `backend/.env.example` describes both settings. Git confirmed that `backend/.env` is ignored and untracked. The local database and backup are ignored.

## Test

| Check | Observed result |
| --- | --- |
| Backend virtual environment `python -m pytest -q` | 43 passed. One Starlette dependency deprecation warning. |
| `python -m pip check` | No broken requirements. |
| `python -m alembic check` | No new upgrade operations detected. |
| Frontend `npm.cmd test` | 9 passed across three files. |
| `npm.cmd run typecheck` | Passed. |
| `npm.cmd run build` | Passed. |
| `npm.cmd run test:e2e` | 3 Edge workflows passed, including the 375-pixel chat, reload, edit, cancellation and confirmation. |
| `npm.cmd run evidence:capture -- stage-03b.spec.ts` | One Edge scenario passed and published seven validated PNGs. |

The backend suite mocks the SDK and tests short answers, scripts, Unicode, sentence and grammar extraction, variations, duplicate handling, cancellation, confirmation, correction history, stale requests, language isolation, persistence and failure handling. Frontend tests cover multiline input, retry and explicit confirmation. Playwright emitted its existing terminal-color warning.

### Groq connectivity

A minimal synthetic extraction with the configured `openai/gpt-oss-120b` model returned the exact fictional form and English meaning. The first strict schema request received HTTP 400 because the provider rejected a nullable enum expressed with `anyOf`. A diagnostic request confirmed that schema issue. JSON object mode with the schema in the prompt and Pydantic validation succeeded. The connectivity check used no private records and wrote no database rows. The [model log](model-usage.md) records attribution.

### Live teaching regression check

A manual duplicate lesson produced the generic incomplete-response message. Four small synthetic requests used the configured model through the Groq SDK. Only finish reasons, content availability, JSON shape and validation diagnostics were inspected. No private lesson was sent. The original failed completion was unavailable.

| Request | Observation |
| --- | --- |
| Original provider, first fictional pair | One choice, finish reason `stop`, content present, JSON object with 13 fields. Pydantic accepted the extraction. |
| Original provider, second fictional pair | One choice, `stop`, content present, JSON object with 13 fields. The empty `explanation` failed validation with `string_too_short`. |
| Revised provider, second pair | One choice, `stop`, content present, JSON object with only `kind: null`. The schema accepted it, but the model skipped the repeated lesson. |
| Revised prompt, same pair | One choice, `stop`, content present, JSON object with nine fields. Pydantic accepted omitted metadata and returned the exact fictional word and meaning. |

The follow-up backend run of `python -m pytest -q --tb=short` passed **63 tests** with the existing Starlette deprecation warning. Twenty new cases cover omitted and blank optional fields, sparse short replies, local duplicates, ambiguity, malformed JSON, unsupported enum labels, empty choices and content, truncation, invalid structure, bounded recovery and a non-retryable finish reason. The browser and frontend results above are from the original Stage 03B run.

A read-only service check used the reported sentence and the actual eligible entries with a provider that would fail on any call. The local match returned a duplicate acknowledgment with no draft. Comparing the six pre-existing tables with the backup again confirmed every row, including all 11 entries. Integrity and foreign-key checks passed.

## Review

### Live teaching fix

The retrieval excerpt represented absent explanations and context as empty strings. Groq could echo them. The original `Extraction` allowed null values but required all keys, and the shared text validator rejected empty strings. The provider converted all validation errors into a single message. The synthetic reproduction identifies the empty explanation as a concrete failure path. The exact original response is unknown.

The fix in `backend/app/conversation/provider.py` sets optional defaults, converts blank optional text to null, keeps the lesson discriminator required and supplies a JSON example. It distinguishes empty responses, truncation, invalid JSON, invalid labels and schema errors. Recoverable output failures get at most one retry with a 2,400-token cap and the same 25-second request timeout. The SDK still has automatic retries disabled. Authentication, rate limits, network errors and blocked completions do not trigger a retry.

`backend/app/conversation/service.py` sends absent excerpt fields as null. It checks complete, unambiguous word and meaning statements against confirmed entries in the selected language before contacting Groq. The learner's reply uses stored spelling and meaning. Ambiguous matches remain subject to clarification. `backend/tests/test_conversation.py` exercises the provider and service through disposable databases.


The first browser run placed the chat fixture before the registry's empty-state check. Moving the scenario after the existing workflows resolved that failure. A backend test also exposed a cancelled form being reused as evidence for an unrelated turn. Grounding now uses the current message, the active extraction and the selected correction target. The gallery was visually reviewed for readability and synthetic content.

### Database preservation

SQLite's backup API created `local-data/backups/pre-03b-20261226T154717870733Z.sqlite3` before migration. The backup passed integrity and foreign-key checks. Alembic migrated revision `0003` to `0004` by adding the conversation table and index. Before and after the isolated runs, every column and row in the existing tables matched the backup.

| Table | Identical rows |
| --- | ---: |
| languages | 1 |
| knowledge_entries | 11 |
| knowledge_revisions | 12 |
| knowledge_contributions | 12 |
| knowledge_forms | 1 |
| knowledge_attributes | 34 |

The permanent database retained five words, five sentences and one grammar rule. It had zero conversation rows at the initial Stage 03B verification, before manual testing. Integrity and foreign-key checks passed after migration.

## Document

The [README](../README.md) covers startup, configuration and teaching. The [architecture](../docs/architecture.md), [database design](../docs/database-design.md) and [roadmap](../docs/roadmap.md) describe the implementation and stage boundaries. The evidence index links this report.

## Ship

The migrated local application is ready to run using the Windows Command Prompt instructions in the README. Changes are in the working tree. No commit, push or deployment was performed.

The prototype stores a whole thread as JSON and assumes a single local speaker. It extracts one lesson per turn. Lexical matching can miss paraphrases and spelling differences. The speaker should review interpretation, scripts and grammatical labels. Drafts survive reload, while edits made in the browser remain temporary until confirmed. Live verification covered synthetic vocabulary extraction and the follow-up duplicate regression checks. Browser workflows used mocks. Physical mobile hardware and assistive technology were outside this run.

## Automate

The [capture scenario](../frontend/evidence-capture/stage-03b.spec.ts) uses the shared gallery helper, an isolated API and a fictional provider. It verifies the draft, the zero count before confirmation, the saved source and status, cancellation, reload and dashboard count. The gallery helper validates PNG signatures, 1440 × 900 dimensions and file size before publishing.

### Automated screenshot gallery

![Welcome and conversation starters](screenshots/stage-03b/01-welcome.png)

![A clarification question](screenshots/stage-03b/02-clarification.png)

![Review before saving](screenshots/stage-03b/03-review.png)

![Editing the meaning](screenshots/stage-03b/04-edit.png)

![Saved and ready to use](screenshots/stage-03b/05-confirmed.png)

![Conversation history after cancellation](screenshots/stage-03b/06-history.png)

![Updated language dashboard](screenshots/stage-03b/07-dashboard.png)

## Original Stage 03B prompt

```text
Project: LinguaSeed AI
Stage 03B: Conversational AI Teaching

This is a continuation of an existing competition
project. Codex has been restarted.

Recover project context by reading:
- AGENTS.md
- README.md
- docs/architecture.md
- docs/database-design.md
- docs/roadmap.md
- evidence/README.md
- Previous stage evidence and model usage
- Relevant backend and frontend source files

Check Git status before implementation.

Stages 01, 02, 03A and 03A.1 are complete.

The application uses React, TypeScript, FastAPI,
SQLAlchemy and SQLite.

Existing knowledge includes 5 words, 5 sentences
and 1 grammar rule in Sourashtra.

Preserve all existing data and functionality.

OBJECTIVE

Implement conversational AI teaching through
which a native speaker naturally teaches AI
their mother tongue using a chat interface.

The AI acts as a curious language learner.
The user is the language expert and teacher.

1. GROQ INTEGRATION

Use the official Groq Python SDK.
Load credentials securely from backend/.env.

GROQ_API_KEY
GROQ_MODEL

Default model: openai/gpt-oss-120b

Implement a replaceable AI provider abstraction.
Use structured JSON output and Pydantic validation.

Never expose credentials in logs, frontend,
screenshots, Git or evidence files.

Verify .env is ignored and untracked.
Create .env.example with placeholders.

Handle invalid credentials, timeouts, rate limits,
network failures and malformed AI responses.

Keep existing manual teaching operational.

2. CONVERSATIONAL INTELLIGENCE

Enable Teach through Conversation from the
existing language details page.

The AI should support:

- Natural multi-turn conversations
- Vocabulary teaching
- Sentence teaching
- Grammar explanations
- Alternative spellings
- Gender-specific expressions
- Colloquial expressions
- Corrections and clarifications

Ask one relevant follow-up question at a time.

Recognize short answers using conversation context.

Never invent target language translations.
Preserve native speaker spelling and Unicode.
Support languages written in Latin characters.

3. EXISTING KNOWLEDGE INTEGRATION

Reuse KnowledgeService.eligible_for_ai().

Retrieve relevant confirmed knowledge from the
selected language before calling the LLM.

Recognize previously taught vocabulary.

Avoid duplicate entries.

Use lightweight lexical retrieval and limited
conversation history to minimize API usage.

Never mix knowledge between languages.

4. KNOWLEDGE EXTRACTION

Extract structured candidate information:

- Entry type
- Target language text
- English meaning
- Writing script
- Alternative forms
- Grammatical attributes
- Context and examples
- Missing information

Ask for clarification when necessary.

Display an editable knowledge preview card
inside the conversation.

Provide:

- Confirm and Save
- Edit
- Cancel

Never save knowledge without explicit user
confirmation.

Reuse existing knowledge services, duplicate
validation and revision history.

Confirmed knowledge becomes self-confirmed
and immediately available for personal use.

Record conversational teaching as its source.

5. CHAT INTERFACE

Create a polished ChatGPT-style interface
consistent with existing LinguaSeed branding.

Include:

- Selected language
- Friendly welcome message
- Suggested conversation starters
- User and AI message bubbles
- Multiline input
- Send button
- Loading indicator
- Inline confirmation cards
- New conversation
- Conversation history
- Responsive mobile layout

Persist conversations locally.

Update dashboard counts after confirmed saves.

6. DATABASE AND SAFETY

Create necessary Alembic migrations.

Back up the existing database before migration.
Verify preservation of existing language records
and all knowledge contributions.

Keep private conversations outside Git.

Explain in the UI that relevant messages and
knowledge are processed by Groq.

7. TESTING

Use mocked Groq responses for automated tests.

Test extraction, conversation context, duplicate
handling, confirmation, cancellation, corrections,
language isolation, persistence and API errors.

Run regression tests, frontend tests, TypeScript
checks, production build and browser tests.

Perform one minimal live Groq connectivity test
using synthetic data without revealing API keys.

8. AUTOMATED EVIDENCE

Reuse the existing screenshot automation.

Capture conversational teaching workflow using
synthetic data.

Create evidence/stage-03b-conversational-ai.md.

Update evidence index, model usage, README,
architecture and roadmap.

Document relevant competition lifecycle stages:
Understand, Plan, Build, Test, Review, Document,
Ship and Automate.

Record actual results only.

9. CONSTRAINTS

No advanced grammar discovery, automatic
translation, embeddings or MCP implementation yet.

Do not hardcode Sourashtra knowledge.
Do not reset the database.
Do not commit or push automatically.

Complete the working implementation.

Provide implementation summary, test results,
Groq connectivity status, database preservation
results, Windows CMD startup commands, manual
testing steps and known limitations.
```
