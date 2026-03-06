# Extension guide: swapping sensors and FC bridge

## Swapping the FC communication layer

The control node uses a `FlightControllerAdapter` implementation. Phase 1 ships with `MavrosAdapter`. To use a different backend (e.g. px4_ros_com, MAVSDK, or a custom bridge):

1. Implement the same contract as in `control/fc_adapter.py`:
   - `connect`, `close`, `set_phase`
   - `prestream_position_setpoints`, `set_mode_offboard`, `arm`
   - `send_position_setpoint`, `hold_position`
   - `land`, `disarm`

2. In `control/control_node.py`, replace the construction of `MavrosAdapter` with your adapter (e.g. from a parameter or factory):
   - Example: `adapter = Px4RosComAdapter(self, ...)` or load via plugin/factory.

3. Keep frame conversion at the adapter edge: internal representation remains NED; convert to the bridge’s frame (e.g. ENU for MAVROS) inside the adapter.

4. Preserve timeout and retry semantics so the control state machine does not block indefinitely.

## Adding or swapping sensors

- **Perception nodes** should publish on ROS 2 topics (e.g. detections, depth, occupancy). Use the **interfaces** package to add new message types so that behavior and other nodes depend on stable contracts.
- **behavior** (or a dedicated mission node) should subscribe to perception topics and publish `MovementIntent` (or higher-level goals) to **control**.
- Do not wire sensors directly into **control**; keep control focused on FC command and status. All sensor fusion and planning stay in behavior/perception layers.

## Adding new missions or behaviors

- Extend **behavior** (or add a new node in a new package) that publishes `MovementIntent` on `behavior/movement_intent`.
- Use parameters or services to select mission type (e.g. square, takeoff, move_local, or a new “inspect_roof” mode).
- Reuse the same **control** node and adapter; no change to the FC boundary.
