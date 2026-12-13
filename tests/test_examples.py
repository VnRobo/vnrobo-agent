"""Check the examples without sending telemetry or requiring a ROS installation."""

import io
import runpy
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


class BasicUsage(unittest.TestCase):
    def run_example(self, version, accepted):
        stdout, stderr = io.StringIO(), io.StringIO()
        with patch("vnrobo_agent.__version__", version), patch("vnrobo_agent.VnRoboAgent") as agent:
            agent.return_value.robot_id = "42"
            agent.return_value.send_heartbeat.return_value = accepted
            with redirect_stdout(stdout), redirect_stderr(stderr), self.assertRaises(SystemExit) as exit_info:
                runpy.run_path(str(EXAMPLES / "basic_usage.py"), run_name="__main__")
        return exit_info.exception.code, stdout.getvalue(), stderr.getvalue(), agent

    def test_legacy_install_exits_before_connecting(self):
        code, _, error, agent = self.run_example("0.1.0", True)
        self.assertEqual(code, 2)
        self.assertIn("wheel", error)
        agent.assert_not_called()

    def test_only_confirmed_reading_prints_success(self):
        for accepted in (True, False):
            with self.subTest(accepted=accepted):
                code, output, error, agent = self.run_example("0.1.2", accepted)
                agent.assert_called_once_with()
                agent.return_value.start.assert_not_called()
                agent.return_value.send_heartbeat.assert_called_once_with(status="online")
                self.assertEqual(code, 0 if accepted else 1)
                self.assertEqual("confirmed for robot 42" in output, accepted)
                self.assertEqual("not confirmed" in error, not accepted)
