"""Save a bounded series of ROS 2 BatteryState readings locally for Fleet's CSV tools."""

import argparse
import math
import os
import sys
import tempfile
import time
from pathlib import Path


class AmbiguousSource(Exception):
    """The ROS graph or battery metadata cannot identify one stable source."""


class BatterySource:
    def __init__(self):
        self.publisher = None
        self.labels = None

    def check(self, publishers, msg):
        # Humble does not pass a publisher ID to this subscription callback.
        # Check the visible endpoints and battery labels on every message.
        if len(publishers) != 1 or publishers[0].topic_type != "sensor_msgs/msg/BatteryState":
            raise AmbiguousSource
        gid = bytes(publishers[0].endpoint_gid)
        if not any(gid) or (self.publisher is not None and gid != self.publisher):
            raise AmbiguousSource
        self.publisher = gid
        # An empty slot can have blank metadata. Keep the last present pack's
        # identity across gaps, just as the heartbeat sender does.
        if not msg.present:
            return
        labels = (msg.serial_number, msg.location, msg.header.frame_id)
        if self.labels is not None and labels != self.labels:
            raise AmbiguousSource
        self.labels = labels


class Capture:
    def __init__(self, count, max_age):
        self.count = count
        self.max_age_ns = max_age * 1_000_000_000
        self.last_stamp = 0
        self.values = []
        self.rejections = {}

    @property
    def skipped(self):
        return sum(self.rejections.values())

    def diagnostics(self):
        if self.skipped:
            return "Skipped by reason: " + ", ".join(
                f"{key}={count}" for key, count in sorted(self.rejections.items())
            )
        if not self.values:
            return "No messages received. Check the topic, ROS domain and publisher."
        return ""

    def receive(self, msg, now_ns):
        if len(self.values) >= self.count:
            return
        stamp = msg.header.stamp
        measured = stamp.sec * 1_000_000_000 + stamp.nanosec
        # Zero stamps use arrival order. For stamped samples, ignore repeats,
        # clock mismatches and old readings, including messages from a backlog.
        # Attribute each skipped sample to just the first failed check.
        if not msg.present:
            reason = "not_present"
        elif math.isnan(msg.percentage):
            reason = "unmeasured"
        elif not 0 <= msg.percentage <= 1:
            reason = "outside_0_to_1"
        elif measured and measured <= self.last_stamp:
            reason = "non_increasing_stamp"
        elif measured and measured > now_ns:
            reason = "future_stamp"
        elif measured and now_ns - measured > self.max_age_ns:
            reason = "too_old"
        else:
            reason = None
        if reason:
            self.rejections[reason] = self.rejections.get(reason, 0) + 1
            return
        # Match the SDK's fraction-to-percent conversion and Fleet's Math.round.
        self.values.append(math.floor(msg.percentage * 100 + 0.5))
        if measured:
            self.last_stamp = measured

    def save(self, path):
        if len(self.values) != self.count:
            raise ValueError("Incomplete capture")
        with tempfile.NamedTemporaryFile(mode="w", encoding="ascii", dir=path.parent) as pending:
            pending.write("batteryLevel\n")
            pending.writelines(f"{value}\n" for value in self.values)
            pending.flush()
            os.fsync(pending.fileno())
            # Publish the complete private file only if the name is still unused.
            os.link(pending.name, path)


def options(args):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New CSV file")
    parser.add_argument("--topic", default="/battery", help="One battery's BatteryState topic")
    parser.add_argument("--count", type=int, default=10, help="Number of readings (1–200)")
    parser.add_argument("--timeout", type=int, default=60, help="Wait up to this many seconds")
    parser.add_argument("--max-age", type=int, default=30, help="Maximum sample age in seconds")
    opt = parser.parse_args(args)
    if not 1 <= opt.count <= 200 or not 1 <= opt.timeout <= 3600 or not 1 <= opt.max_age <= 3600:
        parser.error("Choose 1–200 readings and 1–3600 seconds for each time limit.")
    if opt.output.exists() or opt.output.is_symlink() or not opt.output.parent.is_dir():
        parser.error("Choose a new filename in an existing directory.")
    return opt


def main(args):
    opt = options(args)
    try:
        import rclpy
        from rclpy.qos import qos_profile_sensor_data
        from sensor_msgs.msg import BatteryState
    except ImportError:
        sys.exit("Source ROS 2 Humble and use its system Python with sensor_msgs installed.")

    source = BatterySource()
    samples = Capture(opt.count, opt.max_age)
    rclpy.init(args=[])
    node = rclpy.create_node("vnrobo_battery_csv")
    try:
        def receive(msg):
            source.check(node.get_publishers_info_by_topic(opt.topic), msg)
            samples.receive(msg, node.get_clock().now().nanoseconds)

        node.create_subscription(BatteryState, opt.topic, receive, qos_profile_sensor_data)
        print(f"Waiting for {opt.count} readings on {opt.topic} (up to {opt.timeout}s)...", file=sys.stderr)
        deadline = time.monotonic() + opt.timeout
        while len(samples.values) < opt.count:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                print(f"Timed out. Accepted {len(samples.values)}/{opt.count}, skipped {samples.skipped}. "
                      "No CSV saved.", file=sys.stderr)
                if details := samples.diagnostics():
                    print(details, file=sys.stderr)
                return 1
            rclpy.spin_once(node, timeout_sec=min(remaining, 0.5))
        samples.save(opt.output)
        print(f"Saved {opt.count} readings. Skipped {samples.skipped}.")
        if samples.skipped:
            print(samples.diagnostics(), file=sys.stderr)
        return 0
    except AmbiguousSource:
        print("Cannot verify a single battery. Use one dedicated topic with one stable publisher "
              "and consistent battery labels. No CSV saved.", file=sys.stderr)
        return 1
    except ValueError:
        sys.exit("Check the ROS topic name. No CSV saved.")
    except OSError:
        sys.exit("Cannot create a new CSV here. Check permissions and choose an unused filename.")
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
