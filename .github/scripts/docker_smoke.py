"""Run the offline Docker smoke checks without echoing raw container output."""
import json
import re
import subprocess
import sys
import time
from pathlib import Path

ORIGIN = "http://127.0.0.1:5196"
STATE = "{{.State.Status}} {{.State.ExitCode}} {{.State.OOMKilled}}"
LOG_MARKERS = {
    "Started server process": "Uvicorn started",
    "Waiting for application startup": "startup in progress",
    "Application startup complete": "startup complete",
    "Uvicorn running on": "listener started",
    "Application startup failed": "startup failed",
    "PermissionError": "filesystem permission denied",
    "FileNotFoundError": "missing file",
    "ModuleNotFoundError": "missing module",
    "OperationalError": "database operation failed",
    "alembic.runtime.migration": "migration activity",
    "alembic.util.exc": "migration error",
    "address already in use": "port already in use",
    "The hosted frontend build is missing": "missing frontend bundle",
    "Set an exact HTTPS service origin": "invalid service origin",
    "Hosted mode is required": "hosted mode disabled",
    "Invalid hosted setting": "invalid hosted setting",
    "Traceback (most recent call last)": "Python traceback",
}


def run(*args, timeout=10):
    return subprocess.run(args, capture_output=True, timeout=timeout, check=False)


def state(container, timeout=5):
    result = run("docker", "inspect", "--format", STATE, container, timeout=timeout)
    if result.returncode or not re.fullmatch(
        rb"(created|running|exited|dead|paused|restarting|removing) [0-9]+ (true|false)",
        result.stdout.strip(),
    ):
        raise RuntimeError("Docker state unavailable")
    status, code, oom = result.stdout.decode("ascii").split()
    return status, int(code), oom


def probe(path, timeout):
    result = run("curl", "-q", "--silent", "--noproxy", "*", "--max-time", str(timeout),
                 "--write-out", "\n%{http_code}", ORIGIN + path, timeout=timeout)
    if result.returncode:
        return result.returncode, 0, b""
    body, _, status = result.stdout.rpartition(b"\n")
    return 0, int(status), body


def wait_ready(container):
    deadline = time.monotonic() + 60
    last = "no response"
    while (remaining := deadline - time.monotonic()) > 0:
        status, code, _ = state(container, min(remaining, 2))
        if status != "running":
            raise RuntimeError(f"Container {status} during startup (exit code {code})")
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            break
        try:
            error, http, body = probe("/api/health", min(remaining, 1))
        except subprocess.TimeoutExpired:
            error, http, body = 28, 0, b""
        if error:
            if error not in (7, 28, 52, 55, 56):
                raise RuntimeError(f"Health probe failed (curl {error})")
            last = f"curl {error}"
        elif http == 200:
            try:
                if json.loads(body) == {"status": "ok"}:
                    return
            except (ValueError, UnicodeError):
                pass
            last = "unexpected health response"
        else:
            last = f"HTTP {http}"
        time.sleep(max(0, min(0.5, deadline - time.monotonic())))
    raise RuntimeError(f"Health check timed out after 60 seconds ({last})")


def check(container):
    wait_ready(container)
    user = run("docker", "exec", container, "id", "-u")
    if user.returncode or user.stdout.strip() != b"10001":
        raise RuntimeError("Expected non-root UID 10001")
    inventory = run("docker", "exec", container, "python", "-c",
                    'from pathlib import Path; import os; root = Path("/srv"); '
                    'assert not os.getenv("GROQ_API_KEY"); '
                    'assert not list(root.rglob(".env*")); assert not list(root.rglob("*.sqlite*")); '
                    'assert [p.name for p in root.rglob("*.zip")] == ["fictional-meadow.zip"]')
    if inventory.returncode:
        raise RuntimeError("Offline configuration or image inventory check failed")
    error, status, page = probe("/languages/new", 5)
    if error or status != 200 or b'id="root"' not in page:
        raise RuntimeError("SPA direct navigation failed")
    error, status, archive = probe("/fictional-meadow.zip", 5)
    if error or status != 200 or archive != Path("language-packs/fictional-meadow.zip").read_bytes():
        raise RuntimeError("Fictional sample ZIP mismatch")
    if probe("/api/languages", 5)[:2] != (0, 401):
        raise RuntimeError("Anonymous API request must return 401")


def diagnostics(container):
    try:
        status, code, oom = state(container)
        print(f"Docker status={status} exit_code={code} oom_killed={oom}", file=sys.stderr)
    except (OSError, RuntimeError, subprocess.TimeoutExpired):
        print("Docker state unavailable", file=sys.stderr)
    try:
        logs = run("docker", "logs", "--tail", "80", container)
        if logs.returncode:
            print("Docker logs unavailable", file=sys.stderr)
            return
        # Emit fixed labels only. Even a traceback line may contain a credential.
        labels = [label for marker, label in LOG_MARKERS.items()
                  if marker.encode() in logs.stdout + logs.stderr]
        print("Sanitized Docker logs: " + (", ".join(labels) or "no recognized startup messages"),
              file=sys.stderr)
    except (OSError, subprocess.TimeoutExpired):
        print("Docker logs unavailable", file=sys.stderr)


def main():
    created = run("docker", "create", "-p", "127.0.0.1:5196:10000",
                  "-e", f"LINGUASEED_ORIGIN={ORIGIN}", "-e", "GROQ_API_KEY=", "linguaseed-ci")
    if created.returncode or not re.fullmatch(rb"[a-f0-9]{64}", created.stdout.strip()):
        raise RuntimeError("Docker could not create the smoke container")
    container = created.stdout.decode("ascii").strip()
    try:
        if run("docker", "start", container).returncode:
            raise RuntimeError("Docker could not start the smoke container")
        check(container)
    except Exception:
        diagnostics(container)
        raise
    finally:
        if run("docker", "rm", "-f", container).returncode:
            raise RuntimeError("Docker cleanup failed")
    print("Offline Docker smoke checks passed.")


if __name__ == "__main__":
    try:
        main()
    except RuntimeError as error:
        sys.exit(str(error))
    except (OSError, subprocess.TimeoutExpired, ValueError):
        sys.exit("Docker smoke command failed or timed out.")
