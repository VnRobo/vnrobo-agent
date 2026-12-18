"""Optional live ROS 2 test. Run in an isolated ROS domain with the Agent installed."""

import json
import os
import runpy
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest.mock import patch

import rclpy
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import BatteryState, NavSatFix

from vnrobo_agent import VnRoboAgent, __version__


class Receiver(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.server.calls.append((self.path, self.headers.get("Authorization"), data))
        self.send_response(200)
        self.end_headers()
        self.wfile.write(json.dumps({"success": len(self.server.calls) not in self.server.unconfirmed}).encode())


class RosLoopback(unittest.TestCase):
    def setUp(self):
        self.server = HTTPServer(("127.0.0.1", 0), Receiver)
        self.server.calls = []
        self.server.unconfirmed = {1}
        self.addCleanup(self.server.server_close)
        worker = threading.Thread(target=self.server.serve_forever, args=(0.05,), daemon=True)
        worker.start()
        self.addCleanup(worker.join)
        self.addCleanup(self.server.shutdown)
        env = patch.dict(os.environ, VNROBO_ROBOT_ID="41", VNROBO_DEVICE_TOKEN="vnr_" + "x" * 43,
                         VNROBO_ORG_ID="", NO_PROXY="127.0.0.1", no_proxy="127.0.0.1")
        env.start()
        self.addCleanup(env.stop)
        example = Path(__file__).resolve().parents[1] / "examples/ros2_heartbeat.py"
        self.node_class = runpy.run_path(str(example))["VnRoboHeartbeatNode"]

    def start_node(self, *args):
        rclpy.init(args=["--ros-args", *args])
        self.addCleanup(rclpy.try_shutdown)
        real_init = VnRoboAgent.__init__
        url = f"http://127.0.0.1:{self.server.server_port}"

        def local_init(agent, **kwargs):
            real_init(agent, base_url=url, **kwargs)

        with patch.object(VnRoboAgent, "__init__", local_init):
            self.node = self.node_class()
        self.addCleanup(self.node.destroy_node)
        self.addCleanup(self.node.agent._session.close)

    def spin_until(self, ready):
        deadline = time.monotonic() + 8
        while not ready() and time.monotonic() < deadline:
            rclpy.spin_once(self.node, timeout_sec=0.05)
        self.assertTrue(ready())

    def test_quoted_id_without_location(self):
        self.start_node("-p", 'robot_id:="42"')
        self.assertEqual(self.node.count_subscribers("/fix"), 0)
        self.assertEqual(self.node.count_subscribers("/robot_pose"), 0)
        self.assertEqual(self.server.calls[0][0], "/api/robots/42/heartbeat")
        self.assertNotIn("latitude", self.server.calls[0][2])

    def test_battery_expiry_and_recovery(self):
        self.start_node("-p", "robot_id:=42")
        publisher = self.node.create_publisher(BatteryState, "/battery", qos_profile_sensor_data)
        self.spin_until(publisher.get_subscription_count)
        reading = BatteryState(present=True)
        reading.percentage = 0.5
        reading.header.stamp = self.node.get_clock().now().to_msg()
        reading.header.stamp.sec -= 31
        with patch.object(self.node, "get_logger") as logger:
            log = logger.return_value
            self.node._on_battery(reading)
            self.node._send_heartbeat()
            self.assertNotIn("batteryLevel", self.server.calls[-1][2])
            log.info.assert_called_once_with("Fleet confirmed the first heartbeat for robot 42")
            log.reset_mock()

            def fresh(level):
                reading.header.stamp = self.node.get_clock().now().to_msg()
                reading.percentage = level
                self.node._on_battery(reading)
                self.node._send_heartbeat()

            fresh(0.5)
            self.assertEqual(self.server.calls[-1][2]["batteryLevel"], 50)
            log.info.assert_called_once_with("Fleet confirmed a heartbeat with battery for robot 42")
            log.reset_mock()
            fresh(0.4)
            log.info.assert_not_called()
            self.server.unconfirmed.update({5, 6})
            self.node._send_heartbeat()
            fresh(0.25)
            log.info.assert_not_called()
            self.assertEqual(log.warning.call_count, 1)
            self.assertIn("unconfirmed", log.warning.call_args[0][0])
            log.reset_mock()

            self.node._send_heartbeat()
            log.info.assert_called_once_with("Fleet confirmations resumed for robot 42")
            log.warning.assert_called_once_with("Confirmed heartbeat without fresh battery for robot 42")
            log.reset_mock()
            self.node._send_heartbeat()
            log.warning.assert_not_called()
            fresh(0.0)
            self.assertEqual(self.server.calls[-1][2]["batteryLevel"], 0)
            log.info.assert_called_once_with("Fleet confirmed a heartbeat with battery for robot 42")
            self.assertEqual(len(self.server.calls), 9)

    def test_delayed_battery_cannot_hide_low_charge_or_replay_after_send(self):
        self.start_node()
        pub = self.node.create_publisher(BatteryState, "/battery", qos_profile_sensor_data)
        self.spin_until(pub.get_subscription_count)
        now = self.node.get_clock().now().to_msg()

        def report(seconds, level, present=True):
            reading = BatteryState(present=present, percentage=level)
            reading.header.stamp.sec = now.sec + seconds
            reading.header.stamp.nanosec = now.nanosec
            self.node._on_battery(reading)

        report(-5, 0.09)
        report(-6, 0.75)
        self.node._send_heartbeat()
        self.assertAlmostEqual(self.server.calls[-1][2]["batteryLevel"], 9, places=4)
        report(-5, 0.75)
        self.node._send_heartbeat()
        self.assertNotIn("batteryLevel", self.server.calls[-1][2])
        report(-4, 0.25)
        report(-3, 0.0, present=False)
        report(-4, 0.25)
        self.node._send_heartbeat()
        self.assertNotIn("batteryLevel", self.server.calls[-1][2])
        report(60, 0.75)
        report(-2, 0.0)
        report(-2, 0.75)
        self.node._send_heartbeat()
        self.assertEqual(self.server.calls[-1][2]["batteryLevel"], 0)
        self.node._on_battery(BatteryState(present=True, percentage=0.5))
        self.node._send_heartbeat()
        self.assertEqual(self.server.calls[-1][2]["batteryLevel"], 50)
        report(-1, 0.25)
        self.node._send_heartbeat()
        self.assertEqual(self.server.calls[-1][2]["batteryLevel"], 25)

    def test_battery_order_over_ros(self):
        self.start_node()
        pub = self.node.create_publisher(BatteryState, "/battery", qos_profile_sensor_data)
        self.spin_until(pub.get_subscription_count)
        reading = BatteryState(present=True, percentage=0.09)
        reading.header.stamp = self.node.get_clock().now().to_msg()
        reading.header.stamp.sec -= 2
        pub.publish(reading)
        self.spin_until(lambda: self.node.battery_sample is not None)
        with patch.object(self.node, "_single_publisher", wraps=self.node._single_publisher) as checked:
            reading.header.stamp.sec -= 1
            reading.percentage = 0.75
            pub.publish(reading)
            self.spin_until(lambda: checked.called)
        self.node._send_heartbeat()
        self.assertAlmostEqual(self.server.calls[-1][2]["batteryLevel"], 9, places=4)

    def test_second_source_invalidates_pending_battery_and_keeps_heartbeat(self):
        self.start_node()
        first = self.node.create_publisher(BatteryState, "/battery", qos_profile_sensor_data)
        self.spin_until(first.get_subscription_count)
        first.publish(BatteryState(present=True, percentage=0.75))
        self.spin_until(lambda: self.node.battery_sample is not None)
        other = self.node.create_publisher(BatteryState, "/battery", qos_profile_sensor_data)
        self.spin_until(other.get_subscription_count)
        self.node._send_heartbeat()
        self.assertEqual(len(self.server.calls), 2)
        self.assertEqual(self.server.calls[-1][2]["status"], "online")
        self.assertNotIn("batteryLevel", self.server.calls[-1][2])
        self.node.destroy_publisher(other)
        self.spin_until(lambda: self.node.count_publishers("/battery") == 1)
        self.node._on_battery(BatteryState(present=True, percentage=0.09))
        self.node._send_heartbeat()
        self.assertNotIn("batteryLevel", self.server.calls[-1][2])

    def test_missing_battery_and_changed_pack(self):
        self.start_node()
        pub = self.node.create_publisher(BatteryState, "/battery", qos_profile_sensor_data)
        self.spin_until(pub.get_subscription_count)
        reading = BatteryState(present=True, percentage=0.75, serial_number="fixture-a")
        self.node._on_battery(reading)
        self.node._on_battery(BatteryState(present=False, percentage=0.0))
        self.node._send_heartbeat()
        self.assertNotIn("batteryLevel", self.server.calls[-1][2])
        self.node._on_battery(reading)
        self.node._send_heartbeat()
        self.assertEqual(self.server.calls[-1][2]["batteryLevel"], 75)
        reading.serial_number = "fixture-b"
        self.node._on_battery(reading)
        self.node._send_heartbeat()
        self.assertNotIn("batteryLevel", self.server.calls[-1][2])

    def test_namespaced_battery_ignores_default_topic(self):
        self.start_node("-r", "/battery:=/amr_02/battery")
        # Keep the receiver's global remap off the two simulated sensors.
        publisher = rclpy.create_node("battery_fixture", use_global_arguments=False)
        self.addCleanup(publisher.destroy_node)
        other = publisher.create_publisher(BatteryState, "/battery", qos_profile_sensor_data)
        selected = publisher.create_publisher(BatteryState, "/amr_02/battery", qos_profile_sensor_data)
        self.spin_until(selected.get_subscription_count)
        self.assertEqual(other.get_subscription_count(), 0)
        other.publish(BatteryState(present=True, percentage=0.75))
        selected.publish(BatteryState(present=True, percentage=0.09))
        self.spin_until(lambda: self.node.battery_sample is not None)
        self.node._send_heartbeat()
        self.assertNotIn("batteryLevel", self.server.calls[0][2])
        self.assertAlmostEqual(self.server.calls[-1][2]["batteryLevel"], 9, places=4)

    def test_sensor_delivery_and_ack(self):
        self.start_node("-p", "robot_id:=42", "-p", "interval:=2", "-p", "fix_topic:=/gps/fix")
        self.assertFalse(self.node.confirmed)
        publisher = rclpy.create_node("fleet_fixture")
        self.addCleanup(publisher.destroy_node)
        gps = publisher.create_publisher(NavSatFix, "/gps/fix", qos_profile_sensor_data)
        battery = publisher.create_publisher(BatteryState, "/battery", qos_profile_sensor_data)
        self.spin_until(lambda: gps.get_subscription_count() and battery.get_subscription_count())

        fix = NavSatFix()
        fix.header.stamp = publisher.get_clock().now().to_msg()
        fix.status.status = 0
        fix.latitude, fix.longitude = 21.0, 105.0
        gps.publish(fix)
        reading = BatteryState(present=True)
        reading.percentage = 0.75
        battery.publish(reading)
        self.spin_until(lambda: len(self.server.calls) >= 2)
        self.assertTrue(self.node.confirmed)
        path, auth, data = self.server.calls[1]
        self.assertEqual((path, auth), ("/api/robots/42/heartbeat", "Bearer vnr_" + "x" * 43))
        self.assertEqual(data["batteryLevel"], 75)
        self.assertEqual((data["latitude"], data["longitude"]), ("21.0", "105.0"))
        self.spin_until(lambda: len(self.server.calls) >= 3)
        for field in ("latitude", "longitude", "batteryLevel"):
            self.assertNotIn(field, self.server.calls[2][2])


if __name__ == "__main__":
    if __version__ == "0.1.0":
        raise SystemExit("Legacy agent loaded. Use the verified wheel outside the checkout. See TRIAL.md.")
    unittest.main()
