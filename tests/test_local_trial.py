import io
import runpy
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

import requests

EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "local_trial.py"


class TrialTests(unittest.TestCase):
    def test_installed_agent_delivers_both_readings_without_credentials(self):
        output = io.StringIO()
        env = {
            "VNROBO_DEVICE_TOKEN": "unused",
            "VNROBO_ROBOT_ID": "99",
            "VNROBO_ORG_ID": "unused",
            "HTTP_PROXY": "http://127.0.0.1:1",
        }
        with patch.dict("os.environ", env), redirect_stdout(output), self.assertRaises(SystemExit) as result:
            runpy.run_path(str(EXAMPLE), run_name="__main__")
        self.assertEqual(result.exception.code, 0)
        self.assertEqual(output.getvalue().splitlines(), [
            "Local robot 42 | reading 1 | battery 75% | confirmed",
            "Local robot 42 | reading 2 | battery 74% | confirmed",
            "Local check passed. No Fleet record was created.",
        ])

    def test_legacy_agent_stops_before_binding(self):
        with patch("vnrobo_agent.__version__", "0.1.0"), patch("http.server.ThreadingHTTPServer") as server:
            with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as result:
                runpy.run_path(str(EXAMPLE), run_name="__main__")
            self.assertEqual(result.exception.code, 2)
            server.assert_not_called()

    def test_receipts_require_actual_delivery(self):
        for deliver in (False, True):
            with self.subTest(deliver=deliver):
                self.check_delivery(deliver)

    @patch("vnrobo_agent.__version__", "0.1.2")
    def check_delivery(self, deliver):
        with patch("vnrobo_agent.VnRoboAgent") as factory:
            agent = factory.return_value
            session = requests.Session()
            self.addCleanup(session.close)
            session.headers["X-Org-Id"] = "unrelated"
            agent._session = session

            def send(battery):
                kwargs = factory.call_args.kwargs
                self.assertTrue(kwargs["base_url"].startswith("http://127.0.0.1:"))
                self.assertFalse(session.trust_env)
                if deliver:
                    response = session.post(
                        kwargs["base_url"] + "/api/robots/42/heartbeat",
                        json={"status": "online", "batteryLevel": battery},
                        headers={"Authorization": "Bearer " + kwargs["device_token"]},
                        timeout=2,
                    )
                    response.raise_for_status()
                return True

            agent.send_heartbeat.side_effect = send
            output = io.StringIO()
            with redirect_stdout(output), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as result:
                runpy.run_path(str(EXAMPLE), run_name="__main__")
            self.assertEqual(result.exception.code, 0 if deliver else 1)
            self.assertEqual("Local check passed" in output.getvalue(), deliver)
            self.assertEqual(agent.send_heartbeat.call_count, 2 if deliver else 1)
