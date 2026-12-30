# Stage 06 · Comprehensive evaluation and code review

30 December 2026. Starting revision `36f5273`, clean working tree. The local fictional demo passed. Public release is pending. See the [evaluation report](../docs/evaluation-report.md) for scoring and [engineering review](../docs/code-review.md) for severity, impact and recommendations.

## Competition lifecycle

| Stage | Evidence | Missing or pending |
| --- | --- | --- |
| [x] Understand | [Original request](#original-request), [contributor rules](../AGENTS.md), [earlier planning](stage-01-planning.md) | Speaker-reviewed success criteria for naturalness |
| [x] Plan | [Architecture](../docs/architecture.md), [roadmap](../docs/roadmap.md), isolated test design and held-out cases | Public deployment and consent plan |
| [x] Build | [Runner](../evaluation/run.py), [seed](../evaluation/lessons.json), [cases](../evaluation/cases.json), regression fixes | No new feature required |
| [x] Test | 43/43 fictional cases, 187 unit and integration tests, 13 browser workflows, typecheck and build | Human ratings, large packs, physical devices and accessibility checks |
| [x] Review | [Severity inventory](../docs/code-review.md), dependency audits, Git and privacy checks | Resolve remaining advisories, inspect release history and redact identifying metadata |
| [x] Document | [README](../README.md), [report](../docs/evaluation-report.md), [index](README.md), [model record](model-usage.md) | Exact session model and reasoning settings unavailable |
| [ ] Ship | Clean installs, production build and [local setup](../README.md#run-locally-on-windows-powershell) | Approved distribution, software licence decision, release record and submission confirmation |
| [x] Automate | Repeatable offline evaluation, regression suites and isolated gallery runner | CI workflow and locked Python transitive versions |

## Decisions and changes

The evaluation used two temporary databases, a newly exported fictional archive and independent Python consumers. The model boundary was simulated. No live Groq calls, private database reads, private pack queries, commits or pushes were part of this stage. The owner’s earlier MCP verification remains in [Stage 05A](stage-05a-codex-mcp.md).

- `backend/app/knowledge/service.py`, `backend/app/schemas.py` and `backend/app/conversation/recall.py` align variant validation, script comparison and recall with pack semantics. Tests in `backend/tests/test_packs.py`, `test_languages.py` and `test_reliability.py` cover the regressions. A pre-fix probe recorded script registration 201, duplicate save 201, export 422 and the parent gloss. The rerun recorded 422, 422, 200 and the variant gloss.
- `examples/language-playground/playground.py` and `test_playground.py` guard against mixed gloss languages in local construction.
- `frontend/package.json` and `package-lock.json` update Vite, Vitest and React Router DOM within their existing major versions. The two critical npm findings cleared. Major changes to routing, jsdom and Python frameworks were deferred for separate compatibility review.
- `frontend/evidence-capture/` Stage 03A.1, 03B.1, 03C, 03C.1 and 04 specs and `backend/tests/serve_e2e.py` isolate fictional registration names, use exact registry selectors and check Swagger against the live schema. The initial combined gallery failed on stale assertions and shared fixtures. The last run passed all six workflows. Screenshots stayed in the temporary checkout.
- `evaluation/` adds the dataset and runner. `docs/` adds the evaluation and review, and updates the roadmap. The root README, evidence index, model log and this record document the stage.

## Verification log

Commands below are relative to the indicated folders. The [report](../docs/evaluation-report.md#reproduce-on-windows-cmd) contains the fresh Python installation commands. The backend run used a unique temporary pytest base under its virtual environment. The frontend copy contained tracked source, the fictional ZIP and links to the isolated Python environments. The browser ports were 5293 and 8193, with Gradio on 7861.

| Location | Command | Result |
| --- | --- | --- |
| Root | `backend\.venv\Scripts\python.exe -X utf8 evaluation\run.py` | 43/43. Initial runner errors involved the offline exception type, callback field name and gloss-to-ID mapping. Corrected before the scored run. |
| Backend | `.venv\Scripts\python.exe -m pytest -q --tb=short -p no:cacheprovider --basetemp <new-temporary-directory> -x` | 143 passed, one deprecation warning. Default temporary storage had caused 135 setup errors before the isolated retry. |
| Playground | `.venv\Scripts\python.exe -m unittest -q` | 19 passed |
| MCP | `.venv\Scripts\python.exe -m unittest discover -s tests -q` | 11 passed |
| MCP | `.venv\Scripts\python.exe -X utf8 demo_client.py` | Default fictional sample succeeded with all six tools. An explicit relative path failed in the sandbox. The runner also passed with its absolute temporary ZIP path. |
| Each Python environment | `python -m pip check` | All three existing and three fresh environments passed |
| Separate audit environment | `python -m pip_audit --path <fresh-env>\Lib\site-packages -f json` | Advisory matches in all three installs. See [dependency results](../docs/evaluation-report.md#regression-and-dependency-checks). |
| Frontend | `npm.cmd ci --no-audit --no-fund` | Clean install, 166 packages after updates |
| Frontend | `npm.cmd run test`, `npm.cmd run typecheck`, `npm.cmd run build` | 14 tests passed. Typecheck and production build passed. |
| Frontend | `npm.cmd run test:e2e`, `npm.cmd run evidence:capture`, `npm.cmd run evidence:playground` | 6 + 6 + 1 Edge workflows passed |
| Frontend | `npm.cmd audit --json`, `npm.cmd audit --omit=dev --json` | Four packages flagged overall, two in production. Zero critical after updates. |
| Root | `git status --short --untracked-files=all`, `git diff --check`, `git ls-files`, `git check-ignore --no-index` | Only Stage 06 changes. No whitespace errors. Git reported Windows line-ending notices. Seven representative ignore checks passed. |

## Publication review

The starting index contained 198 files and one ZIP, the fictional sample. A content scan of tracked blobs and the sample members returned zero matches for the tested key, token and private-key patterns. No tracked SQLite signature or backup filename matched. The initial working-tree grep could not stat two historical text artifacts, so the index scan used Git blobs. The scan found one historical Markdown file with local identifying metadata. The [publishing review](README.md#publishing-review) also identifies screenshots needing redaction. Pattern checks cannot establish that all personal data is absent. No private file contents were collected for evidence.

Before release, review the remaining dependency advisories, prepare a redacted copy and have a second reviewer inspect the distribution. A public service requires a separate authenticated design. There was no submission or public deployment.

## Original request

```text
Project: LinguaSeed AI
Stage 06: Comprehensive Evaluation and Code Review

Stages 01 through 05A are complete.
All major features have been implemented.
Manual MCP verification has been completed.

Read AGENTS.md, README.md, architecture,
roadmap, evidence index and previous stage
reports before proceeding.

OBJECTIVE

Perform a comprehensive engineering review,
functional evaluation and competition readiness
assessment.

Avoid introducing new product features.

1. CODE REVIEW

Review the entire repository including:

- FastAPI backend
- React TypeScript frontend
- SQLite models and migrations
- Language pack export and import
- Standalone Python reader
- Gradio playground
- MCP server and client
- Groq integration

Evaluate maintainability, correctness,
validation, error handling, duplication,
dependencies and performance concerns.

Classify findings as Critical, High,
Medium or Low.

Document findings with file references,
impact and recommended fixes.

2. PRIVACY AND SECURITY REVIEW

Check for exposed API keys, credentials,
private language packs, personal data,
database files and backups.

Review ZIP handling, input validation,
session isolation, prompt injection risks
and external provider data sharing.

Never print credentials or private data.

3. END-TO-END EVALUATION

Use disposable databases and fictional data.

Verify the complete workflow:

Register a language.
Teach vocabulary, sentences and grammar.
Confirm contributions.
Correct an entry.
Export a language pack.
Validate the exported pack.
Import it into a fresh database.
Query it through the standalone reader.
Query it through the playground.
Query it through the MCP server.

Verify data consistency throughout.

4. AI AND LANGUAGE EVALUATION

Create a reproducible evaluation dataset
using fictional language knowledge.

Include at least 30 evaluation cases covering:

- Known vocabulary
- Reverse vocabulary lookup
- Exact sentence translation
- Grammar retrieval
- Alternative spellings
- Unseen sentence construction
- Unknown vocabulary
- Insufficient knowledge
- Duplicate handling
- Conversational follow-ups

Separate previously stored examples from
held-out evaluation cases.

Measure actual results including:

- Exact match accuracy
- Retrieval success rate
- Unsupported translation rejection
- Knowledge preservation
- Prediction coverage
- Response consistency

Report numerators and denominators.

Do not fabricate results or claim linguistic
accuracy based solely on software tests.

Distinguish deterministic, mocked AI,
live AI and human-reviewed results.

Avoid unnecessary live Groq calls.

5. REGRESSION TESTING

Run all available automated test suites,
browser workflows, TypeScript checks,
production builds and dependency checks.

Use isolated test environments.

Do not modify the real user database or
private Sourashtra language pack.

6. FIXES

Automatically fix clear, reproducible,
low-risk correctness issues.

Add regression tests for fixes.

Document significant architectural issues
before making extensive changes.

Do not perform unnecessary refactoring.

7. COMPETITION EVIDENCE

Create:

- docs/evaluation-report.md
- docs/code-review.md
- evidence/stage-06-evaluation-review.md

Include evaluation methodology, actual
results, findings, fixes, limitations,
test commands and remaining risks.

Create a checklist mapping the competition's
eight lifecycle stages:

Understand, Plan, Build, Test, Review,
Document, Ship and Automate.

Identify missing evidence.

Update README, roadmap, evidence index
and model usage records.

8. REPOSITORY READINESS

Review Git status, .gitignore, dependency
files and public distribution readiness.

Verify that instructions are reproducible
on a fresh installation where practical.

9. CONSTRAINTS

No paid APIs.
No new major features.
No database or private data modifications.
No automatic Git commit or push.
No fabricated benchmark results.
No private data in public evidence.

FINAL OUTPUT

Provide:

- Overall readiness assessment
- Evaluation results table
- Code review findings by severity
- Issues fixed
- Remaining issues
- Test results
- Competition lifecycle coverage
- Recommended next actions
- Exact Windows CMD commands for committing
  verified changes.
```
