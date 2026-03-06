# astreo

ROS 2 Jazzy workspace for modular drone autonomy: behavior and control nodes with a MAVROS-backed FC adapter.

## Structure

- `src/interfaces` — Custom ROS 2 messages (MovementIntent, VehicleState, ControlStatus).
- `src/control` — Control node and FlightController adapter (MAVROS implementation).
- `src/behavior` — Behavior node publishing movement intents.
- `src/bringup` — Launch files and parameters.
- `docs/architecture` — Technical architecture and ADRs.

## Build (inside devcontainer or Ubuntu with ROS 2 Jazzy)

In the devcontainer, `source /opt/ros/jazzy/setup.bash` is already in your shell (via bashrc). You still need to build the workspace and source it when using ROS 2 commands:

```bash
cd /workspaces/astreo  # or your clone path; devcontainer opens here
colcon build
source install/setup.bash
```

## Run

**PX4 SITL (Gazebo X500)** — devcontainer pins PX4 to tag `v1.15.4`. First time or after changing version:

```bash
cd /root/PX4-Autopilot && git fetch --tags && git checkout v1.15.4 && git submodule update --init --recursive && make clean && make px4_sitl gz_x500
```

Otherwise:

```bash
cd /root/PX4-Autopilot && make px4_sitl gz_x500
```

**Forward SITL MAVLink to host (e.g. QGC):**

```bash
socat -u UDP4-LISTEN:14550,reuseaddr UDP4-SENDTO:host.docker.internal:14550
```

With PX4 SITL **already running**, launch Astreo (MAVROS + control + behavior; control arms the drone via MAVROS):

```bash
colcon build && source install/setup.bash
ros2 launch bringup astreo.launch.py
```

**Order:** Start PX4 SITL first and wait until you see `Ready for takeoff!` and preflight is OK before starting the launch. MAVROS connects to PX4 on port 14580 (default `fcu_url` is `udp://:14540@127.0.0.1:14580`).

**QGroundControl:** Astreo does not upload a waypoint mission to QGC; it uses Offboard mode and streams setpoints. QGC will show "Not Ready" until the control node arms the vehicle (a few seconds after launch). Flight mode will switch to Offboard when the mission runs.

**Runtime missions (no restart):** With the stack running in one terminal (`ros2 launch bringup astreo.launch.py`), use a **second terminal** to trigger missions:

```bash
source install/setup.bash
ros2 run behavior astreo_cli square
ros2 run behavior astreo_cli takeoff
ros2 run behavior astreo_cli move_local '{"move_x":5,"move_y":0}'
```

Or call the service directly: `ros2 service call /behavior/request_mission interfaces/srv/RequestMission "{mission_type: 'square', params: ''}"`. Optional params JSON can override `altitude_m`, `square_size_m`, `hold_s`, `move_x`, `move_y`. Missions are queued and run in order.

**Missions:** The first mission at launch defaults to `square` (flies a square then lands). If you only see arm then disarm with no flight, check you didn’t pass `mission:=takeoff` (that mission only climbs, hovers, then lands). For a second mission sent via CLI, the control node waits 2 s after landing before the next takeoff to reduce erratic behavior; you can tune `post_land_delay_s` or `prestream_s` in the control node if the second flight is still unstable.

**PX4 SITL preflight (yaw estimate, GPS drift):** Normal at sim start. Wait 10–30 s for EKF to settle. If it never clears, you can allow arm without GPS in SITL: in the PX4 shell run `param set COM_ARM_WO_GPS 1` then try again.

Override MAVROS for real hardware: `ros2 launch bringup astreo.launch.py fcu_url:=/dev/ttyACM0:57600`

If MAVROS fails with a GeographicLib "egm96-5.pgm" error (e.g. in an older devcontainer image), install the datasets once:

```bash
sudo apt-get update && sudo apt-get install -y geographiclib-tools && sudo /opt/ros/jazzy/lib/mavros/install_geographiclib_datasets.sh
```

## Devcontainer

Open this folder in Cursor/VS Code and use **Reopen in Container**. The devcontainer builds its own image (Ubuntu 24.04 + PX4 dev environment + ROS 2 Jazzy + MAVROS) from `.devcontainer/Dockerfile`.
