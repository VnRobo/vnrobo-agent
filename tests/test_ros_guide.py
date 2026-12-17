"""Exercise the public ROS handoff without ROS, credentials or outbound requests."""
import hashlib
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

GUIDE = (Path(__file__).resolve().parents[1] / "TRIAL.md").read_text(encoding="utf-8")
BLOCKS = re.findall(r"^```bash\n([\s\S]*?)^```", GUIDE.split("## ROS 2 Humble")[1], re.MULTILINE)


@unittest.skipUnless(shutil.which("bash") and shutil.which("sha256sum"), "Requires Linux guide tools")
class RosGuide(unittest.TestCase):
    def test_verified_download(self):
        trial = BLOCKS[0]
        self.assertNotIn(".zip", trial)
        self.assertIn("ROS_LOCALHOST_ONLY=1 ROS_DOMAIN_ID=104", trial)
        self.assertIn('https://app.vnrobo.com/downloads/$file', trial)
        self.assertIn("file=vnrobo_agent-0.1.2-py3-none-any.whl", trial)
        self.assertIn("9ece2286c500f144629ccb0f6949b297e2b3ae65d7c7bbe21af5a8177d459ca4  vnrobo_agent-0.1.2-py3-none-any.whl", trial)
        check = trial.index("sha256sum -c SHA256SUMS")
        self.assertLess(trial.rindex("curl "), check)
        self.assertLess(check, trial.index("pip install"))
        self.assertLess(check, trial.index("python checked/tests"))
        for name in ("examples/ros2_heartbeat.py", "tests/ros2_loopback.py"):
            digest = hashlib.sha256((Path(__file__).resolve().parents[1] / name).read_bytes()).hexdigest()
            self.assertLess(trial.index(f"{digest}  checked/{name}"), check)
        self.assertLess(BLOCKS[1].index("checked/examples/ros2_heartbeat.py"), BLOCKS[1].index("read -rp"))

    def test_damaged_download_stops_before_install(self):
        with tempfile.TemporaryDirectory() as tmp:
            curl = Path(tmp) / "curl"
            curl.write_text('#!/bin/bash\nprintf damaged > "$4"\n')
            curl.chmod(0o700)
            trial = BLOCKS[0].replace("source /opt/ros/humble/setup.bash", "touch started")
            result = subprocess.run(
                ["bash", "-c", trial], check=False, cwd=tmp, capture_output=True, timeout=5,
                env={"PATH": tmp + os.pathsep + os.defpath, "LC_ALL": "C"},
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(result.stdout.count(b": FAILED"), 3)
            self.assertFalse((Path(tmp) / "fleet-test/started").exists())

    def test_connect_after_trial(self):
        _, connect = BLOCKS
        with tempfile.TemporaryDirectory() as tmp:
            kit = Path(tmp) / "fleet-test"
            python = kit / ".venv/bin/python"
            python.parent.mkdir(parents=True)
            python.write_text("""#!/bin/bash
touch called
[[ $1 == checked/examples/ros2_heartbeat.py && $# == 4 && $ROS_DISTRO == humble ]] || exit 10
[[ $2 == --ros-args && $3 == -r && $4 == "/battery:=$EXPECTED_TOPIC" ]] || exit 12
[[ $VNROBO_DEVICE_TOKEN == synthetic && $VNROBO_ROBOT_ID == 42 && -z $VNROBO_ORG_ID ]] || exit 11
""")
            python.chmod(0o700)
            (kit / "setup.bash").write_text("export ROS_DISTRO=humble\n")
            connect = connect.replace("/opt/ros/humble/setup.bash", "./setup.bash")
            (kit / "SHA256SUMS").write_text(subprocess.check_output(
                ["sha256sum", "setup.bash"], cwd=kit, text=True,
            ))
            sender = kit / "checked/examples/ros2_heartbeat.py"
            sender.parent.mkdir(parents=True)
            source = Path(__file__).resolve().parents[1] / "examples/ros2_heartbeat.py"
            for robot, token, ok, tamper, topic in [
                ("42", "synthetic", False, "sender", "/battery"),
                ("42", "synthetic", True, False, "/amr_02/battery"),
                ("42", "synthetic", False, False, "battery"),
                ("42", "synthetic", False, False, "/a//battery"),
                ("42", "synthetic", False, False, "/a/*"),
                ("42", "synthetic", True, False, "/battery"),
                ("https://app.vnrobo.com/en/onboarding/robot?robot=42", "synthetic", True, False, "/battery"),
                ("https://app.vnrobo.com/dashboard/robots/42", "synthetic", True, False, "/battery"),
                ("https://example.org/dashboard/robots/42", "synthetic", False, False, "/battery"),
                ("2147483648", "synthetic", False, False, "/battery"),
                ("0", "synthetic", False, False, "/battery"),
                ("42", "", False, False, "/battery"),
                ("42", "synthetic", False, True, "/battery"),
            ]:
                with self.subTest(robot=robot, ok=ok, topic=topic):
                    command = connect.replace("battery_topic=/battery", f"battery_topic={topic}")
                    shutil.copyfile(source, sender)
                    if tamper == "sender":
                        sender.write_text("changed")
                    elif tamper:
                        (kit / "setup.bash").write_text("exit 0\n")
                    called = kit / "called"
                    called.unlink(missing_ok=True)
                    result = subprocess.run(
                        ["bash", "-x", "-c", command], cwd=tmp, text=True, timeout=5, check=False,
                        env={"PATH": os.defpath, "EXPECTED_TOPIC": topic,
                             "VNROBO_ORG_ID": "old", "VNROBO_DEVICE_TOKEN": "old"},
                        input=f"{robot}\n{token}\n", capture_output=True,
                    )
                    self.assertEqual(result.returncode == 0, ok)
                    self.assertEqual(called.exists(), ok)
                    self.assertNotIn("synthetic", result.stdout + result.stderr)
