# Full LinguaSeed application on Render

The project owner reports the [Stage 08A.1 Docker Web Service](https://linguaseed-ai.onrender.com/) is live. Stage 08A.2 awaits redeployment. The [static demo](render-deployment.md) remains an optional fallback.

## Stage 08A.2 redeployment

1. Export any confirmed lessons you need before redeploying. The replacement instance starts with empty temporary storage. Check the existing service's auto-deploy setting before pushing. Use manual deployment for review.
2. Review the [Stage 08A.2 evidence](../evidence/stage-08a2-complete-product.md) and run the local checks below. From `frontend`, use `set "LINGUASEED_BROWSER_PYTHON=.venv-host\Scripts\python.exe"` and `npm.cmd run test:e2e` for the local tests. Set `CAPTURE_PRODUCT=true` and run `npm.cmd run test:product` to refresh the new gallery. Leave `CAPTURE_HOSTED` unset to preserve the earlier stage's screenshots.
3. Stage and commit the reviewed change set. Push to the configured branch only when authorized. Check GitHub Actions for the runtime audits, browser tests and the Docker smoke result. The new Python dependencies are installed from `backend/requirements.txt` during the image build.
4. Open the existing service in Render. Keep the Docker settings, `/api/health`, hosted mode, Groq secret and quotas below. Choose **Manual Deploy → Deploy latest commit** or select the verified commit. Confirm the deployed SHA and health status. [Render deployments](https://render.com/docs/deploys)
5. Open the live URL, verify the updated homepage and visit a fictional language dashboard. Check the storage icon, CSV and XLSX preview, local translations and grammar review. Verify that a second browser cannot access the first browser's records. Check any consented Groq call separately. Roll back to the previous successful deploy if the checks fail.

Datasets are limited to 256 KiB, 512 KiB expanded, 150 data rows and 20 columns. The server rejects formulas, macros, external links and unsafe archives. The playground uses the existing provider allowance. Grammar discovery runs locally.

## Windows CMD verification

Use Python 3.13.17, Node.js 24.15.0 and Edge. Start in the repository root in a fresh Command Prompt. The test database is disposable. The hosted browser test uses port 5195 and clears the Groq key for its server.

```bat
set "LINGUASEED_HOSTED=false"
set "GROQ_API_KEY="
set "VITE_DEMO_MODE=false"
python -m venv backend\.venv-host
backend\.venv-host\Scripts\python.exe -m pip install -r backend\requirements-dev.txt
cd backend
.venv-host\Scripts\python.exe -m pytest -q --tb=short -p no:cacheprovider
cd ..\frontend
npm.cmd ci --include=dev
npm.cmd run typecheck
npm.cmd test
npm.cmd run build:hosted
npm.cmd run test:hosted
```

For a manual preview, change from `frontend` to `backend` and start the same-origin server on loopback. Open http://127.0.0.1:5195/ in Edge. Stop it with Ctrl+C. Use a fresh terminal for the local development workflow.

```bat
cd ..\backend
set "LINGUASEED_HOSTED=true"
set "RENDER_EXTERNAL_URL="
set "LINGUASEED_ORIGIN=http://127.0.0.1:5195"
set "GROQ_API_KEY="
.venv-host\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 5195 --no-access-log
```

The browser can use Secure cookies on loopback. For Docker, start Docker Desktop with Linux containers. From the repository root, run these commands. The image uses a single non-root process. The port mapping limits access to the local computer.

```bat
docker version
docker build -t linguaseed-hosted .
docker run --rm -p 127.0.0.1:5196:10000 -e LINGUASEED_ORIGIN=http://127.0.0.1:5196 linguaseed-hosted
```

In another CMD window check `curl.exe -fsS http://127.0.0.1:5196/api/health` and open http://127.0.0.1:5196/languages/new. Check a refresh, register a fictional language, confirm a lesson and export a ZIP. Restart the container and verify the old session is gone. The Docker build and launch still need verification.

## Stage 08A.2 source review

From the repository root, verify the branch and stage the reviewed files. Inspect the staged diff before committing. Check the service's auto-deploy setting before any push.

```bat
git branch --show-current
git status --short
git add -- .github/workflows/ci.yml README.md
git add -- backend/app/conversation/api.py backend/app/conversation/prediction.py backend/app/conversation/provider.py backend/app/hosting.py backend/app/knowledge/service.py backend/app/main.py backend/app/datasets.py backend/app/discovery.py backend/app/playground.py backend/requirements.txt backend/tests/serve_e2e.py backend/tests/test_product.py
git add -- frontend/hosted-tests/hosted.spec.ts frontend/package.json frontend/playwright.config.ts frontend/playwright.product.config.ts frontend/src/App.tsx frontend/src/Home.tsx frontend/src/Languages.tsx frontend/src/RegisterLanguage.tsx frontend/src/packs/PackDialogs.tsx frontend/src/packs/packs.css frontend/src/tools frontend/tests/registry.test.tsx frontend/tests/workflow.spec.ts frontend/tests/product.spec.ts frontend/tests/product.test.tsx
git add -- docs/architecture.md docs/render-full-deployment.md docs/roadmap.md evidence/README.md evidence/model-usage.md evidence/stage-08a2-complete-product.md evidence/screenshots/stage-08a2
git diff --cached --check
git diff --cached --stat
git diff --cached
git commit -m "Integrate translation playground, dataset import and grammar discovery"
```

When ready to publish the reviewed commit to the configured branch, run `git push origin main`. Wait for CI before selecting the commit in Render.

## Original Stage 08A and 08A.1 source review

The working tree includes both Stage 08A and 08A.1. Review the release and history privately. The Docker context allowlist protects the image only. It cannot sanitize Git history. Keep the repository private if its history contains personal material. Use a reviewed clean snapshot for any public repository. Review the staged list and diff locally before deciding to commit or push.

```bat
git branch --show-current
git status --short --untracked-files=all
git diff --check
git add -- .dockerignore .gitignore Dockerfile .github/workflows/ci.yml README.md
git add -- backend/app/api.py backend/app/database.py backend/app/main.py backend/app/hosting.py backend/app/serve.py backend/app/conversation/api.py backend/app/conversation/provider.py backend/app/knowledge/api.py backend/app/packs/api.py backend/app/packs/service.py backend/migrations/env.py backend/linguaseed_pack.py backend/tests/test_hosted.py examples/language-playground/linguaseed_pack.py
git add -- frontend/package.json frontend/package-lock.json frontend/tsconfig.json frontend/vite.config.ts frontend/playwright.config.ts frontend/playwright.demo.config.ts frontend/playwright.hosted.config.ts frontend/src/App.tsx frontend/src/Home.tsx frontend/src/main.tsx frontend/src/api.ts frontend/src/Conversation.tsx frontend/src/knowledge/Summary.tsx frontend/src/knowledge/TeachingForm.tsx frontend/src/packs/PackDialogs.tsx frontend/src/demo frontend/demo-tests frontend/hosted-tests frontend/tests/conversation.test.tsx frontend/tests/registry.test.tsx frontend/tests/teaching.test.tsx
git add -- docs/architecture.md docs/code-review.md docs/roadmap.md docs/stage-08a-hosting.md docs/render-deployment.md docs/render-full-deployment.md evidence/README.md evidence/model-usage.md evidence/stage-07-automation.md evidence/stage-08a-public-demo.md evidence/stage-08a1-full-deployment.md evidence/screenshots/stage-08a evidence/screenshots/stage-08a1
git diff --cached --check
git diff --cached --stat
git diff --cached
```

After reviewing the staged changes, confirming `main` and verifying the intended private remote, run these only when ready to publish the changes. Wait for the GitHub Actions Docker and browser checks.

```bat
git commit -m "Prepare isolated LinguaSeed Docker service and retain static fallback"
git push origin main
```

## Render dashboard

1. Select **New → Web Service**, connect the GitHub repository and select the reviewed branch. The service will expose a public URL even if the Git repository is private.
2. Enter the following settings. Leave the Docker command blank to use the image entry point. The Docker build uses the repository root because it needs the frontend, backend and fictional sample. [Docker services](https://render.com/docs/docker) · [Web services](https://render.com/docs/web-services)
3. Set the runtime variables below. Render automatically provides `PORT` and `RENDER_EXTERNAL_URL`. Use the generated service domain without a custom alias. The runtime validates the exact host and origin. [Render environment variables](https://render.com/docs/environment-variables)
4. Check the workspace's free allowances and use a dedicated Groq project on the free plan. Verify the model is enabled and the account has no paid usage enabled. Use the dashboard's secret value field for the key. Docker services also receive Render variables as build arguments. The Dockerfile declares no secret arguments and never copies a key into a layer. Never set a Groq key in a Vite variable. [Groq limits](https://console.groq.com/docs/rate-limits) · [Render Docker secrets](https://render.com/docs/docker#using-secrets-with-docker)
5. Only after explicit release approval, select **Create Web Service**. Check the health probe and inspect the deployed commit. Verify the steps below before sharing the link. [Health checks](https://render.com/docs/health-checks)

| Setting | Value |
| --- | --- |
| Repository | `https://github.com/kvodivyalakshmi/LinguaSeed` |
| Branch | `main` |
| Runtime | Docker |
| Root directory | Blank |
| Dockerfile path | `./Dockerfile` |
| Docker build context | `.` |
| Docker command | Blank |
| Instance | Free, one instance, no disk |
| Health check path | `/api/health` |
| Auto-deploy | Off |
| `LINGUASEED_HOSTED` | `true` |
| `LINGUASEED_SESSION_SECONDS` | `3600` |
| `LINGUASEED_AI_SESSION_LIMIT` | `12` |
| `LINGUASEED_AI_HOURLY_LIMIT` | `60` |
| `GROQ_MODEL` | `openai/gpt-oss-120b` |
| `GROQ_API_KEY` | Dedicated free-plan key, supplied only in Render |
| `PORT` | Render default `10000` |
| `RENDER_EXTERNAL_URL` | Render-provided HTTPS origin |
| `VITE_DEMO_MODE` | Fixed to `false` in the image build |

## Verification and limits

- Confirm the health route responds without a cookie. Open the homepage and a direct language route. Check that the browser receives a Secure, HttpOnly, SameSite Strict cookie. Refresh and test with a second private window. Test a foreign language ID, a conversation ID and a ZIP export from the second session. Expect 404. Confirm the second registry stays empty.
- Use **Import Language Pack → Review Fictional Meadow sample** and inspect the lessons. Explicitly trust the pack for personal use or confirm lessons individually. Test an export and verify it with the standalone reader.
- With the consent box clear, test local recall. For an explicitly authorized live check, use a single fictional teaching turn after checking consent. Verify the draft, confirmation and retrieval. Check provider usage for that call and inspect logs for accidental content. A missing key or exhausted allowance leaves forms and local retrieval usable.
- Each browser session expires after one hour. Other tabs in that browser share the cookie. A restart, redeploy or idle shutdown discards all sessions and resets the process budget. Export before leaving. Free services can spin down after 15 minutes without traffic, take about a minute to wake and share 750 monthly workspace hours. Monitor bandwidth and build minutes. [Render free services](https://render.com/docs/free)
- The service admits 32 sessions, six simultaneous API requests and three per session. It allows 90 requests per minute per visitor, 200 write attempts excluding exports, 64 KiB JSON, 256 KiB ZIPs, 512 KiB expanded archives and 150 imported lessons per pack. Each SQLite database has a 512-page limit. Large packs or a full database can prevent an export. Export early.
- The Groq gate permits one concurrent request, 12 calls per visitor and 60 per rolling hour across visitors. A fresh cookie cannot bypass the running process's shared budget. Provider failures count toward the budget. The SDK has zero retries. A turn permits 2,000 characters, 32 KiB serialized visitor context and up to 2,000 completion tokens. The provider can impose stricter organization-wide limits. The in-process budget is neither a persistent billing control nor a defense against all anonymous traffic. [Groq rate limits](https://console.groq.com/docs/rate-limits)
- This single-instance design trades durability for cost. A visitor can occupy available slots by creating new sessions. The cookie is a bearer credential. Avoid shared browsers and sensitive content. Further public release gates include a successful Linux image build, verification of the actual Render origin and cookies, free-plan confirmation and a controlled live Groq test.
