"""Send Fleet Monitor heartbeats from a ROS 2 node using environment credentials."""

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import BatteryState

from vnrobo_agent import VnRoboAgent


class VnRoboHeartbeatNode(Node):
    def __init__(self):
        super().__init__("vnrobo_heartbeat")
        self.agent = VnRoboAgent()
        self.battery_pct = None
        self.create_subscription(BatteryState, "/battery", self._on_battery, 10)
        self.create_timer(60.0, self._send_heartbeat)

    def _on_battery(self, message):
        if 0 <= message.percentage <= 1:
            self.battery_pct = message.percentage * 100

    def _send_heartbeat(self):
        accepted = self.agent.send_heartbeat(
            battery=self.battery_pct,
            payload={"framework": "ros2"},
        )
        if not accepted:
            self.get_logger().warning("Fleet Monitor did not confirm the heartbeat.")


def main(args=None):
    rclpy.init(args=args)
    node = None
    try:
        node = VnRoboHeartbeatNode()
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        if node is not None:
            node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
