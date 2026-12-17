"""Run only in an isolated ROS domain. Publishes synthetic BatteryState messages."""

import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import rclpy
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import BatteryState

SCRIPT = Path(__file__).resolve().parents[1] / "examples" / "ros2_battery_csv.py"


def main():
    if os.environ.get("ROS_LOCALHOST_ONLY") != "1" or not os.environ.get("ROS_DOMAIN_ID"):
        sys.exit("Use a disposable, localhost-only ROS domain.")
    rclpy.init()
    node = rclpy.create_node("battery_csv_fixture")
    topic = "/vnrobo_csv_fixture/battery"
    publisher = node.create_publisher(BatteryState, topic, qos_profile_sensor_data)
    try:
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "readings.csv"
            cmd = [sys.executable, str(SCRIPT), str(target), "--topic", topic]
            empty = subprocess.run(cmd + ["--timeout", "1"], check=False, capture_output=True, timeout=10)
            assert empty.returncode == 1 and b"Timed out" in empty.stderr and not target.exists()
            assert b"No messages received" in empty.stderr
            with subprocess.Popen(cmd + ["--count", "2", "--timeout", "3"],
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) as child:
                end = time.monotonic() + 2
                while not publisher.get_subscription_count():
                    assert time.monotonic() < end and child.poll() is None
                    time.sleep(0.05)
                time.sleep(0.4)
                publisher.publish(BatteryState(percentage=75.0, present=True, serial_number="fixture-only"))
                out, err = child.communicate(timeout=8)
                assert child.returncode == 1 and not out and not target.exists(), err
                assert "outside_0_to_1=1" in err and "fixture-only" not in err, err
            with subprocess.Popen(cmd + ["--count", "7", "--timeout", "12"],
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) as child:
                end = time.monotonic() + 8
                while publisher.get_subscription_count() == 0:
                    assert time.monotonic() < end and child.poll() is None
                    time.sleep(0.05)
                time.sleep(0.4)
                for fraction, present in [(0.0, False), (float("nan"), True), (75.0, True)] + [
                    (v, True) for v in (0.0, 0.09, 0.10, 0.125, 0.19, 0.20, 1.0)
                ]:
                    msg = BatteryState(percentage=fraction, present=present,
                                       serial_number="fixture-only" if present else "")
                    msg.header.stamp = node.get_clock().now().to_msg()
                    publisher.publish(msg)
                    time.sleep(0.08)
                output, err = child.communicate(timeout=15)
                assert "not_present=1, outside_0_to_1=1, unmeasured=1" in err, err
                assert "fixture-only" not in err
                assert child.returncode == 0 and "Skipped 3" in output, output
            expected = "batteryLevel\n0\n9\n10\n13\n19\n20\n100\n"
            assert target.read_text() == expected
            analysis = subprocess.run(
                [sys.executable, "-I", "-S", str(SCRIPT.with_name("local_trial.py")), "--analyze", str(target)],
                check=True, capture_output=True, text=True, timeout=10,
            )
            assert "critical=2 | warning=3 | normal=2" in analysis.stdout, analysis.stdout
            assert "1–5 | min=0% | recovery / phục hồi=6" in analysis.stdout, analysis.stdout
            refuse = subprocess.run(cmd, check=False, capture_output=True, timeout=5)
            assert refuse.returncode == 2 and target.read_text() == expected
            other = node.create_publisher(BatteryState, topic, qos_profile_sensor_data)
            mixed = Path(folder) / "mixed.csv"
            args = [sys.executable, str(SCRIPT), str(mixed), "--topic", topic, "--count", "2", "--timeout", "8"]
            with subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) as child:
                end = time.monotonic() + 6
                while not (publisher.get_subscription_count() and other.get_subscription_count()):
                    assert time.monotonic() < end and child.poll() is None
                    time.sleep(0.05)
                time.sleep(0.4)
                publisher.publish(BatteryState(percentage=0.75, present=True))
                other.publish(BatteryState(percentage=0.09, present=True))
                out, err = child.communicate(timeout=10)
                assert not mixed.exists(), mixed.read_text()
                assert child.returncode == 1 and "single battery" in err and not out, err
            print(expected, end="")
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
