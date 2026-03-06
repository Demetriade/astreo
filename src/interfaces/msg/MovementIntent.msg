# Phase 1 contract: high-level movement intent (local NED target + hold duration).
# behavior publishes this; control consumes and drives FC.
std_msgs/Header header
geometry_msgs/Point position   # local NED (m): x, y, z (z negative = up)
float32 hold_seconds           # how long to hold at this position
string intent_id               # optional id for correlation with ControlStatus
bool land_after                # if true, after holding run land and disarm
