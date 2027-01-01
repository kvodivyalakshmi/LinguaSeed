# Stage 08A · Public interactive demo

**Status** · Local production preview verified. Deployment and hosted validation of the extended workflow are pending. The [Stage 07 record](stage-07-automation.md) includes the owner-reported first CI pass.

## Decisions and changes

- The [Vite configuration](../frontend/vite.config.ts) selects a separate entry and output directory when the flag is true. The public build requires the flag. It suppresses Vite environment exposure, restricts browser connections and checks the sample's SHA-256 before emitting the ZIP.
- [Home](../frontend/src/Home.tsx) shares the branding and illustration. The [demo](../frontend/src/demo/main.tsx) reuses the lesson summary and provides registration, review, confirmation, search, counts and reset. The [memory adapter](../frontend/src/demo/memory.ts) holds each tab's lessons in React state. The [fixture](../frontend/src/demo/sample.json) mirrors the archive. Confirmed practice entries are personal to the session.
- [Guides](../frontend/src/demo/Guides.tsx) use a scripted fictional conversation with local confirmation, retrieval and correction. The MCP selector illustrates six tools using sample data. No live model, MCP server, uploads, external provider or persistent database is available in the demo. Only the original sample is downloadable.
- Updated the npm manifest and lockfile for React Router DOM 7.18.8, removed obsolete router flags in the local entry and tests, and isolated normal browser tests from the demo flag. Added the [demo runner](../frontend/playwright.demo.config.ts), [browser tests](../frontend/demo-tests/demo.spec.ts), TypeScript inclusion and ignored build directory.
- Extended [CI](../.github/workflows/ci.yml) with a static build, fixture parity, bundle checks and Chromium workflows. Updated README, architecture, roadmap, hosting assessment, code review, evidence index, model usage and Stage 07. The [Render guide](../docs/render-deployment.md) gives the preview commands and release checks.

## Verification

Windows, Node.js 24.15.0, npm 11.12.1 and Edge. Codex assisted development. Exact model and reasoning settings are unverified. No model inference was used by the demo.

