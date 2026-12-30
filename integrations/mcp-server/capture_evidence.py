"""Publish only successful fictional demonstrations and sanitized test summaries."""
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from demo_client import HERE, SAMPLE

OUTPUT = HERE.parent.parent / "evidence" / "stage-05"


def run(*args):
    process = subprocess.run([sys.executable, "-X", "utf8", *args], cwd=HERE,
                             capture_output=True, text=True, encoding="utf-8", timeout=120)
    if process.returncode:
        raise SystemExit("Capture failed. Run the demo and tests separately to diagnose.")
    return process


def main():
    demo = run("demo_client.py", "--pack", str(SAMPLE)).stdout
    if "Language: Fictional Meadow | Pack 1.0.0" not in demo or "Unknown word [missing]" not in demo:
        raise SystemExit("Unexpected sample output.")
    tests = run("-m", "unittest", "discover", "-s", "tests", "-v").stderr
    # The SDK can print a diagnostic between a test name and its status.
    passed = re.findall(r"^(test_\w+) \(test_mcp\.\w+\.\w+\) \.\.\. (?:[^\n]*\n)?ok$", tests, re.MULTILINE)
    total = re.search(r"^Ran (\d+) tests? in ", tests, re.MULTILINE)
    if not total or len(passed) != int(total[1]) or not tests.rstrip().endswith("OK"):
        raise SystemExit("Could not verify every test result.")
    summary = "\n".join(f"{name} ... ok" for name in passed) + f"\n\n{len(passed)} tests passed.\n"
    if re.search(r"(?i)(?:[a-z]:[\\/]|/users/|/home/|gsk_|api_key|\.env\b)", demo + summary):
        raise SystemExit("Unexpected private material in evidence.")
    OUTPUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=OUTPUT) as folder:
        for filename, data in (("demo.txt", demo), ("tests.txt", summary)):
            file = Path(folder) / filename
            file.write_text(data, encoding="utf-8")
            file.replace(OUTPUT / filename)
    print(f"Captured the fictional demo and {len(passed)} passing tests.")


if __name__ == "__main__":
    main()
