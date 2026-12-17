"""Preview a battery reading offline or send one heartbeat to a dedicated Fleet test robot."""

import argparse
import getpass
import http.client
import json
import re
import sys
import warnings
from contextlib import closing
from datetime import datetime, timezone

HOST = "app.vnrobo.com"


def robot_number(value):
    match = re.fullmatch(
        r"(?:https://app\.vnrobo\.com/(?:en/)?(?:onboarding/robot\?robot=|dashboard/robots/))?"
        r"([1-9][0-9]{0,9})", value.strip()
    )
    if match and int(match[1]) <= 2147483647:
        return int(match[1])
    return None


def heartbeat_body(battery):
    # Fleet excludes this exact marker when measuring activity outside test tools.
    payload = {"status": "online", "payload": '{"source":"first_ping.py"}'}
    if battery is not None:
        payload["batteryLevel"] = battery
    return json.dumps(payload, separators=(",", ":")).encode()


def send(robot, token, battery=None):
    body = heartbeat_body(battery)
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


def percentage(value, vi):
    value = value.strip()
    if not re.fullmatch(r"[0-9]{1,3}", value) or int(value) > 100:
        sys.exit("Nhập số nguyên từ 0 đến 100. Chưa gửi dữ liệu." if vi else
                 "Enter a whole number from 0 to 100. Nothing sent.")
    return int(value)


def battery_level(battery, vi):
    # Fleet uses strict thresholds on fresh online readings.
    if battery < 10:
        return "khẩn cấp" if vi else "critical"
    if battery < 20:
        return "cảnh báo" if vi else "warning"
    return "bình thường" if vi else "normal"


def preview(value, vi, age=None):
    battery = percentage(value, vi)
    level = battery_level(battery, vi)
    print("Xem thử ngoại tuyến. Không gửi dữ liệu." if vi else "Offline preview. Nothing sent.")
    if age is None:
        print(heartbeat_body(battery).decode())
        print(f"Pin {battery}% khi vừa nhận tín hiệu: {level}." if vi else
              f"Battery {battery}% on a fresh heartbeat: {level}.")
    else:
        # Match the Fleet sample at whole minutes, including the five-minute boundary.
        if age > 5:
            print(f"Mất tín hiệu {age} phút. Pin lần cuối: {battery}%. Chưa rõ mức pin hiện tại." if vi else
                  f"No heartbeat for {age} min. Last known battery: {battery}%. Current level unknown.")
        else:
            print(f"Pin {battery}% cách đây {age} phút: {level}." if vi else
                  f"Battery {battery}% reported {age} min ago: {level}.")
    sample = "/" if vi else "/en"
    minutes = 0 if age is None else age
    print(("Xem mô phỏng: " if vi else "View simulation: ") +
          f"https://{HOST}{sample}#fleet-sample/{battery}/{minutes}")
    path = "/onboarding/robot" if vi else "/en/onboarding/robot"
    print(("Thiết lập robot thử: " if vi else "Set up a test robot: ") + f"https://{HOST}{path}")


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
        battery = percentage(input(text("Test battery (0-100): ", "Mức pin thử (0-100): ")), vi)
    print(text(f"Robot {robot} will appear online. This clears its current location.",
               f"Robot {robot} sẽ hiện trực tuyến. Lần gửi này sẽ xóa vị trí hiện tại."))
    if battery is not None:
        level = battery_level(battery, vi)
        print(text(f"Test battery: {battery}% (replaces the current reading).",
                   f"Mức pin thử: {battery}% (thay thế mức pin hiện tại)."))
        print(text(f"Expected Fleet level on a fresh heartbeat: {level}.",
                   f"Mức dự kiến trên Fleet khi vừa nhận tín hiệu: {level}."))
    else:
        print(text("The current battery reading will be cleared.",
                   "Mức pin hiện tại sẽ bị xóa."))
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
    # The dashboard shows UTC. The local attempt time is a hint, not a server receipt.
    started = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    uncertain = text(
        f"Unconfirmed. Check Fleet history for robot {robot} near {started} before retrying. "
        "This is your computer's send time. The heartbeat may already be saved.",
        f"Chưa xác nhận. Kiểm tra lịch sử robot {robot} trong Fleet gần {started} trước khi thử lại. "
        "Đây là giờ gửi trên máy của bạn. Fleet có thể đã lưu heartbeat.",
    )
    try:
        status = send(robot, token, battery)
    except KeyboardInterrupt:
        print(uncertain, file=sys.stderr)
        sys.exit(130)
    except (http.client.HTTPException, OSError, ValueError, RecursionError):
        status = None
    if status in (401, 403):
        sys.exit(text("Check the token, its expiry and robot ID.",
                      "Kiểm tra token, hạn dùng và ID robot."))
    if status == 429:
        sys.exit(text("Rate limited. Wait before retrying.", "Quá nhiều yêu cầu. Hãy chờ trước khi thử lại."))
    if status != 200:
        sys.exit(uncertain)
    print(text("Heartbeat confirmed.", "Đã xác nhận heartbeat."))
    if battery is not None:
        print(text(f"Check for {battery}% in Fleet.", f"Kiểm tra mức pin {battery}% trong Fleet."))
    prefix = "" if vi else "/en"
    print(f"https://{HOST}{prefix}/dashboard/robots/{robot}")



def cli(argv):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--vi", action="store_true", help="Tiếng Việt")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--preview", metavar="PERCENT", help="Preview 0-100 offline without a token")
    mode.add_argument("--battery", action="store_true", help="Prompt for a test battery percentage")
    parser.add_argument("--age-minutes", metavar="MINUTES",
                        help="Simulate 0-10 minutes since the last heartbeat, with --preview only")
    args = parser.parse_args(argv)
    age = args.age_minutes
    if age is not None:
        if args.preview is None or not re.fullmatch(r"[0-9]|10", age):
            parser.error("Dùng --age-minutes với --preview và số nguyên 0–10." if args.vi else
                         "Use --age-minutes with --preview and a whole number from 0 to 10.")
        age = int(age)
    if args.preview is not None:
        return preview(args.preview, args.vi, age)
    main(args.vi, args.battery)


if __name__ == "__main__":
    try:
        cli(sys.argv[1:])
    except (EOFError, KeyboardInterrupt):
        sys.exit(130)
