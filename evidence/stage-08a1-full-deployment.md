# Stage 08A.1 · Full application deployment preparation

**Status** · The hosted application passed local checks with fictional data. The owner reported a successful Docker build followed by a failed readiness check. The corrected workflow awaits a hosted run. Render and live Groq remain unverified. No deployment, commit, push or Render account change was performed during the CI fix.

## Docker CI follow-up

The owner reported that the [first Docker job](https://github.com/kvodivyalakshmi/LinguaSeed/actions/runs/53164001135/job/164630759321) built `linguaseed-ci` and then failed with `curl: (56) Recv failure: Connection reset by peer` and step exit code 1. The job page was unavailable for independent review. The original probe used `--retry-connrefused`, which covers connection refusal. A reset during startup can fail that check immediately. The original `--rm` and stop trap left no container diagnostics. The actual reason for the reset is unknown.

The Dockerfile uses UID 10001, a single Uvicorn worker and port 10000 by default. The loopback mapping and configured origin agree. The image copies the frontend, Alembic files and sample. Hosted startup creates a temporary directory and migrates a fresh SQLite template there. Normal startup requires readable assets and migrations, a writable temporary directory and valid hosted settings. Groq credentials are checked only on provider calls. No application, permission, migration or image changes were needed for the confirmed probe defect.

The [workflow](../.github/workflows/ci.yml) now runs [offline regression tests](../.github/scripts/test_docker_smoke.py) and the [smoke helper](../.github/scripts/docker_smoke.py). The helper creates and starts a container with an explicitly empty key. It checks state before each probe and polls for at most 60 seconds. It retries refused and reset connections, timeouts and temporary HTTP failures. Readiness requires HTTP 200 and the exact JSON object `{"status":"ok"}`. An exited container fails immediately. On failure the helper reports status, exit code and OOM state, then reads the last 80 log lines and emits only fixed diagnostic labels before removal. It retains the UID, file inventory, SPA, ZIP and unauthenticated API assertions.

| Follow-up check | Outcome |
| --- | --- |
| `python -m unittest discover -s .github/scripts -p test_docker_smoke.py -v` | Four passed. Covered retry, invalid health data, the 60-second deadline, early exit and sanitized diagnostics before removal. |
| Loopback TCP reset with real curl and simulated running container state | Curl returned 56 on the first connection. The next request returned HTTP 200 with the expected JSON and the loop completed. |
| `python -m uvicorn app.main:app --host 127.0.0.1 --port 5196 --no-access-log` with hosted mode, matching origin and empty key | Actual local server started and migrated successfully. The new probe verified HTTP 200 health, SPA navigation, identical sample ZIP and HTTP 401 without a session. |
| `docker version` and authorized retry | Docker Desktop Linux engine pipe unavailable. Container startup and the corrected GitHub Actions job remain pending. |
| `git diff --check` | Passed with a Windows line-ending notice. |

Codex assisted the CI follow-up. Exact model settings are unverified. No provider calls were made. The original verification below describes the earlier preparation stage.

<details>
<summary>Original Docker CI fix request</summary>

```text
LinguaSeed AI — Stage 08A.1 Docker CI Fix

The first GitHub Actions Docker verification failed.

Workflow:
https://github.com/kvodivyalakshmi/LinguaSeed/actions/runs/53164001135/job/164630759321

The Docker image built successfully.

Actual error:

#27 exporting layers 1.0s done
#27 writing image sha256 completed
#27 naming to docker.io/library/linguaseed-ci done
#27 DONE 1.0s
curl: (56) Recv failure: Connection reset by peer
Error: Process completed with exit code 1.

Investigate and fix the Docker startup and
CI smoke test.

Inspect:
- Dockerfile
- .dockerignore
- .github/workflows/ci.yml
- backend/app/serve.py
- backend/app/main.py
- backend/app/hosting.py
- Database initialization and migrations

Requirements:

1. Identify possible container startup failures,
including non-root filesystem permissions,
missing files, environment configuration,
temporary SQLite paths and port binding.

2. Review the existing curl readiness check.
The current retry configuration may not handle
connection reset errors.

Implement a bounded readiness polling loop
with a maximum wait of 60 seconds.

Handle connection refused, connection reset
and temporary startup failures.

Require a successful HTTP 200 response and
the expected health response content.

3. Monitor container state during startup.
If the container exits, fail immediately with
useful sanitized diagnostics.

4. Capture sanitized Docker logs and container
exit status on failure before cleanup.

Avoid automatically removing the container
before diagnostics are collected.

Never print environment secrets or credentials.

5. Preserve all existing smoke test assertions,
visitor isolation, non-root execution and
security protections.

Do not bypass tests or suppress genuine failures.

6. Verify that the container can start without
a Groq API key, using existing offline behavior.

7. Test locally where possible.
If Docker remains unavailable, clearly report
that remote verification is pending.

8. Update Stage 08A.1 evidence with the failure,
investigation and corrective changes.

No unnecessary application changes.
No automatic commit or push.

Provide the root cause if established,
changes made and exact Git commands.
```

</details>

## Decisions and changes

- [Dockerfile](../Dockerfile) builds the normal React frontend, installs Python runtime dependencies separately and starts a single non-root Uvicorn worker on the supplied port. The [context allowlist](../.dockerignore) excludes private files, test environments, history and other packs. The [server entry](../backend/app/serve.py) requires hosted mode.
- [FastAPI](../backend/app/main.py) serves the frontend, assets, sample and API. The [visitor boundary](../backend/app/hosting.py) checks origin, cookies, request limits and expiry. Alembic migrates an empty temporary template. Each visitor gets a private copy. The local database path is ignored in hosted mode.
- The registry, knowledge and pack routes use the request engine. The [pack service](../backend/app/packs/service.py) binds review to a session and applies hosted limits. Both standalone reader copies support smaller archive limits. The local reader defaults remain available.
- The [conversation API](../backend/app/conversation/api.py) passes explicit consent and session context to the [Groq provider](../backend/app/conversation/provider.py). Hosted turns use environment-only configuration, a per-session allowance, a shared hourly gate and one in-flight provider call. Malformed completions do not trigger another call.
- The [frontend configuration](../frontend/vite.config.ts) builds a same-origin client without Vite environment exposure. The application adds a temporary workspace notice, a Groq checkbox and an optional sample review. Consent resets when switching conversations. The static fallback remains separate.
- Added [backend tests](../backend/tests/test_hosted.py), [browser tests](../frontend/hosted-tests/hosted.spec.ts), a dedicated Playwright configuration and [CI checks](../.github/workflows/ci.yml). Updated README, architecture, roadmap, hosting assessment, security review, evidence index and model usage. The [deployment guide](../docs/render-full-deployment.md) includes exact Windows, Git and Render instructions.

## Verification

Windows, Python 3.13.17, Node.js 24.15.0, npm 11.12.1 and Edge. Codex assisted development. Exact model and reasoning settings are unverified. The provider SDK was mocked. No live inference was requested.

| Check | Result |
| --- | --- |
| `python -m venv backend/.venv-host` and installation of `backend/requirements-dev.txt` and pip-audit | Passed in a separate environment. |
| `pip-audit -r backend/requirements.txt` | No known vulnerabilities reported. The first attempt with `--disable-pip` required hashed dependencies and was rerun without that option. |
| `python -m pytest -q --tb=short -p no:cacheprovider` | 153 passed, including eight hosted tests. One Starlette TestClient deprecation warning. The first sandbox run denied temporary storage. Authorized retry passed. |
| Hosted isolation | Tested two session cookies, direct foreign IDs, revision and conversation access, ZIP review replay, import, export, expiration, cleanup, migration and a new app instance. The configured local database was never created. |
| Hosted protection | Tested same-origin headers, invalid input, oversize JSON, ZIP and expanded archive limits, storage exhaustion, session capacity, write limits, absent credentials, consent, multi-lesson drafts, confirmation, local recall, shared budgets, cooldown and single-flight Groq. The storage test initially set the page limit after engine creation. Setting it before admission exercised HTTP 507 and rollback. |
| `npm run typecheck`, `npm test`, `npm run test:e2e -- --reporter=list` | TypeScript passed. 15 unit tests and six local Edge workflows passed. |
| `npm run build:hosted` | Passed with dummy Vite variables and again after the final consent change. No dummy values, Groq key reference, loopback API URL or scripted walkthrough in the bundle scan. |
| `npm run build -- --outDir dist/local-check` | The ordinary production bundle built separately and retained its loopback API URL. |
| `CAPTURE_HOSTED=true` and `npm run test:hosted -- --reporter=list` | One Edge workflow passed on port 5195. Same-origin teaching, refresh, local recall, a separate browser context, fictional import and mobile width checks passed. |
| Reader parity | SHA-256 matched between backend and playground readers. |
| `docker version` | Client 29.2.0 installed. The Linux engine pipe was unavailable even after an authorized retry. The Docker build, image contents and running container remain unverified. |
| `docker manifest inspect` | Registry manifests resolved for both pinned tags, `python:3.13.17-slim-bookworm` and `node:24.15.0-bookworm-slim`. |
| CI | Extended the existing workflow to build hosted assets, run Chromium and smoke-test the Docker image. The updated workflow has not run on GitHub. |

## Remaining release gates

Verify the Linux container, dependency and base-image advisories, temporary storage limits under load and the deployed HTTPS origin. Confirm the free Groq plan and model access before a consented fictional turn. The service-wide quota resets on restart. Session slots can be exhausted by repeated anonymous visits. Full storage may prevent new exports. Review Git history independently of the image allowlist. The [security review](../docs/code-review.md#stage-08a1-hosted-application) and [Render guide](../docs/render-full-deployment.md) record these tradeoffs.

## Gallery

Playwright captured fictional material only. The chat shows local recall with consent unchecked.

- [Hosted homepage](screenshots/stage-08a1/01-home.png)
- [Contribution review](screenshots/stage-08a1/02-review.png)
- [Confirmed lesson recall](screenshots/stage-08a1/03-recall.png)
- [Isolated registry](screenshots/stage-08a1/04-registry.png)
- [Mobile conversation](screenshots/stage-08a1/05-mobile.png)

## Original request

```text
Project: LinguaSeed AI
Stage 08A.1: Full Application Docker Deployment
Preparation for Render

IMPORTANT REQUIREMENT CHANGE

The project owner wants to deploy the actual
working LinguaSeed application publicly.

The existing static demo implemented in Stage
08A is insufficient for the primary deployment.

The hosted application must provide the real
functionality available in the original local
application running on port 5173, including
actual Groq-powered conversational teaching.

Retain the static demo as an optional fallback.
Do not make it the primary hosted experience.

Read AGENTS.md, README.md, existing architecture,
docs/stage-08a-hosting.md, security review and
Stage 08A implementation.

1. DOCKER ARCHITECTURE

Create a production-ready multi-stage Dockerfile
at repository root.

- Build React frontend using Node.js.
- Use the normal application production build.
- Disable VITE_DEMO_MODE for this deployment.
- Serve compiled frontend through FastAPI.
- Serve existing backend API from the same origin.
- Support React Router direct navigation.
- Preserve existing API and error routes.
- Bind to 0.0.0.0 using Render's PORT variable.
- Add a lightweight health endpoint.
- Run as a non-root user.
- Create a comprehensive .dockerignore.
- Minimize image size and runtime dependencies.

Preserve existing Windows local development.

2. REAL APPLICATION FUNCTIONALITY

Enable the actual existing features:

- Language registration
- Vocabulary teaching
- Sentence teaching
- Grammar teaching
- Real conversational AI teaching
- Multiple lesson extraction
- Confirmation and corrections
- Knowledge retrieval
- AI predictions
- Revision history
- Language pack export and import

Do not substitute scripted conversations,
mock AI responses or simulated predictions
in the hosted application.

3. PUBLIC VISITOR ISOLATION

Implement a hosted deployment mode using an
explicit server-side environment setting.

Provide anonymous, isolated visitor sessions.

Use secure random session identifiers and
secure HttpOnly cookies.

Enforce ownership server-side for all language,
knowledge, conversation, revision, import
and export operations.

Prevent visitors from viewing or modifying
another visitor's records, including through
direct API requests.

Never rely only on frontend isolation.

Use temporary SQLite storage appropriate
for a single-instance Render free web service.

Apply migrations safely at startup.

Implement bounded session expiry and cleanup.

Provide a clear notice that hosted data is
temporary and encourage language pack export.

Do not include my personal SQLite database,
Sourashtra ZIP or conversation history.

4. GROQ INTEGRATION

Reuse the existing Groq integration.

Read GROQ_API_KEY and GROQ_MODEL exclusively
from server-side environment variables.

Never expose credentials to the frontend,
Docker image, repository or logs.

Implement reasonable configurable limits:

- Per-session AI request limits
- Global AI request budget
- Input and context size limits
- Concurrent request limits
- Provider rate-limit handling

Account for anonymous session recreation.

Prevent uncontrolled retries and API abuse.

Require informed consent before sending
visitor content to Groq.

When limits are reached, keep local retrieval,
manual teaching and export available.

No paid APIs.

5. SECURITY AND RESOURCE PROTECTION

Review all publicly accessible endpoints.

Implement appropriate same-origin protections,
request validation, upload limits, ZIP safety,
safe error handling and resource limits.

Prevent unbounded database and session growth.

Avoid logging personal lessons or messages.

Review existing runtime dependency advisories.

Keep personal files, test fixtures containing
private data and development secrets out of
the Docker build context and image.

6. USER INTERFACE

Preserve the existing professional homepage
and complete application experience.

Remove public demo-only messaging, scripted
features and misleading Run Full Application
buttons from hosted mode.

Allow visitors to start teaching immediately.

Provide optional fictional sample data through
an explicit action, isolated per visitor.

Clearly explain temporary hosted storage.

7. TESTING

Verify actual functionality using isolated
test databases and fictional language data.

Test:

- Docker build and startup where available
- Frontend and backend on one origin
- SPA route refresh
- Registration and teaching
- Two independent visitor sessions
- Cross-session access rejection
- Conversation isolation
- Import and export isolation
- Rate limits and missing Groq credentials
- Session expiry and cleanup
- Migration and restart behavior
- Mobile and desktop layouts
- Existing local application regression

Use mocked Groq in automated tests.
Allow limited live verification with fictional
data only where already authorized.

If Docker is unavailable locally, validate
what is possible and report unverified steps.

8. RENDER DEPLOYMENT

Consult current official Render documentation.

Prepare deployment using a single Docker
Web Service targeting the free instance.

Provide exact Render dashboard settings:

- Repository and branch
- Runtime
- Root directory
- Dockerfile path
- Build context
- Environment variables
- Health check
- Instance type
- Auto-deploy configuration

Optionally provide a validated render.yaml
without secret values.

Do not require persistent paid disks.

Do not deploy or modify my Render account.

9. AUTOMATION AND EVIDENCE

Extend GitHub Actions to validate the Docker
build and smoke tests where practical.

Create:

docs/render-full-deployment.md
evidence/stage-08a1-full-deployment.md

Automatically capture safe screenshots.

Update README, architecture, roadmap,
evidence index and model usage.

Document temporary storage, privacy controls,
AI quotas and remaining limitations.

10. CONSTRAINTS

Target zero hosting cost.
No paid infrastructure.
No private database changes.
No credentials in Git.
No automatic commit or push.
No unnecessary redesign.
No public deployment without explicit approval.

Do not declare public deployment readiness if
visitor isolation, credential protection or
resource controls remain incomplete.

FINAL OUTPUT

Provide implementation summary, architecture,
tests, security findings, remaining blockers,
Windows CMD testing instructions, exact Git
commands and step-by-step Render deployment
instructions.

Clearly distinguish locally verified behavior
from actual Render deployment.
```
