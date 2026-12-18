"""Send Fleet heartbeats from ROS 2. Set VNROBO_ROBOT_ID and VNROBO_DEVICE_TOKEN.

Run python3 examples/ros2_heartbeat.py in a sourced ROS 2 shell.
To share geographic coordinates, explicitly pass --ros-args -p fix_topic:=/fix.
"""

import rclpy
from rcl_interfaces.msg import ParameterDescriptor
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import BatteryState, NavSatFix, NavSatStatus

from vnrobo_agent import VnRoboAgent, __version__


class VnRoboHeartbeatNode(Node):
    def __init__(self):
        super().__init__("vnrobo_heartbeat")
        # ROS parses robot_id:=42 as an integer. Also accept quoted IDs and
        # the empty default that delegates to the Agent's environment lookup.
        self.declare_parameter("robot_id", "", ParameterDescriptor(dynamic_typing=True))
        self.declare_parameter("interval", 30)
        self.declare_parameter("fix_topic", "")

        robot_id = self.get_parameter("robot_id").value
        if type(robot_id) not in (int, str):
            raise ValueError("robot_id must be a positive integer or numeric string")
        interval = self.get_parameter("interval").value
        self.agent = VnRoboAgent(
            robot_id=None if robot_id == "" else str(robot_id),
            interval=interval,
        )
        self.confirmed = False
        self.awaiting_confirmation = False
        self.last_confirmed_battery = False
        self.battery_sample = None
        self.fix = None
        self.max_age_ns = interval * 1_000_000_000
        self.last_battery_stamp = 0
        self.battery_source = None
        self.battery_labels = None
        self.battery_blocked = False
        self.battery_subscription = self.create_subscription(
            BatteryState, "/battery", self._on_battery, qos_profile_sensor_data,
        )
        fix_topic = self.get_parameter("fix_topic").value.strip()
        if fix_topic:
            self.create_subscription(NavSatFix, fix_topic, self._on_fix, qos_profile_sensor_data)

        # Start the timer after the initial HTTP call. Never start a second sender.
        self._send_heartbeat()
        self.create_timer(float(interval), self._send_heartbeat)

    def _block_battery(self):
        self.battery_blocked = True
        self.battery_sample = None
        self.get_logger().warning(
            "Battery source unclear or changed. Heartbeats continue without battery. "
            "Check the topic and restart the sender.",
        )

    def _single_publisher(self):
        if self.battery_blocked:
            return False
        # Query the resolved name so a ROS remap selects the same topic as the subscription.
        publishers = self.get_publishers_info_by_topic(self.battery_subscription.topic_name)
        if len(publishers) != 1 or publishers[0].topic_type != "sensor_msgs/msg/BatteryState":
            self._block_battery()
            return False
        gid = bytes(publishers[0].endpoint_gid)
        if not any(gid) or (self.battery_source is not None and gid != self.battery_source):
            self._block_battery()
            return False
        self.battery_source = gid
        return True

    def _on_battery(self, msg):
        if not self._single_publisher():
            return
        if msg.present:
            labels = (msg.serial_number, msg.location, msg.header.frame_id)
            if self.battery_labels is not None and self.battery_labels != labels:
                self._block_battery()
                return
            self.battery_labels = labels

        stamp = msg.header.stamp
        measured = stamp.sec * 1_000_000_000 + stamp.nanosec
        received = self.get_clock().now().nanoseconds
        if measured < 0 or measured > received:
            self.battery_sample = None
            return
        if measured:
            # Keep ordering across sends and empty slots. A delayed sample
            # cannot replace a newer reading or resurrect a removed pack.
            if measured <= self.last_battery_stamp:
                return
            self.last_battery_stamp = measured

        # Drivers without a timestamp still use arrival order and receipt age.
        self.battery_sample = None
        if msg.present and 0 <= msg.percentage <= 1:
            self.battery_sample = (measured or received, msg.percentage * 100.0)

    def _on_fix(self, msg):
        # A map-frame PoseStamped is not a WGS 84 fix. Invalid fixes also
        # invalidate any earlier sample waiting to be sent.
        self.fix = None
        if (msg.status.status >= NavSatStatus.STATUS_FIX
                and -90 <= msg.latitude <= 90 and -180 <= msg.longitude <= 180):
            self.fix = msg

    def _send_heartbeat(self):
        now = self.get_clock().now().nanoseconds
        battery = None
        if self.battery_sample is not None:
            measured, percentage = self.battery_sample
            self.battery_sample = None
            if self._single_publisher() and 0 <= now - measured <= self.max_age_ns:
                battery = percentage
        location = None
        if self.fix is not None:
            stamp = self.fix.header.stamp
            measured = stamp.sec * 1_000_000_000 + stamp.nanosec
            age = now - measured
            if measured > 0 and 0 <= age <= self.max_age_ns:
                location = {"lat": self.fix.latitude, "lng": self.fix.longitude}
            self.fix = None
        accepted = self.agent.send_heartbeat(
            status="online",
            battery=battery,
            location=location,
            payload={"framework": "ros2"},
        )
        robot = self.agent.robot_id
        if not accepted:
            if not self.awaiting_confirmation:
                self.get_logger().warning(f"Heartbeat unconfirmed for robot {robot}. Check Fleet and the Agent logs.")
            self.awaiting_confirmation = True
            return

        if not self.confirmed:
            self.confirmed = True
            self.get_logger().info(f"Fleet confirmed the first heartbeat for robot {robot}")
        elif self.awaiting_confirmation:
            self.get_logger().info(f"Fleet confirmations resumed for robot {robot}")

        # Only an acknowledged payload can change the last known battery state.
        has_battery = battery is not None
        if has_battery and (not self.last_confirmed_battery or self.awaiting_confirmation):
            self.get_logger().info(f"Fleet confirmed a heartbeat with battery for robot {robot}")
        elif not has_battery and self.last_confirmed_battery:
            self.get_logger().warning(f"Confirmed heartbeat without fresh battery for robot {robot}")
        self.last_confirmed_battery = has_battery
        self.awaiting_confirmation = False

    def destroy_node(self):
        self.agent.stop()
        super().destroy_node()


def main(args=None):
    if __version__ == "0.1.0":
        raise SystemExit("Legacy agent loaded. Install the README wheel and run outside the checkout.")
    rclpy.init(args=args)
    node = None
    try:
        node = VnRoboHeartbeatNode()
        rclpy.spin(node)
    except ValueError as error:
        raise SystemExit(str(error)) from None
    except KeyboardInterrupt:
        pass
    finally:
        if node is not None:
            node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
