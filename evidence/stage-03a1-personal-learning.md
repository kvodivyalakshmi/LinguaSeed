# Stage 03A.1 Simplified Personal Learning Workflow

## Product refinement

Following the project owner’s manual usability testing, the competition MVP prioritizes personal learning. Independent review added unnecessary friction for a single native speaker. The speaker confirms their own language knowledge and can correct it immediately.

| Previous Stage 03A workflow | Revised Stage 03A.1 workflow |
| --- | --- |
| Enter, review, confirm and save, pending independent review | Enter, Review and Save, Confirm and Save, self-confirmed and ready to use |
| Correct an entry and create a new pending revision | Correct an entry and create a new active self-confirmed revision, retaining the previous revision |
| Existing pending submissions await a reviewer | Open a pending entry and choose Confirm Entry after inspecting its content |

## Implementation decisions

- The database stores `self_confirmed` separately from `approved`. Manual save and correction are explicit confirmation operations. The server controls the status and records a UTC `confirmed_at` timestamp. Client-supplied approval or source-type overrides are rejected.
- Existing pending and draft revisions require explicit confirmation. POST `/api/languages/{language_id}/knowledge/{kind}/{entry_id}/confirm` accepts the expected revision number. The entry's source and revision ID remain intact. A stale, rejected, or already-confirmed revision cannot be made active by this operation.
- A new correction retains the predecessor’s content, confirmation timestamp, and original status in `superseded_from_status`. A correction of an independently approved entry is self-confirmed. Its historical approval is preserved.
- The repository and `KnowledgeService.eligible_for_ai(language_id, kind=None)` select only current revisions with `self_confirmed` or `approved` status. Future AI and imported drafts must be explicitly confirmed. The service is ready for reuse by conversational teaching.
- Dashboard totals count logical entries. `ready_count` counts current confirmed states, and `needs_confirmation_count` counts current pending and draft states. Previous pending and approved count fields preserve their original meanings. Grouped knowledge browser filters use the same conditions as the dashboard.
- The existing UI uses personal language, a review step, clear success messages, and an explicit legacy confirmation action. The local prototype relies on a single trusted speaker and loopback startup.

## Database migration and preservation

SQLite backup API created a consistent pre-migration copy at `local-data/backups/pre-03a1-20261218T173612844224Z.sqlite3`. The backup is ignored by Git. Its integrity and foreign-key checks passed at revision `0002`. It contained one language and zero rows in the five knowledge tables.

Alembic revision `0003` adds the self-confirmed status and two nullable history fields. SQLite batch migration runs in one explicit transaction with foreign-key enforcement suspended on the migration connection and a foreign-key check before commit. The check constraint continues to distinguish independent approval. No legacy status is automatically promoted.

After applying migration, all previously existing columns and rows in the six data tables matched the backup. SQLite integrity and foreign-key checks passed and Alembic reported no schema drift. The API returned Sourashtra with Latin, Tamil and Sourashtra scripts and zero knowledge entries. A separate populated disposable migration test verified preservation of a legacy pending revision, its superseded predecessor, source information, attributes and related forms before explicit confirmation. No fictional knowledge was introduced into the local application database.

## Changed files

- Backend model, schema, repository, service and API in `backend/app/knowledge/`
- Language response schema in `backend/app/schemas.py`
- New migration `backend/migrations/versions/0003_personal_confirmation.py` and transaction handling in `backend/migrations/env.py`
- Regression suite `backend/tests/test_knowledge.py`
- Frontend dashboard, home copy, API types and styles in `frontend/src/Languages.tsx`, `App.tsx`, `api.ts` and `styles.css`
- Knowledge UI in `frontend/src/knowledge/api.ts`, `TeachingForm.tsx`, `Summary.tsx` and `Workspace.tsx`
- Frontend tests in `frontend/tests/teaching.test.tsx`, `registry.test.tsx` and `workflow.spec.ts`
- `AGENTS.md`, `README.md`, `docs/architecture.md`, `docs/database-design.md`, `docs/roadmap.md`, the evidence index, model log and this new record

