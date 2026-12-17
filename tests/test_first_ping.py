import getpass
import io
import json
import runpy
import unittest
from contextlib import redirect_stderr, redirect_stdout
from email.message import Message
from pathlib import Path
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / "examples" / "first_ping.py"
PING = runpy.run_path(str(SCRIPT))
TOKEN = "vnr_" + "a" * 43


class FirstPing(unittest.TestCase):
    def setUp(self):
        def mock(target, **kwargs):
            stub = patch(target, **kwargs)
            self.addCleanup(stub.stop)
            return stub.start()

        self.tty = mock("sys.stdin.isatty", return_value=True)
        self.input = mock("builtins.input", side_effect=["42", "YES"])
        self.secret = mock("getpass.getpass", return_value=TOKEN)
        self.https = mock("http.client.HTTPSConnection")
        self.conn = self.https.return_value
        self.response = self.conn.getresponse.return_value
        self.response.status = 200
        self.response.headers = Message()
        self.response.headers["Content-Type"] = "application/json; charset=utf-8"
        self.response.read.return_value = b'{"success":true}'

    def test_urls_and_bounds(self):
        parse = PING["robot_number"]
        for value in ["42", "https://app.vnrobo.com/en/onboarding/robot?robot=42",
                      "https://app.vnrobo.com/dashboard/robots/42"]:
            self.assertEqual(parse(value), 42)
        for value in ["0", "01", "2147483648", "https://example.org/dashboard/robots/42",
                      "https://app.vnrobo.com/dashboard/robots/42?x=1", "42/"]:
            self.assertIsNone(parse(value))

    def invoke(self, vi=False, battery=False):
        out = io.StringIO()
        with redirect_stdout(out):
            try:
                PING["main"](vi, battery)
            except SystemExit as exc:
                return out.getvalue() + str(exc)
        return out.getvalue()

    def test_preview_is_offline_and_matches_the_send_body(self):
        self.tty.return_value = False
        for value, en, vi in [(0, "critical", "khẩn cấp"), (9, "critical", "khẩn cấp"),
                              (10, "warning", "cảnh báo"), (19, "warning", "cảnh báo"),
                              (20, "normal", "bình thường"), (100, "normal", "bình thường")]:
            for flags, level, prefix in [([], en, "/en"), (["--vi"], vi, "")]:
                with self.subTest(value=value, flags=flags), redirect_stdout(io.StringIO()) as output:
                    PING["cli"](flags + ["--preview", str(value)])
                    lines = output.getvalue().splitlines()
                    self.assertIn("Không gửi dữ liệu" if flags else "Nothing sent", lines[0])
                    self.assertEqual(lines[1].encode(), PING["heartbeat_body"](value))
                    self.assertEqual(json.loads(lines[1])["batteryLevel"], value)
                    self.assertIn(f": {level}.", lines[2])
                    sample = prefix or "/"
                    self.assertTrue(lines[3].endswith(f"https://app.vnrobo.com{sample}#fleet-sample/{value}/0"))
                    self.assertTrue(lines[4].endswith(f"https://app.vnrobo.com{prefix}/onboarding/robot"))
        self.input.assert_not_called()
        self.secret.assert_not_called()
        self.https.assert_not_called()

    def test_preview_last_heartbeat(self):
        for age, value, en, vi in [
            (0, 20, "normal", "bình thường"),
            (5, 9, "critical", "khẩn cấp"),
            (6, 9, "No heartbeat", "Mất tín hiệu"),
            (10, 100, "No heartbeat", "Mất tín hiệu"),
        ]:
            for flags, label, path in [([], en, "/en"), (["--vi"], vi, "/")]:
                with self.subTest(age=age, flags=flags), redirect_stdout(io.StringIO()) as output:
                    PING["cli"](flags + ["--preview", str(value), "--age-minutes", str(age)])
                    text = output.getvalue()
                    self.assertIn(label, text)
                    self.assertIn(f"https://app.vnrobo.com{path}#fleet-sample/{value}/{age}", text)
                    if age > 5:
                        self.assertNotIn("critical", text)
                        self.assertNotIn("khẩn cấp", text)
                        self.assertIn("lần cuối" if flags else "Last known", text)
        self.input.assert_not_called()
        self.secret.assert_not_called()
        self.https.assert_not_called()

    def test_age_cannot_trigger_a_send(self):
        for args in [[], ["--battery"], ["--preview", "9", "--battery"]]:
            with self.subTest(args=args), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                PING["cli"](args + ["--age-minutes", "6"])
        for value in ["-1", "11", "0.5", "6m", "", "1" * 5000]:
            with self.subTest(value=value), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                PING["cli"](["--preview", "9", "--age-minutes", value])
        self.input.assert_not_called()
        self.secret.assert_not_called()
        self.https.assert_not_called()

    def test_invalid_preview_never_enters_send_mode(self):
        for args in [[], ["--battery"], ["10", "--battery"], ["101"], ["1.5"], ["-1"], [""]]:
            with self.subTest(args=args), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                PING["cli"](["--preview"] + args)
        self.input.assert_not_called()
        self.secret.assert_not_called()
        self.https.assert_not_called()

    def test_default_warns_before_confirmation(self):
        self.input.side_effect = ["42", "NO"]
        self.assertIn("battery reading will be cleared", self.invoke())
        self.secret.assert_not_called()
        self.https.assert_not_called()

    def test_post_once(self):
        self.assertIn("/en/dashboard/robots/42", self.invoke())
        self.https.assert_called_once_with("app.vnrobo.com", timeout=10)
        body = self.conn.request.call_args.args[2]
        self.assertEqual(json.loads(body), {"status": "online", "payload": '{"source":"first_ping.py"}'})
        self.conn.request.assert_called_once_with(
            "POST", "/api/robots/42/heartbeat", body,
            {"Authorization": "Bearer " + TOKEN, "Content-Type": "application/json"})
        self.conn.close.assert_called_once()

    def test_battery(self):
        for value, vi in [(0, False), (9, True), (73, False), (100, True)]:
            with self.subTest(value=value):
                self.conn.reset_mock()
                self.input.side_effect = ["42", str(value), "YES"]
                output = self.invoke(vi, battery=True)
                self.assertIn(("Mức pin thử" if vi else "Test battery") + f": {value}%", output)
                self.assertIn(f"{value}% " + ("trong Fleet" if vi else "in Fleet"), output)
                self.conn.request.assert_called_once()
                data = json.loads(self.conn.request.call_args.args[2])
                self.assertEqual(data, {
                    "status": "online", "payload": '{"source":"first_ping.py"}', "batteryLevel": value,
                })
                self.assertIs(type(data["batteryLevel"]), int)

    def test_invalid_battery_stops_before_confirmation(self):
        for value in ["", " ", "-1", "101", "1.5", "73%", "9e1", "0" * 10000]:
            self.input.side_effect = ["42", value]
            self.assertIn("Nothing sent", self.invoke(battery=True))
        self.secret.assert_not_called()
        self.https.assert_not_called()

    def check_cancel_prompt(self, battery, vietnamese, level):
        with redirect_stdout(io.StringIO()) as out:
            answers = iter(["42", str(battery)])

            def respond(prompt):
                if "YES" in prompt:
                    self.assertIn(f"{battery}% ", out.getvalue())
                    self.assertIn(f": {level}.", out.getvalue())
                    self.assertIn("vị trí" if vietnamese else "location", out.getvalue())
                    return "no"
                return next(answers)

            self.input.side_effect = respond
            PING["main"](vietnamese, True)
            self.assertIn("Đã hủy" if vietnamese else "Cancelled", out.getvalue())

    def test_battery_impact_before_confirmation(self):
        for battery, en, vi in [(0, "critical", "khẩn cấp"), (9, "critical", "khẩn cấp"),
                                (10, "warning", "cảnh báo"), (19, "warning", "cảnh báo"),
                                (20, "normal", "bình thường"), (100, "normal", "bình thường")]:
            for vietnamese, level in [(True, vi), (False, en)]:
                with self.subTest(battery=battery, vietnamese=vietnamese):
                    self.check_cancel_prompt(battery, vietnamese, level)
        self.secret.assert_not_called()
        self.https.assert_not_called()

    def test_no_battery_warns_about_both_cleared_readings(self):
        for vi in (False, True):
            self.input.side_effect = ["42", "no"]
            output = self.invoke(vi)
            self.assertIn("vị trí" if vi else "location", output)
            self.assertIn("Mức pin hiện tại" if vi else "current battery", output)
            self.assertNotIn("critical", output)
        self.secret.assert_not_called()
        self.https.assert_not_called()

    def test_cancel_battery_preview(self):
        self.input.side_effect = ["42", "73", "no"]
        output = self.invoke(True, battery=True)
        self.assertIn("Mức pin thử: 73%", output)
        self.assertIn("Đã hủy", output)
        self.secret.assert_not_called()
        self.https.assert_not_called()

    def test_unconfirmed_battery(self):
        self.input.side_effect = ["42", "73", "YES"]
        self.response.status = 500
        output = self.invoke(battery=True)
        self.assertIn("Unconfirmed", output)
        self.assertNotIn("73% in Fleet", output)
        self.conn.request.assert_called_once()

    def test_vi(self):
        self.assertIn("https://app.vnrobo.com/dashboard/robots/42", self.invoke(True))

    def test_cancel_or_invalid_id(self):
        for values in [["42", ""], ["42", "no"], ["bad"]]:
            self.input.side_effect = values
            self.invoke()
        self.secret.assert_not_called()
        self.https.assert_not_called()

    def test_noninteractive_or_visible_token(self):
        self.tty.return_value = False
        self.invoke()
        self.input.assert_not_called()
        self.tty.return_value = True
        self.secret.side_effect = getpass.GetPassWarning()
        self.invoke()
        self.https.assert_not_called()

    def test_invalid_token(self):
        self.secret.return_value = TOKEN + "\n"
        self.assertNotIn(TOKEN, self.invoke())
        self.https.assert_not_called()

    def test_failure_does_not_retry_or_display_response(self):
        for status, body in [(307, b""), (401, b""), (429, b""), (500, b""),
                             (200, json.dumps({"success": 1, "value": TOKEN}).encode()),
                             (200, b"<html>"), (200, b" " * 4097 + b'{"success":true}')]:
            with self.subTest(status=status):
                self.input.side_effect = ["42", "YES"]
                self.response.status = status
                self.response.read.return_value = body
                self.conn.reset_mock()
                output = self.invoke()
                self.assertNotIn(TOKEN, output)
                self.assertNotIn("/dashboard", output)
                self.conn.request.assert_called_once()

    def test_unconfirmed_attempt_points_to_history_in_utc(self):
        for vi, level in [(False, "0"), (True, "73")]:
            with self.subTest(vi=vi):
                self.conn.reset_mock()
                self.input.side_effect = ["42", level, "YES"]
                self.conn.getresponse.side_effect = TimeoutError(TOKEN)
                output = self.invoke(vi, battery=True)
                self.assertRegex(output, r"42 .*20[0-9]{2}-[01][0-9]-[0-3][0-9] [0-2][0-9]:[0-5][0-9]:[0-5][0-9] UTC")
                self.assertIn("lịch sử" if vi else "history", output)
                self.assertIn("Chưa xác nhận" if vi else "Unconfirmed", output)
                self.assertNotIn(TOKEN, output)
                self.assertNotIn("/dashboard", output)
                self.conn.request.assert_called_once()

    def test_interrupted_send_keeps_exit_code_and_warns_before_retry(self):
        self.conn.getresponse.side_effect = KeyboardInterrupt
        out = io.StringIO()
        with redirect_stderr(out), redirect_stdout(out), self.assertRaises(SystemExit) as error:
            PING["main"](False)
        self.assertEqual(error.exception.code, 130)
        self.assertIn("Unconfirmed", out.getvalue())
        self.assertIn("UTC", out.getvalue())
        self.assertNotIn(TOKEN, out.getvalue())
        self.conn.request.assert_called_once()

    def test_interrupted_prompt_has_no_attempt(self):
        self.secret.side_effect = KeyboardInterrupt
        out = io.StringIO()
        with redirect_stderr(out), redirect_stdout(out), self.assertRaises(KeyboardInterrupt):
            PING["main"](True)
        self.assertNotIn("UTC", out.getvalue())
        self.https.assert_not_called()

    def test_rejections_do_not_suggest_a_possible_write(self):
        for status in (401, 403, 429):
            self.conn.reset_mock()
            self.input.side_effect = ["42", "YES"]
            self.response.status = status
            output = self.invoke()
            self.assertNotIn("UTC", output)
            self.assertNotIn("Unconfirmed", output)
            self.conn.request.assert_called_once()

    def test_timeout(self):
        self.conn.getresponse.side_effect = TimeoutError(TOKEN)
        output = self.invoke()
        self.assertIn("Check Fleet", output)
        self.assertNotIn(TOKEN, output)
        self.conn.request.assert_called_once()
