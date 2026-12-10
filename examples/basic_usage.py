"""Send a single Fleet Monitor heartbeat using environment credentials."""

from vnrobo_agent import VnRoboAgent

if not VnRoboAgent().send_heartbeat(status="online"):
    raise SystemExit("Fleet Monitor did not confirm the heartbeat.")
