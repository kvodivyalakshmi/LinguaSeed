# Stage 07 · Continuous integration and automation

**Implemented and checked locally. The project owner reported that the [first GitHub-hosted run](https://github.com/kvodivyalakshmi/LinguaSeed/actions/runs/52914368026) passed. The outcome is user-reported.** The [workflow](../.github/workflows/ci.yml) runs one offline validation job on a GitHub-hosted Ubuntu 24.04 runner with Python 3.13 and Node.js 24. It uses the official v7 actions for checkout, runtime setup and failure artifacts. The README badge points to the repository’s main branch.

## Triggers and permissions

A push to `main`, a pull request targeting `main` or a manual dispatch starts the workflow. New pushes and pull request updates cancel superseded runs for the same event and branch or pull request. Manual runs use a separate concurrency group. The job has a 25-minute timeout, read-only repository contents permission and checkout credentials disabled after cloning. No provider credentials, deployment or publication steps are required.

## Execution

| Step | Check |
| --- | --- |
| Python setup | Install the backend, playground and MCP requirements into three separate virtual environments. Run `pip check` in each. |
| Backend | Run pytest. Apply Alembic migrations and check schema consistency against a disposable SQLite file under the runner’s temporary directory. |
| Consumers | Run playground unittest and MCP unittest, including real stdio subprocesses. Verify the standalone reader against the fictional sample using isolated Python. |
| Evaluation | Run `evaluation/run.py` with all three environments. The existing runner fails on missed expectations and uses its own temporary databases. |
| Frontend | Install from the lockfile using `npm ci`, then run typecheck, Vitest and the production build. |
| Browser | Install Playwright Chromium and Linux system dependencies. Run the six application workflows against loopback servers with a fictional provider and temporary database. |

One job shares the environments across checks. The pip and npm caches store downloads keyed by the dependency files. The browser runner selects Edge and Windows commands on Windows, and Chromium and POSIX paths on Linux. Gallery capture remains a separate local activity. The workflow uses the fictional sample and fixtures only. The private native-speaker runner is excluded.

The job summary records step outcomes including skipped steps. Bash uses pipefail so logging through `tee` preserves failures. Only selected count lines are copied into the summary. On failure, the workflow uploads the summary alone for three days. Raw logs, databases, screenshots and browser traces stay out of the artifact.

## Local verification

The local checks used a clean Windows source copy, Python 3.13.17, Node.js 24.15.0 and isolated browser ports. The Linux configuration was inspected with the platform selector set to Linux. Local Chromium was exercised by selecting that channel in a disposable Windows copy. Neither check establishes hosted Linux behavior.

| Check | Local result |
| --- | --- |
| Workflow validation | actionlint 1.7.12, YAML parsing, trigger and permission assertions, Bash syntax and the 13 step outcome mappings passed |
| Python installs and `pip check` | Three clean environments passed |
| Backend `python -m pytest -q --tb=short` | 145 passed, one Starlette HTTPX deprecation warning |
| `python -m alembic upgrade head` and `python -m alembic check` | Passed, no schema drift |
| Playground `python -m unittest -q` | 19 passed |
| MCP `python -m unittest discover -s tests -q` | 11 passed |
| Standalone reader with `-I -S` | Fictional sample loaded and lookup verified |
| `python evaluation/run.py` | 43/43 fictional cases, 14/14 lessons and 4/4 forms preserved |
| `npm ci`, `npm run typecheck`, `npm test`, `npm run build` | Passed, 15 Vitest tests |
| `npm run test:e2e` | 6/6 Edge workflows |
| Chromium | 6/6 workflows in a disposable Windows copy with the Chromium channel selected |
| Failure summary | Verified with local results, a simulated failure outcome and a marker excluded from the summary |

The dependency consistency checks and clean installs do not resolve security advisories. The [Stage 06A review](stage-06a-release-readiness.md#dependency-decisions) records the outstanding production and development findings. The workflow uses no forced upgrades.

## First hosted run and troubleshooting

1. After pushing the workflow to `main`, open [LinguaSeed CI](https://github.com/kvodivyalakshmi/LinguaSeed/actions/workflows/ci.yml). Select the push run for the new commit and check its SHA.
2. For a manual run, choose **Run workflow**, select `main` and start the run. GitHub requires the workflow on the default branch. [Manual workflow instructions](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow)
3. Open **Offline validation** and check the summary, test counts and evaluation metrics. A skipped step means a preceding check prevented execution. On failure, inspect the first failed step and download `ci-failure-summary` if available.
4. For install failures, compare the manifest and lockfile with the runtime versions. For schema failures, inspect the Alembic revision and disposable path. For browser failures, check Chromium installation, the two loopback servers and the first failing locator. For evaluation failures, inspect the recorded group and case number in the fictional dataset.
5. Record the first hosted run link, commit and outcome after it completes. The badge reflects GitHub’s reported status. [Workflow badges](https://docs.github.com/en/actions/how-tos/monitor-workflows/add-a-status-badge)

## Competition lifecycle

The workflow supports **Understand** and **Plan** through documented fixtures and checks, **Build** through clean installation and compilation, **Test** through regression and evaluation, and **Review** through pull request results. **Document** uses the run summary and evidence record. **Automate** runs these checks on each eligible change. **Ship** remains a separate release decision.

The changes include the workflow, platform-aware Playwright configuration, README badge, roadmap, evidence index and model usage record. No live AI calls, private database access, commits or pushes occurred.

## Original request

```text
Project: LinguaSeed AI
Stage 07: Continuous Integration and Automation

Stages 01 through 06B are complete.

Read AGENTS.md, README.md, dependency files,
existing test configurations, evaluation scripts
and previous evidence reports.

OBJECTIVE

Implement reliable GitHub Actions continuous
integration for LinguaSeed.

Use standard GitHub-hosted Linux runners.
Avoid paid services and unnecessary workflows.

1. GITHUB ACTIONS

Create .github/workflows/ci.yml

Trigger on:

- Push to main
- Pull requests targeting main
- Manual workflow_dispatch

Use least-privilege permissions.

Cancel superseded workflow runs where appropriate.

Use supported GitHub Actions versions and
compatible Python and Node.js versions.

2. BACKEND VALIDATION

Automatically perform:

- Clean dependency installation
- Dependency consistency check
- Backend pytest suite
- Disposable SQLite migration
- Alembic schema consistency check

Never access production data or private databases.

3. FRONTEND VALIDATION

Automatically perform:

- npm ci
- TypeScript validation
- Vitest tests
- Production build
- Playwright Chromium browser workflows
  where compatible

Adapt existing Edge-specific configuration
for Linux CI without breaking Windows testing.

4. PLAYGROUND AND MCP

Install dependencies independently.

Run playground unit tests.

Run MCP server tests including actual local
stdio client-server communication.

Verify the fictional language pack reader.

Do not require Groq credentials or live AI calls.

5. AUTOMATED EVALUATION

Execute the existing fictional 43-case
evaluation suite.

Fail the workflow on unexpected evaluation
failures.

Do not execute private native-speaker evaluation
or require private language packs.

6. SECURITY AND RELIABILITY

- No secrets or API keys required.
- No private data in workflow logs.
- Use dependency caching where appropriate.
- Set reasonable timeouts.
- Avoid unnecessary dependency installation.
- Keep workflow permissions read-only.
- Do not use pull_request_target.
- Do not automatically deploy or publish.

7. REPORTING

Produce a readable GitHub Actions job summary.

Include actual test and evaluation outcomes.

Upload sanitized diagnostic artifacts on failure
where useful, with short retention.

Keep existing dependency advisory findings
documented. Do not conceal failures.

8. DOCUMENTATION AND EVIDENCE

Add a GitHub Actions status badge to README
using the actual repository URL.

Create evidence/stage-07-automation.md.

Document:

- Workflow architecture
- Automated checks
- Trigger conditions
- How to run manually
- How to investigate failures
- How automation supports the competition
  lifecycle

Update roadmap, evidence index and model usage.

9. VALIDATION

Validate workflow YAML and configuration.

Run equivalent local checks where practical.

Clearly distinguish local validation from
actual GitHub-hosted execution.

Do not claim successful GitHub Actions execution
until a real remote workflow has completed.

10. CONSTRAINTS

No new application features.
No paid services.
No live AI calls.
No production database changes.
No automatic commit or push.

Provide implementation summary, local test
results, exact Windows CMD Git commands and
instructions for verifying the first remote
GitHub Actions run.

Keep the implementation simple and reliable.
```
