"""Send one online heartbeat to a dedicated Fleet test robot. Standard library only."""

import argparse
import getpass
import http.client
import json
import re
import sys
import warnings
from contextlib import closing

HOST = "app.vnrobo.com"


def robot_number(value):
    match = re.fullmatch(
        r"(?:https://app\.vnrobo\.com/(?:en/)?(?:onboarding/robot\?robot=|dashboard/robots/))?"
        r"([1-9][0-9]{0,9})", value.strip()
    )
    if match and int(match[1]) <= 2147483647:
        return int(match[1])
    return None


def send(robot, token, battery=None):
    # Fleet excludes this exact marker when measuring activity outside test tools.
    payload = {"status": "online", "payload": '{"source":"first_ping.py"}'}
    if battery is not None:
        payload["batteryLevel"] = battery
    body = json.dumps(payload, separators=(",", ":")).encode()
    # Never follow a redirect or retry a write with an uncertain result.
    with closing(http.client.HTTPSConnection(HOST, timeout=10)) as conn:
        conn.request(
            "POST", f"/api/robots/{robot}/heartbeat", body,
            {"Authorization": "Bearer " + token, "Content-Type": "application/json"},
        )
        response = conn.getresponse()
        if response.status != 200:
            return response.status
        if response.headers.get_content_type() != "application/json":
            return None
        body = response.read(4097)
        if len(body) > 4096:
            return None
        data = json.loads(body)
        return 200 if isinstance(data, dict) and data.get("success") is True else None


def main(vi, ask_battery=False):
    def text(en, vietnamese):
        return vietnamese if vi else en

    if not sys.stdin.isatty():
        sys.exit(text("Run in an interactive terminal.", "Hãy chạy trong cửa sổ dòng lệnh tương tác."))
    robot = robot_number(input(text("Test robot ID or URL: ", "ID hoặc URL robot thử: ")))
    if robot is None:
        sys.exit(text("Check the numeric robot ID.", "Kiểm tra lại ID robot dạng số."))
    battery = None
    if ask_battery:
        value = input(text("Test battery (0-100): ", "Mức pin thử (0-100): ")).strip()
        if not re.fullmatch(r"[0-9]{1,3}", value) or int(value) > 100:
            sys.exit(text("Enter a whole number from 0 to 100. Nothing sent.",
                          "Nhập số nguyên từ 0 đến 100. Chưa gửi dữ liệu."))
        battery = int(value)
    print(text(f"Robot {robot} will appear online. This replaces current telemetry.",
               f"Robot {robot} sẽ hiện trực tuyến. Dữ liệu hiện tại sẽ bị thay thế."))
    if battery is not None:
        print(text(f"Test battery: {battery}%", f"Mức pin thử: {battery}%"))
    if input(text("Type YES to send once: ", "Gõ YES để gửi một lần: ")) != "YES":
        print(text("Cancelled. Nothing sent.", "Đã hủy. Chưa gửi dữ liệu."))
        return
    with warnings.catch_warnings():
        warnings.simplefilter("error", getpass.GetPassWarning)
        try:
            token = getpass.getpass(text("Device token (hidden): ", "Device Token (ẩn): "))
        except (getpass.GetPassWarning, OSError):
            sys.exit(text("Cannot hide input. Nothing sent.", "Không thể ẩn dữ liệu nhập. Chưa gửi."))
    if not re.fullmatch(r"vnr_[a-zA-Z0-9_-]{43}", token):
        sys.exit(text("Check the Device Token format.", "Kiểm tra định dạng Device Token."))
    try:
        status = send(robot, token, battery)
    except (http.client.HTTPException, OSError, ValueError, RecursionError):
        status = None
    if status in (401, 403):
        sys.exit(text("Check the token, its expiry and robot ID.",
                      "Kiểm tra token, hạn dùng và ID robot."))
    if status == 429:
        sys.exit(text("Rate limited. Wait before retrying.", "Quá nhiều yêu cầu. Hãy chờ trước khi thử lại."))
    if status != 200:
        sys.exit(text("Unconfirmed. Check Fleet before retrying.",
                      "Chưa xác nhận. Kiểm tra Fleet trước khi thử lại."))
    print(text("Heartbeat confirmed.", "Đã xác nhận heartbeat."))
    if battery is not None:
        print(text(f"Check for {battery}% in Fleet.", f"Kiểm tra mức pin {battery}% trong Fleet."))
    prefix = "" if vi else "/en"
    print(f"https://{HOST}{prefix}/dashboard/robots/{robot}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--vi", action="store_true", help="Tiếng Việt")
    parser.add_argument("--battery", action="store_true", help="Prompt for a test battery percentage")
    args = parser.parse_args()
    try:
        main(args.vi, args.battery)
    except (EOFError, KeyboardInterrupt):
        sys.exit(130)
