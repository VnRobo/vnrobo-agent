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
[[ $* == 'ping --robot-id=42' && $VNROBO_DEVICE_TOKEN == fixture ]] || exit 10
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
                ]:
                    with self.subTest(guide=filename, version=version, robot=robot, expected=expected):
                        called.unlink(missing_ok=True)
                        proc = subprocess.run(
                            ["bash", "-c", ping], cwd=tmp, timeout=5, check=False,
                            env={
                                "PATH": os.defpath,
                                "VERSION": version,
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
