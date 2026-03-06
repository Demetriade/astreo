# Module boundaries and data flow

## Package roles

| Package    | Role |
|-----------|------|
| **interfaces** | Canonical message and service definitions (MovementIntent, VehicleState, ControlStatus, RequestLand). All other packages depend only on these contracts. |
| **control**    | FC-facing node and adapter abstraction. Subscribes to movement intents, runs connect/offboard/arm/hold/land/disarm state machine. Uses `FlightControllerAdapter` (e.g. `MavrosAdapter`) to talk to PX4. |
| **behavior**   | Mission/planning node. Publishes high-level movement intents (takeoff, square, move_local) on `behavior/movement_intent`. |
| **bringup**    | Launch files and default parameters for SITL and real vehicle. |

## Data flow (Phase 1)

```mermaid
flowchart LR
  behavior[behavior_node] -->|MovementIntent| control[control_node]
  control -->|PoseStamped setpoints, SetMode, CommandBool| mavros[MAVROS]
  mavros -->|MAVLink| px4[PX4]
  control -->|ControlStatus| status[control/status]
```

- **behavior** publishes `MovementIntent` on `behavior/movement_intent`.
- **control** subscribes to that topic, queues intents, and runs the FC state machine. It uses an adapter (e.g. `MavrosAdapter`) to publish setpoints and call MAVROS services.
- **control** publishes `ControlStatus` on `control/status` for observability.
- Future: perception/sensors feed into **behavior** via topics; **control** stays FC-only.

## Adapter boundary

The **control** package keeps a strict adapter boundary:

- `FlightControllerAdapter` (protocol in `control/fc_adapter.py`) defines the operations: connect, prestream, set_mode_offboard, arm, send_position_setpoint, hold_position, land, disarm.
- `MavrosAdapter` (in `control/mavros_adapter.py`) is the Phase 1 implementation using MAVROS topics and services.
- Replacing MAVROS with px4_ros_com, MAVSDK, or a hardware-specific bridge is done by implementing the same protocol and swapping the adapter in the control node (e.g. via a factory or dependency injection).

## Frames

- **Internal (interfaces):** Local NED (x North, y East, z Down; negative z = up).
- **MAVROS setpoint_position/local:** ENU (x East, y North, z Up). Conversion is done inside `MavrosAdapter` at the adapter edge.
