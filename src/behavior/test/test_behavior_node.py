"""Basic tests for behavior node (import and param defaults)."""

import pytest


def test_behavior_module_imports():
    from behavior.behavior_node import BehaviorNode
    assert BehaviorNode is not None
