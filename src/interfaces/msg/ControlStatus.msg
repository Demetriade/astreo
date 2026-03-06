# Phase 1 contract: control phase or event (control node publishes).
std_msgs/Header header
string phase    # e.g. connect, offboard, arm, move_local, land, disarm
bool success
string intent_id  # matches MovementIntent.intent_id when applicable
string message   # optional human-readable detail
