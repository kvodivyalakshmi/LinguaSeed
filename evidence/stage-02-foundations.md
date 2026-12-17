# Stage 02 Application Foundations and Language Registration

## Objectives and decisions

Implement the registry, its local persistence, and the public-facing workflow. Alembic owns the SQLite schema. The database enforces slug uniqueness, including for concurrent requests. Slugs use Unicode compatibility normalization and case folding. Original text, writing scripts, and UTC timestamps remain available through the API. Codes are optional and use syntax validation without a registry lookup. Counts start at zero in the API schema while knowledge tables remain planned. The real browser workflow uses a disposable database. Neither test suite seeds normal application data.

The built-in ImageGen tool produced [the homepage illustration](../frontend/public/language-seed.png). The generation prompt follows.

> Editorial botanical illustration for LinguaSeed AI, an AI platform learning from many languages. Cream paper backdrop, a central delicate teal and forest-green seedling growing from layered seed shapes, surrounded by thin orbital paths connecting abstract speech bubbles and subtle seed-like nodes. Refined screenprinted texture, restrained colors, airy balanced square composition, premium scientific field-guide aesthetic. No typography, letters, or watermark.

Model provenance is recorded in [model usage](model-usage.md).

## File inventory

Created

- `backend/alembic.ini`
- `backend/app/api.py`
- `backend/app/config.py`
- `backend/app/database.py`
- `backend/app/main.py`
- `backend/app/models.py`
- `backend/app/repositories.py`
- `backend/app/schemas.py`
- `backend/app/services.py`
- `backend/migrations/env.py`
- `backend/migrations/script.py.mako`
- `backend/migrations/versions/0001_create_languages.py`
- `backend/requirements-dev.txt`
- `backend/requirements.txt`
- `backend/tests/serve_e2e.py`
- `backend/tests/test_languages.py`
- `evidence/stage-02-foundations.md`
- `frontend/index.html`
- `frontend/package-lock.json`
- `frontend/package.json`
- `frontend/playwright.config.ts`
- `frontend/public/language-seed.png`
- `frontend/src/App.tsx`
- `frontend/src/Languages.tsx`
- `frontend/src/RegisterLanguage.tsx`
- `frontend/src/api.ts`
- `frontend/src/main.tsx`
- `frontend/src/styles.css`
- `frontend/tests/registry.test.tsx`
- `frontend/tests/workflow.spec.ts`
- `frontend/tsconfig.json`
- `frontend/vite.config.ts`

Updated

- `.gitignore`
- `README.md`
- `docs/database-design.md`
- `docs/roadmap.md`
- `evidence/README.md`
- `evidence/model-usage.md`

## Dependency installation and verification

| Command | Observed result |
| --- | --- |
| `python -m venv .venv` and `python -m pip install -r requirements-dev.txt` using the virtual environment | Installed FastAPI 0.121.3, Uvicorn 0.38.0, SQLAlchemy 2.0.44, Alembic 1.17.2, Pydantic 2.12.4, HTTPX 0.28.1, and pytest 9.0.1 plus transitive dependencies. Python 3.13.17 was used. |
| `python -m pytest -q` using the virtual environment | 13 passed. Verified health, CORS, validation, duplicate handling, Unicode and scripts, two distinct synthetic configurations, list and detail retrieval, invalid and unknown IDs, and persistence across application lifespans. Starlette reported one dependency deprecation warning. |
| `npm.cmd install --no-audit --no-fund` | Installed 165 packages and generated the lockfile. Node v24.15.0 and npm 11.12.1 were used. The manifest lists React, React DOM, React Router, Lucide React, Vite, Tailwind CSS, TypeScript, Vitest, Testing Library, jsdom, and Playwright with exact direct versions. npm reported a transitive whatwg-encoding deprecation. |
| `npm.cmd run typecheck` | Passed. |
| `npm.cmd run build` | Passed. Vite generated the production bundle. |
| `npm.cmd test` | 3 passed. Covered registration and detail navigation, search and zero counts, and duplicate feedback. |
| `npm.cmd run test:e2e` | 1 passed in Microsoft Edge. Exercised the home entry point, empty registry, real registration with multiple scripts, details and reload, mobile registry search, and horizontal fit at 375 px on the registry, form, and homepage. The runner emitted a terminal color environment warning. |
| `python -m pip check` and `python -m alembic upgrade head` / `python -m alembic check` using the virtual environment | No broken requirements or schema drift. A SQLite count query confirmed zero rows in the normal local registry. |
| `git diff --check`, `git status --short --untracked-files=all`, and `git check-ignore` | No whitespace errors. Git listed the intended changes and confirmed ignores for local SQLite, the Python virtual environment, Node dependencies, builds, and browser test results. Git emitted Windows line-ending conversion notices. |

