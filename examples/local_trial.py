"""Verify two synthetic heartbeats against a receiver on this machine only."""

import json
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from vnrobo_agent import VnRoboAgent, __version__

READINGS = (75, 74)
TOKEN = "vnr_" + "x" * 43  # Synthetic. Never use a real token here.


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
        if index >= len(READINGS) or data != {"status": "online", "batteryLevel": READINGS[index]}:
            self.send_error(400)
            return
        self.server.readings.append(data["batteryLevel"])
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(b'{"success":true}')


def trial():
    if __version__ not in ("0.1.2", "0.2.0"):
        print("Install the verified 0.1.2 wheel from the README first.", file=sys.stderr)
        return 2

    with ThreadingHTTPServer(("127.0.0.1", 0), Receiver) as server:
        server.readings = []
        origin = f"http://127.0.0.1:{server.server_port}"
        agent = VnRoboAgent(robot_id=42, device_token=TOKEN, base_url=origin)
        # Ignore inherited workspace, proxy and netrc settings for this local exercise.
        agent._session.trust_env = False
        agent._session.headers.pop("X-Org-Id", None)
        worker = threading.Thread(target=server.serve_forever, args=(0.05,), daemon=True)
        worker.start()
        try:
            for number, battery in enumerate(READINGS, 1):
                confirmed = agent.send_heartbeat(battery=battery)
                if not confirmed or server.readings != list(READINGS[:number]):
                    print("Local receipt missing. Check the installed wheel.", file=sys.stderr)
                    return 1
                print(f"Local robot 42 | reading {number} | battery {server.readings[-1]}% | confirmed")
        finally:
            server.shutdown()
            worker.join()
            agent._session.close()
    print("Local check passed. No Fleet record was created.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(trial())
    except OSError:
        sys.exit("Could not start the local check. Allow loopback networking and try again.")
