# VnRobo Agent

Send robot status, battery and location to [VnRobo Fleet Monitor](https://app.vnrobo.com). Requires Python 3.8 or later.

## Send your first heartbeat

1. Sign in to Fleet Monitor, choose a workspace and add a robot. Record the numeric ID from the robot detail URL.
2. Create a token in the robot's **Device access** panel. Ask a workspace administrator if you need permission.
3. On your robot, install the SDK and enter the token. Replace `42` with your robot's ID.

```bash
python3 -m pip install 'vnrobo-agent>=0.2.0,<0.3'
export VNROBO_ROBOT_ID=42
read -rsp 'Device token: ' VNROBO_DEVICE_TOKEN
printf '\n'
export VNROBO_DEVICE_TOKEN
vnrobo-agent ping
```

Open the robot detail page and check **Last Heartbeat**. To send periodic heartbeats, run `vnrobo-agent start --interval 60` and stop with Ctrl+C. Store the token in your device's secret configuration for unattended use. If you rotate it, update that configuration and restart the agent.

## Python

```python
from vnrobo_agent import VnRoboAgent

agent = VnRoboAgent()  # VNROBO_ROBOT_ID and VNROBO_DEVICE_TOKEN
accepted = agent.send_heartbeat(
    status="online",
    battery=73,
    location={"lat": 21.0285, "lng": 105.8542},
    payload={"task": "picking"},
)
if not accepted:
    raise RuntimeError("Fleet Monitor did not confirm the heartbeat.")
```

Accepted statuses are `online`, `offline` and `error`. Battery is a percentage from 0 to 100, sent as a whole number. Additional JSON-serializable data goes in `payload`. Call `agent.start()` and `agent.stop()` to send periodic status-only heartbeats from an existing program.

For ROS 2, see [the example node](examples/ros2_heartbeat.py). With `rclpy` and `sensor_msgs` available, run it with the same environment variables. The node reads the `/battery` topic and sends one heartbeat per minute.

## Migrating from 0.1

- Replace `api_key`, `--api-key` and `VNROBO_API_KEY` with a per-robot token. Python accepts `device_token` or `VNROBO_DEVICE_TOKEN`. The CLI reads `VNROBO_DEVICE_TOKEN`.
- Replace a robot name or serial number with its numeric dashboard ID. The SDK posts to `/api/robots/{id}/heartbeat`. For a self-hosted service, pass its origin as `base_url` in Python or `--base-url` in the CLI.
- Replace the `metadata` argument with `payload` and map custom statuses to the three accepted values.

See the [developer documentation](https://vnrobo.com/en/docs) for the REST API and additional examples.

## License

[MIT](LICENSE)
