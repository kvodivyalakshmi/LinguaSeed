# Stage 08A.2 · Integrated language tools

**Status** · The owner reports that [Stage 08A.1](https://linguaseed-ai.onrender.com/) is deployed. The job did not independently verify that site. Stage 08A.2 passed local checks and awaits redeployment. No commit, push, deployment or competition submission was made.

## Implementation

- [Playground](../backend/app/playground.py) and [React chat](../frontend/src/tools/Playground.tsx) use the selected language’s current confirmed revisions. Exact lookup includes alternative spellings and reverse glosses. The existing recall, rule construction, grounding and Groq services handle predictions. The chat sends up to four previous questions and ten generated forms. It keeps no server-side thread. Clearing it removes past questions and resets consent.
- [Dataset API](../backend/app/datasets.py) and [review interface](../frontend/src/tools/Dataset.tsx) offer fictional CSV and XLSX templates, mapping, validation and batch confirmation. The digest covers the destination, file bytes, mapping and review results. The server repeats checks under a write lock. Only new, explicitly confirmed entries are saved. Source type, row and batch are retained. Notes remain private to the workspace.
- [Grammar analysis](../backend/app/discovery.py) and [review controls](../frontend/src/tools/Discovery.tsx) compare confirmed bilingual frames in matching scripts and contexts. Suggestions show the variable words and supporting sentence revisions. Rejection dismisses a suggestion for the current page. Saving requires speaker confirmation. The service rechecks supporting revisions and duplicate patterns before writing.
- [Dashboard](../frontend/src/Languages.tsx), [homepage](../frontend/src/Home.tsx) and [storage information](../frontend/src/tools/StorageInfo.tsx) preserve the original branding and replace placeholders. The hosted information icon appears before registration and next to export. The original expiry and isolation rules remain active.
- [CI](../.github/workflows/ci.yml) now runs runtime audits and a separate product workflow. Updated README, architecture, roadmap, deployment guide, evidence index and model usage. See the [deployment guide](../docs/render-full-deployment.md) for the existing service and manual redeployment.

## Verification

Windows, Python 3.13.17, Node.js 24.15.0, Edge and Playwright. Codex used repository inspection, code editing, automated checks and browser screenshot review. Exact model and reasoning settings are unverified. All test lessons were fictional. The AI prediction image uses the local test provider. No live Groq inference was performed.

| Command | Result |
| --- | --- |
| `python -m pytest -q --tb=short -p no:cacheprovider` | 161 passed, including eight new cases. One existing Starlette TestClient deprecation warning. |
| `npm run typecheck`, `npm test` | TypeScript passed. 18 Vitest tests passed. |
| `npm run build:hosted`, `npm run build -- --outDir dist/local-check` | Both production builds passed. |
| `VITE_DEMO_MODE=true`, `npm run build:demo`, `npm run test:demo` | The optional fallback built and passed three Edge workflows. |
| `npm run test:e2e` | Six original Edge workflows passed with an empty registry. |
| `CAPTURE_PRODUCT=true` and `npm run test:product` | One separate Edge workflow passed. Verified XLSX and CSV, mapping, confirmation, retrieval, reference expansion, mocked AI, clearing the chat, rejection, edit, confirmation and mobile widths. |
| `npm run test:hosted` | One keyless same-origin workflow passed, covering all three tools, the storage icon, direct access isolation and ZIP import. |
| `python -m unittest -q` in the independent playground | 19 passed. |
| `python -m unittest discover -s tests -q` in MCP | 11 passed. |
| `backend/.venv-host/Scripts/python.exe -X utf8 evaluation/run.py` | All 43 fictional cases passed. Preserved 14/14 lessons and 4/4 forms. |
| `pip check`, `pip-audit -r backend/requirements.txt`, `npm audit --omit=dev` | No broken requirements or known runtime vulnerabilities reported. |
| `docker version` | The Docker Desktop Linux engine remained unavailable after an authorized retry. The new image and hosted CI run remain unverified. |

The initial gallery run used the wrong desktop viewport. The next checks exposed ambiguous XLSX and grammar editor selectors. The gallery now uses 1440 × 900 and explicit accessible selectors. The combined browser run also exposed a shared registry between the product and original workflow. The [product runner](../frontend/playwright.product.config.ts) now starts its own disposable database. Both suites passed independently. The final screenshot review confirmed that expanded prediction references scroll into view.

## Security and limits

Hosted routes use the same request-scoped engine, cookie, origin checks, storage quota and Groq budget as the existing application. Foreign visitor IDs returned 404 on all three tools. The dataset reader limits input to 256 KiB, expanded workbook data to 512 KiB, 150 rows and 20 columns. It rejects unsafe ZIP parts, formulas, external links and macro-bearing workbooks. It uses pinned openpyxl 3.1.5, et-xmlfile 2.0.0 and defusedxml 0.7.1. Earlier development-only advisories remain documented in the [security review](../docs/code-review.md).

Grammar discovery is deterministic. It considers up to 150 confirmed English sentence pairs, each with 2–16 whitespace-separated tokens per side and a maximum of 256 characters. It returns up to ten suggestions. A generic `[term]` remains descriptive until a speaker supplies a supported typed pattern. The service stores at most 20 example pairs in the confirmed rule. Grammar suggestions do not prove general usage. AI predictions still require review, even with valid references. A free instance can restart and lose temporary data. Export before redeployment.

## Gallery

- [Homepage](screenshots/stage-08a2/01-home.png)
- [Dataset upload](screenshots/stage-08a2/02-upload.png)
- [Mapped preview](screenshots/stage-08a2/03-preview.png)
- [Import summary](screenshots/stage-08a2/04-import.png)
- [Language dashboard](screenshots/stage-08a2/05-dashboard.png)
- [Translation playground](screenshots/stage-08a2/06-playground.png)
- [Confirmed translation](screenshots/stage-08a2/07-confirmed.png)
- [Mocked AI prediction with references](screenshots/stage-08a2/08-ai-prediction.png)
- [Grammar discovery](screenshots/stage-08a2/09-discovery.png)
- [Confirmed rule](screenshots/stage-08a2/10-rule.png)
- [Mobile playground](screenshots/stage-08a2/11-mobile.png)

## Original request

```text
Project: LinguaSeed AI
Stage 08A.2: Final Feature Integration and UI Refinement

The full application is deployed successfully at
https://linguaseed-ai.onrender.com/

The existing live website has three Coming Soon
features and a prominent Temporary Workspace
banner.

Complete these features and refine the user
experience while preserving existing functionality.

Read AGENTS.md, README.md, architecture,
knowledge services, conversation implementation,
independent Gradio playground, Docker configuration
and hosted security controls before implementation.

1. INTEGRATED TRANSLATION PLAYGROUND

Implement a dedicated React playground accessible
from each language dashboard.

Reuse existing playground retrieval and reasoning
logic through shared services where practical.

Automatically use the selected language's
confirmed knowledge.

Support:
- Bidirectional vocabulary translation
- Exact sentence translations
- Alternative spellings
- Natural language questions
- Grammar explanations
- Contextual follow-ups
- New sentence predictions
- Suggested questions
- Clear conversation
- Expandable supporting references
- Knowledge statistics

Provide a spacious, professional chat interface
with a multiline input and readable responses.

Clearly distinguish confirmed knowledge,
rule-based predictions, AI predictions and
insufficient knowledge.

Use deterministic retrieval first.

Reuse existing Groq integration, consent,
quotas and rate-limit handling.

Preserve the independent Gradio application.

2. DATASET IMPORT

Implement the Import Dataset feature.

Support CSV and XLSX uploads.

Provide downloadable fictional sample templates.

Support column mapping for:

- Native text
- English meaning
- Writing script
- Entry type
- Optional notes

Support vocabulary and sentence entries.

Include:
- Drag-and-drop upload
- Preview before saving
- Unicode support
- Required field validation
- Registered script validation
- Duplicate detection
- Invalid row reporting
- Explicit confirmation
- Import results summary

Reuse existing knowledge services.

Preserve contribution provenance and make
confirmed imported lessons available to
conversation, retrieval and language pack export.

Reject unsafe files, formulas and macros.

Enforce upload, decompression, row count,
field length and storage limits.

Use maintained dependencies and audit them.

Preserve existing ZIP language pack import.

3. AI GRAMMAR DISCOVERY

Implement the AI Grammar Discovery feature.

Analyze confirmed parallel sentences belonging
to the selected language.

Identify recurring structures and variable
components through deterministic pattern
analysis where supported.

Optionally use Groq for grounded reasoning
and explanations with explicit consent.

Display:
- Suggested grammar pattern
- Natural English explanation
- Supporting sentence pairs
- Number of supporting examples
- Variable components
- Limitations
- Editable rule preview

Provide Accept, Edit and Reject controls.

Require native-speaker confirmation before
saving any discovered rule.

Prevent duplicate rules.

Do not invent grammar conclusions, supporting
examples or arbitrary confidence percentages.

When evidence is insufficient, explain what
additional examples are required.

No hardcoded language-specific grammar.

4. REMOVE TEMPORARY WORKSPACE BANNER

Remove the prominent Temporary Workspace
alert currently displayed below the navigation
bar across the hosted website.

Preserve all existing session expiry,
visitor isolation and temporary storage logic.

Provide a subtle accessible information icon
near the dashboard and export functionality.

Display the following information there:

"Your lessons are stored temporarily for up
to one hour and may be lost if the service
restarts. Export them to keep a copy."

Avoid repeated warnings and intrusive banners.
Ensure visitors can discover the storage
limitation before contributing data.

5. UI AND USER EXPERIENCE

Replace all three Coming Soon cards with
working navigation.

Preserve the existing green and cream branding,
homepage illustration and visual identity.

Maintain responsive desktop and mobile layouts.

Ensure consistent spacing, typography, buttons,
loading indicators and error messages.

Update the homepage to communicate the complete
product journey:

Teach → Discover → Translate → Export → Connect

Highlight:
- Conversational AI teaching
- Native-speaker knowledge contribution
- Dataset import
- Grammar discovery
- Translation playground
- Portable language packs
- MCP integration

Include useful GitHub documentation links.

Do not introduce misleading demo buttons,
fake AI responses or unfinished placeholders.

6. HOSTED DEPLOYMENT SAFETY

All features must operate in both the existing
local application and full hosted application.

Preserve:
- Visitor-specific temporary databases
- Server-side ownership enforcement
- Session expiry and cleanup
- Groq consent and request limits
- Upload protections
- Same-origin protections
- Credential confidentiality

Verify new routes cannot access another
visitor's records.

Maintain compatibility with the existing
Render Docker Web Service and free-tier
resource constraints.

No paid services or additional AI providers.

7. TESTING AND QUALITY

Add backend, frontend and browser tests for
all new functionality.

Verify:
- Playground translation and prediction
- Missing knowledge handling
- Conversational context
- CSV and XLSX imports
- Invalid files and duplicate handling
- Unicode and multiple scripts
- Grammar discovery with fictional examples
- Rule confirmation and rejection
- Cross-session isolation
- Temporary banner removal
- Mobile and desktop layouts
- Existing application regression

Run all relevant automated test suites,
production builds, dependency checks and
Docker validation where available.

Extend GitHub Actions with appropriate checks.

Use fictional data and disposable databases.

8. CODEX EVIDENCE PACK

Automatically capture screenshots of:

- Updated homepage
- Updated language dashboard
- Translation playground
- Confirmed translations
- AI prediction with references
- Dataset upload and preview
- Successful dataset import
- Grammar discovery
- Grammar confirmation
- Mobile layout

Create evidence/stage-08a2-complete-product.md.

Update README, architecture, roadmap,
deployment documentation, evidence index
and model usage records.

Document implementation decisions, actual
test results, remaining limitations and
Codex capabilities used.

Distinguish current live functionality from
new changes awaiting deployment.

9. FINAL CONSTRAINTS

Do not modify private databases or language packs.
Do not expose private Sourashtra contributions.
Do not introduce paid dependencies.
Do not perform unrelated refactoring.
Do not remove existing working features.
Do not automatically commit, push or deploy.
Do not submit any competition forms.

Implement the requested features incrementally.
Resolve reproducible issues and verify results.

10. FINAL RESPONSE

Provide:
- Implementation summary
- Features completed
- Architecture changes
- Test results
- Security and dependency findings
- Remaining limitations
- Windows CMD local testing instructions
- Exact Git staging and commit commands
- Render redeployment instructions
- Evidence pack updates

Do not claim deployment until the updated
application has actually been deployed.
```
