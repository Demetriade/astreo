# Topic and service contract catalog (Phase 1)

## Topics

| Topic | Type | Publisher | Subscriber | Description |
|-------|------|-----------|------------|-------------|
| `behavior/movement_intent` | `interfaces/MovementIntent` | behavior_node | control_node | High-level target position (NED) + hold duration + optional land_after. |
| `control/status` | `interfaces/ControlStatus` | control_node | (optional) | Phase and success of control steps (connect, offboard, arm, hold_done, land_and_disarm). |
| `mavros/setpoint_position/local` | `geometry_msgs/PoseStamped` | control (via MavrosAdapter) | MAVROS | Position setpoint in ENU (MAVROS convention). |
| `mavros/state` | `mavros_msgs/State` | MAVROS | control (MavrosAdapter) | Connected, armed, mode. |

## Services (used by control adapter)

| Service | Type | Caller | Description |
|---------|------|--------|-------------|
| `mavros/set_mode` | `mavros_msgs/srv/SetMode` | MavrosAdapter | Set OFFBOARD or AUTO.LAND. |
| `mavros/cmd/arming` | `mavros_msgs/srv/CommandBool` | MavrosAdapter | Arm or disarm. |

## Services (astreo application)

| Service | Type | Caller | Description |
|---------|------|--------|-------------|
| `behavior/request_mission` | `interfaces/srv/RequestMission` | CLI, future voice/JSON clients | Request a mission at runtime (square, takeoff, move_local). Behavior node queues and runs it; no ROS restart. |

## Interfaces package definitions

- **MovementIntent.msg:** header, position (Point), hold_seconds, intent_id, land_after.
- **VehicleState.msg:** header, position, velocity, mode, armed, battery_remaining_pct, battery_voltage_v, system_status.
- **ControlStatus.msg:** header, phase, success, intent_id, message.
- **RequestLand.srv:** (empty request) — success, message (response).
- **RequestMission.srv:** mission_type (string), params (string, optional JSON) — accepted, message (response).