The default PowerShell sandbox helper failed to start. Project reads, writes, and checks ran through approved PowerShell commands. The first frontend write exceeded the Windows command length limit. Smaller batches resolved the error. No commit or push command was executed.

## Manual verification

The project owner confirmed that the website ran locally and that Sourashtra was registered with Latin, Tamil, and Sourashtra writing scripts. The supplied dashboard and detail captures show the saved record with those three script tags and zero vocabulary, sentence, and grammar-rule counts. Swagger shows a successful `GET /api/languages` response with the same record and scripts.

The automated test results are recorded above. The initial empty SQLite count was measured before the manual registration.

## Screenshot gallery

![Stage 02 prompt in Codex with GPT-6.2-Sol and medium reasoning visible](screenshots/stage-02/01-model-selection.png)

*Codex model and reasoning displayed alongside the Stage 02 prompt.*

![Codex completion summary showing the Stage 02 implementation and folder structure](screenshots/stage-02/02-codex-summary.png)

*Stage 02 implementation summary, including the completed registry and project structure.*

![LinguaSeed AI homepage with its tagline, seedling illustration, and two entry points](screenshots/stage-02/03-homepage.png)

*The local homepage shows the Start Teaching and Explore Languages actions.*

![Blank Add a language form with standard writing-script choices and a custom script field](screenshots/stage-02/04-registration-form.png)

*The registration form before entry, with required fields and writing-script options.*

![Language registry showing one Sourashtra record with three scripts and zero knowledge counts](screenshots/stage-02/05-language-dashboard.png)

*The populated registry shows the Sourashtra card, script tags, and search field.*

![Sourashtra details with Latin, Tamil, and Sourashtra script tags and Coming Soon features](screenshots/stage-02/06-language-details.png)

*The saved record shows all three scripts, zero knowledge counts, and the six planned features.*

![FastAPI Swagger UI showing the health and three language routes](screenshots/stage-02/07-swagger-api.png)

*Swagger displays the four Stage 02 API operations.*

![Swagger GET languages response showing HTTP 200 and the saved Sourashtra record](screenshots/stage-02/08-test-results.png)

*Manual API verification. The language list returned HTTP 200 and the saved Sourashtra record with all three scripts.*

## Limitations and pending verification

Stage 02 supports registration and viewing. Editing, deletion, authentication, teaching, review, translation, and deployment are later capabilities. The local API is intended to bind to loopback. The list returns all records, with search performed in the browser.