## Model and dependencies

The existing Python and npm dependencies were reused without additions or upgrades. Codex performed the implementation. A stage-specific model identifier and reasoning setting were unavailable for verification. Capture the model selection or session metadata if available. The Stage 03A model capture remains associated with its original stage. [Model usage](model-usage.md)

## Tests and results

| Command or check | Actual outcome |
| --- | --- |
| Backend virtual environment `python -m pytest -q` | 28 passed, including the earlier registry and structured-teaching tests, current self-confirmed submissions and corrections, unconfirmed eligibility exclusion, explicit legacy confirmation, approval-forgery rejection, grouped filters, language isolation, logical counts and migration with populated legacy relationships. One existing Starlette dependency deprecation warning. |
| Backend virtual environment `python -m pip check` | No broken requirements. |
| `npm.cmd run typecheck` | Passed. |
| `npm.cmd run build` | Passed. |
| `npm.cmd test` | Seven passed, including review, cancel without POST, explicit confirmation UI, personal progress and earlier registration cases. |
| `npm.cmd run test:e2e` | Two passed in Microsoft Edge. Covered registration, responsive registry, personal word, sentence and grammar teaching, alternatives, cancellation, filtering, correction history and updated progress. The existing terminal-color environment warning was emitted. |
| SQLite backup, `alembic upgrade head`, `alembic check`, comparison and API reads | Passed. Verified original table content, referential integrity, language registration and scripts. |

## Limitations and manual evidence

The browser automated workflow covers new self-confirmed saves and corrections, with legacy confirmation covered directly by backend and frontend unit tests. The current user database had no pending entries to demonstrate. The local app has no authentication or community authorization. The migration requires an online SQLite connection to perform its batch table copy. An LLM provider is a later stage.

Capture the Stage 03A.1 Codex model selection if available, the teaching options, Review and Save preview, friendly success message, Self-confirmed badge, dashboard totals, legacy Confirm Entry before and after using a disposable fixture, correction history, mobile layout and test output. Keep the backup and any private speaker content outside public evidence.

## Automated screenshot gallery

Captured in Microsoft Edge on 2026-12-22 with a 1440 × 900 viewport. Longer pages use full-page capture. The gallery uses a fresh fictional language in an isolated SQLite database. New saves and corrections were performed through the real UI and verified by Playwright. See the [automated verification report](stage-03a1-test-results.md) for results and image dimensions.

![Language dashboard showing the fictional registry and actual fixture counts.](screenshots/stage-03a1/01-language-dashboard.png)

*Language dashboard showing the fictional registry and actual fixture counts.*

![Three structured teaching options.](screenshots/stage-03a1/02-teaching-options.png)

*Three structured teaching options.*

![Filled word form with an additional meaning and alternative spelling.](screenshots/stage-03a1/03-teach-word.png)

*Filled word form with an additional meaning and alternative spelling.*

![Review and Save preview showing the original value, meaning, variant and synthetic source.](screenshots/stage-03a1/04-review-contribution.png)

*Review and Save preview showing the original value, meaning, variant and synthetic source.*

![Vocabulary browser showing five self-confirmed fictional words.](screenshots/stage-03a1/05-vocabulary-list.png)

*Vocabulary browser showing five self-confirmed fictional words.*

![Sentence browser showing five fictional bilingual entries, including paired expressions.](screenshots/stage-03a1/06-sentence-list.png)

*Sentence browser showing five fictional bilingual entries, including paired expressions.*

![Grammar rule detail with a plain-text pattern, examples, context and exception.](screenshots/stage-03a1/07-grammar-rule.png)

*Grammar rule detail with a plain-text pattern, examples, context and exception.*

![Saved word with its Self-confirmed badge and first revision.](screenshots/stage-03a1/08-self-confirmed.png)

*Saved word with its Self-confirmed badge and first revision.*

![Sentence detail showing separate speaker and subject gender and an alternative expression.](screenshots/stage-03a1/09-gender-variation.png)

*Sentence detail showing separate speaker and subject gender and an alternative expression.*

