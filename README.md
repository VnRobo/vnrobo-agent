# VnRobo Fleet Monitor for Python

**Connecting a robot today?** Send once with Python below or use the verified **0.1.2 wheel** for recurring reports. The 0.1.0 package on PyPI uses an older API key protocol. Fleet now requires a numeric robot ID and a Device Token. Never paste a Device Token into a command line, a source file or a GitHub issue.

[Set up a robot](https://app.vnrobo.com/en/onboarding/robot) · [Fleet documentation](https://vnrobo.com/en/docs) · [Tài liệu tiếng Việt](https://vnrobo.com/docs) · [Gửi heartbeat đầu tiên](BAT-DAU.md)

**No Linux machine?** [Try two heartbeats in Colab](https://colab.research.google.com/github/VnRobo/vnrobo-colab-labs/blob/main/fleet_trial.ipynb) · [Thử trên trình duyệt](https://colab.research.google.com/github/VnRobo/vnrobo-colab-labs/blob/main/fleet_trial.ipynb). Use a CPU runtime and simulated data. Keep real tokens out of notebooks. To connect later, try the single heartbeat below on your own computer.

**[Try Fleet locally without an account or a robot](TRIAL.md)** · [Thử Fleet trên máy với Python hoặc ROS 2](TRIAL.md)

[Check your battery CSV locally](TRIAL.md#battery-csv) · [Thử cảnh báo pin với tệp CSV trên máy](TRIAL.md#battery-csv)

[Export ROS 2 battery readings to CSV](TRIAL.md#ros-2-to-csv) · [Xuất số đo pin ROS 2 để xem biểu đồ](TRIAL.md#ros-2-to-csv)

## Send once with Python on Windows, macOS or Linux

Try it locally with Python 3.8 or later. No agent installation, account or robot required.

[Download first_ping.py](https://app.vnrobo.com/downloads/first_ping-1.py) from Fleet into an empty folder. Open a terminal there. Check the full filename, including the extension, is `first_ping.py`. The download includes the MIT notice at the end, so its SHA-256 differs from the source file in this repository.

**1. Check the file before running it.** Choose the command for your system. It reads the file to check SHA-256 without running it. Continue only if you see `OK`. If you see `STOP` or an error, check your folder and download again from the link above.

Windows PowerShell

```powershell
py -3 -I -S -c "import hashlib,sys; h=hashlib.sha256(open('first_ping.py','rb').read(65537)).hexdigest(); sys.exit('STOP') if h!='594c62c1520bb63d4b771a233391b1603133d395af8e652bd81aa6e02fa8ceff' else print('OK')"
```

macOS / Linux

```sh
python3 -I -S -c "import hashlib,sys; h=hashlib.sha256(open('first_ping.py','rb').read(65537)).hexdigest(); sys.exit('STOP') if h!='594c62c1520bb63d4b771a233391b1603133d395af8e652bd81aa6e02fa8ceff' else print('OK')"
```

**2. Preview offline.**

| Terminal | Command |
| --- | --- |
| Windows PowerShell | `py -3 -I first_ping.py --preview 10` |
| macOS / Linux | `python3 -I first_ping.py --preview 10` |

**Is 10% critical?** The command prints a sample payload and the alert level for a fresh heartbeat. At 10% you should see **warning**. Change `10` to `9` (critical), then `20` (normal). The preview never asks for a token or sends data. If an older copy lacks `--preview` or `--age-minutes`, download the file above and check its SHA-256 again.

**See the same reading in Fleet.** When online, open the **View simulation** link printed by the command. At 10% and 0 minutes, try dropping the battery to 9%. The public sample needs no account and does not change any robot. Use **Set up a test robot** only when you want to sign in and connect a device.

**What if the robot stops reporting?** Keep the battery at 9%. Run `python3 -I first_ping.py --preview 9 --age-minutes 5`, then change the last number to `6`. On Windows replace `python3` with `py -3`. Compare [minute 5](https://app.vnrobo.com/en#fleet-sample/9/5) with [minute 6](https://app.vnrobo.com/en#fleet-sample/9/6). The critical battery alert gives way to a missing heartbeat. Now 9% is only the last known reading. Use whole minutes from 0 to 10 with `--preview` only. The command runs offline. Open the link to see the same example in your browser.

**Send once to Fleet.** [Create a dedicated test robot](https://app.vnrobo.com/en/onboarding/robot) in the correct workspace. Copy its setup URL or numeric ID. Ask a workspace admin to create a **Device Token** under **Device access**. Save it when first displayed. Run `py -3 -I first_ping.py` on Windows or `python3 -I first_ping.py` on macOS and Linux. This replaces current telemetry, including battery and location.

**Want to see a battery reading?** Add `--battery` to the send command above. Run `py -3 -I first_ping.py --battery` on Windows or `python3 -I first_ping.py --battery` on macOS and Linux. After the robot ID, enter a whole number from 0 to 100, such as `73`. Before typing `YES`, check the expected level for a fresh reading. For example, 9% is critical, 10% is a warning and 20% is normal. Sending clears the current location and replaces the battery reading. Type anything else to cancel before entering a token. Open the printed link and look for 73% on the test robot. The default command clears the current battery reading.

Fleet stores the label `{"source":"first_ping.py"}` with each heartbeat from this example so reports can separate test activity.

Enter the robot ID or URL, check the number and type `YES`. This replaces current telemetry, so use only a test robot. Paste the token at the hidden prompt in your own terminal. Never put it in a command, notebook or message. Open the printed link to check the heartbeat time. If a reply is lost or you press Ctrl+C while waiting, the command shows the robot ID and the UTC time on your computer. Refresh the robot’s heartbeat history and check nearby rows for your test reading before sending again. A matching time alone cannot prove delivery. The command never retries automatically. For recurring reports on Linux, continue with step 1.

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

1. Sign in to [create a dedicated test robot](https://app.vnrobo.com/en/onboarding/robot). Check the workspace name. If needed, select **Choose another workspace** before **Continue**. A ping records an online heartbeat and replaces current telemetry. Avoid a robot already sending measurements.
2. After creation, keep **API Integration** open. For robot 42 the address ends in `/onboarding/robot?robot=42`. Closed the tab? Open the same robot from the [robot list](https://app.vnrobo.com/en/dashboard/robots). Its detail URL ends in `/dashboard/robots/42`. Use your own robot ID.
3. Under **Device access**, a workspace administrator selects **Create device token**. Save it securely when shown. You can only see it once. If you already have a token, use the saved one. Replacing it invalidates the old token immediately.

Run the entire block below in the directory with your virtual environment. At the first prompt, type the numeric ID or paste the full setup or detail URL from the address bar. The command extracts the ID locally. At the second prompt, paste the token and press Enter. Input is hidden. Keep the token out of URLs, commands and support messages. After confirmation, press Enter to finish, type `sample` to record a simulated battery reading or `start` to keep reporting.

```bash
(
  set +x
  set +a
  unset VNROBO_DEVICE_TOKEN VNROBO_ORG_ID VNROBO_ROBOT_ID
  agent=.venv-vnrobo/bin/vnrobo-agent
  [[ $("$agent" --version) == 'vnrobo-agent 0.1.2' ]] || { echo 'Check the installation in step 1.' >&2; exit 1; }
  read -rp 'Robot ID or URL: ' robot_id || exit 1
  if [[ $robot_id =~ ^https://app[.]vnrobo[.]com/(en/)?(onboarding/robot[?]robot=|dashboard/robots/)([0-9]+)$ ]]; then
    robot_id=${BASH_REMATCH[3]}
  fi
  if ! [[ $robot_id =~ ^[1-9][0-9]{0,9}$ ]] || (( robot_id > 2147483647 )); then
    echo 'Enter the numeric ID from the robot page.' >&2
    exit 2
  fi
  read -rsp 'Device token: ' VNROBO_DEVICE_TOKEN || exit 1
  printf '\n'
  [[ -n $VNROBO_DEVICE_TOKEN ]] || { echo 'Device token required.' >&2; exit 1; }
  VNROBO_DEVICE_TOKEN="$VNROBO_DEVICE_TOKEN" "$agent" ping --robot-id="$robot_id" || exit 1
  printf 'Open robot · https://app.vnrobo.com/en/dashboard/robots/%s\n' "$robot_id" >&2
  [[ -t 0 && -t 2 ]] || exit 0
  IFS= read -r -t 30 -p 'Within 30s: Enter to stop, sample to write simulated 75% battery to Fleet, start to report every minute: ' choice || { printf '\n' >&2; exit 0; }
  if [[ $choice == sample ]]; then
    export VNROBO_DEVICE_TOKEN VNROBO_ROBOT_ID="$robot_id"
    exec .venv-vnrobo/bin/python -I -c '
from vnrobo_agent import VnRoboAgent
agent = VnRoboAgent()
if not agent.send_heartbeat(battery=75):
    raise SystemExit("Battery unconfirmed. Check Fleet before retrying.")
print("Fleet confirmed simulated battery 75% for robot", agent.robot_id)
'
  fi
  [ "$choice" = start ] || exit 0
  printf '%s\n' 'Next heartbeat in 60 seconds. Press Ctrl+C to stop.' >&2
  sleep 60 || exit 1
  export VNROBO_DEVICE_TOKEN
  exec "$agent" start --robot-id="$robot_id" --interval=60
)
```

For robot 42, expect `Heartbeat confirmed for robot 42.` Open the link printed after confirmation to check the latest heartbeat time for that robot. If you are still on the setup page, select **Check heartbeat**. The token entered above leaves scope when the subshell exits.

| Result | What to check |
| --- | --- |
| HTTP 401 or 403 | Match the token to the robot and workspace and check its expiry. |
| HTTP 429 | Wait before trying again. |
| Timeout or unconfirmed heartbeat | Check Fleet before retrying. A lost response can hide a successful write. |
| Import or version mismatch | Leave the source checkout and use the virtual environment created above. |

## 3. Keep reporting

After a successful ping, the terminal waits up to 30 seconds for your choice. Pressing Enter, waiting or running with piped input ends the test after one heartbeat.

**See a battery reading in Fleet.** Only on a dedicated test robot, type `sample` and press Enter to send another heartbeat with a simulated 75% battery level and exit. Follow the terminal link or find the robot in the [robot list](https://app.vnrobo.com/en/dashboard/robots). Reload the detail page if it was already open. Expect 75% unless a newer reading arrived. The next heartbeat without a battery reading clears the current level.

To keep the same test robot online, type `start` and press Enter at that prompt. Leave the terminal open. The next heartbeat goes out after 60 seconds, then once a minute. Reload the robot details to check that the timestamp advances. Stop with Ctrl+C. Use one sender per robot. For ROS 2, [run six local Humble tests and connect a test robot](TRIAL.md#ros-2-humble).

## 4. Run the examples with the installed wheel

Download [basic_usage.py](examples/basic_usage.py) next to the virtual environment. In the second block above, replace only `"$agent" ping --robot-id="$robot_id"` with `VNROBO_ROBOT_ID="$robot_id" .venv-vnrobo/bin/python basic_usage.py` and press Enter at the reporting prompt. This sends one heartbeat for the test robot.

For [ros2_heartbeat.py](examples/ros2_heartbeat.py), source ROS 2 Humble and use the system Python with `python3 -m venv --system-site-packages .venv-vnrobo` in step 1. Set `VNROBO_DEVICE_TOKEN` via your secret manager and `VNROBO_ROBOT_ID` to the numeric test robot ID. Run `.venv-vnrobo/bin/python ros2_heartbeat.py` as the only sender. It sends a heartbeat every 30 seconds. Each heartbeat includes the latest valid `/battery` sample at most once, within one interval of its ROS timestamp. Use the same ROS clock as the publisher. For a zero timestamp the node uses receipt time. If no fresh reading arrives, Fleet clears the current battery level while the node keeps reporting online. Location is off by default. Only add `--ros-args -p fix_topic:=/fix` to share recent geographic fixes from a NavSatFix topic.

## Testing the 0.2.0 source candidate

For development only, install this checkout with `python3 -m pip install .` in a separate virtual environment. From the repository root, run `python3 -I examples/local_trial.py` in that environment. The receiver on 127.0.0.1 must confirm both simulated readings (75% and 74%). This step needs no robot, account or token and creates no Fleet records.

With this candidate, you can also copy a robot setup or details URL into `VNROBO_ROBOT_ID` or pass it as `--robot-id`. For example, `https://app.vnrobo.com/en/onboarding/robot?robot=42` identifies robot 42. Only the number is used. A confirmed `vnrobo-agent ping` on the default service prints a link to that robot. The published 0.1.2 wheel still needs the number.

For a live integration, use a test robot with its numeric ID in `VNROBO_ROBOT_ID` and a token supplied through your secret manager in `VNROBO_DEVICE_TOKEN`. The client retries connection timeouts only. If a response is lost or the server returns an error, check Fleet before sending another reading.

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

Accepted statuses are `online`, `offline` and `error`. Battery is a percentage from 0 to 100, rounded to the nearest whole number with ties rounded up. Additional JSON-serializable data goes in `payload`. Call `agent.start()` and `agent.stop()` to send periodic status-only heartbeats from an existing program.

## Migrating from 0.1

- Replace `api_key`, `--api-key` and `VNROBO_API_KEY` with a per-robot token. Python accepts `device_token` or `VNROBO_DEVICE_TOKEN`. The CLI reads `VNROBO_DEVICE_TOKEN`.
- Replace a robot name or serial number with its numeric dashboard ID. The SDK posts to `/api/robots/{id}/heartbeat`. For a self-hosted service, pass its origin as `base_url` in Python or `--base-url` in the CLI.
- Replace the `metadata` argument with `payload` and map custom statuses to the three accepted values.

See the [developer documentation](https://vnrobo.com/en/docs) for the REST API and additional examples.

## License

[MIT](LICENSE)
