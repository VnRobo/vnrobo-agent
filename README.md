# VnRobo Fleet Monitor for Python

**Connecting a robot today?** Use the verified **0.1.2 wheel** below. The source on this branch and the 0.1.0 package on PyPI use an older API key protocol. Fleet now requires a numeric robot ID and a Device Token. Never paste a Device Token into a command line, a source file or a GitHub issue.

[Set up a robot](https://app.vnrobo.com/onboarding/robot) · [Fleet documentation](https://vnrobo.com/en/docs) · [Hướng dẫn tiếng Việt](https://vnrobo.com/docs)

## 1. Install and check the version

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

Continue only if the checksum passes and the last line reads `vnrobo-agent 0.1.2`. If the checksum fails, stop and get the current download and checksum from [robot setup](https://app.vnrobo.com/onboarding/robot).

## 2. Confirm one heartbeat

Choose the correct workspace and create a **test robot**. A ping records an online heartbeat and replaces current telemetry. Avoid a robot that is already sending measurements.

Find the numeric ID on the robot page. A workspace administrator can create a token in **Device access**. In the same directory, run the block below. Enter the ID, then the token at the hidden prompt.

```bash
(
  set +x
  unset VNROBO_DEVICE_TOKEN VNROBO_ORG_ID
  read -rp 'Numeric robot ID: ' robot_id || exit 1
  [[ $robot_id =~ ^[1-9][0-9]*$ ]] || exit 2
  read -rsp 'Device token: ' VNROBO_DEVICE_TOKEN || exit 1
  printf '\n'
  export VNROBO_DEVICE_TOKEN
  .venv-vnrobo/bin/vnrobo-agent ping --robot-id="$robot_id"
)
```

For robot 42, expect `Heartbeat confirmed for robot 42.` Check the latest heartbeat in [Fleet Monitor](https://app.vnrobo.com/dashboard/robots). The token entered above leaves scope when the subshell exits.

| Result | What to check |
| --- | --- |
| HTTP 401 or 403 | Match the token to the robot and workspace and check its expiry. |
| HTTP 429 | Wait before trying again. |
| Timeout or unconfirmed heartbeat | Check Fleet before retrying. A lost response can hide a successful write. |
| Import or version mismatch | Leave the source checkout and use the virtual environment created above. |

## 3. Keep reporting

For a dedicated test robot, repeat the second block with the last command changed to `.venv-vnrobo/bin/vnrobo-agent start --robot-id="$robot_id" --interval=60`. Stop with Ctrl+C. Use one sender per robot. For ROS 2 setup, see the [Fleet guide](https://vnrobo.com/en/docs).

## License

[MIT](LICENSE)