| Command or check | Result |
| --- | --- |
| `npm ci --include=dev --no-fund` | Clean install passed. The demo rebuilt with identical asset names and passed all three workflows again, including the content security policy and sample reset checks. |
| `npm run typecheck`, `npm run build`, `npm test` | Passed. 15 Vitest tests across four files. |
| `npm run test:e2e -- --reporter=list` | Six local Edge workflows passed using temporary SQLite and a fictional provider. |
| `npm audit --omit=dev` | Initially flagged React Router. Zero vulnerabilities after upgrade. |
| `npm audit` | Three high findings remain in test-only parse5 and ws. See the [review](../docs/code-review.md#stage-08a-static-demo). |
| `VITE_DEMO_MODE=true` and `npm run build:demo` | Passed with dummy Vite variables. Five files in the output. No API origin, dummy values, provider key name or Sourashtra text in the bundle scan. |
| `python -I -S -X utf8 backend/linguaseed_pack.py frontend/dist-demo/fictional-meadow.zip --word noru` | Validated Fictional Meadow 1.0.0. The alternate spelling returned nóru and tree. The emitted archive matched the original byte for byte. All five JSON files matched the UI fixture. |
| `CAPTURE_DEMO=true` and `npm run test:demo -- --reporter=list` | Three Edge workflows passed on a static preview with no backend listener on port 8000. Checked direct routes, reload, two tabs, review, counts, search, reset, storage, download, scripted correction, MCP examples and mobile widths. The request guard observed only same-origin static traffic. |
| `git diff --check` | Passed with Windows line-ending notices. |

The sandbox initially blocked esbuild and npm registry access. Authorized retries succeeded. The first build rejected a mistyped digest. The corrected pin matches the verified ZIP. The browser test initially counted the embedded example as standalone text. Separate assertions for the sentence, example and spelling passed. Local YAML parsing was unavailable in the system and backend Python environments. The extended Linux job and Render hosting remain unverified.

## Gallery

Playwright captured fictional data at 1440 × 900 and 390 × 844. The full-page images include content below the fold.

- [Desktop home](screenshots/stage-08a/01-home.png)
- [Review before confirmation](screenshots/stage-08a/02-review.png)
- [Updated dashboard](screenshots/stage-08a/03-dashboard.png)
- [Fictional Meadow](screenshots/stage-08a/04-sample.png)
- [Scripted correction](screenshots/stage-08a/05-conversation.png)
- [MCP demonstration](screenshots/stage-08a/06-integration.png)
- [Mobile home](screenshots/stage-08a/07-mobile.png)

## Original request

```text
Project: LinguaSeed AI
Stage 08A: Public Interactive Demo and Render
Static Site Deployment Preparation

Stages 01 through 07 are complete.

The first GitHub Actions run passed successfully.

Record the successful hosted CI run in Stage 07
evidence using this URL:

https://github.com/kvodivyalakshmi/LinguaSeed/actions/runs/52914368026

Identify it as user-reported unless independently
verified.

Read AGENTS.md, README.md, docs/architecture.md,
docs/stage-08a-hosting.md, docs/code-review.md
and existing frontend implementation.

OBJECTIVE

Prepare a safe, interactive public demonstration
for Render Static Sites using the existing React,
TypeScript and Vite frontend.

Preserve the complete local application.

1. DEMO MODE

Introduce a separate build-time configuration:

VITE_DEMO_MODE=true

Default must remain false for normal development.

Demo mode must work independently without:

- FastAPI backend
- SQLite database
- Groq API
- External AI services
- Authentication
- Paid infrastructure

Use a separate browser-local data adapter.

Preserve existing production API behavior
when demo mode is disabled.

2. PUBLIC DEMO EXPERIENCE

Reuse the existing homepage, branding,
illustrations and responsive components.

Add prominent actions:

- Try Interactive Demo
- Explore Sample Language
- View GitHub
- Run Full Application

Include a clear demo mode indicator.

Explain the project in simple language suitable
for competition judges.

Highlight the journey:

Teach → Confirm → Export → Integrate

3. SAMPLE LANGUAGE

Use the existing Fictional Meadow sample pack.

Provide preloaded vocabulary, sentences,
grammar and examples.

Additional fictional examples can be created
if necessary for a meaningful demonstration.

Do not publish private Sourashtra contributions,
personal information or conversation history.

4. INTERACTIVE TEACHING

Allow visitors to experience:

- Registering a temporary language
- Adding vocabulary
- Adding sentences
- Adding grammar rules
- Previewing and confirming contributions
- Searching knowledge
- Viewing updated dashboard counts

Store temporary changes in browser memory only.

Provide a Reset Demo button.

Refreshing the page resets the demo.

Ensure separate visitors cannot access
each other's data.

5. CONVERSATIONAL TEACHING DEMONSTRATION

Provide a guided interactive walkthrough of
the existing conversational teaching workflow.

Use clearly labelled scripted examples or
deterministic local interactions.

Show teaching, draft extraction, confirmation,
knowledge retrieval and correction.

Do not present simulated responses as live AI.

Explain that the full local application supports
live Groq-powered conversations.

6. PORTABILITY AND MCP

Provide a downloadable verified fictional
language pack.

Explain how independent applications consume
the ZIP.

Include a visual MCP demonstration using
fictional examples and actual tool names.

Link to GitHub integration documentation.

Clearly distinguish demonstrations from live
MCP execution.

7. SECURITY AND PRIVACY

No credentials, private files or personal data.

No backend calls in demo mode.

Do not include .env contents in browser builds.

Disable unsupported uploads and external
provider functionality.

Review existing frontend runtime advisories
for applicability to the public demo.

Resolve applicable release-blocking issues
and document remaining risks.

8. RENDER COMPATIBILITY

Prepare a reproducible Render Static Site build.

Provide exact settings for:

- GitHub repository
- Branch
- Root directory
- Build command
- Publish directory
- Environment variables
- SPA rewrite rules
- Node.js version

Ensure direct navigation and page refresh work.

Do not deploy or modify Render account settings.

9. TESTING

Verify:

- Normal application remains functional
- Demo works with backend stopped
- No external API calls
- Temporary teaching and dashboard updates
- Demo reset and visitor isolation
- Sample pack download
- Responsive desktop and mobile layouts
- Production build and direct navigation

Add automated regression tests.

Extend GitHub Actions to validate demo builds
without breaking existing checks.

10. EVIDENCE

Automatically capture screenshots with
fictional data.

Create evidence/stage-08a-public-demo.md
and docs/render-deployment.md.

Update README, architecture, roadmap,
evidence index and model usage.

Record what is implemented and what remains
simulated or unavailable in the public demo.

11. CONSTRAINTS

Zero hosting cost target.
No paid APIs.
No production database modifications.
No private language data.
No automatic commit, push or deployment.
Avoid unnecessary redesign and dependencies.

Provide implementation summary, test results,
Windows CMD preview instructions, exact Render
configuration and remaining deployment blockers.

Do not claim live deployment until verified.
```
