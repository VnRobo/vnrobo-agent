# VnRobo Fleet Monitor for Python

**Connecting a robot today?** Use the verified **0.1.2 wheel** below. The source on this branch and the 0.1.0 package on PyPI use an older API key protocol. Fleet now requires a numeric robot ID and a Device Token. Never paste a Device Token into a command line, a source file or a GitHub issue.

[Set up a robot](https://app.vnrobo.com/en/onboarding/robot) · [Fleet documentation](https://vnrobo.com/en/docs) · [Tài liệu tiếng Việt](https://vnrobo.com/docs) · [Gửi heartbeat đầu tiên](BAT-DAU.md)

**No Linux machine?** [Try two heartbeats in Colab](https://colab.research.google.com/github/VnRobo/vnrobo-colab-labs/blob/main/fleet_trial.ipynb) · [Thử trên trình duyệt](https://colab.research.google.com/github/VnRobo/vnrobo-colab-labs/blob/main/fleet_trial.ipynb). Use a CPU runtime and simulated data. Keep real tokens out of notebooks. To connect later, start at step 1 on your own Linux machine.

**[Try Fleet locally without an account or a robot](TRIAL.md)** · [Thử Fleet trên máy với Python hoặc ROS 2](TRIAL.md)

## 1. Install and check the version

**Finished the [local Python trial](TRIAL.md#python)?** Stay in that directory and go to [step 2](#2-confirm-one-heartbeat). The trial already installed the wheel.

In an empty directory on Linux, use Bash with curl, sha256sum and Python 3 with venv. Run outside this repository so the local Python source cannot shadow the installed package.

```bash
(
  set -e
  file=vnrobo_agent-0.1.2-py3-none-any.whl
  curl --fail --silent --show-error "https://app.vnrobo.com/downloads/$file" -o "$file"
  printf '%s  %s\n' 9ece2286c500f144629ccb0f6949b297e2b3ae65d7c7bbe21af5a8177d459ca4 "$file" | sha256sum -c -
  python3 -m venv .venv-vnrobo
  .venv-vnrobo/bin/python -m pip install "./$file"
  .venv-vnrobo/bin/vnrobo-agent --version
)
```

Continue only if the checksum passes and the last line reads `vnrobo-agent 0.1.2`. If the checksum fails, stop and get the current download and checksum from [robot setup](https://app.vnrobo.com/en/onboarding/robot).

## 2. Confirm one heartbeat

Sign in, check the workspace and [create a dedicated test robot](https://app.vnrobo.com/en/onboarding/robot). A ping records an online heartbeat and replaces current telemetry. Avoid a robot that is already sending measurements.

1. Open the robot from the [robot list](https://app.vnrobo.com/en/dashboard/robots). For a URL ending in `/robots/42`, enter only `42`.
2. Ask a workspace administrator to open **Device access** and select **Create device token**. Store the token securely when it appears. If you already have one, use it. Replacing it invalidates the old token immediately.
3. In the directory with your virtual environment, run the entire block below. Enter the ID, then paste the token at the hidden prompt and press Enter.

```bash
(
  set +x
  unset VNROBO_DEVICE_TOKEN VNROBO_ORG_ID VNROBO_ROBOT_ID
  agent=.venv-vnrobo/bin/vnrobo-agent
  [[ $("$agent" --version) == 'vnrobo-agent 0.1.2' ]] || { echo 'Check the installation in step 1.' >&2; exit 1; }
  read -rp 'Numeric robot ID: ' robot_id || exit 1
  if ! [[ $robot_id =~ ^[1-9][0-9]{0,9}$ ]] || (( robot_id > 2147483647 )); then
    echo 'Enter the numeric ID from the robot page.' >&2
    exit 2
  fi
  read -rsp 'Device token: ' VNROBO_DEVICE_TOKEN || exit 1
  printf '\n'
  [[ -n $VNROBO_DEVICE_TOKEN ]] || { echo 'Device token required.' >&2; exit 1; }
  export VNROBO_DEVICE_TOKEN
  "$agent" ping --robot-id="$robot_id"
)
```

For robot 42, expect `Heartbeat confirmed for robot 42.` Check the latest heartbeat in [Fleet Monitor](https://app.vnrobo.com/en/dashboard/robots). The token entered above leaves scope when the subshell exits.

| Result | What to check |
| --- | --- |
| HTTP 401 or 403 | Match the token to the robot and workspace and check its expiry. |
| HTTP 429 | Wait before trying again. |
| Timeout or unconfirmed heartbeat | Check Fleet before retrying. A lost response can hide a successful write. |
| Import or version mismatch | Leave the source checkout and use the virtual environment created above. |

## 3. Keep reporting

For a dedicated test robot, repeat the second block with the last command changed to `"$agent" start --robot-id="$robot_id" --interval=60`. Stop with Ctrl+C. Use one sender per robot. For ROS 2 setup, see the [Fleet guide](https://vnrobo.com/en/docs).

## 4. Run the examples with the installed wheel

Download [basic_usage.py](examples/basic_usage.py) next to the virtual environment. In the second block above, replace the final command with `VNROBO_ROBOT_ID="$robot_id" .venv-vnrobo/bin/python basic_usage.py`. This sends one heartbeat for the test robot.

For [ros2_heartbeat.py](examples/ros2_heartbeat.py), source ROS 2 Humble and use the system Python with `python3 -m venv --system-site-packages .venv-vnrobo` in step 1. Set `VNROBO_DEVICE_TOKEN` via your secret manager and `VNROBO_ROBOT_ID` to the numeric test robot ID. Run `.venv-vnrobo/bin/python ros2_heartbeat.py` as the only sender. It sends an initial status, then reports every 30 seconds with battery readings from `/battery`. Location is off by default. Only add `--ros-args -p fix_topic:=/fix` to share recent geographic fixes from a NavSatFix topic.

## License

[MIT](LICENSE)
