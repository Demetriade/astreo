#!/usr/bin/env python3
"""Behavior node: publishes deterministic movement intents (takeoff, square, move-local)."""

from __future__ import annotations

import json
import queue
import threading
import time
from typing import Any, Dict, List, Tuple

import rclpy
from geometry_msgs.msg import Point
from interfaces.msg import MovementIntent
from interfaces.srv import RequestMission
from rclpy.node import Node
from std_msgs.msg import Header

MissionSpec = Tuple[str, Dict[str, Any]]


def main(args=None):
    rclpy.init(args=args)
    node = BehaviorNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


class BehaviorNode(Node):
    """Publishes high-level movement intents to control/behavior/movement_intent."""

    _MAX_QUEUE_SIZE = 10

    def __init__(self):
        super().__init__("behavior_node")
        self.declare_parameter("mission", "square")  # square | takeoff | move_local
        self.declare_parameter("altitude_m", 2.0)
        self.declare_parameter("square_size_m", 3.0)
        self.declare_parameter("hold_s", 2.0)
        self.declare_parameter("move_x", 5.0)
        self.declare_parameter("move_y", 0.0)
        self.declare_parameter("start_delay_s", 2.0)
        self._intent_pub = self.create_publisher(
            MovementIntent, "behavior/movement_intent", 10
        )
        self._mission_queue: queue.Queue[MissionSpec] = queue.Queue(maxsize=self._MAX_QUEUE_SIZE)
        self._running = True
        self._srv = self.create_service(
            RequestMission, "/behavior/request_mission", self._on_request_mission
        )
        self._worker = threading.Thread(target=self._mission_worker, daemon=True)
        self._worker.start()
        self.get_logger().info("behavior_node started (runtime missions via behavior/request_mission)")

    def _on_request_mission(
        self, request: RequestMission.Request, response: RequestMission.Response
    ) -> RequestMission.Response:
        mission_type = (request.mission_type or "").strip().lower() or "square"
        if mission_type not in ("square", "takeoff", "move_local"):
            response.accepted = False
            response.message = f"unknown mission_type: {mission_type}"
            return response
        params: Dict[str, Any] = {}
        if request.params and request.params.strip():
            try:
                params = json.loads(request.params)
            except json.JSONDecodeError as e:
                response.accepted = False
                response.message = f"invalid params JSON: {e}"
                return response
        try:
            self._mission_queue.put_nowait((mission_type, params))
        except queue.Full:
            response.accepted = False
            response.message = "mission queue full, try again later"
            return response
        response.accepted = True
        response.message = f"queued {mission_type}"
        return response

    def _mission_worker(self) -> None:
        start_delay = float(self.get_parameter("start_delay_s").value)
        time.sleep(start_delay)
        # Enqueue initial mission from parameters (backward compatible)
        initial = self.get_parameter("mission").value
        if initial not in ("square", "takeoff", "move_local"):
            initial = "square"
        try:
            self._mission_queue.put_nowait((initial, {}))
        except queue.Full:
            pass
        while self._running:
            try:
                mission_type, params = self._mission_queue.get(timeout=0.5)
            except queue.Empty:
                continue
            alt = self._param(params, "altitude_m", "altitude_m", 2.0)
            alt = -abs(float(alt))
            hold_s = float(self._param(params, "hold_s", "hold_s", 2.0))
            if mission_type == "square":
                self._run_square(alt, hold_s, params)
            elif mission_type == "takeoff":
                self._run_takeoff(alt, hold_s)
            elif mission_type == "move_local":
                x = float(self._param(params, "move_x", "move_x", 5.0))
                y = float(self._param(params, "move_y", "move_y", 0.0))
                self._run_move_local(alt, x, y, hold_s)
            else:
                self._run_square(alt, hold_s, params)

    def _param(
        self, params: Dict[str, Any], key: str, param_name: str, default: float
    ) -> float:
        if key in params and params[key] is not None:
            return float(params[key])
        return float(self.get_parameter(param_name).value)

    def _publish_intent(
        self,
        x: float,
        y: float,
        z: float,
        hold_seconds: float,
        intent_id: str = "",
        land_after: bool = False,
    ) -> None:
        msg = MovementIntent(
            header=Header(stamp=self.get_clock().now().to_msg(), frame_id="map"),
            position=Point(x=x, y=y, z=z),
            hold_seconds=hold_seconds,
            intent_id=intent_id,
            land_after=land_after,
        )
        self._intent_pub.publish(msg)
        time.sleep(0.3)

    def _run_takeoff(self, z_ned: float, hold_s: float) -> None:
        self._publish_intent(0.0, 0.0, z_ned, hold_s, "takeoff_hover", land_after=True)

    def _run_move_local(
        self,
        z_ned: float,
        x: float,
        y: float,
        hold_s: float,
    ) -> None:
        self._publish_intent(0.0, 0.0, z_ned, 2.0, "start")
        time.sleep(0.3)
        self._publish_intent(x, y, z_ned, hold_s, "move_local", land_after=True)

    def _run_square(self, z_ned: float, hold_s: float, params: Dict[str, Any] | None = None) -> None:
        size = float(
            self._param(params or {}, "square_size_m", "square_size_m", 3.0)
        )
        legs: List[Tuple[float, float, float, str, bool]] = [
            (0.0, 0.0, z_ned, "leg0", False),
            (size, 0.0, z_ned, "leg1", False),
            (size, size, z_ned, "leg2", False),
            (0.0, size, z_ned, "leg3", False),
            (0.0, 0.0, z_ned, "leg4", True),
        ]
        for x, y, z, iid, land_after in legs:
            self._publish_intent(x, y, z, hold_s, iid, land_after=land_after)
            time.sleep(0.3)
        self.get_logger().info("square mission intents published")
