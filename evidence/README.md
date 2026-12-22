# Codex Evidence Pack

This index covers completed LinguaSeed AI development stages. Each stage record preserves its original prompt, implementation decisions, verification results, and screenshot evidence. See the [model usage log](model-usage.md) for the source and limits of model attribution.

## Development progress

| Stage | Objective | Model used | Implementation summary | Test results | Screenshot references | Completion status |
| --- | --- | --- | --- | --- | --- | --- |
| [01](stage-01-planning.md) | Plan and initialize LinguaSeed AI | GPT-6.2-Sol, medium, as shown in Codex | Defined architecture, database design, the roadmap, contributor rules, and the initial directory scaffold. | Verified 16 scaffold files and eight relative Markdown links. Application tests did not apply. | [Model selection](screenshots/stage-01/01-model-selection.png) | Complete |
| [02](stage-02-foundations.md) | Build the application foundations and language registry | GPT-6.2-Sol, medium, as shown in Codex. Built-in ImageGen for the homepage illustration, exact image model unspecified. | Implemented the FastAPI and SQLite registry, migrations, homepage, searchable dashboard, registration form, and language details. | 13 pytest, three Vitest, and one Playwright test passed. TypeScript and production build passed. The project owner manually registered Sourashtra with Latin, Tamil, and Sourashtra scripts. | [Model selection](screenshots/stage-02/01-model-selection.png), [application and API gallery](stage-02-foundations.md#screenshot-gallery) | Complete |
| [03A](stage-03a-structured-teaching.md) | Structured language teaching | GPT-6.2-Sol, high, as shown in Codex | Added teaching forms, a knowledge browser, revision history, and database-backed counts. | 25 pytest, five Vitest, and two Edge tests passed. TypeScript and production build passed. Existing language data matched its backup. | [Model selection](screenshots/stage-03/01-model-selection.png), [structured teaching gallery](stage-03a-structured-teaching.md#supplemental-automated-screenshots) | Complete |
| [03A.1](stage-03a1-personal-learning.md) | Simplify personal learning | Codex; exact model and reasoning require confirmation | Self-confirmation, legacy confirmation, AI-eligible current knowledge, personal progress and revision history. | 28 pytest, seven Vitest and two Edge tests passed. TypeScript and production build passed. Existing SQLite data matched its backup. | [Automated gallery](stage-03a1-personal-learning.md#automated-screenshot-gallery), [test report](stage-03a1-test-results.md) | Complete |

## Automated evidence capture

From the repository root, open the frontend folder and run

```bat
cd frontend
npm run evidence:capture
```

In PowerShell, use `npm.cmd run evidence:capture` if execution policy blocks the npm script shim. Microsoft Edge and the existing project dependencies are required. The command starts isolated loopback servers on frontend port 5193 and backend port 8093. The Python runner applies migrations to a fresh temporary SQLite database. It refuses to reuse an existing listener. The permanent development servers may stay open.

For a future stage, add a scenario inside `frontend/evidence-capture/` using the shared `createGallery(stage, testInfo)` helper and `playwright.evidence.config.ts`. Use only synthetic fixtures, wait for successful API requests and visible content, and call the gallery's publish method after every assertion. To execute a specific stage, run `npm run evidence:capture -- stage-03a1.spec.ts`. Optional environment variables `LINGUASEED_BROWSER_FRONTEND_PORT` and `LINGUASEED_BROWSER_BACKEND_PORT` select other non-application ports if needed.

The [automated test report](stage-03a1-test-results.md) includes the observed results and dimensions for all eleven screenshots. The [Stage 03A.1 gallery](stage-03a1-personal-learning.md#automated-screenshot-gallery) contains the complete public-safe set.

## Evidence still to capture

- The Stage 03A.1 model setting and the evidence-automation session model and reasoning effort remain unverified. Capture each applicable setting if available.
- Stage 03A and 03A.1 now have all eleven requested desktop screenshots. The current gallery is supplemental evidence from the Stage 03A.1 implementation.

- Capture the Stage 02 terminal output for pytest, Vitest, Playwright, TypeScript, and the production build. The written stage record contains the results, and the supplied file named `08-test-results.png` shows the manual Swagger response.
- Capture the registry before registration, the completed form with multiple scripts selected, the immediate success message, and the populated registry at mobile width. The Playwright record covers the empty state, registration success, and responsive checks.
- Record physical-device, keyboard, and assistive-technology checks when they are performed.

## Publishing review

A visual review found no visible credentials, access tokens, or private speaker data. The Stage 01 notes include a local Windows user-profile path. The Stage 01 and Stage 02 Codex captures expose local working paths, and the Swagger overview includes a browser profile avatar. Crop or mask those details in any public copy if they are unnecessary. The details page and Swagger response also show a local record UUID, and the response shows timestamps. Those are ordinary application metadata and can be omitted from public screenshots if desired.

Preserve the original evidence privately if publishing redacted copies. Keep credentials and private speaker data out of future records, and identify any redactions.
