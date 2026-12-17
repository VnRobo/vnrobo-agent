import io
import runpy
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

import requests

EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "local_trial.py"


class TrialTests(unittest.TestCase):
    def setUp(self):
        argv = patch("sys.argv", [str(EXAMPLE)])
        argv.start()
        self.addCleanup(argv.stop)
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.file = Path(folder.name) / "battery.csv"

    def test_csv_local_delivery(self):
        self.file.write_bytes(b"\xef\xbb\xbfbatteryLevel\r\n100\r\n20\r\n19\r\n10\r\n9\r\n0\r\n9\r\n")
        with patch("sys.argv", [str(EXAMPLE), "--csv", str(self.file)]):
            self.check_delivery(True, [100, 20, 19, 10, 9, 0, 9])
            self.check_delivery(False, [100, 20, 19, 10, 9, 0, 9])

    @patch("vnrobo_agent.__version__", "0.1.2")
    def test_bad_csv_never_opens_a_receiver_or_echoes_input(self):
        for body in (None, b"", b"x,y", b"batteryLevel", b"batteryLevel\n1\n101", b"batteryLevel\n9.9",
                     b"batteryLevel\n1,2", b"batteryLevel\n-1", b"batteryLevel\n\n", b"batteryLevel\nsecret",
                     b"batteryLevel\n" + b"2\n" * 201, b"9" * 8193, b"\xff", b'batteryLevel\n"9'):
            with self.subTest(size=len(body or b"")):
                if body is not None:
                    self.file.write_bytes(body)
                err = io.StringIO()
                with patch("http.server.ThreadingHTTPServer") as server, redirect_stderr(err), patch(
                    "sys.argv", [str(EXAMPLE), "--csv", str(self.file)]
                ), self.assertRaises(SystemExit) as result:
                    runpy.run_path(str(EXAMPLE), run_name="__main__")
                self.assertEqual(result.exception.code, 2)
                self.assertNotIn("secret", err.getvalue())
                server.assert_not_called()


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

    def test_installed_agent_replays_csv_with_fleet_thresholds(self):
        self.file.write_text("batteryLevel\n20\n10\n9\n45\n")
        output = io.StringIO()
        with patch("sys.argv", [str(EXAMPLE), "--csv", str(self.file)]), redirect_stdout(output), self.assertRaises(SystemExit) as result:
            runpy.run_path(str(EXAMPLE), run_name="__main__")
        self.assertEqual(result.exception.code, 0)
        self.assertEqual(output.getvalue().count("| confirmed"), 4)
        self.assertIn("critical=1 | warning=1 | normal=2", output.getvalue())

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
    def check_delivery(self, deliver, readings=None):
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
            expected = readings or [75, 74]
            self.assertEqual([c.kwargs["battery"] for c in agent.send_heartbeat.call_args_list],
                             expected if deliver else expected[:1])
            if readings and deliver:
                self.assertIn("Low battery episodes / Đợt pin yếu: 1", output.getvalue())
                self.assertIn("3–7 | min=0% | recovery / phục hồi=none yet", output.getvalue())
                self.assertIn("critical=3 | warning=2 | normal=2", output.getvalue())
            else:
                self.assertNotIn("critical=", output.getvalue())
                self.assertNotIn("Low battery episodes", output.getvalue())
