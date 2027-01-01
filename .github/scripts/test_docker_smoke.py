"""Offline regression checks for the CI readiness and diagnostic paths."""
import io
import subprocess
import unittest
from contextlib import redirect_stderr
from unittest.mock import patch

import docker_smoke as smoke


class Readiness(unittest.TestCase):
    def setUp(self):
        self.now = 0.0
        for name, replacement in (
            ("monotonic", lambda: self.now),
            ("sleep", self.advance),
        ):
            timer = patch.object(smoke.time, name, replacement)
            timer.start()
            self.addCleanup(timer.stop)

    def advance(self, delay):
        self.now += delay

    @patch.object(smoke, "state", return_value=("running", 0, "false"))
    @patch.object(smoke, "probe")
    def test_retries_until_exact_health_response(self, probe, state):
        probe.side_effect = [
            (7, 0, b""), (56, 0, b""), (0, 503, b""), (0, 200, b"bad json"),
            (0, 200, b'{"status":"starting"}'), (0, 200, b'{"status":"ok"}'),
        ]
        smoke.wait_ready("fixture")
        self.assertEqual(probe.call_count, 6)
        self.assertEqual(state.call_count, 6)

    @patch.object(smoke, "state", return_value=("running", 0, "false"))
    @patch.object(smoke, "probe", return_value=(0, 200, b'{"status":"wrong"}'))
    def test_deadline_rejects_wrong_body(self, probe, state):
        with self.assertRaisesRegex(RuntimeError, "timed out after 60 seconds"):
            smoke.wait_ready("fixture")
        self.assertEqual(self.now, 60)

    @patch.object(smoke, "state", return_value=("exited", 1, "false"))
    @patch.object(smoke, "probe")
    def test_early_exit_without_http_probe(self, probe, state):
        with self.assertRaisesRegex(RuntimeError, "exit code 1"):
            smoke.wait_ready("fixture")
        probe.assert_not_called()
        self.assertEqual(self.now, 0)


class Diagnostics(unittest.TestCase):
    @patch.object(smoke, "run")
    def test_sanitized_logs_and_exit_before_removal(self, run):
        def result(output):
            return subprocess.CompletedProcess([], 0, output, b"")

        run.side_effect = [
            result(b"a" * 64), result(b""), result(b"exited 1 false"),
            result(b"exited 1 false"), result(b"PermissionError: fictional-secret-value"),
            result(b""),
        ]
        stderr = io.StringIO()
        with redirect_stderr(stderr), self.assertRaisesRegex(RuntimeError, "exit code 1"):
            smoke.main()
        self.assertEqual([call.args[1] for call in run.call_args_list],
                         ["create", "start", "inspect", "inspect", "logs", "rm"])
        self.assertIn("exit_code=1", stderr.getvalue())
        self.assertIn("filesystem permission denied", stderr.getvalue())
        self.assertNotIn("fictional-secret-value", stderr.getvalue())
