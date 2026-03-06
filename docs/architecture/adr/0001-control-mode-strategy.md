# ADR 0001: Control mode strategy (PX4-first hybrid)

## Status

Accepted.

## Date

2026-03-02

## Context

Astreo must remain autonomous offline and prioritize safety and recoverability. PX4 runs on the flight controller; the ROS 2 stack (astreo) runs on the companion computer (e.g. Raspberry Pi). Two broad control styles are available: mission-first control through PX4 (AUTO.MISSION, LOITER, RTL, LAND) and continuous Offboard control from the companion using local setpoints.

Continuous Offboard increases risk if the companion software stalls or sensor fusion is degraded.

## Decision

Adopt a PX4-first hybrid strategy:

1. **PX4 owns low-level flight and baseline navigation**
   - Stabilization and motor control
   - Mission/waypoint following
   - Failsafes and recovery (RTL, geofence, landing)

2. **Companion (astreo) owns high-level autonomy and supervision**
   - Perception and world understanding
   - Mission planning and intent interpretation
   - Mission updates and mode orchestration

3. **Offboard is for short, bounded micro-maneuvers**
   - Obstacle sidestep, precision repositioning, close-range alignment
   - Always followed by safe return to a PX4-managed mode when complete

## Control policy

- Default mode for outdoor/GPS-reliable operation: **PX4 AUTO.MISSION**.
- When hazard is detected: command safe hold (LOITER), optionally perform a short Offboard maneuver with bounded speed/duration, then rejoin mission or reposition and resume.
- Do not keep the vehicle in Offboard longer than needed for the local reactive action.

## Environment split

- **Outdoor GPS available:** mission waypoints are primary.
- **Mixed reliability:** mission-first with increased hold/replan frequency.
- **GPS-denied indoor:** companion may own more navigation logic (VIO/SLAM + local planning); PX4 still owns control loops and safety.

## Consequences

- Better safety baseline and failsafe behavior.
- Clear module boundaries between astreo and PX4.
- Easier validation and iterative rollout.
- Slightly slower reaction than always-Offboard; requires robust mission update and reposition orchestration.

## Implementation guidance

- Keep astreo split between: mission manager (PX4 mission lifecycle), reactive maneuver module (short Offboard actions), safety supervisor (mode transitions and fallback policy).
- Log mode transitions and rationale in telemetry for evaluation.
