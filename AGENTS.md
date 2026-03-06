# Astreo - Project Memory for AI Sessions

## Mission
Astreo is a PoC for autonomous AI-native drones that can receive natural language mission intents and execute them safely. The stack is built on ROS 2 for modular nodes, multiple sensors, and swappable FC communication.

Example intents:
- "Hey Astreo, could you inspect the roof at this address?"
- "Hey Astreo, follow me."
- "Hey Astreo, take some distance to follow me."
- "Hey Astreo, could you find the park near me?"

Current input modality is intentionally open (voice, text, buttons, or hybrid). Start with the simplest viable approach and evolve.

## System Context
- Flight controller: Pixhawk running PX4 firmware.
- Onboard brain: Raspberry Pi 5 (8GB RAM) or devcontainer for development.
- Communication: ROS 2 nodes; FC bridge is MAVROS (Phase 1), swappable to px4_ros_com or others.
- Optional cloud backend/web app may be used for non-critical computation.
- Core requirement: the drone must remain autonomous if internet connectivity is lost.
- Development: use the astreo devcontainer (px4io/px4-dev + ROS 2 Jazzy + MAVROS) on macOS or native Ubuntu.

## Repository Map
- `astreo/`: ROS 2 Jazzy workspace (this project). Primary implementation area.
  - `astreo/src/interfaces`: Custom ROS 2 messages and services (contracts).
  - `astreo/src/control`: FC-facing node and adapter (e.g. MavrosAdapter).
  - `astreo/src/behavior`: Mission/planning node publishing movement intents.
  - `astreo/src/bringup`: Launch files and default parameters.
  - `astreo/docs/architecture`: Technical docs, ADRs, topic catalog, extension guide.
  - `astreo/.devcontainer`: Devcontainer for macOS (Ubuntu + ROS 2 + MAVROS).
- `PX4-Autopilot/`: Local upstream PX4 source for simulation/reference only. Do not modify (sibling to astreo in parent repo).

## Architecture Direction
Keep architecture modular but not over-engineered:
- Separate mission/planning (behavior) from vehicle control (control) and FC communication (adapter).
- Keep FC communication behind an adapter interface so MAVROS, px4_ros_com, or others can be swapped.
- Stabilize contracts in `interfaces` so perception and behavior can evolve independently.
- Long-term: PX4 is primary for flight/navigation/safety; companion runs perception, planning, and mission adaptation.
- Use Offboard for short reactive maneuvers, then return to PX4-managed modes.

Reference flow:

```mermaid
flowchart LR
sensors[SensorTopics] --> behavior[behaviorNode]
behavior --> control[controlNode]
control --> fcAdapter[FlightControllerAdapter]
fcAdapter --> mavros[MAVROS]
mavros --> px4[PX4]
```

## Engineering Standards
- Python-first implementation in ROS 2 packages (control, behavior).
- Keep functions focused and reasonably short.
- Design modules so implementations can be swapped (especially FC communication).
- Prefer explicit interfaces and composition over tight coupling.
- Linting and unit tests for meaningful changes; run tests in devcontainer (`colcon test`, `pytest`).
- Use the astreo devcontainer for consistent ROS 2 Jazzy + MAVROS environment.
- Add comments only when they carry high-value context (safety, constraints, deprecation, non-obvious decisions).

## Delivery Strategy
Phase work incrementally:
1. Minimal mission loop with deterministic behaviors (Phase 1: square, takeoff, move_local via ROS 2 + MAVROS).
2. Reliable FC adapter abstraction and optional telemetry/logging.
3. Offline-capable autonomy behaviors and fallbacks.
4. Optional cloud augmentation that never blocks core mission safety.
5. Sensor expansion (camera, lidar, perception nodes) once baseline is stable.

## Safety and Scope Notes
- Prioritize predictable and recoverable behavior over feature breadth.
- Treat internet services as optional enhancers, not dependencies for core autonomy.
- Never change PX4 internals in this repository unless explicitly requested by the project owner.
