#!/usr/bin/env python3
"""Control node: subscribes to movement intents, drives FC via adapter (MAVROS)."""

from __future__ import annotations

import queue
import threading
import time
from typing import Optional

import rclpy
from interfaces.msg import ControlStatus, MovementIntent
from rclpy.node import Node
from std_msgs.msg import Header

from control.fc_adapter import LocalNedPosition
from control.mavros_adapter import MavrosAdapter


def main(args=None):
    rclpy.init(args=args)
    node = ControlNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.shutdown()
        node.destroy_node()
        rclpy.shutdown()


class ControlNode(Node):
    """Subscribes to behavior/movement_intent, runs FC state machine via FlightControllerAdapter."""

    def __init__(self):
        super().__init__("control_node")
        self.declare_parameter("setpoint_rate_hz", 20.0)
        self.declare_parameter("prestream_s", 1.2)
        self.declare_parameter("post_land_delay_s", 2.0)
        self.declare_parameter("mavros_prefix", "mavros")
        self._intent_queue: queue.Queue[Optional[MovementIntent]] = queue.Queue()
        self._adapter: Optional[MavrosAdapter] = None
        self._worker_thread: Optional[threading.Thread] = None
        self._running = True
        self._home_ned: Optional[LocalNedPosition] = None

        self._status_pub = self.create_publisher(ControlStatus, "control/status", 10)
        self._intent_sub = self.create_subscription(
            MovementIntent, "behavior/movement_intent", self._on_intent, 10
        )
        self._adapter = MavrosAdapter(
            self,
            setpoint_rate_hz=float(self.get_parameter("setpoint_rate_hz").value),
            prestream_count=max(50, int(20 * float(self.get_parameter("prestream_s").value))),
            mavros_prefix=str(self.get_parameter("mavros_prefix").value),
        )
        self._worker_thread = threading.Thread(target=self._run_mission_worker, daemon=True)
        self._worker_thread.start()
        self.get_logger().info("control_node started (MAVROS adapter)")

    def _publish_status(self, phase: str, success: bool, intent_id: str = "", message: str = "") -> None:
        self._status_pub.publish(
            ControlStatus(
                header=Header(stamp=self.get_clock().now().to_msg(), frame_id=""),
                phase=phase,
                success=success,
                intent_id=intent_id,
                message=message,
            )
        )

    def _on_intent(self, msg: MovementIntent) -> None:
        self._intent_queue.put(msg)

    def _run_mission_worker(self) -> None:
        first = True
        while self._running:
            try:
                intent = self._intent_queue.get(timeout=0.5)
            except queue.Empty:
                continue
            if intent is None:
                break
            if self._adapter is None:
                continue
            target = LocalNedPosition(
                x_m=float(intent.position.x),
                y_m=float(intent.position.y),
                z_m=float(intent.position.z),
            )
            hold_s = max(0.0, float(intent.hold_seconds))
            intent_id = intent.intent_id or ""

            try:
                if first:
                    first = False
                    takeoff_alt_m = abs(target.z_m) if target.z_m != 0 else 2.0
                    self._home_ned = LocalNedPosition(0.0, 0.0, -takeoff_alt_m)
                    self._adapter.set_phase("connect")
                    self._adapter.connect()
                    self._adapter.set_phase("prestream")
                    self._adapter.prestream_position_setpoints(
                        self._home_ned, duration_s=float(self.get_parameter("prestream_s").value)
                    )
                    self._adapter.set_phase("offboard")
                    self._adapter.set_mode_offboard()
                    self._adapter.set_phase("arm")
                    self._adapter.arm()
                    self._adapter.set_phase("takeoff_hold")
                    self._adapter.hold_position(self._home_ned, hold_s=2.0)
                    self._publish_status("prepare_offboard", True, intent_id)

                self._adapter.set_phase("move_local")
                self._adapter.hold_position(target, hold_s=hold_s)
                self._publish_status("hold_done", True, intent_id)

                if intent.land_after:
                    self._adapter.set_phase("return_home")
                    if self._home_ned is not None:
                        self._adapter.hold_position(self._home_ned, hold_s=2.0)
                    self._adapter.set_phase("land")
                    self._adapter.land()
                    self._adapter.set_phase("disarm")
                    self._adapter.disarm()
                    self._adapter.set_phase("completed")
                    self._publish_status("land_and_disarm", True, intent_id, "mission complete")
                    # Let PX4/EKF settle before next mission to avoid erratic behavior on re-arm.
                    delay = max(0.0, float(self.get_parameter("post_land_delay_s").value))
                    if delay > 0:
                        time.sleep(delay)
                    # Next intent will need arm+takeoff again; keep worker running for queued missions.
                    first = True
            except Exception as e:  # noqa: BLE001
                self.get_logger().error("mission step failed: %s" % e)
                self._publish_status("error", False, intent_id, str(e))
                first = True
        self.get_logger().info("mission worker finished")

    def shutdown(self) -> None:
        self._running = False
        self._intent_queue.put(None)
        if self._worker_thread is not None:
            self._worker_thread.join(timeout=2.0)
        if self._adapter is not None:
            self._adapter.set_phase("shutdown")
            self._adapter.close()


if __name__ == "__main__":
    main()
