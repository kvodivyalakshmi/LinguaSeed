# Stage 08A · Render free-tier demonstration

**Stage 08A.1 update.** The [full hosted design](render-full-deployment.md) adds separate visitor databases, request limits and provider consent. The [static demo](render-deployment.md) is an optional fallback. The following assessment describes the original local application.

**Block public hosting of the current application.** The release is a local single-user prototype. The safest first public demo is a read-only fictional sample with local browser interactions and no external provider. A writable public demo needs a separate isolation design and verification before deployment.

| Area | Current behavior | Stage 08A requirement |
| --- | --- | --- |
| Visitor isolation | The API exposes the registry, lessons, history and mutations to any client. A language ID identifies a record and grants no ownership. Gradio session state does not protect the main API. | Serve only a fictional read-only snapshot or enforce server-side ownership for every read, write, import, export and conversation. Test two simultaneous browsers, cross-session IDs, retries and expired sessions. |
| SQLite and resets | A shared SQLite file survives across visitors while a process is running. Free Render instances lose local files on restart, redeploy and idle shutdown. | Seed from a checked-in fictional fixture. Use a disposable per-visitor store for writable demos, with expiry, bounded storage and reset confined to that visitor. Test startup, repeated resets and interrupted writes. Disclose data loss. |
| Groq | The backend reads a local file. Its process lock and cooldown constrain simultaneous calls but do not enforce per-visitor budgets. The playground can read the backend configuration. | Start with provider access disabled. If later enabled, require explicit sharing consent, server-only secrets, per-visitor and global quotas, concurrency limits, bounded tokens and a hard spending cutoff. Never put a key in a Vite variable. |
| CORS and configuration | Defaults allow loopback origins. The frontend uses a build-time API URL. | Use an exact HTTPS origin allowlist, validate host and proxy settings, and test preflight and rejected origins. CORS does not authorize requests. Configure the public API URL before building. |
| Uploads | The reader checks the ZIP layout, size, expansion ratio, checksums and references. Gradio caches uploads and import holds a SQLite write lock. | Disable public uploads for the first demo. If enabled later, enforce limits before parsing, isolate temporary files, expire them, limit request rates and test concurrent uploads and malformed archives. |
| Deployment | Local startup binds loopback. The MCP integration uses stdio. | For a future web service only, bind to `0.0.0.0` and Render’s `PORT`, add a health check and pin supported runtimes. Use a static frontend with a fallback rewrite to `index.html` for client routes. Keep MCP local and public Gradio sharing disabled. |

Render currently spins down a free web service after 15 minutes without inbound traffic. Free services have no persistent disk and share a monthly workspace allowance of 750 instance hours. Account for cold starts, build minutes and outbound bandwidth. Verify the limits again at deployment. [Render free instances](https://render.com/docs/free) · [Web services](https://render.com/docs/web-services) · [Environment variables](https://render.com/docs/environment-variables)

A static site can serve the production frontend, but the current frontend depends on REST for registry and teaching operations. A static-only demo needs a separate read-only data path. [Render static sites](https://render.com/docs/static-sites) · [Rewrites](https://render.com/docs/redirects-rewrites)

Groq limits apply at organization level. A visitor could consume shared capacity even when all requests stay within provider limits. [Groq rate limits](https://console.groq.com/docs/rate-limits)

Before exposing any service, close applicable runtime advisories, verify the release contents, test isolation and reset behavior, and review logs for accidental lesson or credential disclosure. Stage 06A performed no deployment.
