"""Tests for FC adapter interface and LocalNedPosition."""

import pytest
from control.fc_adapter import FlightControllerError, LocalNedPosition


def test_local_ned_position():
    p = LocalNedPosition(x_m=1.0, y_m=2.0, z_m=-3.0)
    assert p.x_m == 1.0
    assert p.y_m == 2.0
    assert p.z_m == -3.0


def test_flight_controller_error():
    e = FlightControllerError("test")
    assert str(e) == "test"
    assert isinstance(e, RuntimeError)
