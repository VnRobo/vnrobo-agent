"""Send one reading for a test robot. See the README for the verified wheel."""

import sys

from vnrobo_agent import VnRoboAgent, __version__


def main():
    if __version__ == "0.1.0":
        print("Legacy agent loaded. Install the README wheel and run outside the checkout.", file=sys.stderr)
        return 2
    try:
        agent = VnRoboAgent()  # VNROBO_ROBOT_ID and VNROBO_DEVICE_TOKEN
    except ValueError as error:
        print(error, file=sys.stderr)
        return 2
    if not agent.send_heartbeat(status="online"):
        print("Heartbeat not confirmed. Check Fleet before retrying.", file=sys.stderr)
        return 1
    print(f"Heartbeat confirmed for robot {agent.robot_id}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
