"""Flight controller adapter interface: abstract contract for FC backends (MAVROS, px4_ros_com, etc.)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class LocalNedPosition:
    """Local NED position in meters (x North, y East, z Down; negative z = up)."""
    x_m: float
    y_m: float
    z_m: float


class FlightControllerError(RuntimeError):
    """Raised when FC communication or control fails."""


class FlightControllerAdapter(Protocol):
    """Protocol for any FC backend (MAVROS, px4_ros_com, MAVSDK, etc.)."""

    def set_phase(self, phase: str) -> None:
        """Set current execution phase for logging/telemetry."""

    def connect(self) -> None:
        """Open connection and discover target (e.g. wait for MAVROS/state)."""

    def close(self) -> None:
        """Release resources."""

    def prestream_position_setpoints(self, target: LocalNedPosition, duration_s: float) -> None:
        """Stream setpoints before entering OFFBOARD (required by PX4)."""

    def set_mode_offboard(self) -> None:
        """Switch PX4 to OFFBOARD."""

    def arm(self) -> None:
        """Arm the vehicle."""

    def send_position_setpoint(self, target: LocalNedPosition) -> None:
        """Publish one local-NED position setpoint."""

    def hold_position(self, target: LocalNedPosition, hold_s: float) -> None:
        """Publish setpoint at rate for hold_s seconds."""

    def land(self) -> None:
        """Switch to LAND mode."""

    def disarm(self) -> None:
        """Disarm the vehicle."""
