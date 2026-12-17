import io
import runpy
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
exporter = runpy.run_path(str(EXAMPLES / "ros2_battery_csv.py"))
Capture = exporter["Capture"]


def reading(fraction, sec=0, present=True):
    stamp = SimpleNamespace(sec=sec, nanosec=0)
    return SimpleNamespace(header=SimpleNamespace(stamp=stamp), percentage=fraction, present=present)


class BatteryCSV(unittest.TestCase):
    def test_requires_one_stable_battery_source(self):
        endpoint = SimpleNamespace(topic_type="sensor_msgs/msg/BatteryState", endpoint_gid=[1, 2])
        msg = SimpleNamespace(present=True, serial_number="private", location="left", header=SimpleNamespace(frame_id="pack"))
        source = exporter["BatterySource"]()
        source.check([endpoint], msg)
        source.check([endpoint], msg)
        for publishers in ([], [endpoint, endpoint]):
            with self.assertRaises(exporter["AmbiguousSource"]):
                source.check(publishers, msg)
        for obj, field, value in [(endpoint, "endpoint_gid", [0, 0]), (endpoint, "endpoint_gid", [3, 4]),
                                  (endpoint, "topic_type", "other"), (msg, "serial_number", "replacement"),
                                  (msg, "location", "right"), (msg.header, "frame_id", "")]:
            with self.subTest(field=field), patch.object(obj, field, value):
                with self.assertRaises(exporter["AmbiguousSource"]) as err:
                    source.check([endpoint], msg)
                self.assertNotIn("private", str(err.exception))

    def test_absence_does_not_set_or_reset_pack_labels(self):
        endpoint = SimpleNamespace(topic_type="sensor_msgs/msg/BatteryState", endpoint_gid=[1, 2])
        empty = SimpleNamespace(present=False, serial_number="", location="", header=SimpleNamespace(frame_id=""))
        pack = SimpleNamespace(present=True, serial_number="a", location="left", header=SimpleNamespace(frame_id="pack"))
        source = exporter["BatterySource"]()
        for msg in (empty, pack, empty, pack, empty):
            source.check([endpoint], msg)
        with patch.object(pack, "serial_number", "b"), self.assertRaises(exporter["AmbiguousSource"]):
            source.check([endpoint], pack)

    def test_publisher_must_stay_unique_even_during_absence(self):
        first = SimpleNamespace(topic_type="sensor_msgs/msg/BatteryState", endpoint_gid=[1])
        other = SimpleNamespace(topic_type="sensor_msgs/msg/BatteryState", endpoint_gid=[2])
        empty = SimpleNamespace(present=False, serial_number="", location="", header=SimpleNamespace(frame_id=""))
        source = exporter["BatterySource"]()
        source.check([first], empty)
        for publishers in ([], [first, other], [other]):
            with self.assertRaises(exporter["AmbiguousSource"]):
                source.check(publishers, empty)

    def test_fraction_and_rounding(self):
        capture = Capture(101, 1)
        for value in range(101):
            capture.receive(reading(value / 100), 0)
        capture.receive(reading(0), 0)
        self.assertEqual(capture.values, list(range(101)))
        half = Capture(1, 1)
        half.receive(reading(0.125), 0)
        self.assertEqual(half.values, [13])

    def test_invalid_readings_and_stamp_boundaries(self):
        capture = Capture(5, 10)
        for msg in [reading(float("nan")), reading(float("inf")), reading(-0.1), reading(75),
                    reading(0, present=False), reading(0, 9), reading(0, 21), reading(0.5, 10),
                    reading(0.8, 15), reading(0.6), reading(1, 15), reading(1, 14), reading(1, 20)]:
            capture.receive(msg, 20_000_000_000)
        self.assertEqual(capture.values, [50, 80, 60, 100])
        self.assertEqual(capture.skipped, 9)
        self.assertEqual(capture.rejections, {
            "not_present": 1, "outside_0_to_1": 3, "unmeasured": 1,
            "too_old": 1, "future_stamp": 1, "non_increasing_stamp": 2,
        })

    def test_one_reason_per_reading_and_no_values_in_diagnostics(self):
        capture = Capture(1, 1)
        self.assertIn("No messages received", capture.diagnostics())
        capture.receive(reading(float("nan"), 12345, present=False), 0)
        capture.receive(reading(75, 12345), 0)
        capture.receive(reading(0.75, 12345), 0)
        capture.receive(reading(0.75, 12345), 0)
        capture.receive(reading(0.75), 0)
        capture.receive(reading(75), 0)  # Ignore late callbacks after completion.
        self.assertEqual(capture.values, [75])
        self.assertEqual(capture.skipped, 4)
        self.assertEqual(capture.diagnostics(),
                         "Skipped by reason: future_stamp=2, not_present=1, outside_0_to_1=1")

    def test_partial_valid_capture_is_not_a_silent_topic(self):
        capture = Capture(2, 1)
        capture.receive(reading(0), 0)
        self.assertEqual(capture.diagnostics(), "")

    def test_publish_only_complete_without_replacing_anything(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "battery.csv"
            capture = Capture(1, 30)
            with self.assertRaises(ValueError):
                capture.save(path)
            self.assertFalse(path.exists())
            capture.receive(reading(0.09), 0)
            capture.save(path)
            self.assertEqual(path.read_bytes(), b"batteryLevel\n9\n")
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            path.write_text("existing")
            with self.assertRaises(FileExistsError):
                capture.save(path)
            self.assertEqual(path.read_text(), "existing")
            self.assertEqual(list(path.parent.iterdir()), [path])

    def test_reject_invalid_bounds_before_ros(self):
        for flag, value in [("--count", 0), ("--count", 201), ("--timeout", -1), ("--max-age", 3601)]:
            with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as result:
                exporter["main"](["unused.csv", flag, str(value)])
            self.assertEqual(result.exception.code, 2)
