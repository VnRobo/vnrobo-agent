"""Run the two copyable Bash snippets with a fake CLI and no network."""
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(shutil.which("bash"), "Linux setup guides require Bash")
class GuideTests(unittest.TestCase):
    def test_first_heartbeat(self):
        for filename in ("README.md", "BAT-DAU.md"):
            text = (ROOT / filename).read_text(encoding="utf-8")
            _, ping = re.findall(r"^```bash\n([\s\S]*?)^```", text, re.MULTILINE)
            with tempfile.TemporaryDirectory() as tmp:
                cli = Path(tmp) / ".venv-vnrobo/bin/vnrobo-agent"
                cli.parent.mkdir(parents=True)
                cli.write_text("""#!/bin/bash
if [[ $1 == --version ]]; then echo "vnrobo-agent $VERSION"; exit 0; fi
touch called
[[ $* == "ping --robot-id=$EXPECTED_ID" && $VNROBO_DEVICE_TOKEN == fixture ]] || exit 10
[[ -z $VNROBO_ORG_ID && -z $VNROBO_ROBOT_ID ]] || exit 11
exit "$RESULT"
""")
                cli.chmod(0o700)
                called = Path(tmp) / "called"
                for version, robot, token, result, expected, send in [
                    ("0.1.0", "42", "fixture", 0, 1, False),
                    ("0.1.2", "2147483648", "fixture", 0, 2, False),
                    ("0.1.2", "42", "", 0, 1, False),
                    ("0.1.2", "https://app.vnrobo.com/onboarding/robot?robot=42", "fixture", 0, 0, True),
                    ("0.1.2", "https://app.vnrobo.com/en/onboarding/robot?robot=42", "fixture", 0, 0, True),
                    ("0.1.2", "https://app.vnrobo.com/dashboard/robots/42", "fixture", 0, 0, True),
                    ("0.1.2", "https://app.vnrobo.com/en/dashboard/robots/42", "fixture", 0, 0, True),
                    *[("0.1.2", url, "", 0, 2, False) for url in (
                        "https://app.vnrobo.com/onboarding/robot",
                        "https://app.vnrobo.com/onboarding/robot?robot=42&robot=9",
                        "https://app.vnrobo.com/onboarding/robot?robot=2147483648",
                        "https://app.vnrobo.com/dashboard/robots/0",
                        "https://app.vnrobo.com/dashboard/robots/042",
                        "https://app.vnrobo.com/dashboard/robots/42/edit",
                        "https://example.com/dashboard/robots/42",
                        "https://app.vnrobo.com.example.com/dashboard/robots/42",
                        "http://app.vnrobo.com/dashboard/robots/42",
                    )],
                    ("0.1.2", "42", "fixture", 1, 1, True),
                    ("0.1.2", "42", "fixture", 0, 0, True),
                    ("0.1.2", "901", "fixture", 0, 0, True),
                ]:
                    with self.subTest(guide=filename, version=version, robot=robot, expected=expected):
                        called.unlink(missing_ok=True)
                        robot_id = "901" if robot == "901" else "42"
                        proc = subprocess.run(
                            ["bash", "-c", ping], cwd=tmp, timeout=5, check=False,
                            env={
                                "PATH": os.defpath,
                                "VERSION": version,
                                "EXPECTED_ID": robot_id,
                                "RESULT": str(result),
                                "VNROBO_ORG_ID": "stale",
                                "VNROBO_ROBOT_ID": "27",
                                "VNROBO_DEVICE_TOKEN": "old",
                            },
                            input=f"{robot}\n{token}\n", text=True, capture_output=True,
                        )
                        self.assertEqual(proc.returncode, expected)
                        self.assertEqual(called.exists(), send)
                        self.assertNotIn("fixture", proc.stdout + proc.stderr)
                        prefix = "/en" if filename == "README.md" else ""
                        detail = f"https://app.vnrobo.com{prefix}/dashboard/robots/{robot_id}"
                        links = re.findall(r"https?://\S+", proc.stderr)
                        self.assertEqual(links, [detail] if expected == 0 else [])
                        self.assertNotIn("https://", proc.stdout)

    @unittest.skipUnless(os.name == "posix", "Needs a pseudo-terminal")
    def test_reporting_requires_confirmation_and_a_terminal(self):
        import pty

        for filename in ("README.md", "BAT-DAU.md"):
            text = (ROOT / filename).read_text(encoding="utf-8")
            _, block = re.findall(r"^```bash\n([\s\S]*?)^```", text, re.MULTILINE)
            with tempfile.TemporaryDirectory() as tmp:
                cli = Path(tmp) / ".venv-vnrobo/bin/vnrobo-agent"
                cli.parent.mkdir(parents=True)
                cli.write_text("""#!/bin/bash
if [[ $1 == --version ]]; then echo 'vnrobo-agent 0.1.2'; exit 0; fi
[[ $VNROBO_DEVICE_TOKEN == fixture ]] || exit 10
[[ -z $VNROBO_ORG_ID && -z $VNROBO_ROBOT_ID ]] || exit 11
echo "$*"
if [[ $1 == ping ]]; then exit "$RESULT"; fi
""")
                cli.chmod(0o700)
                # Record the delay without waiting a minute or contacting Fleet.
                delay = Path(tmp) / "sleep"
                delay.write_text("""#!/bin/bash
[[ -z $VNROBO_DEVICE_TOKEN ]] || exit 12
echo "wait $*"
""")
                delay.chmod(0o700)
                ping = ["ping --robot-id=42"]
                repeat = ping + ["wait 60", "start --robot-id=42 --interval=60"]
                for terminal, choice, result, expected in [
                    (True, "start", 0, repeat),
                    (False, "sample", 0, ping),
                    (True, "sample", 1, ping),
                    (True, "Sample", 0, ping),
                    (True, "", 0, ping),
                    (True, "yes", 0, ping),
                    (False, "start", 0, ping),
                    (True, "start", 1, ping),
                ]:
                    with self.subTest(guide=filename, terminal=terminal, choice=choice, result=result):
                        master, slave = pty.openpty()
                        try:
                            data = f"42\nfixture\n{choice}\n".encode()
                            if terminal:
                                os.write(master, data)
                            proc = subprocess.run(
                                ["bash", "-c", block], cwd=tmp, timeout=5, check=False,
                                stdin=slave if terminal else None,
                                input=None if terminal else data,
                                stdout=subprocess.PIPE, stderr=slave,
                                env={"PATH": tmp + ":" + os.defpath, "RESULT": str(result)},
                            )
                        finally:
                            os.close(slave)
                            os.close(master)
                        self.assertEqual(proc.returncode, result)
                        self.assertEqual(proc.stdout.decode().strip().splitlines(), expected)

    @unittest.skipUnless(os.name == "posix", "Needs a pseudo-terminal")
    def test_sample_reports_battery_only_after_ping(self):
        import pty
        import sys

        for filename in ("README.md", "BAT-DAU.md"):
            text = (ROOT / filename).read_text(encoding="utf-8")
            _, block = re.findall(r"^```bash\n([\s\S]*?)^```", text, re.MULTILINE)
            with tempfile.TemporaryDirectory() as tmp:
                cli = Path(tmp) / ".venv-vnrobo/bin/vnrobo-agent"
                cli.parent.mkdir(parents=True)
                cli.write_text("""#!/bin/bash
if [[ $1 == --version ]]; then echo 'vnrobo-agent 0.1.2'; exit 0; fi
[[ $* == 'ping --robot-id=42' ]] || exit 11
echo ping >calls
""")
                cli.chmod(0o700)
                python = cli.with_name("python")
                python.write_text(f"""#!{sys.executable}
import os, sys, types
from pathlib import Path

assert sys.argv[1:3] == ["-I", "-c"]
assert os.environ["VNROBO_DEVICE_TOKEN"] == "fixture"
assert not os.getenv("VNROBO_ORG_ID")
class Agent:
    robot_id = os.environ["VNROBO_ROBOT_ID"]
    def send_heartbeat(self, *, battery):
        with Path("calls").open("a") as log:
            print(self.robot_id, battery, file=log)
        return os.environ["ACCEPT"] == "yes"

sys.modules["vnrobo_agent"] = types.SimpleNamespace(VnRoboAgent=Agent)
exec(sys.argv[3])
""")
                python.chmod(0o700)
                for accepted in (True, False):
                    master, slave = pty.openpty()
                    try:
                        os.write(master, b"https://app.vnrobo.com/dashboard/robots/42\nfixture\nsample\n")
                        proc = subprocess.run(
                            ["bash", "-c", block], check=False, cwd=tmp, timeout=5,
                            stdin=slave, stdout=subprocess.PIPE, stderr=slave,
                            env={"PATH": os.defpath, "ACCEPT": "yes" if accepted else "no",
                                 "VNROBO_ORG_ID": "old", "VNROBO_ROBOT_ID": "3"},
                        )
                    finally:
                        os.close(slave)
                        os.close(master)
                    self.assertEqual(proc.returncode, 0 if accepted else 1)
                    self.assertEqual((Path(tmp) / "calls").read_text().splitlines(), ["ping", "42 75"])
                    self.assertEqual(b"75%" in proc.stdout, accepted)
                    self.assertNotIn(b"fixture", proc.stdout)
