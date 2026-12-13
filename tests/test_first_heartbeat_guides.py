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
