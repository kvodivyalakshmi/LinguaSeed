# Render Static Site · Stage 08A

The public demo is prepared for deployment. The settings below describe a proposed site. Verify the source snapshot, workspace allowances and build before publishing.

## Windows Command Prompt preview

Use Node.js 24.15.0. From the repository root in a fresh CMD window run each line in order. The preview serves the built assets on loopback. Open http://127.0.0.1:4173/languages/meadow and refresh. Stop with Ctrl+C.

```bat
cd frontend
npm.cmd ci --include=dev
set "VITE_DEMO_MODE=true"
npm.cmd run build:demo
npm.cmd run preview:demo -- --host 127.0.0.1 --port 4173
```

The preview needs the same flag to select the output directory. For normal development use a fresh terminal or clear the flag with `set "VITE_DEMO_MODE="` and follow the [local setup](../README.md#windows-command-prompt).

## Render settings

| Field | Value |
| --- | --- |
| Service | Static Site |
| GitHub repository | https://github.com/kvodivyalakshmi/LinguaSeed |
| Branch | `main` |
| Root directory | Leave blank for the repository root |
| Build command | `npm ci --prefix frontend --include=dev && npm run build:demo --prefix frontend` |
| Publish directory | `frontend/dist-demo` |
| Environment variable | `VITE_DEMO_MODE=true` |
| Environment variable | `NODE_VERSION=24.15.0` |
| Auto-deploy | Off for manual release review |
| Rewrite source | `/*` |
| Rewrite destination | `/index.html` |
| Action | Rewrite |

The build reads the fictional archive from the repository root. The demo command requires the flag and fails if the ZIP digest changes. Set only the two variables above. The site needs no server, database, credentials or provider. Render serves matching files before applying the fallback. [Static sites](https://render.com/docs/static-sites) · [Node version](https://render.com/docs/node-version) · [Rewrites](https://render.com/docs/redirects-rewrites)

## Release checks

1. Review the selected commit and Git history for private data. Keep historical personal material private. Confirm the repository and integration links are accessible to the intended viewers.
2. Verify the new CI checks on the release commit. Inspect `frontend/dist-demo` for the HTML, bundled JavaScript and CSS, seedling image and fictional ZIP only. Compare the downloaded ZIP with the tracked sample.
3. Check the workspace's included bandwidth and pipeline minutes. The zero-cost target depends on staying within the free allowances. [Render limits](https://render.com/docs/free)
4. After an authorized deployment, verify the actual HTTPS URL, direct navigation and reload on `/languages/meadow`, `/conversation` and `/integrate`. Confirm the ZIP downloads as a ZIP and the browser network panel shows only static assets during teaching. Test a second tab and a reset before sharing the URL.

## Local verification

From `frontend` after building, run `npm.cmd run test:demo` with the preview stopped. Playwright starts a separate preview on port 5194. Set `CAPTURE_DEMO=true` to refresh the fictional gallery. From the repository root, validate the archive with the standalone reader.

```bat
python -I -S -X utf8 backend\linguaseed_pack.py frontend\dist-demo\fictional-meadow.zip --word noru
```

The static demo uses a scripted conversation and simulated MCP results. All visitor changes expire on refresh or reset. The download contains the original sample only. The [integration guide](../integrations/mcp-server/README.md) explains real local tool execution.