The [evidence index](README.md#evidence-still-to-capture) lists the remaining competition captures and manual checks. See the [model usage log](model-usage.md) for verified settings and attribution limits.

## Original Stage 02 prompt

```text
Project: LinguaSeed AI
Stage 02: Application Foundations and Language Registration

Stage 01 has been completed and pushed to GitHub.

Before implementing anything, read the following files:

- AGENTS.md
- README.md
- docs/architecture.md
- docs/database-design.md
- docs/roadmap.md
- evidence/README.md
- evidence/model-usage.md

Follow the existing project architecture and
development guidelines.

OBJECTIVE

Build the first functional version of LinguaSeed AI
where users can register and manage languages.

The application should be designed as a professional,
competition-ready AI product with a clean, modern
and responsive user interface.

--------------------------------------------------
1. BACKEND DEVELOPMENT
--------------------------------------------------

Use:
- Python
- FastAPI
- SQLAlchemy
- SQLite
- Alembic
- Pydantic

Implement a modular backend with separate layers for:

- API routes
- Database models
- Request and response schemas
- Business logic
- Database repositories
- Configuration

Implement the following REST API endpoints:

GET  /api/health
POST /api/languages
GET  /api/languages
GET  /api/languages/{id}

Language registration should support:

- Unique internal ID
- Language name
- Automatically generated unique slug
- Native language name (optional)
- Standardized language code (optional)
- Country (optional)
- Region (optional)
- Multiple writing scripts
- Description (optional)
- Creation timestamp
- Updated timestamp

Requirements:

- Support Unicode characters.
- Support languages without standardized codes.
- Allow multiple writing scripts.
- Validate all inputs.
- Prevent duplicate registrations by slug.
- Return meaningful error messages.
- Maintain persistent SQLite storage.
- Keep local database files outside Git.
- Configure CORS appropriately for local development.

--------------------------------------------------
2. FRONTEND DEVELOPMENT
--------------------------------------------------

Use:
- React
- TypeScript
- Vite
- Tailwind CSS
- Lucide React icons

Product name: LinguaSeed AI

Tagline:
Every language deserves a place in AI.

DESIGN EXPECTATIONS

Create a visually appealing, professional AI
product that would impress competition judges.

Design direction:

- Nature-inspired visual identity.
- Deep forest green, soft cream and teal accents.
- Original minimal sprout or seed logo.
- Modern typography.
- Generous spacing.
- Subtle transitions and animations.
- Responsive desktop and mobile layouts.
- Accessible controls and readable contrast.
- Consistent design system.

Avoid generic admin dashboard templates, excessive
gradients, unnecessary decorative elements and
cluttered layouts.

--------------------------------------------------
3. WEBSITE PAGES
--------------------------------------------------

A. HOME PAGE

Include:

- LinguaSeed AI logo and navigation.
- Strong hero section.
- Tagline and short product explanation.
- Primary button: Start Teaching
- Secondary button: Explore Languages

Explain the three core concepts:

1. Teach
   Share your language knowledge naturally.

2. Learn
   Build a validated language knowledge base.

3. Connect
   Make language knowledge available to AI
   applications through APIs and MCP.

Include an original visual illustration representing
language diversity and AI learning.

The Start Teaching button should guide users to
select or register a language.

Clearly indicate features planned for future stages.

B. LANGUAGE DASHBOARD

Include:

- Registered language count.
- Add New Language button.
- Search languages.
- Language cards.
- Empty state for first-time users.

Each language card should display:

- Language name
- Native name if available
- Country or region
- Supported writing scripts
- Vocabulary count
- Sentence count
- Grammar rule count
- View Language button

Use actual database values.
Knowledge counts should initially be zero.

C. ADD NEW LANGUAGE

Create a user-friendly registration form.

Allow selection of multiple writing scripts and
custom script names.

Provide clear validation, loading states, success
messages and error handling.

After registration, automatically navigate to the
registered language's details page.

D. LANGUAGE DETAILS PAGE

Display the registered language information.

Show the future capabilities:

- Teach through Conversation
- Teach through Forms
- Vocabulary
- Sentences
- Grammar Rules
- Translation Playground

Clearly mark unimplemented features as Coming Soon.

Do not implement Stage 03 functionality yet.

--------------------------------------------------
4. TESTING AND VERIFICATION
--------------------------------------------------

Implement automated tests using pytest and
appropriate frontend testing tools.

Verify:

- Backend health endpoint.
- Successful language registration.
- Duplicate registration handling.
- Unicode text handling.
- Multiple writing scripts.
- Missing required fields.
- Retrieval of registered languages.
- Retrieval of an individual language.
- Handling of invalid language IDs.
- Database persistence after restart.
- Registration of two distinct synthetic language
  configurations.
- Frontend production build.
- TypeScript validation.

If browser testing is available, verify the complete
registration workflow and responsive layout.

Do not populate the actual application database
with fictional language data.

--------------------------------------------------
5. DOCUMENTATION AND CODEX EVIDENCE PACK
--------------------------------------------------

Update:

- README.md
- docs/roadmap.md
- docs/database-design.md if required
- evidence/README.md
- evidence/model-usage.md

Create:

- evidence/stage-02-foundations.md

Record:

- Original Stage 02 prompt
- Development objectives
- Model and reasoning effort when verifiable
- Implementation decisions
- Files created and modified
- Dependencies installed
- Commands executed
- Actual test results
- Errors encountered and resolutions
- Known limitations
- Pending manual verification

Never fabricate development evidence or test results.

Provide a section listing screenshots that I should
capture manually for competition submission.

--------------------------------------------------
6. DEVELOPMENT CONSTRAINTS
--------------------------------------------------

- Do not integrate any LLM or paid API yet.
- Do not implement RAG or vector databases.
- Do not implement MCP yet.
- Do not implement conversational teaching yet.
- Do not invent Sourashtra vocabulary.
- Do not hardcode language-specific business logic.
- Preserve Stage 01 documentation and evidence.
- Do not expose credentials or private information.
- Do not commit or push changes automatically.

--------------------------------------------------
7. FINAL OUTPUT
--------------------------------------------------

Install the required dependencies, implement the
features and run all available tests.

Provide:

1. Implementation summary.
2. Project folder structure.
3. Dependencies installed.
4. Backend startup commands for Windows PowerShell.
5. Frontend startup commands for Windows PowerShell.
6. Local website URL.
7. FastAPI Swagger documentation URL.
8. Automated test results.
9. Evidence pack updates.
10. Known issues.
11. Manual verification instructions.

Complete the working implementation rather than
only providing a development plan.
```
