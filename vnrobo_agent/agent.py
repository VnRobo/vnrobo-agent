"""Core VnRoboAgent class — sends heartbeats to VnRobo Fleet Monitor.

Matches the live API contract in `client/saasvnrobot/src/app/api/robots/[id]/heartbeat/route.ts`:
POST /api/robots/{robot_id}/heartbeat, auth via a per-robot Bearer token, body {status, batteryLevel, latitude, longitude, payload}.
"""

from __future__ import annotations

import json
import logging
import math
import os
import re
import threading
import time
from typing import Any, Dict, Optional, Union
from urllib.parse import urlsplit

import requests

logger = logging.getLogger("vnrobo_agent")

VALID_STATUSES = ("online", "offline", "error")
DEFAULT_BASE_URL = "https://app.vnrobo.com"
MAX_ROBOT_ID = 2_147_483_647


class VnRoboAgent:
    """Lightweight agent that sends periodic heartbeats to VnRobo Fleet Monitor.

    Usage:
        agent = VnRoboAgent(robot_id="42")  # VNROBO_DEVICE_TOKEN from environment
        agent.start()
        # ... robot does its thing ...
        agent.stop()
    """

    def __init__(
        self,
        *,
        robot_id: Optional[Union[int, str]] = None,
        device_token: Optional[str] = None,
        base_url: str = DEFAULT_BASE_URL,
        interval: int = 60,
    ):
        candidate_id = os.environ.get("VNROBO_ROBOT_ID", "") if robot_id is None else robot_id
        identifier = str(candidate_id) if type(candidate_id) in (int, str) else ""
        # A copied Fleet link identifies a robot. Never use it as the request origin.
        match = re.fullmatch(
            r"(?:https://app\.vnrobo\.com/(?:en/)?(?:onboarding/robot\?robot=|dashboard/robots/))?"
            r"([1-9][0-9]{0,9})", identifier
        )
        if not match or int(match[1]) > MAX_ROBOT_ID:
            raise ValueError(
                "Set VNROBO_ROBOT_ID or pass a Fleet setup link, robot detail URL or numeric ID "
                "(1–2147483647)."
            )
        self.robot_id = match[1]

        token = os.environ.get("VNROBO_DEVICE_TOKEN", "") if device_token is None else device_token
        if not isinstance(token, str) or not re.fullmatch(r"vnr_[A-Za-z0-9_-]{43}", token):
            raise ValueError(
                "Set VNROBO_DEVICE_TOKEN or pass a valid device_token from the robot's "
                "Device access panel."
            )
        origin = urlsplit(base_url)
        if (
            origin.scheme not in ("http", "https") or not origin.hostname
            or origin.username is not None or origin.query or origin.fragment
            or origin.path.rstrip("/")
        ):
            raise ValueError("base_url must be an HTTP(S) origin without credentials.")
        if type(interval) is not int or interval < 1:
            raise ValueError("interval must be a positive integer in seconds.")

        self.base_url = base_url.rstrip("/")
        self.interval = interval
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._lock = threading.Lock()
        self._request_lock = threading.Lock()
        self._session = requests.Session()
        self._session.headers.update({"Authorization": f"Bearer {token}"})

        self._max_retries = 3
        self._base_backoff = 2

    @property
    def endpoint(self) -> str:
        return f"{self.base_url}/api/robots/{self.robot_id}/heartbeat"

    def start(self) -> None:
        """Start the background heartbeat thread."""
        with self._lock:
            if self._thread is not None and self._thread.is_alive():
                logger.warning("Agent already running.")
                return

            self._stop_event.clear()
            self._thread = threading.Thread(
                target=self._heartbeat_loop, daemon=True, name="vnrobo-heartbeat"
            )
            self._thread.start()
            logger.info(
                "VnRobo agent started (robot_id=%s, interval=%ds)",
                self.robot_id,
                self.interval,
            )

    def stop(self) -> None:
        """Stop the background heartbeat thread."""
        with self._lock:
            self._stop_event.set()
            if self._thread is not None:
                self._thread.join(timeout=36)
                if not self._thread.is_alive():
                    self._thread = None
        logger.info("VnRobo agent stopped.")

    def send_heartbeat(
        self,
        status: str = "online",
        battery: Optional[float] = None,
        location: Optional[Dict[str, float]] = None,
        payload: Optional[Dict[str, Any]] = None,
    ) -> bool:
        """Send a single heartbeat to the fleet monitor.

        Args:
            status: Robot status — must be "online", "offline", or "error"
                (the only values the server accepts).
            battery: Battery percentage (0-100), or None if not applicable.
            location: Dict with "lat" and "lng" keys, or None.
            payload: Any extra JSON-serializable data — sent as a JSON string.

        Returns:
            True if the heartbeat was accepted, False otherwise.
        """
        if status not in VALID_STATUSES:
            raise ValueError(f"status must be one of {VALID_STATUSES}, got {status!r}")

        body: Dict[str, Any] = {"status": status}

        if battery is not None:
            if not math.isfinite(battery) or not 0 <= battery <= 100:
                raise ValueError("battery must be a finite percentage between 0 and 100.")
            # Fleet uses Math.round for nonnegative percentages, including exact halves.
            whole = math.floor(battery)
            body["batteryLevel"] = whole + 1 if battery - whole >= 0.5 else whole
        if location is not None:
            body["latitude"] = str(location["lat"])
            body["longitude"] = str(location["lng"])
        if payload is not None:
            body["payload"] = json.dumps(payload, allow_nan=False)

        with self._request_lock:
            return self._send_with_retry(body)

    def _send_with_retry(self, body: Dict[str, Any]) -> bool:
        """Retry only a connection timeout, before sending the reading."""
        for attempt in range(self._max_retries):
            try:
                response = self._session.post(
                    self.endpoint,
                    json=body,
                    timeout=10,
                    allow_redirects=False,
                )
            except requests.ConnectTimeout:
                logger.warning("Heartbeat connection timed out (attempt %d).", attempt + 1)
            except requests.RequestException:
                logger.warning("Heartbeat not confirmed. Check Fleet before sending again.")
                return False
            else:
                if response.status_code == 200:
                    try:
                        receipt = response.json()
                    except ValueError:
                        receipt = None
                    if isinstance(receipt, dict) and receipt.get("success") is True:
                        return True
                    logger.warning("Heartbeat response did not confirm acceptance.")
                    return False

                logger.warning("Heartbeat not confirmed (HTTP %d).", response.status_code)
                return False

            if attempt < self._max_retries - 1:
                time.sleep(self._base_backoff ** (attempt + 1))

        return False

    def _heartbeat_loop(self) -> None:
        """Background loop that sends heartbeats at the configured interval."""
        while not self._stop_event.is_set():
            self.send_heartbeat()
            self._stop_event.wait(self.interval)

    @property
    def is_running(self) -> bool:
        """Check if the heartbeat thread is active."""
        return self._thread is not None and self._thread.is_alive()
