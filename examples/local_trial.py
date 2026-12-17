"""Analyze a battery CSV offline or replay readings against a local receiver."""

import argparse
import csv
import io
import json
import re
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

READINGS = (75, 74)
TOKEN = "vnr_" + "x" * 43  # Synthetic. Never use a real token here.


MAX_ROWS = 200
MAX_BYTES = 8192


def read_battery(path):
    if not path.is_file():
        raise ValueError("Choose a regular CSV file / Chọn tệp CSV thông thường")
    with path.open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("CSV exceeds 8192 bytes / Tệp vượt quá 8192 byte")
    rows = csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    if next(rows, None) != ["batteryLevel"]:
        raise ValueError("Expected one column / Cần một cột: batteryLevel")
    values = []
    for row in rows:
        if len(values) == MAX_ROWS:
            raise ValueError("At most 200 readings / Tối đa 200 số đo")
        if len(row) != 1 or not re.fullmatch(r"[0-9]{1,3}", row[0]) or int(row[0]) > 100:
            raise ValueError(f"Line / Dòng {rows.line_num}: whole percent / phần trăm nguyên 0–100")
        values.append(int(row[0]))
    if not values:
        raise ValueError("No readings / Thiếu số đo")
    return tuple(values)


def severity(level):
    # Fleet treats each row here as a fresh online reading.
    if level < 10:
        return "critical"
    return "warning" if level < 20 else "normal"


def episodes(readings):
    """Yield first, last, minimum percent and recovery using 1-based reading numbers."""
    start = None
    for number, level in enumerate(readings, 1):
        if severity(level) != "normal":
            if start is None:
                start, minimum = number, level
            else:
                minimum = min(minimum, level)
        elif start is not None:
            yield start, number - 1, minimum, number
            start = None
    if start is not None:
        yield start, len(readings), minimum, None


class Receiver(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        if self.path != "/api/robots/42/heartbeat":
            self.send_error(404)
            return
        if self.headers.get("Authorization") != "Bearer " + TOKEN or "X-Org-Id" in self.headers:
            self.send_error(403)
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 1024:
                raise ValueError
            data = json.loads(self.rfile.read(size))
        except ValueError:
            self.send_error(400)
            return
        index = len(self.server.readings)
        if (index >= len(self.server.expected) or not isinstance(data, dict)
                or type(data.get("batteryLevel")) is not int
                or data != {"status": "online", "batteryLevel": self.server.expected[index]}):
            self.send_error(400)
            return
        self.server.readings.append(data["batteryLevel"])
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(b'{"success":true}')


def summary(readings):
    counts = {"critical": 0, "warning": 0, "normal": 0}
    for level in readings:
        counts[severity(level)] += 1
    print("Fresh readings / Số đo mới | " + " | ".join(f"{k}={v}" for k, v in counts.items()))
    runs = list(episodes(readings))
    print(f"Low battery episodes / Đợt pin yếu: {len(runs)}")
    for first, last, minimum, recovery in runs:
        span = str(first) if first == last else f"{first}–{last}"
        back = recovery if recovery is not None else "none yet / chưa thấy"
        print(f"Readings / Lần đo {span} | min={minimum}% | recovery / phục hồi={back}")


def trial(csv_path=None, *, analyze=False):
    try:
        readings = READINGS if csv_path is None else read_battery(csv_path)
    except (OSError, UnicodeError, csv.Error):
        print("Cannot read UTF-8 CSV / Không đọc được CSV UTF-8", file=sys.stderr)
        return 2
    except ValueError as error:
        print(error, file=sys.stderr)
        return 2

    if analyze:
        print("Offline analysis. No heartbeat sent. / Phân tích ngoại tuyến. Chưa gửi heartbeat.")
        summary(readings)
        return 0

    try:
        from vnrobo_agent import VnRoboAgent, __version__
    except ModuleNotFoundError:
        print("Install the verified 0.1.2 wheel or use --analyze CSV offline.", file=sys.stderr)
        return 2
    if __version__ != "0.1.2":
        print("Install the verified 0.1.2 wheel from the README first.", file=sys.stderr)
        return 2

    with ThreadingHTTPServer(("127.0.0.1", 0), Receiver) as server:
        server.expected = readings
        server.readings = []
        origin = f"http://127.0.0.1:{server.server_port}"
        agent = VnRoboAgent(robot_id=42, device_token=TOKEN, base_url=origin)
        # Ignore inherited workspace, proxy and netrc settings for this local exercise.
        agent._session.trust_env = False
        agent._session.headers.pop("X-Org-Id", None)
        worker = threading.Thread(target=server.serve_forever, args=(0.05,), daemon=True)
        worker.start()
        try:
            for number, battery in enumerate(readings, 1):
                confirmed = agent.send_heartbeat(battery=battery)
                if not confirmed or server.readings != list(readings[:number]):
                    print("Local receipt missing. Check the installed wheel.", file=sys.stderr)
                    return 1
                message = f"Local robot 42 | reading {number} | battery {server.readings[-1]}% | confirmed"
                if csv_path is not None:
                    label = severity(server.readings[-1])
                    message += f" | {label}"
                print(message)
        finally:
            server.shutdown()
            worker.join()
            agent._session.close()
    if csv_path is not None:
        summary(server.readings)
    print("Local check passed. No Fleet record was created.")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--analyze", type=Path, metavar="CSV", help="Summarize a battery CSV without the SDK or network")
    mode.add_argument("--csv", type=Path, help="Local batteryLevel column, 1–200 whole percentages")
    args = parser.parse_args()
    try:
        sys.exit(trial(args.analyze or args.csv, analyze=args.analyze is not None))
    except OSError:
        sys.exit("Could not start the local check. Allow loopback networking and try again.")
