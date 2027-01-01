"""Single-process hosted boundary. Every visitor gets a separate migrated SQLite file."""
import asyncio
import hashlib
import os
import secrets
import shutil
import time
from collections import deque
from contextlib import asynccontextmanager, suppress
from dataclasses import dataclass, field
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit

from alembic import command
from alembic.config import Config
from sqlalchemy import URL
from sqlalchemy.engine import Engine
from starlette.datastructures import MutableHeaders
from starlette.requests import ClientDisconnect, Request
from starlette.responses import JSONResponse, Response

from .database import build_engine

ROOT = Path(__file__).resolve().parents[1]
COOKIE = "__Host-linguaseed"
MAX_SESSIONS = 32
MAX_ACTIVE = 6
MAX_POSTS = 200
PAGE_LIMIT = 512
ZIP_LIMIT = 256 * 1024
JSON_LIMIT = 64 * 1024


def setting(name, default, ceiling):
    value = int(os.environ.get(name, default))
    if not 1 <= value <= ceiling:
        raise ValueError(f"Invalid hosted setting {name}")
    return value


def public_origin():
    origin = os.environ.get("RENDER_EXTERNAL_URL") or os.environ.get("LINGUASEED_ORIGIN", "")
    parsed = urlsplit(origin)
    loopback = parsed.hostname in ("localhost", "127.0.0.1")
    if (parsed.scheme != "https" and not (loopback and parsed.scheme == "http")
            or not parsed.hostname or parsed.username or origin != f"{parsed.scheme}://{parsed.netloc}"):
        raise RuntimeError("Set an exact HTTPS service origin or a loopback test origin.")
    return origin


@dataclass
class Visitor:
    path: Path
    engine: Engine
    expires: float
    active: int = 0
    posts: int = 0
    ai_calls: int = 0
    review_scope: bytes = field(default_factory=lambda: secrets.token_bytes(32))
    recent: deque = field(default_factory=deque)

    def close(self):
        self.engine.dispose()
        self.path.unlink(missing_ok=True)


class Visitors:
    def __init__(self, directory):
        self.directory = directory
        self.ttl = setting("LINGUASEED_SESSION_SECONDS", 3600, 86400)
        self.sessions = {}
        self.active = 0
        self.template = directory / "template.sqlite3"
        config = Config(str(ROOT / "alembic.ini"))
        config.attributes["database_url"] = URL.create("sqlite", database=str(self.template))
        command.upgrade(config, "head")

    def cleanup(self):
        now = time.monotonic()
        for token, visitor in list(self.sessions.items()):
            if visitor.expires <= now and not visitor.active:
                visitor.close()
                del self.sessions[token]

    def create(self):
        self.cleanup()
        if len(self.sessions) >= MAX_SESSIONS:
            return None, None
        token = secrets.token_urlsafe(32)
        path = self.directory / (hashlib.sha256(token.encode()).hexdigest() + ".sqlite3")
        shutil.copyfile(self.template, path)
        engine = build_engine(URL.create("sqlite", database=str(path)), page_limit=PAGE_LIMIT)
        visitor = Visitor(path, engine, time.monotonic() + self.ttl)
        self.sessions[token] = visitor
        return token, visitor

    async def sweep(self):
        while True:
            await asyncio.sleep(30)
            self.cleanup()


@asynccontextmanager
async def hosted_storage(app):
    with TemporaryDirectory(prefix="linguaseed-hosted-") as directory:
        visitors = Visitors(Path(directory))
        app.state.visitors = visitors
        task = asyncio.create_task(visitors.sweep())
        try:
            yield
        finally:
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task
            for visitor in visitors.sessions.values():
                visitor.close()


def reject(status, message):
    return JSONResponse({"detail": message}, status, headers={"Cache-Control": "no-store"})


def valid_request(request, origin):
    headers = request.headers
    if headers.get("host") != urlsplit(origin).netloc:
        return False
    if headers.get("origin", origin) != origin:
        return False
    if (headers.get("sec-fetch-site", "same-origin") not in ("same-origin", "none")
            and not (request.method == "GET" and headers.get("sec-fetch-mode") == "navigate"
                     and headers.get("sec-fetch-dest") == "document")):
        return False
    if request.method == "POST":
        return headers.get("origin") == origin and headers.get("x-linguaseed") == "1"
    return True


