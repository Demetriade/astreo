"""MAVROS-backed implementation of FlightControllerAdapter."""

from __future__ import annotations

import threading
import time
from typing import Optional

import rclpy
from geometry_msgs.msg import Point, Pose, PoseStamped, Quaternion
from mavros_msgs.msg import State
from mavros_msgs.srv import CommandBool, SetMode
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy
from std_msgs.msg import Header

from control.fc_adapter import FlightControllerError, LocalNedPosition


def _ned_to_enu_position(ned: LocalNedPosition) -> tuple[float, float, float]:
    """Convert NED (x North, y East, z Down) to MAVROS ENU (x East, y North, z Up)."""
    return (ned.y_m, ned.x_m, -ned.z_m)


class MavrosAdapter:
    """
    FlightControllerAdapter implementation using MAVROS topics/services.
    Uses the given ROS 2 node for publishers, clients, and clock; callers must spin that node.
    """

    def __init__(
        self,
        node: Node,
        setpoint_rate_hz: float = 20.0,
        prestream_count: int = 100,
        state_timeout_s: float = 15.0,
        service_timeout_s: float = 5.0,
        mavros_prefix: str = "mavros",
    ):
        self._node = node
        self._setpoint_rate_hz = setpoint_rate_hz
        self._prestream_count = prestream_count
        self._state_timeout_s = state_timeout_s
        self._service_timeout_s = service_timeout_s
        self._prefix = mavros_prefix.rstrip("/")
        self._phase = "idle"
        self._state: Optional[State] = None
        self._state_lock = threading.Lock()
        qos = QoSProfile(depth=10, reliability=ReliabilityPolicy.RELIABLE)

        self._setpoint_pub = node.create_publisher(
            PoseStamped, f"{self._prefix}/setpoint_position/local", qos
        )
        self._state_sub = node.create_subscription(
            State, f"{self._prefix}/state", self._on_state, qos
        )
        self._arming_client = node.create_client(
            CommandBool, f"{self._prefix}/cmd/arming"
        )
        self._set_mode_client = node.create_client(
            SetMode, f"{self._prefix}/set_mode"
        )

    def set_phase(self, phase: str) -> None:
        self._phase = phase

    def _on_state(self, msg: State) -> None:
        with self._state_lock:
            self._state = msg

    def _wait_connected(self) -> None:
        deadline = time.monotonic() + self._state_timeout_s
        while rclpy.ok():
            with self._state_lock:
                if self._state is not None and self._state.connected:
                    return
            if time.monotonic() > deadline:
                raise FlightControllerError("MAVROS state timeout: not connected")
            time.sleep(0.1)

    def connect(self) -> None:
        self._wait_connected()

    def close(self) -> None:
        pass

    def _period_s(self) -> float:
        return 1.0 / self._setpoint_rate_hz

    def _publish_setpoint(self, target: LocalNedPosition) -> None:
        x, y, z = _ned_to_enu_position(target)
        msg = PoseStamped(
            header=Header(
                stamp=self._node.get_clock().now().to_msg(),
                frame_id="map",
            ),
            pose=Pose(
                position=Point(x=x, y=y, z=z),
                orientation=Quaternion(x=0.0, y=0.0, z=0.0, w=1.0),
            ),
        )
        self._setpoint_pub.publish(msg)

    def prestream_position_setpoints(self, target: LocalNedPosition, duration_s: float) -> None:
        end = time.monotonic() + duration_s
        while time.monotonic() < end and rclpy.ok():
            self._publish_setpoint(target)
            time.sleep(self._period_s())
        for _ in range(self._prestream_count):
            self._publish_setpoint(target)
            time.sleep(self._period_s())

    def set_mode_offboard(self) -> None:
        if not self._set_mode_client.wait_for_service(self._service_timeout_s):
            raise FlightControllerError("set_mode service not available")
        req = SetMode.Request()
        req.custom_mode = "OFFBOARD"
        future = self._set_mode_client.call_async(req)
        while rclpy.ok() and not future.done():
            time.sleep(0.02)
        if not future.result().mode_sent:
            raise FlightControllerError("set_mode OFFBOARD failed")

    def arm(self) -> None:
        if not self._arming_client.wait_for_service(self._service_timeout_s):
            raise FlightControllerError("cmd/arming service not available")
        req = CommandBool.Request()
        req.value = True
        future = self._arming_client.call_async(req)
        while rclpy.ok() and not future.done():
            time.sleep(0.02)
        if not future.result().success:
            raise FlightControllerError("arming failed")

    def send_position_setpoint(self, target: LocalNedPosition) -> None:
        self._publish_setpoint(target)

    def hold_position(self, target: LocalNedPosition, hold_s: float) -> None:
        end = time.monotonic() + hold_s
        while time.monotonic() < end and rclpy.ok():
            self._publish_setpoint(target)
            time.sleep(self._period_s())

    def land(self) -> None:
        if not self._set_mode_client.wait_for_service(self._service_timeout_s):
            raise FlightControllerError("set_mode service not available")
        req = SetMode.Request()
        req.custom_mode = "AUTO.LAND"
        future = self._set_mode_client.call_async(req)
        while rclpy.ok() and not future.done():
            time.sleep(0.02)
        if not future.result().mode_sent:
            self._node.get_logger().warn("set_mode AUTO.LAND may have failed")

    def disarm(self) -> None:
        if not self._arming_client.wait_for_service(self._service_timeout_s):
            raise FlightControllerError("cmd/arming service not available")
        req = CommandBool.Request()
        req.value = False
        future = self._arming_client.call_async(req)
        while rclpy.ok() and not future.done():
            time.sleep(0.02)
