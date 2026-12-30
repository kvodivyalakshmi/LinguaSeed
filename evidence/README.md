# Codex Evidence Pack

This index covers completed LinguaSeed AI development stages. Each stage record preserves its original prompt, implementation decisions, verification results, and evidence artifacts. See the [model usage log](model-usage.md) for the source and limits of model attribution.

## Development progress

| Stage | Objective | Model used | Implementation summary | Test results | Evidence artifacts | Completion status |
| --- | --- | --- | --- | --- | --- | --- |
| [01](stage-01-planning.md) | Plan and initialize LinguaSeed AI | GPT-6.2-Sol, medium, as shown in Codex | Defined architecture, database design, the roadmap, contributor rules, and the initial directory scaffold. | Verified 16 scaffold files and eight relative Markdown links. Application tests did not apply. | [Model selection](screenshots/stage-01/01-model-selection.png) | Complete |
| [02](stage-02-foundations.md) | Build the application foundations and language registry | GPT-6.2-Sol, medium, as shown in Codex. Built-in ImageGen for the homepage illustration, exact image model unspecified. | Implemented the FastAPI and SQLite registry, migrations, homepage, searchable dashboard, registration form, and language details. | 13 pytest, three Vitest, and one Playwright test passed. TypeScript and production build passed. The project owner manually registered Sourashtra with Latin, Tamil, and Sourashtra scripts. | [Model selection](screenshots/stage-02/01-model-selection.png), [application and API gallery](stage-02-foundations.md#screenshot-gallery) | Complete |
| [03A](stage-03a-structured-teaching.md) | Structured language teaching | GPT-6.2-Sol, high, as shown in Codex | Added teaching forms, a knowledge browser, revision history, and database-backed counts. | 25 pytest, five Vitest, and two Edge tests passed. TypeScript and production build passed. Existing language data matched its backup. | [Model selection](screenshots/stage-03/01-model-selection.png), [structured teaching gallery](stage-03a-structured-teaching.md#supplemental-automated-screenshots) | Complete |
| [03A.1](stage-03a1-personal-learning.md) | Simplify personal learning | Codex; exact model and reasoning require confirmation | Self-confirmation, legacy confirmation, AI-eligible current knowledge, personal progress and revision history. | 28 pytest, seven Vitest and two Edge tests passed. TypeScript and production build passed. Existing SQLite data matched its backup. | [Automated gallery](stage-03a1-personal-learning.md#automated-screenshot-gallery), [test report](stage-03a1-test-results.md) | Complete |
| [03B](stage-03b-conversational-ai.md) | Conversational teaching | Codex, exact setting unverified. Groq requested openai/gpt-oss-120b for the live check. | Language-scoped chat, lexical retrieval, editable drafts and explicit confirmation. | 63 pytest after the live teaching fix. The initial run passed 9 Vitest and 3 Edge tests. TypeScript, production build and synthetic Groq extraction passed. Existing SQLite rows matched the backup. | [Seven synthetic screenshots](stage-03b-conversational-ai.md#automated-screenshot-gallery) | Complete |
| [03B.1](stage-03b1-conversation-improvements.md) | Real user testing and conversation refinement | Codex setting unverified. Groq requested openai/gpt-oss-120b for synthetic live checks. | Multiple review cards, conversational replies, contextual answers and database recall. | 75 pytest, 9 Vitest and 4 Edge tests passed. TypeScript, production build and two fictional live requests passed. All existing records matched the backup. | [Six synthetic screenshots](stage-03b1-conversation-improvements.md#automated-screenshot-gallery) | Complete |
| [03C](stage-03c-active-learning.md) | Conversational reasoning and active learning | Codex setting unverified. Groq requested openai/gpt-oss-120b for fictional checks. | Grounded predictions, supporting revisions, grammar hypotheses and explicit feedback review. | 89 pytest, 9 Vitest, 5 Edge workflows, TypeScript and build passed. Three fictional live requests. All original database rows matched the backup. | [Six synthetic screenshots](stage-03c-active-learning.md#automated-gallery) | Complete |
| [03C.1](stage-03c1-semantic-reasoning.md) | Semantic reasoning | Codex setting unverified. Groq requested openai/gpt-oss-120b. | Contextual intent, specific words, explanations and varied construction. | 108 pytest, 9 Vitest, 5 Edge workflows, TypeScript and build passed. Fictional live checks included two rate limits. Existing records matched the backup. | [Four synthetic screenshots](stage-03c1-semantic-reasoning.md#automated-gallery) | Complete |
| [03C.2](stage-03c1-semantic-reasoning.md#stage-03c2-free-tier-reliability-refinement) | Free-tier reliability | Codex setting unverified. Mocked provider. | Local recall, retry countdown, message retention and offline rules. | 120 pytest, 12 Vitest and 5 Edge workflows passed. TypeScript and build passed. All 24 entries and three conversations matched the backup. | [Stage 03C.1 gallery](stage-03c1-semantic-reasoning.md#automated-gallery) | Complete |
| [04](stage-04-language-packs.md) | Portable language packs | Codex setting unverified. No application LLM. | Versioned ZIP, reviewed import, provenance, standalone reader and fictional sample. | 140 pytest, 14 Vitest, six Edge workflows, TypeScript and build passed. All 26 entries and four conversations matched the backup. | [Six screenshots](stage-04-language-packs.md#automated-gallery) | Complete |
| [04A](stage-04a-playground.md) | Independent language playground | Codex settings unverified. One synthetic Groq call. | Local Gradio ZIP consumer, deterministic retrieval and optional grounded predictions. | Nine Python tests, TypeScript and an isolated Edge workflow passed. | [Six screenshots](stage-04a-playground.md#automated-gallery) | Complete |
| [04A.1](stage-04a-playground.md#stage-04a1--playground-ui-and-ai-experience-refinement) | Playground refinement | Codex settings unverified. Synthetic Groq tests. | Larger chat, natural responses, collapsible sources and targeted diagnostics. | 14 Python tests, TypeScript, Edge desktop and mobile checks passed. | [Updated gallery](stage-04a-playground.md#refinement-gallery) | Complete |
| [04A.2](stage-04a-playground.md#stage-04a2--natural-language-understanding-and-usability) | Playground intent recognition | Codex settings unverified. Mocked Groq. | Local summaries, flexible queries, mode toggle and consent reset. | 51 local prompts matched in both modes, 18 Python tests and Edge passed. | [Gallery](stage-04a-playground.md#stage-04a2-gallery) | Complete |
| [05](stage-05-mcp-integration.md) | Read-only MCP integration | Codex settings unverified. No application LLM. | Six stdio tools, standalone client and optional Codex configuration. | 11 MCP tests, 20 pack tests and 18 playground tests passed. | [Demo](stage-05/demo.txt), [tests](stage-05/tests.txt) | Complete |
| [05A](stage-05a-codex-mcp.md) | Live Codex MCP integration | Codex CLI, exact model unverified | Local stdio registration and private pack verification | Six tools discovered, six live calls completed | [Sanitized results](stage-05a-codex-mcp.md#test-and-review) | Complete |
| [06](stage-06-evaluation-review.md) | Evaluation and engineering review | Codex, exact settings unverified | Fictional round trip, validation and recall fixes, dependency updates and gallery isolation | 43/43 cases, 143 pytest, 19 playground, 11 MCP, 14 Vitest, 13 Edge workflows, TypeScript and build passed | [Evaluation](../docs/evaluation-report.md), [review](../docs/code-review.md), [lifecycle](stage-06-evaluation-review.md#competition-lifecycle) | Review complete, release pending |
| [06A](stage-06a-release-readiness.md) | Public release readiness | Codex, exact settings unverified | Dependency updates, evidence redaction and local release verification | 145 pytest, 19 playground, 11 MCP, 15 Vitest, 13 Edge workflows and 43 fictional cases | [Review](../docs/code-review.md#stage-06a-disposition), [hosting assessment](../docs/stage-08a-hosting.md) | Local demo ready, publication pending |

See the [Stage 04 through 04A.2 closure](stage-04a-playground.md#final-closure-for-stage-04-through-04a2) for user-reported verification and the earlier regression run.

## Automated evidence capture

For the current Stage 04A.2 gallery, install the [playground dependencies](../examples/language-playground/README.md), free port 7861 and run `npm.cmd run evidence:playground` from frontend. This separate configuration starts only Gradio with a fictional Groq response. It excludes the main application and database.

From the repository root, open the frontend folder and run

```bat
cd frontend
npm run evidence:capture
```

In PowerShell, use `npm.cmd run evidence:capture` if execution policy blocks the npm script shim. Microsoft Edge and the existing project dependencies are required. The command starts isolated loopback servers on frontend port 5193 and backend port 8093. The Python runner applies migrations to a fresh temporary SQLite database. It refuses to reuse an existing listener. The permanent development servers may stay open.

For a future stage, add a scenario inside `frontend/evidence-capture/` using the shared `createGallery(stage, testInfo)` helper and `playwright.evidence.config.ts`. Use only synthetic fixtures, wait for successful API requests and visible content, and call the gallery's publish method after every assertion. To execute a specific stage, run `npm run evidence:capture -- stage-03a1.spec.ts`. For Stage 03B, run `npm run evidence:capture -- stage-03b.spec.ts`. For Stage 03B.1, run `npm run evidence:capture -- stage-03b1.spec.ts`. For Stage 03C, run `npm run evidence:capture -- stage-03c.spec.ts`. For Stage 03C.1, run `npm run evidence:capture -- stage-03c1.spec.ts`. For Stage 04, run `npm run evidence:capture -- stage-04.spec.ts`. The browser runner substitutes a fictional provider. Optional environment variables `LINGUASEED_BROWSER_FRONTEND_PORT` and `LINGUASEED_BROWSER_BACKEND_PORT` select other non-application ports if needed.

The [automated test report](stage-03a1-test-results.md) includes the observed results and dimensions for all eleven screenshots. The [Stage 03A.1 gallery](stage-03a1-personal-learning.md#automated-screenshot-gallery) contains the complete public-safe set.

## Evidence still to capture

- Stage 06A prepared a redacted snapshot. Remaining work includes advisory review, submission confirmation and independent speaker ratings for linguistic claims. See the [release checklist](stage-06-evaluation-review.md#competition-lifecycle).

- The Stage 03B Codex model setting and reasoning effort remain unverified.
- The Stage 03A.1 model setting and the evidence-automation session model and reasoning effort remain unverified. Capture each applicable setting if available.
- Stage 03A and 03A.1 now have all eleven requested desktop screenshots. The current gallery is supplemental evidence from the Stage 03A.1 implementation.

- Capture the Stage 02 terminal output for pytest, Vitest, Playwright, TypeScript, and the production build. The written stage record contains the results, and the supplied file named `08-test-results.png` shows the manual Swagger response.
- Capture the registry before registration, the completed form with multiple scripts selected, the immediate success message, and the populated registry at mobile width. The Playwright record covers the empty state, registration success, and responsive checks.
- Record physical-device, keyboard, and assistive-technology checks when they are performed.

## Publishing review

Stage 06A replaced a personal path with a placeholder, masked identifying areas of historical captures and regenerated three registry and API images with fictional data. Earlier commits retain original metadata. Use the reviewed source snapshot for distribution. See the [release record](stage-06a-release-readiness.md).