![Corrected active word alongside its expanded superseded original revision.](screenshots/stage-03a1/10-revision-history.png)

*Corrected active word alongside its expanded superseded original revision.*

![Swagger UI showing all eleven API operations and schemas.](screenshots/stage-03a1/11-swagger-api.png)

*Swagger UI showing all eleven API operations and schemas.*

The exact Stage 03A.1 model selection still requires manual evidence. The two previously supplied application screenshots are preserved with their original checksums in Git-ignored local storage.

## Original task prompt

The user message repeated the same complete Stage 03A.1 instructions three times. A single complete copy is preserved here.

```text
Project: LinguaSeed AI
Stage 03A.1: Simplified Personal Learning Workflow

Stage 03A has already been implemented.

This is a product requirement change to simplify
the application for the upcoming competition.

Read AGENTS.md, existing documentation, database
models, frontend implementation and evidence records
before making changes.

Do not rebuild the application from scratch.
Modify the existing implementation.

==================================================
1. REVISED PRODUCT VISION
==================================================

LinguaSeed AI is initially a personal AI language
teaching platform.

A single native speaker should be able to teach
the application their mother tongue through
structured forms and, in future stages, natural
conversations.

The experience should feel like teaching a friend
a new language.

The native speaker is the primary authority for
their personal language knowledge.

Community contributions, independent reviewers,
authentication, administrator roles and community
voting are future enhancements.

The competition MVP should remain simple and
easy to demonstrate.

==================================================
2. SIMPLIFY THE REVIEW WORKFLOW
==================================================

Current workflow:

User enters knowledge
-> Review contribution
-> Confirm and Save
-> Pending independent review

Required workflow:

User enters knowledge
-> Review contribution
-> Confirm and Save
-> Self-confirmed
-> Immediately available for personal use

Apply this workflow to:

- Vocabulary
- Sentences
- Grammar rules
- Corrections
- Alternative spellings
- Alternative expressions

A manually entered contribution that the user
explicitly confirms should immediately become
usable personal knowledge.

Do not require another reviewer.

Do not simply rename Pending Review in the UI.
Implement the actual backend and database logic.

Distinguish self-confirmed knowledge from
independently approved knowledge.

==================================================
3. KNOWLEDGE VALIDATION RULES
==================================================

Apply the following rules:

Manual contribution confirmed by the user:
- Self-confirmed
- Ready for personal AI usage

User-confirmed correction:
- Self-confirmed
- Latest revision becomes active
- Previous revision remains in history

AI-generated suggestion in future:
- Requires user confirmation

Imported dataset entry in future:
- Requires user confirmation

Do not automatically trust unconfirmed external
datasets or AI-generated predictions.

Provide a reusable backend method for retrieving
knowledge eligible for future AI usage.

Only current, confirmed, active knowledge should
be returned by this method.

Do not integrate an LLM yet.

==================================================
4. EXISTING DATABASE AND MIGRATION
==================================================

Preserve:

- Existing registered languages
- Vocabulary
- Sentences
- Grammar rules
- Writing scripts
- Alternative forms
- Revision history
- Contribution provenance

Create a consistent database backup before
performing any migration.

Use Alembic migrations where required.

Existing pending entries should remain available
for explicit user confirmation.

Provide a simple Confirm Entry action for existing
pending contributions.

Do not falsely represent self-confirmed knowledge
as independently reviewed.

Retain compatibility with a future community
review workflow without implementing it now.

==================================================
5. USER INTERFACE SIMPLIFICATION
==================================================

Update the existing frontend to use simple,
friendly language.

Replace unnecessary references to:

- Independent reviewers
- Pending independent review
- Community approval
- Contributor management

Use user-friendly terminology such as:

- Teach a Word
- Teach a Sentence
- Teach a Grammar Rule
- Review and Save
- Self-confirmed
- Ready to use
- Needs confirmation
- My Knowledge Base
- Correct entry

After saving a word, display a friendly message:

"Word saved successfully. It is now available
in your knowledge base."

Provide similar messages for sentences and
grammar rules.

Keep the existing visual identity and responsive
design.

Avoid unnecessary redesign or additional complexity.

==================================================
6. DASHBOARD CHANGES
==================================================

Update the dashboard and language details page
to display:

- Words
- Sentences
- Grammar rules
- Ready to use
- Needs confirmation, when applicable

Calculate all counts from actual database records.

Do not count previous revisions as additional
knowledge entries.

Display a simple progress summary such as:

"You have taught 10 words, 5 sentences and
2 grammar rules."

Use actual values dynamically.

Do not display fabricated learning scores,
confidence percentages or translation accuracy.

==================================================
7. KNOWLEDGE BROWSER
==================================================

Update the knowledge browser to support:

- Self-confirmed status
- Needs confirmation status
- Search and filtering
- Correct entry
- Revision history
- Confirm existing pending entries

Ensure user corrections are immediately available
after confirmation.

Preserve the original contribution history.

Do not require authentication for this local
single-user competition prototype.

Do not expose an unrestricted shared public
database.

==================================================
8. FUTURE APPLICATION PLAN
==================================================

Update the roadmap to reflect the revised
competition MVP.

Stage 03A:
Structured teaching through forms.
Already implemented.

Stage 03A.1:
Simplified personal learning workflow.
Current task.

Stage 03B:
Conversational AI teaching.

Stage 03C:
AI-assisted knowledge extraction and grammar
pattern discovery.

Stage 04:
Translation, sentence prediction and human
corrections.

Stage 05:
MCP integration and evaluation.

Stage 06:
Deployment, evidence consolidation and competition
submission.

Move the following to future scope:

- Community-based review
- Multiple contributor roles
- Authentication
- Community voting
- Advanced dataset importing
- Speech recognition
- Text-to-speech

Do not implement future stages now.

==================================================
9. AUTOMATED TESTING
==================================================

Update existing tests to reflect the revised
product requirements.

Verify:

- Manual word submission becomes self-confirmed.
- Manual sentence submission becomes self-confirmed.
- Grammar submission becomes self-confirmed.
- Review cancellation does not save data.
- Existing pending entries can be confirmed.
- Unconfirmed entries are excluded from AI-ready
  knowledge.
- Corrected entries become active immediately.
- Previous revisions remain accessible.
- Historical revisions do not inflate statistics.
- Duplicate detection continues to work.
- Dashboard counts are accurate.
- Language isolation is maintained.
- Existing language registrations are preserved.
- Independent approval cannot be forged through
  the API.
- Existing Stage 02 and 03A functionality works.

Run backend tests, frontend tests, TypeScript
checks, production build and browser tests
where available.

Use disposable test databases.

==================================================
10. CODEX EVIDENCE PACK
==================================================

Create:

evidence/stage-03a1-personal-learning.md

Update:

- evidence/README.md
- evidence/model-usage.md
- docs/architecture.md
- docs/database-design.md
- docs/roadmap.md
- README.md
- AGENTS.md where necessary

Document this as a product requirement refinement
following manual usability testing.

Explain that independent review introduced
unnecessary friction for a single native speaker
and that the competition MVP now prioritizes
personal learning.

Preserve all previous evidence and original prompts.

Record implementation decisions, actual test
results, migration details, model usage when
verifiable and screenshot recommendations.

==================================================
11. CONSTRAINTS
==================================================

- Do not rebuild the project.
- Do not introduce unnecessary dependencies.
- Do not integrate paid APIs.
- Do not integrate LLMs yet.
- Do not implement conversational teaching yet.
- Do not implement authentication.
- Do not implement community management.
- Do not remove revision history.
- Do not reset the database.
- Do not hardcode Sourashtra-specific functionality.
- Do not commit or push automatically.

==================================================
12. FINAL OUTPUT
==================================================

Complete the implementation and provide:

1. Summary of changes.
2. Previous versus revised workflow.
3. Database migration and backup details.
4. Existing data preservation confirmation.
5. Automated test results.
6. Windows Command Prompt startup instructions.
7. Manual verification checklist.
8. Evidence pack updates.
9. Known limitations.
10. Readiness for conversational AI integration.
```