class HostedBoundary:
    def __init__(self, app, origin):
        self.app = app
        self.origin = origin

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        request = Request(scope, receive)
        path = scope["path"]
        api = path == "/api" or path.startswith("/api/")
        health = path == "/api/health" and request.method == "GET"
        document = path == "/" or path == "/languages" or path.startswith("/languages/")
        if not health and not valid_request(request, self.origin):
            return await reject(403, "Use the configured same-origin site.")(scope, receive, send)
        if len(path) > 512 or len(scope["query_string"]) > 1024:
            return await reject(414, "Request URL too long.")(scope, receive, send)

        visitors = request.app.state.visitors
        token = request.cookies.get(COOKIE)
        visitor = visitors.sessions.get(token)
        if visitor and visitor.expires <= time.monotonic():
            visitor = None
        issue = False
        if document and request.method == "GET" and not visitor:
            token, visitor = visitors.create()
            if not visitor:
                return await reject(503, "All visitor spaces are busy. Try again later.")(scope, receive, send)
            issue = True

        started = False

        async def secure_send(message):
            nonlocal started
            if message["type"] == "http.response.start":
                started = True
                headers = MutableHeaders(scope=message)
                headers["X-Content-Type-Options"] = "nosniff"
                headers["Referrer-Policy"] = "no-referrer"
                headers["Content-Security-Policy"] = (
                    "default-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'none'; "
                    "frame-ancestors 'none'; form-action 'self'; style-src 'self' 'unsafe-inline'"
                )
                headers["Cache-Control"] = "private, no-store"
                if issue and message["status"] == 200:
                    cookie = Response()
                    cookie.set_cookie(COOKIE, token, secure=True, httponly=True, samesite="strict",
                                      max_age=visitors.ttl, path="/")
                    headers.append("set-cookie", cookie.headers["set-cookie"])
            await send(message)

        if not api or health:
            return await self.app(scope, receive, secure_send)
        if request.method not in ("GET", "POST"):
            return await reject(405, "Method not allowed.")(scope, receive, secure_send)
        if not visitor:
            return await reject(401, "Your temporary session ended. Reload the home page.")(scope, receive, send)
        now = time.monotonic()
        while visitor.recent and visitor.recent[0] <= now - 60:
            visitor.recent.popleft()
        if len(visitor.recent) >= 90 or visitors.active >= MAX_ACTIVE or visitor.active >= 3:
            return await reject(429, "Too many requests. Try again shortly.")(scope, receive, send)
        if request.method == "POST" and visitor.posts >= MAX_POSTS and not path.endswith("/pack"):
            return await reject(429, "Session write limit reached. Export your work before expiry.")(scope, receive, send)
        visitor.recent.append(now)
        visitor.active += 1
        visitors.active += 1
        scope.setdefault("state", {})["visitor"] = visitor
        try:
            if request.method == "POST":
                body = await self.process_body(request, secure_send)
                if body is None:
                    return
                visitor.posts += 1
                original = receive

                async def replay():
                    nonlocal body
                    if body is None:
                        return await original()
                    data, body = body, None
                    return {"type": "http.request", "body": data, "more_body": False}

                receive = replay
            await self.app(scope, receive, secure_send)
        except ClientDisconnect:
            return
        except Exception:
            # Suppress tracebacks containing untrusted request or SQL parameters.
            if not started:
                await reject(500, "The request could not be processed.")(scope, receive, secure_send)
        finally:
            visitors.active -= 1
            visitor.active -= 1

    async def process_body(self, request, send):
        # Bound chunked requests too. Replay the validated body to FastAPI.
        path = request.scope["path"]
        dataset = path.endswith(("/datasets/preview", "/datasets/import"))
        upload = path.startswith("/api/language-packs/") or dataset
        limit = ZIP_LIMIT if upload else JSON_LIMIT
        media = request.headers.get("content-type", "").split(";")[0]
        expected = "application/zip" if upload else "application/json"
        if dataset:
            expected = "application/octet-stream"
        if media != expected:
            await reject(415, "Unsupported request format.")(request.scope, request.receive, send)
            return None
        body = bytearray()
        try:
            async with asyncio.timeout(10):
                async for chunk in request.stream():
                    if len(body) + len(chunk) > limit:
                        await reject(413, "Request exceeds the hosted size limit.")(request.scope, request.receive, send)
                        return None
                    body.extend(chunk)
        except TimeoutError:
            await reject(408, "Upload timed out.")(request.scope, request.receive, send)
            return None
        return bytes(body)
