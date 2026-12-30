# Stage 06A · Public release readiness and remediation

**Local fictional demo ready. Keep the existing repository history private.** The source snapshot is suitable for local review with the limitations below. Public hosting and submission remain pending. The [finding dispositions](../docs/code-review.md#stage-06a-disposition) cover all five High, seven Medium and five Low findings. The [Stage 08A assessment](../docs/stage-08a-hosting.md) addresses Render without deploying a service.

## Before and after

| Risk | Stage 06 baseline | Stage 06A result |
| --- | --- | --- |
| Historical exposure | Personal path, identifying screenshots and original commit metadata | Redacted current files. Existing history retains original data. Use a separate source snapshot. |
| Backend dependencies | 12 raw audit rows | Zero after FastAPI 0.170.7, Starlette 1.11.2 and pytest 9.2.0 |
| Playground dependencies | 66 raw rows | Nine after Gradio 6.34.0, Starlette 1.11.2 and Pillow 13.0.0 |
| MCP dependencies | 12 raw rows | Zero after MCP 1.30.0 and pydantic-settings 2.16.4 |
| Frontend dependencies | Four affected packages, two production | Same four. Major upgrades deferred pending compatibility testing. |
| Local validation | A numeric error location could break display. Pack locking could yield an unhandled error. | Safe error display and retryable HTTP 503 on SQLite write-lock contention. |
| Shared hosting | Visitors could read and change shared records and spend provider capacity. | Blocked pending a separate isolation and usage design. |

## Privacy and distribution

The starting tree contained uncommitted Stage 06 work based on `36f5273`. The history check inspected seven reachable commits and 266 distinct file blobs, including 69 PNG versions and the single fictional ZIP. It found one distinct author email in commit metadata, two versions of a planning note containing a personal path, and historical screenshots with identifying details. No credential pattern, database signature, backup filename or unexpected archive matched. The scan covered common key formats and inspected the fictional ZIP contents. It cannot identify every possible secret or private string.

The current planning note uses `<PROJECT_ROOT>`. Five historical screenshots received opaque masks covering terminal paths, window details or browser identity. Three Stage 02 screenshots were recreated with Fictional Lantern through the isolated Edge runner. The [Stage 02 record](stage-02-foundations.md) distinguishes these recreations from the original manual check. The original evidence remains in Git history. The review included all 68 evidence screenshots in contact sheets, the illustration, configuration examples and historical logs. Two text evidence files denied direct sandbox reads and were checked from their Git blobs. No history rewrite, commit or push occurred.

The local source ZIP at `build/06a/LinguaSeed-06A.zip` contains 206 files, including 69 PNGs and only the fictional sample archive. It excludes Git metadata, virtual environments, build output, local storage and credentials. Nine representative ignore probes passed. The inventory and ZIP integrity checks were repeated after documentation changes. Keep the snapshot separate from the original repository. Review the project licence and release approval before publishing.

## Dependency decisions

The audits used fresh Python environments and a separate pip-audit installation. Counts are raw scanner rows, including duplicate advisory IDs. The backend and MCP scans cleared. The playground retains eight rows for orjson 3.13.0 covering four IDs, PYSEC-2026-4403 through 4406, and one for Pillow 13.0.0, CVE-2026-137940. The scanner supplied no fixed version for these findings. The playground handles ZIP lessons through the standard-library reader, and the UI has no ImageMath feature. Gradio still depends on these libraries. Restrict use to trusted fictional inputs and reassess before exposing the service.

The frontend audit returned zero critical, three high and one moderate package findings. The production subset returned one high and one moderate. React Router and React Router DOM 6.30.6 remain affected. Route matching can consume excessive CPU on crafted paths. The client uses local links and client-side routing. The suggested 7.18.8 migration needs route, navigation and browser tests. jsdom 26.1.0 and parse5 7.3.0 are development dependencies. The parser advisory concerns malformed input. The suggested jsdom 31.3.0 update requires a separate runtime compatibility check. [Router advisory](https://github.com/advisories/GHSA-x8j4-g9rr-8j87) · [parse5 advisory](https://github.com/advisories/GHSA-wp8c-jm64-5g84)

## Local verification

Use the [Windows setup](../README.md#run-locally-on-windows-powershell) and [three-environment evaluation instructions](../docs/evaluation-report.md#reproduce-on-windows-cmd). Python 3.13.17 and Node 24.15.0 were tested. The isolated copy had no provider key or private pack. The tests used temporary databases, local browser ports 5293 and 8193 and a mocked playground on 7861. No live Groq calls were made.

| Command | Stage 06A result |
| --- | --- |
| Backend `python -m pytest -q --tb=short --basetemp <temporary-directory>` | 145 passed. Starlette warns about the HTTPX test client. |
| Playground `python -m unittest -q` | 19 passed |
| MCP `python -m unittest discover -s tests -q` and `python -X utf8 demo_client.py` | 11 passed and all six tools demonstrated |
| `npm.cmd ci --no-audit --no-fund`, `npm.cmd run test`, `npm.cmd run typecheck`, `npm.cmd run build` | Clean install, 15 tests passed, typecheck and production build passed |
| `npm.cmd run test:e2e`, `npm.cmd run evidence:capture`, `npm.cmd run evidence:playground` | 6 + 6 + 1 Edge workflows passed. One additional fictional registry capture passed. |
| `backend\.venv\Scripts\python.exe -X utf8 evaluation\run.py` | 43/43 cases. 14/14 lessons and 4/4 variants preserved. Exact 24/24, retrieval 26/26, rejection 7/7, prediction 5/5, consistency 41/41. |
| `python -m pip check` in each Python environment | All three passed |
| `python -m pip_audit --path <environment>\Lib\site-packages -f json`, `npm.cmd audit --json`, `npm.cmd audit --omit=dev --json` | Results above. Nonzero audit exits indicate outstanding advisories. |

An independently extracted copy of the ZIP passed all three fresh Python installs and `pip check`, `npm.cmd ci`, the production build and the complete 43-case offline evaluation. In the backend, `python -m alembic upgrade head` and `python -m alembic check` succeeded against an explicitly selected disposable SQLite file. Alembic reported no new upgrade operations. The final archive refresh changed this evidence record only.

Local defaults bind to loopback. Gradio sharing is disabled. Browser preflight rejects an external origin under the default configuration. The ZIP reader validates names, size, compression, checksums and relationships without extraction. The backend returns short provider errors and the new busy response omits raw diagnostics. A configured backend can forward recent conversations, drafts and lessons. The playground requires an AI toggle and can inherit backend settings. Keep keys absent for an offline demo.

The [Stage 06 report](../docs/evaluation-report.md) retains earlier results. The new checks cover fictional behavior only. The runtime versions are tested examples and transitive Python dependencies can change.

## Files and decisions

Updated the three Python dependency sets, pack write handling, frontend validation, regression tests, Git exclusions, historical evidence, README, roadmap, model log and evidence index. The source snapshot was prepared locally. Stage 08A remains planning work. No public endpoint, authentication system or new product feature was introduced.

## Original request

```text
Project: LinguaSeed AI
Stage 06A: Public Release Readiness and Remediation

Stage 06 evaluation and code review are complete.

Read AGENTS.md, docs/code-review.md,
docs/evaluation-report.md and Stage 06 evidence.

The competition deadline is approaching.
Prioritize safe public distribution and a
reproducible local runnable release.

Do not introduce new major features.

1. REVIEW OUTSTANDING FINDINGS

Review all five open High severity findings
and remaining Medium and Low findings.

Classify each as:
- Release blocker
- Fix before submission
- Accepted limitation
- Future improvement

Explain the classification.

2. PRIVACY AND EVIDENCE CLEANUP

Review tracked files, documentation, evidence,
screenshots, configuration examples and logs.

Remove or redact personal usernames, absolute
personal paths, email addresses, private language
content and other unnecessary identifying details.

Use portable paths such as <PROJECT_ROOT>
and <USER_HOME> where appropriate.

Preserve genuine evidence and historical accuracy.

Regenerate affected screenshots using fictional
data where practical.

Review existing Git history for accidental
credentials or sensitive personal information.

Report historical exposure separately without
printing sensitive values.

Do not rewrite Git history or force push.

3. DEPENDENCY REMEDIATION

Review the actual npm and Python audit findings
across backend, playground and MCP environments.

Apply compatible security updates where safe.

Avoid blind force upgrades and unnecessary
major-version migrations.

Distinguish production and development risks.

Run regression tests after changes.

Document remaining advisories, affected versions,
practical exposure and outstanding actions.

4. LOCAL DEPLOYMENT SAFETY

Verify that default startup instructions bind
services to localhost.

Keep Gradio public sharing disabled.

Review CORS configuration, provider consent,
ZIP handling and sensitive error messages.

Clearly document that the application is a
local single-user prototype.

Do not introduce authentication infrastructure
or public deployment.

5. RELEASE READINESS

Verify that a new developer can run the project
using fictional sample data without API keys.

Verify installation instructions, environment
templates and dependency files.

Confirm private databases and language packs
are excluded from distribution.

6. TESTING

Run affected regression suites, dependency
checks, production builds and evaluation cases.

Use fictional data and disposable databases.

Do not modify the real database or private pack.
Avoid live Groq calls.

7. DOCUMENTATION

Update code review findings and their resolutions.

Create evidence/stage-06a-release-readiness.md.

Provide a before-and-after risk table.

Update README, roadmap, evidence index and
model usage documentation.

Preserve previous test results and distinguish
new verification results.

8. FINAL REPORT

Provide:
- Findings resolved
- Findings remaining
- Release blockers
- Privacy review results
- Dependency audit results
- Test results
- Public repository readiness
- Exact Windows CMD Git commands for verified
  Stage 06 and 06A files

No automatic commit or push.
No history rewriting.
No fabricated results.

ADDITIONAL DEPLOYMENT CONTEXT

We plan to host a public demonstration on
Render's free tier in Stage 08A.

During this review, identify any issues that
would prevent safe public hosting, including:

- Visitor data isolation
- Temporary SQLite storage
- Groq API usage and abuse prevention
- CORS and environment configuration
- File upload safety
- Public demo data reset
- Render deployment compatibility

Document recommendations for Stage 08A.

Do not implement deployment or public demo
features during Stage 06A.
```
