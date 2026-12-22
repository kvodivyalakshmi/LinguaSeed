# Stage 03A and 03A.1 automated evidence report

**Run date:** 2026-12-22

The current Stage 03A.1 implementation was exercised using the existing Microsoft Edge and Playwright installation. The screenshot scenarios retrospectively illustrate the Stage 03A structured forms and the Stage 03A.1 personal-confirmation behavior.

## Executed checks

| Command | Observed result |
| --- | --- |
| Backend `python -m pytest -q` (project virtual environment) | 28 passed in 7.26 seconds. One Starlette dependency deprecation warning. |
| Backend `python -m pip check` | No broken requirements found. |
| Frontend `npm.cmd run typecheck` | Passed. |
| Frontend `npm.cmd run build` | Passed. Vite built the production bundle in 4.71 seconds. |
| Frontend `npm.cmd test` | 7 passed in 2 files. Duration 5.85 seconds. |
| Frontend `npm.cmd run test:e2e` | 2 passed in Microsoft Edge. Duration 19.4 seconds. |
| Frontend `npm.cmd run evidence:capture` | 1 Edge capture scenario passed in 16.8 seconds. All 11 PNGs published after page and API assertions. |

The first capture-run typecheck rejected `reducedMotion` as a top-level Playwright use option. Moving it into browser context options resolved the error. The final typecheck, capture run and regression run passed. Playwright emitted its existing terminal-color environment warning during both browser runs.

Total regression tests passed: 37. One additional screenshot scenario passed.

## Screenshot verification

Edge used a 1440 × 900 desktop viewport, with full-page captures for longer content. Each PNG was checked for its signature, dimensions and nontrivial file size. All were visually inspected to confirm that the relevant page content was rendered and readable.

| Screenshot | Actual dimensions | Subject |
| --- | --- | --- |
| [01-language-dashboard.png](screenshots/stage-03a1/01-language-dashboard.png) | 1440 × 900 | Language dashboard showing the fictional registry and actual fixture counts. |
| [02-teaching-options.png](screenshots/stage-03a1/02-teaching-options.png) | 1440 × 900 | Three structured teaching options. |
| [03-teach-word.png](screenshots/stage-03a1/03-teach-word.png) | 1440 × 2095 | Filled word form with an additional meaning and alternative spelling. |
| [04-review-contribution.png](screenshots/stage-03a1/04-review-contribution.png) | 1440 × 1025 | Review and Save preview showing the original value, meaning, variant and synthetic source. |
| [05-vocabulary-list.png](screenshots/stage-03a1/05-vocabulary-list.png) | 1440 × 1378 | Vocabulary browser showing five self-confirmed fictional words. |
| [06-sentence-list.png](screenshots/stage-03a1/06-sentence-list.png) | 1440 × 1378 | Sentence browser showing five fictional bilingual entries, including paired expressions. |
| [07-grammar-rule.png](screenshots/stage-03a1/07-grammar-rule.png) | 1440 × 1343 | Grammar rule detail with a plain-text pattern, examples, context and exception. |
| [08-self-confirmed.png](screenshots/stage-03a1/08-self-confirmed.png) | 1440 × 1228 | Saved word with its Self-confirmed badge and first revision. |
| [09-gender-variation.png](screenshots/stage-03a1/09-gender-variation.png) | 1440 × 1238 | Sentence detail showing separate speaker and subject gender and an alternative expression. |
| [10-revision-history.png](screenshots/stage-03a1/10-revision-history.png) | 1440 × 1763 | Corrected active word alongside its expanded superseded original revision. |
| [11-swagger-api.png](screenshots/stage-03a1/11-swagger-api.png) | 1440 × 2099 | Swagger UI showing all eleven API operations and schemas. |

## Isolation and preservation

Browser runs started a dedicated Vite server on port 5193 and FastAPI on port 8093. The API runner migrated a fresh temporary SQLite database. The screenshot scenario verified an empty starting registry and used only the fictional language and synthetic example fixtures. The permanent application and its existing servers were not used for capture writes.

Read-only snapshots of all six permanent data tables and the Alembic version table were compared before and after the test and screenshot runs. Their hashes and row counts matched exactly. The permanent database retained one language, 11 logical knowledge entries and 12 revisions. The report contains only counts and outcomes.

Two project-owner manual screenshots were already present in the target folder. Their original bytes were preserved under Git-ignored `local-data/evidence-originals/stage-03a1/` to make the public gallery synthetic and avoid exposing browser chrome. The Stage 03A model-selection screenshot was retained.

## Remaining manual evidence

The exact Stage 03A.1 and evidence-automation model identifiers and reasoning efforts require a corresponding session capture or log. An immediate post-save screen was asserted in the browser test; the published gallery shows the subsequent Self-confirmed entry. Legacy pending confirmation is covered by regression tests. A separate manual image of that workflow, and physical-device or assistive-technology checks, remain available as supplementary evidence.

## Files added or updated

- Added `frontend/evidence-capture/capture.ts`, `frontend/evidence-capture/stage-03a1.spec.ts`, `frontend/playwright.local.ts` and `frontend/playwright.evidence.config.ts`.
- Updated `frontend/package.json`, `frontend/playwright.config.ts`, `frontend/tsconfig.json` and `backend/tests/serve_e2e.py` for repeatable, isolated runs.
- Added the eleven PNGs and this report. Updated the evidence index, both stage records, model usage log and repository README.
- No new dependencies or application business logic changes.

## Original evidence capture request

```text
Task: Automate Stage 03A and 03A.1 competition
evidence collection for LinguaSeed AI.

Use the existing Playwright installation and
Microsoft Edge browser to capture application
screenshots automatically.

The application is running at:

Frontend: http://127.0.0.1:5173
Backend: http://127.0.0.1:8000

Create a reusable evidence capture script so that
future development stages can also collect
screenshots automatically.

Save screenshots under:

evidence/screenshots/stage-03a1/

Capture the following:

01-language-dashboard.png
02-teaching-options.png
03-teach-word.png
04-review-contribution.png
05-vocabulary-list.png
06-sentence-list.png
07-grammar-rule.png
08-self-confirmed.png
09-gender-variation.png
10-revision-history.png
11-swagger-api.png

Requirements:

- Use a desktop viewport of 1440 x 900.
- Capture clean, professional screenshots.
- Wait for API responses and page rendering.
- Avoid loading screens and incomplete content.
- Use full-page screenshots where appropriate.
- Verify that screenshots are generated correctly.
- Do not modify existing permanent database records.
- Use a disposable database with clearly labelled
  synthetic examples for screenshots requiring
  new submissions or corrections.
- Use synthetic data for public evidence unless
  the user has explicitly approved real examples.
- Never fabricate screenshots or test results.

Run automated tests using isolated environments.

Save actual test results as a Markdown report.

Update:
- evidence/README.md
- evidence/model-usage.md
- evidence/stage-03a-structured-teaching.md
- evidence/stage-03a1-personal-learning.md

Embed screenshots using relative Markdown links
with short descriptive captions.

Preserve existing evidence and model screenshots.

Document the confirmed model information only.
Mark unavailable model details as unverified.

Create a reusable command such as:

npm run evidence:capture

Document how to execute it for future stages.

Do not change application business logic.
Do not commit or push automatically.

Provide a summary of captured screenshots,
test results and any missing evidence requiring
manual attention.
```
