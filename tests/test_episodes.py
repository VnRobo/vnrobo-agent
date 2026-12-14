import runpy
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "examples" / "local_trial.py"


class Episodes(unittest.TestCase):
    def check(self, readings, expected):
        episodes = runpy.run_path(str(SCRIPT))["episodes"]
        self.assertEqual(list(episodes(readings)), expected)

    def test_recovery_and_unfinished_episode(self):
        self.check([20, 10, 9, 45, 19], [(2, 3, 9, 4), (5, 5, 19, None)])

    def test_adjacent_low_readings_stay_together(self):
        self.check([20, 10, 9, 19, 19], [(2, 5, 9, None)])
        self.check([0] * 200, [(1, 200, 0, None)])

    def test_recovery_at_threshold(self):
        self.check([20, 100], [])
        self.check([19, 20, 0, 20], [(1, 1, 19, 2), (3, 3, 0, 4)])
