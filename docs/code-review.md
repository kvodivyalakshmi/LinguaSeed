# Stage 06 engineering review

Review baseline `36f5273`. Scope covers the local single-speaker MVP, its independent pack consumers and the competition evidence. Severity reflects impact and exposure in the documented setup. Dependency ratings come from the scanners. No exploitation or load testing was performed.

## Critical

| Status | Finding and action |
| --- | --- |
| Fixed | [Frontend dependencies](../frontend/package.json) and [lockfile](../frontend/package-lock.json) pinned Vite 7.2.2 and Vitest 4.0.10. A network-exposed Vite development server and a listening Vitest UI can expose the host. The documented workflow binds loopback and runs Vitest once. Updated to 7.3.8 and 4.1.12 and verified with a clean install. The audit now reports zero critical packages. [Vite advisory](https://github.com/advisories/GHSA-p4f5-76q4-ffq7) · [Vitest advisory](https://github.com/advisories/GHSA-5xrq-8626-4rwp) |

## High

| Status | Finding and action |
| --- | --- |
| Open | [API startup](../backend/app/main.py) and [conversation routes](../backend/app/conversation/api.py) provide access to local history, writes and provider calls without authentication. CORS controls browser access, while local clients can call the API directly. Keep services on loopback. Before shared deployment, implement authenticated ownership, authorization and request limits. |
| Open | [Frontend lockfile](../frontend/package-lock.json) still resolves affected React Router and test-only parse5 through jsdom. React Router has a route matching denial-of-service advisory. The UI uses client routing and local links. The audit recommends major upgrades. Test routing, browser history and Node compatibility in a separate change. [Router advisory](https://github.com/advisories/GHSA-x8j4-g9rr-8j87) · [parse5 advisory](https://github.com/advisories/GHSA-wp8c-jm64-5g84) |
| Open | Fresh Python installs returned advisory matches in [backend](../backend/requirements-dev.txt), [playground](../examples/language-playground/requirements.txt) and [MCP](../integrations/mcp-server/requirements.txt). Prioritize Starlette, Gradio and MCP before distribution. Check applicability to the actual endpoints and stdio transport, update compatible pins, lock transitive dependencies and repeat the isolation tests. |
| Open | [Provider context](../backend/app/conversation/service.py) includes recent turns, partial lessons, drafts and predictions. A configured backend can send a turn to Groq before falling back to local construction. [Playground](../examples/language-playground/app.py) has a per-pack toggle, but the backend relies on disclosure and configuration. For the demo use fictional material and omit provider credentials. Before sharing real data require a clear opt-in and show the outbound scope. |
| Open | [Historical evidence](../evidence/README.md#publishing-review) includes a local path and screenshots with identifying metadata. Review and redact a public copy before uploading. Preserve originals privately and inspect history separately before exposing a repository. |

## Medium

| Status | Finding and action |
| --- | --- |
| Fixed | [Knowledge validation](../backend/app/knowledge/service.py) accepted repeated normalized variants. A fictional save returned 201 and export then returned 422. New saves and corrections reject repeats using the reader’s identity fields. Existing affected lessons require a reviewed correction. [Regression](../backend/tests/test_packs.py) |
| Fixed | [Registration](../backend/app/schemas.py) accepted scripts differing only by internal spacing, allowing a normalized key collision and an invalid export. New registrations reject the collision. Existing profiles remain readable. [Regression](../backend/tests/test_languages.py) |
| Fixed | [Recall](../backend/app/conversation/recall.py) returned the primary gloss for a variant with its own meaning. It now reports the specific gloss and retains it for follow-ups. [Regression](../backend/tests/test_reliability.py) |
| Fixed | [Playground construction](../examples/language-playground/playground.py) could substitute a non-English gloss into an English template. Local construction now requires English on both sides. [Regression](../examples/language-playground/test_playground.py) |
| Open | [Conversation generation](../backend/app/conversation/prediction.py) and [playground interpretation](../examples/language-playground/playground.py) check tokens and references. A supported token set can still yield a wrong meaning. Free-form explanations and replies can carry instructions or unsupported claims. Treat lesson text and model output as untrusted, show citations and require human review. Add adversarial fictional cases for contradictory glosses and instructions. |
| Open | [Conversation duplicate checks](../backend/app/conversation/service.py) can treat a variant and a parent gloss as interchangeable and ignore new examples or variants when the fingerprint matches. Distinguish exact duplicates from proposed enrichment and route changes through reviewed corrections. |
| Open | [Pack import](../backend/app/packs/service.py) considers an identical lesson a duplicate regardless of source credit or licence. Skipping it can omit new attribution. [Export](../backend/app/packs/archive.py) carries current revision terms. Surface differing terms in the review and preserve provenance through corrections. |
| Open | [Pack import](../backend/app/packs/api.py) validates and inserts under a SQLite write lock. Each lesson has multiple flushes. A large pack or concurrent writer may delay requests or cause an unhandled busy error. Benchmark near the format limits, shorten lock duration where possible and return a retryable error on contention. |
| Open | [Conversation storage](../backend/app/conversation/api.py) rewrites the entire JSON thread. [Generation](../backend/app/conversation/prediction.py) scans confirmed lessons and can combine every eligible rule with every eligible word. Provider context limits do not bound local work. Profile long histories and large dictionaries, then limit candidate enumeration and paginate history. |
| Open | [MCP server](../integrations/mcp-server/server.py) labels validated ZIP records confirmed. Checksums validate bytes, and the archive cannot prove who confirmed a lesson. Treat confirmation as the pack’s claim. Load only reviewed packs and keep source IDs with answers. |
| Open | [Gradio app](../examples/language-playground/app.py) keeps state per session but caches files on disk with timed cleanup. Removal clears the UI and session, while temporary copies can persist. Use a protected temporary directory and test cleanup on process exit and interrupted uploads. |

## Low

| Status | Finding and action |
| --- | --- |
| Fixed | [Gallery tests](../frontend/evidence-capture/) shared a registry, reused language names, assumed a single article and counted a historical number of Swagger operations. Use distinct fixtures, scoped selectors and the current OpenAPI operation count. |
| Open | [Reader copy](../examples/language-playground/linguaseed_pack.py) duplicates the [standalone reader](../backend/linguaseed_pack.py). The byte parity test passed. Generate the copy during packaging or keep that check mandatory. |
| Open | [Frontend validation](../frontend/src/api.ts) assumes a string at index 1 of the error location. Handle numeric or missing locations and nested paths. [Pack preview](../frontend/src/packs/PackDialogs.tsx) mounts all entries at once. Measure large previews before adding paging. |
| Open | [MCP demo](../integrations/mcp-server/demo_client.py) prints supplied lesson text and only the first sample per category. Use the fictional default for evidence. Escape terminal controls and clarify ambiguity in future display changes. |
| Open | [Git exclusions](../.gitignore) protect default data directories, keys, environments and ZIPs with a fictional exception. Generic backup names outside these directories need care. Keep local backups under ignored storage and inspect staged paths. |
| Open | [Backend](../backend/app/main.py) advertises 0.4.0 and [frontend](../frontend/package.json) 0.2.0. Establish a release identifier and record the tested Python and Node versions. No root software licence or automated CI workflow was found. |

## Controls reviewed

The [migration environment](../backend/migrations/env.py) uses an explicit SQLite transaction and foreign-key validation. The [repository](../backend/app/knowledge/repository.py) scopes current reads by language and kind, filters eligible revisions and guards stale updates. The [pack service](../backend/app/packs/service.py) binds review to the input bytes, destination and snapshot. The [reader](../backend/linguaseed_pack.py) checks exact member names, compressed and expanded limits, paths, symlinks, encryption, JSON keys, references, licences and checksums without extraction. Invalid input tests include duplicate members, traversal, size limits, invalid Unicode and digest changes.

React escapes rendered strings and filters the selected language’s results. Gradio disables Markdown rendering and escapes metadata. Its browser fixture checks a second session. MCP is read-only with bounded replies and no arbitrary file query. The provider adapters constrain output and report short errors. These checks cover normal local use. The [evaluation](evaluation-report.md) describes the actual tests and remaining gaps.

## Stage 08A.1 hosted application

The hosted boundary checks origin, session cookie, write headers, request sizes and concurrency before routing. Each session uses a separate SQLite file. The public service disables API documentation, access logging and provider retries. Hosted imports keep the standalone ZIP validation and add smaller limits and visitor-specific review digests. The provider requires a strict consent flag. The [test record](../evidence/stage-08a1-full-deployment.md) covers isolation, failure handling and storage exhaustion.

The current backend runtime requirements passed pip-audit. The frontend production audit passed in Stage 08A. Development-only jsdom dependencies remain flagged. Review the actual image and base layers after the Linux build. Anonymous visitors can exhaust available session slots. The shared Groq budget resets at process restart. Confirm free-plan limits and verify deployment before sharing. The existing Git history still requires separate privacy review.

## Stage 08A static demo

React Router DOM 7.18.8 replaces 6.30.6. The production audit initially identified route matching, redirect and server hydration issues. The demo uses fixed internal links and client routing only. Both builds passed with the new router. The final production audit reported zero vulnerabilities. The full audit still reports high severity findings in test-only jsdom dependencies parse5 and ws. These packages are outside the static bundle. Keep test servers on loopback and use fictional fixtures. The Python and shared API findings apply to the separate local services.

## Stage 06A disposition

The original severity and results above are the Stage 06 baseline. These decisions apply to a local demo with fictional data. The [Stage 08A assessment](stage-08a-hosting.md) covers public hosting separately.

| Finding | Classification | Decision |
| --- | --- | --- |
| High · API access | Release blocker | Shared hosting requires isolation or a read-only design. Loopback only for the local release. |
| High · npm | Fix before submission | Router 6.30.6 remains affected in production. Upgrade and verify deep links and navigation before exposing the UI. jsdom 26.1.0 and parse5 7.3.0 are test dependencies. |
| High · Python | Fix before submission | Updated FastAPI, Starlette, pytest, Gradio, Pillow, MCP and pydantic-settings. Remaining Gradio dependencies need review before public execution. |
| High · provider data | Release blocker | Keep the public demo offline until consent and usage limits are enforceable. For local use, an empty key disables provider calls. |
| High · evidence | Release blocker | Redacted the working tree. Existing Git history still contains personal metadata. Use a reviewed source snapshot without history for distribution. |
| Medium · grounding | Accepted limitation | A token match cannot establish meaning. Use labeled predictions and review before saving. |
| Medium · conversation duplicates | Future improvement | Review enrichment through the existing correction path. Distinguish new information from duplicates in a later design. |
| Medium · imported credits | Fix before submission | Limit the demonstration to the fictional sample. Resolve source and licence conflicts before redistributing merged lessons. |
| Medium · SQLite contention | Accepted limitation | Write-lock acquisition now returns a retryable 503 for busy or locked SQLite. Large imports still need profiling. |
| Medium · history and generation cost | Future improvement | Profile long threads and large dictionaries before changing storage or retrieval. |
| Medium · MCP confirmation | Accepted limitation | The exporter asserts confirmation. Load a reviewed pack and retain source IDs. |
| Medium · Gradio cache | Accepted limitation | Temporary copies can persist. Use fictional material and keep uploads private to the local user. |
| Low · reader duplication | Accepted limitation | The parity test verifies byte equality in each run. |
| Low · frontend validation and previews | Future improvement | Numeric error locations now display the server message. Large previews still mount all entries. |
| Low · MCP terminal output | Accepted limitation | Use the fictional default. Treat other pack strings as untrusted and avoid publishing raw transcripts. |
| Low · backup exclusions | Fix before submission | Added exclusions for common backup, dump and log files. Verify the release inventory independently. |
| Low · release metadata | Future improvement | The snapshot uses the Stage 06A identifier and records tested runtimes. A project licence decision and CI remain open. |
