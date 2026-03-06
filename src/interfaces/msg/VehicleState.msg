# Phase 1 contract: vehicle state / telemetry (from FC via adapter).
std_msgs/Header header
geometry_msgs/Point position   # local NED (m)
geometry_msgs/Vector3 velocity # NED (m/s)
string mode                    # PX4 mode string (e.g. OFFBOARD, LAND)
bool armed
float32 battery_remaining_pct
float32 battery_voltage_v
string system_status           # e.g. MAV_STATE_ACTIVE
