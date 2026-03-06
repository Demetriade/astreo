#!/usr/bin/env python3
"""CLI to request missions at runtime via behavior/request_mission (no ROS restart)."""

from __future__ import annotations

import json
import sys

import rclpy
from interfaces.srv import RequestMission
from rclpy.node import Node


def main(args: list[str] | None = None) -> int:
    argv = (args or sys.argv)[1:]
    if not argv:
        print("Usage: ros2 run behavior astreo_cli <mission_type> [params_json]", file=sys.stderr)
        print("  mission_type: square | takeoff | move_local", file=sys.stderr)
        print("  params_json: optional, e.g. '{\"altitude_m\":2,\"square_size_m\":3}'", file=sys.stderr)
        print("  Example: ros2 run behavior astreo_cli square", file=sys.stderr)
        print("  Example: ros2 run behavior astreo_cli move_local '{\"move_x\":5,\"move_y\":0}'", file=sys.stderr)
        return 1
    mission_type = argv[0].strip().lower()
    params_str = argv[1] if len(argv) > 1 else ""
    if params_str and params_str.strip():
        # Validate JSON
        try:
            json.loads(params_str)
        except json.JSONDecodeError as e:
            print(f"Invalid params JSON: {e}", file=sys.stderr)
            return 1
    rclpy.init()
    node = Node("astreo_cli")
    client = node.create_client(RequestMission, "/behavior/request_mission")
    if not client.wait_for_service(timeout_sec=5.0):
        print("Service /behavior/request_mission not available.", file=sys.stderr)
        print("Start the stack first: ros2 launch bringup astreo.launch.py", file=sys.stderr)
        node.destroy_node()
        rclpy.shutdown()
        return 1
    req = RequestMission.Request()
    req.mission_type = mission_type
    req.params = params_str
    future = client.call_async(req)
    rclpy.spin_until_future_complete(node, future, timeout_sec=10.0)
    node.destroy_node()
    rclpy.shutdown()
    if not future.done() or future.exception() is not None:
        print("Service call failed or timed out", file=sys.stderr)
        return 1
    response = future.result()
    if response.accepted:
        print(response.message)
        return 0
    print(response.message, file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
