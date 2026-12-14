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
        self.assertIn("https://app.vnrobo.com/downloads/vnrobo-ros2-humble-2.zip", trial)
        self.assertIn("e3c34c3400a5feadc2b70e0c689ce7a4dfdd4c2eb33913138c8e35d2f475a99c", trial)
        self.assertLess(trial.index("sha256sum -c -"), trial.index("unzip -q"))
        self.assertIn("ROS_LOCALHOST_ONLY=1 ROS_DOMAIN_ID=104", trial)
        for name in ("examples/ros2_heartbeat.py", "tests/ros2_loopback.py"):
            digest = hashlib.sha256((Path(__file__).resolve().parents[1] / name).read_bytes()).hexdigest()
            self.assertIn(f"{digest} checked/{name} | sha256sum -c -", trial)
            self.assertLess(trial.index(digest), trial.index("python checked/tests"))
        self.assertLess(BLOCKS[1].index("checked/examples/ros2_heartbeat.py"), BLOCKS[1].index("read -rp"))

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
