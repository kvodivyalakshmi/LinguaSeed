# Model usage

| Stage | Work | Tool | Verified model information |
| --- | --- | --- | --- |
| 01 | Planning, documentation, and scaffold | Codex | The [model-selection capture](screenshots/stage-01/01-model-selection.png) records the switch to `gpt-6.2-sol` with medium reasoning effort. |
| 02 | Application implementation, tests, and evidence | Codex | The [model-selection capture](screenshots/stage-02/01-model-selection.png) shows GPT-6.2-Sol with medium reasoning effort alongside the Stage 02 prompt. The same model and effort appear in the [completion summary capture](screenshots/stage-02/02-codex-summary.png). |
| 02 | Homepage illustration | Built-in ImageGen | Tool execution was verified during Stage 02. The exact image model identifier was unavailable. |
| 03A | Structured teaching, migration, testing, and evidence | Codex | The supplied [model-selection screenshot](screenshots/stage-03/01-model-selection.png) records a switch to `gpt-6.2-sol` with high reasoning effort before this stage. |
| 03A.1 | Personal confirmation, migration, workflow testing, and evidence | Codex | Exact model identifier and reasoning effort require manual confirmation. A Stage 03A.1-specific capture is unavailable. |
| 03A / 03A.1 evidence automation | Automated browser capture, regression tests and evidence updates | Codex; Microsoft Edge and Playwright were execution tools | Exact Codex model identifier and reasoning effort remain unverified. The existing Stage 03A model-selection image has its original attribution. |
| 03B | Conversation implementation, tests and evidence | Codex | Exact model identifier and reasoning effort are unverified. |
| 03B | Synthetic connectivity check | Groq Python SDK | Configured and requested `openai/gpt-oss-120b`. JSON extraction succeeded with the fictional fixture. Automated tests used mocks. |
| 03B | Live teaching regression check | Groq Python SDK | Four synthetic requests with `openai/gpt-oss-120b` reproduced a blank-field validation failure and verified the revised prompt and parser. |
| 03B.1 | Conversation refinement, testing and evidence | Codex | Exact model identifier and reasoning effort are unverified. |
| 03B.1 | Fictional teaching session | Groq Python SDK | Two requests with configured `openai/gpt-oss-120b` produced a teaching question and three word pairs. The short answer was handled locally. |
| 03C | Conversational reasoning, feedback, testing and documentation | Codex | Exact model identifier and reasoning effort are unverified. |
| 03C | Synthetic live checks | Groq Python SDK | Three requests with configured `openai/gpt-oss-120b` exercised a greeting, a shortfall and a cited prediction. Automated tests used mocks or local logic. |
| 03C.1 | Semantic reasoning, tests and documentation | Codex | Exact model identifier and reasoning effort are unverified. |
| 03C.1 | Fictional conversational checks | Groq Python SDK | Configured `openai/gpt-oss-120b` was used for specific-word generation, continuity, translation and explanation. Two HTTP 429 responses interrupted live checks. |
| 04 | Portable pack implementation, testing, documentation and evidence | Codex, Playwright, Edge and Python | Codex model and reasoning effort unverified. Export, import and the standalone reader use no application LLM. |
| 04A | Independent playground, tests and gallery | Codex, Gradio, Playwright and Edge | Codex settings unverified. One fictional Groq request used `openai/gpt-oss-120b`. Automated tests and gallery used a mocked provider. |
| 04A.1 | Playground UI, conversation and diagnostics | Codex, Gradio, Edge and Playwright | Codex settings unverified. Seven fictional completions with `openai/gpt-oss-120b` across baseline and revised settings. Browser capture used a fixture. |
| 04A.2 | Playground intent routing, UI, tests and documentation | Codex, Gradio, Playwright and Edge | Codex settings unverified. All provider tests used mocks. No live Groq requests. |
| 04 through 04A.2 closure | Evidence review and regression tests | Codex, Python, Vitest, Playwright and Edge | Codex settings unverified. Mocked provider checks only. No live Groq calls. |
| 05 | MCP integration, documentation and tests | Codex, Python MCP SDK and unittest | Codex model and reasoning settings unverified. The demo and server used no language model or API credentials. |
| 05A | Live AI-driven MCP invocation | Codex CLI 0.178.0 and Python MCP SDK | Six completed tool calls in a signed-in Codex session. Exact model and reasoning settings unverified. |
| 06 | Engineering review, evaluation, regression fixes and documentation | Codex, Python, npm, Playwright and Edge | Exact Codex model and reasoning settings unverified. Local retrieval and rule construction, simulated provider failures and mocked outputs. Zero live Groq calls. |
| 06A | Release review, dependency checks and evidence cleanup | Codex, Python, npm, Edge and Playwright | Exact Codex settings unverified. Fictional fixtures and mocked providers. No live Groq calls. Original model evidence retained with privacy masks. |
| 06B | Native-speaker worksheet, scoring and closure | Codex, local MCP SDK, Python and Edge | Codex settings unverified. Offline retrieval and rule construction with no external inference or training. The contributing native speaker rated all 18 cases. |
| 07 | CI implementation and local verification | Codex, actionlint, Python, npm and Playwright | Exact Codex settings unverified. Fictional fixtures, mocked providers and deterministic evaluation. No live Groq calls. |
| 08A | Public demo, static build, regression tests and evidence | Codex, Node.js, npm and Playwright | Exact model and reasoning settings unverified. No live AI or MCP calls in the demo. |
| 08A.1 | Full application hosting and security checks | Codex, Python, npm, pip-audit and Playwright | Exact Codex settings unverified. Groq SDK mocked for automated tests. No live inference. Default hosted model configuration is openai/gpt-oss-120b. |
| 08A.2 | Integrated language tools, review, tests and screenshots | Codex, Python, npm, pip-audit, Vitest and Playwright | Exact Codex settings unverified. The AI prediction screenshot used the fictional test provider. No live inference. |

The captures verify the displayed Codex settings. Per-turn attribution would require session logs. Stages 01 and 02 did not use an application LLM provider.
