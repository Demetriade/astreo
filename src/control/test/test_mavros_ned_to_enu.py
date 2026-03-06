"""Tests for NED to ENU conversion used by MavrosAdapter."""

import pytest
from control.fc_adapter import LocalNedPosition
from control.mavros_adapter import _ned_to_enu_position


def test_ned_to_enu_origin():
    ned = LocalNedPosition(0.0, 0.0, 0.0)
    enu = _ned_to_enu_position(ned)
    assert enu == (0.0, 0.0, 0.0)


def test_ned_to_enu_z_up():
    # NED z negative = up -> ENU z positive
    ned = LocalNedPosition(0.0, 0.0, -2.0)
    enu = _ned_to_enu_position(ned)
    assert enu[2] == 2.0
    assert enu[0] == 0.0
    assert enu[1] == 0.0


def test_ned_to_enu_north_east():
    # NED x=North, y=East -> ENU x=East, y=North
    ned = LocalNedPosition(1.0, 2.0, 0.0)
    enu = _ned_to_enu_position(ned)
    assert enu[0] == 2.0  # East from y
    assert enu[1] == 1.0  # North from x
    assert enu[2] == 0.0
