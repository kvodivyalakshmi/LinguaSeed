"""Hosted entry point. One worker owns the temporary sessions and Groq budget."""
import os

import uvicorn


def main():
    if os.environ.get("LINGUASEED_HOSTED") != "true":
        raise RuntimeError("Hosted mode is required for the public server.")
    uvicorn.run("app.main:app", host="0.0.0.0", port=int(os.environ.get("PORT", "10000")),
                workers=1, access_log=False, proxy_headers=False, server_header=False,
                limit_concurrency=32, timeout_keep_alive=5, ws="none")


if __name__ == "__main__":
    main()
