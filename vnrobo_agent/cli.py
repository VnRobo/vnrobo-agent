"""Command-line interface for vnrobo-agent."""

import argparse
import logging
import signal
import threading

from vnrobo_agent import __version__
from vnrobo_agent.agent import DEFAULT_BASE_URL, VnRoboAgent


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="vnrobo-agent",
        description="VnRobo Fleet Monitor heartbeat agent. Reads VNROBO_DEVICE_TOKEN.",
    )
    parser.add_argument(
        "--version", action="version", version=f"vnrobo-agent {__version__}"
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    start = subparsers.add_parser("start", help="Start sending heartbeats")
    ping = subparsers.add_parser("ping", help="Send one test heartbeat")
    for command in (start, ping):
        command.add_argument("--robot-id", help="Robot ID or Fleet setup/detail URL (or set VNROBO_ROBOT_ID)")
        command.add_argument("--base-url", default=DEFAULT_BASE_URL, help="Fleet Monitor origin")
    start.add_argument("--interval", type=int, default=60, help="Heartbeat interval in seconds")

    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s [vnrobo-agent] %(message)s")
    try:
        agent = VnRoboAgent(
            robot_id=args.robot_id,
            base_url=args.base_url,
            interval=getattr(args, "interval", 60),
        )
    except ValueError as exc:
        parser.error(str(exc))

    if args.command == "ping":
        if agent.send_heartbeat():
            print("Fleet Monitor accepted the heartbeat.")
            if agent.base_url == DEFAULT_BASE_URL:
                print(f"{DEFAULT_BASE_URL}/dashboard/robots/{agent.robot_id}")
            return
        parser.exit(1, "Fleet Monitor did not confirm the heartbeat. Check logs.\n")

    finished = threading.Event()

    def request_stop(*_args):
        finished.set()

    signal.signal(signal.SIGINT, request_stop)
    signal.signal(signal.SIGTERM, request_stop)
    agent.start()
    print(f"Sending heartbeats every {args.interval}s. Press Ctrl+C to stop.")
    try:
        finished.wait()
    finally:
        agent.stop()


if __name__ == "__main__":
    main()
