import runpy
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / "examples" / "local_trial.py"


class OfflineAnalysis(unittest.TestCase):
    def analyze(self, data, *extra):
        # Use the documented isolated interpreter without site packages.
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "private.csv"
            path.write_bytes(data)
            return subprocess.run(
                [sys.executable, "-I", "-S", str(SCRIPT), "--analyze", str(path), *extra],
                check=False, cwd=tmp, capture_output=True, encoding="utf-8", timeout=10,
            )

    def test_standalone_summary(self):
        result = self.analyze(b"batteryLevel\n20\n10\n9\n45\n0\n")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("critical=2 | warning=1 | normal=2", result.stdout)
        self.assertIn("2–3 | min=9% | recovery / phục hồi=4", result.stdout)
        self.assertIn("5 | min=0% | recovery / phục hồi=none yet", result.stdout)
        self.assertNotIn("confirmed", result.stdout)

    def test_invalid_final_row_has_no_partial_output(self):
        result = self.analyze(b"batteryLevel\n0\nprivate-value\n")
        self.assertEqual(result.returncode, 2)
        self.assertIn("Dòng 3", result.stderr)
        self.assertNotIn("private", result.stderr)
        self.assertEqual(result.stdout, "")

    def test_analysis_never_creates_a_socket(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "battery.csv"
            path.write_bytes(b"batteryLevel\n19\n20\n")
            trial = runpy.run_path(str(SCRIPT))["trial"]
            with patch("socket.socket", side_effect=AssertionError("unexpected socket")), patch("builtins.print"):
                self.assertEqual(trial(path, analyze=True), 0)

    def test_cannot_mix_receiver_and_analysis(self):
        result = self.analyze(b"batteryLevel\n30\n", "--csv", "other.csv")
        self.assertEqual(result.returncode, 2)
        self.assertIn("--csv", result.stderr)
        self.assertEqual(result.stdout, "")
