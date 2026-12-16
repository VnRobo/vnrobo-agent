import io
import json
import logging
import os
import threading
import unittest
from contextlib import redirect_stdout
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest.mock import patch

import requests

from vnrobo_agent import VnRoboAgent
from vnrobo_agent.cli import main

TOKEN = "vnr_" + "x" * 43


class HeartbeatHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.loads(
            self.rfile.read(int(self.headers["Content-Length"]))
        )
        self.server.seen.append((self.path, dict(self.headers), body))
        status, reply = self.server.responses.pop(0)
        if status is None:
            self.close_connection = True
            return
        self.send_response(status)
        if status in (301, 307):
            self.send_header("Location", "/unexpected")
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(reply)

    def do_GET(self):
        self.server.seen.append((self.path, dict(self.headers), None))
        self.send_error(405)

    def log_message(self, *_):
        pass


class HeartbeatContract(unittest.TestCase):
    def setUp(self):
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), HeartbeatHandler)
        self.server.seen = []
        self.server.responses = []
        self.thread = threading.Thread(target=self.server.serve_forever, kwargs={"poll_interval": 0.01})
        self.thread.start()
        self.base_url = f"http://127.0.0.1:{self.server.server_port}"
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.thread.join)
        self.addCleanup(self.server.shutdown)

    def agent(self):
        return VnRoboAgent(robot_id=42, device_token=TOKEN, base_url=self.base_url)

    def test_exact_route_scope_and_fields(self):
        self.server.responses = [(200, b'{"success":true}')]
        with patch.dict(os.environ, {"VNROBO_ORG_ID": "unrelated-org"}):
            agent = self.agent()
        self.assertTrue(agent.send_heartbeat(
            status="error", battery=72.6, location={"lat": 21.0, "lng": 105.5},
            payload={"mode": "sample"},
        ))
        (path, headers, body), = self.server.seen
        self.assertEqual("/api/robots/42/heartbeat", path)
        self.assertEqual("Bearer " + TOKEN, headers["Authorization"])
        self.assertEqual("application/json", headers["Content-Type"])
        self.assertNotIn("X-Org-Id", headers)
        self.assertEqual({
            "status": "error", "batteryLevel": 73, "latitude": "21.0", "longitude": "105.5",
            "payload": '{"mode": "sample"}',
        }, body)

    def test_battery_matches_fleet_rounding(self):
        agent = self.agent()
        for value, expected in ((0, 0), (0.49999999999999994, 0), (0.5, 1), (9.5, 10),
                                (19.5, 20), (72.5, 73), (99.5, 100), (100, 100)):
            with self.subTest(value=value):
                self.server.responses = [(200, b'{"success":true}')]
                self.assertTrue(agent.send_heartbeat(battery=value))
                self.assertEqual(self.server.seen[-1][2]["batteryLevel"], expected)

    def test_only_explicit_success_confirms_receipt_and_never_redirects(self):
        invalid_responses = [
            (301, b'{"success":true}'), (307, b'{"success":true}'),
            (204, b''), (201, b'{"success":true}'),
            (200, b'{"success":false}'), (200, b'{"success":1}'),
            (200, b'<form>sign in</form>'), (200, b'[]'),
            (401, b'{"error":"unauthorized"}'),
        ]
        with self.assertLogs("vnrobo_agent", logging.WARNING) as logs:
            for status, body in invalid_responses:
                with self.subTest(status=status, body=body):
                    self.server.responses = [(status, body)]
                    self.server.seen.clear()
                    self.assertFalse(self.agent().send_heartbeat())
                    self.assertEqual(1, len(self.server.seen))
        self.assertTrue(all(TOKEN not in line for line in logs.output))

    def test_never_replays_a_reading_after_an_unconfirmed_write(self):
        for status in (503, None):
            with self.subTest(status=status), patch("vnrobo_agent.agent.time.sleep") as sleep:
                self.server.seen.clear()
                self.server.responses = [(status, b""), (200, b'{"success":true}')]
                self.assertFalse(self.agent().send_heartbeat())
                self.assertEqual(1, len(self.server.seen))
                sleep.assert_not_called()

    def test_connection_timeouts_are_bounded(self):
        agent = self.agent()
        with patch.object(agent._session, "post", side_effect=requests.ConnectTimeout) as post, \
                patch("vnrobo_agent.agent.time.sleep") as sleep:
            self.assertFalse(agent.send_heartbeat())
            self.assertEqual(3, post.call_count)
            self.assertEqual([(2,), (4,)], [c.args for c in sleep.call_args_list])

    def test_numeric_id_status_battery_and_token_are_validated(self):
        for value in (0, -1, True, 1.0, "003", " 3", "3/heartbeat", "٤", 2147483648):
            with self.subTest(robot_id=value), self.assertRaises(ValueError):
                VnRoboAgent(robot_id=value, device_token=TOKEN)
        self.assertEqual("2147483647", VnRoboAgent(robot_id="2147483647", device_token=TOKEN).robot_id)
        with self.assertRaisesRegex(ValueError, "VNROBO_DEVICE_TOKEN"):
            VnRoboAgent(robot_id=42, device_token="legacy")
        with self.assertRaisesRegex(ValueError, "status"):
            self.agent().send_heartbeat(status="training")
        for battery in (-1, 101, float("nan"), float("inf")):
            with self.subTest(battery=battery), self.assertRaises(ValueError):
                self.agent().send_heartbeat(battery=battery)
        self.assertEqual([], self.server.seen)

    def test_setup_and_detail_urls_only_supply_the_numeric_id(self):
        for language in ("", "en/"):
            for route in ("onboarding/robot?robot=", "dashboard/robots/"):
                url = f"https://app.vnrobo.com/{language}{route}42"
                agent = VnRoboAgent(robot_id=url, device_token=TOKEN)
                self.assertEqual(agent.endpoint, "https://app.vnrobo.com/api/robots/42/heartbeat")
        for value in ("http://app.vnrobo.com/dashboard/robots/42",
                      "https://other.example/dashboard/robots/42",
                      "https://app.vnrobo.com/onboarding/robot?robot=42&robot=43",
                      "https://app.vnrobo.com/dashboard/robots/42#notes",
                      "https://app.vnrobo.com/dashboard/robots/2147483648"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                VnRoboAgent(robot_id=value, device_token=TOKEN)
        self.assertEqual([], self.server.seen)

    def test_ping_shows_dashboard_only_after_confirmation(self):
        url = "https://app.vnrobo.com/en/onboarding/robot?robot=42"
        env = {"VNROBO_ROBOT_ID": url, "VNROBO_DEVICE_TOKEN": TOKEN}
        with patch.dict(os.environ, env), patch("sys.argv", ["vnrobo-agent", "ping"]):
            for accepted in (False, True):
                output = io.StringIO()
                with patch.object(VnRoboAgent, "send_heartbeat", return_value=accepted), redirect_stdout(output):
                    if accepted:
                        main()
                    else:
                        with self.assertRaises(SystemExit):
                            main()
                self.assertEqual("https://app.vnrobo.com/dashboard/robots/42" in output.getvalue(), accepted)
                self.assertNotIn(TOKEN, output.getvalue())

    def test_cli_uses_environment_credentials_and_propagates_failure(self):
        self.server.responses = [(401, b"{}"), (200, b'{"success":true}')]
        env = {"VNROBO_ROBOT_ID": "42", "VNROBO_DEVICE_TOKEN": TOKEN}
        argv = ["vnrobo-agent", "ping", "--base-url", self.base_url,
                "--robot-id", "https://app.vnrobo.com/dashboard/robots/27"]
        output = io.StringIO()
        with patch.dict(os.environ, env), patch("sys.argv", argv), redirect_stdout(output):
            with self.assertRaises(SystemExit) as failed:
                main()
            self.assertEqual(1, failed.exception.code)
            main()
        self.assertEqual(2, len(self.server.seen))
        self.assertEqual([item[0] for item in self.server.seen], ["/api/robots/27/heartbeat"] * 2)
        self.assertNotIn("app.vnrobo.com", output.getvalue())

    def test_legacy_environment_value_is_not_used_as_device_credential(self):
        env = {"VNROBO_ROBOT_ID": "42", "VNROBO_API_KEY": TOKEN}
        with patch.dict(os.environ, env, clear=True), self.assertRaisesRegex(ValueError, "VNROBO_DEVICE_TOKEN"):
            VnRoboAgent()


if __name__ == "__main__":
    unittest.main()
