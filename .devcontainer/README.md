# Astreo devcontainer

Self-built image that matches the same PX4 setup you’d use when imaging a Raspberry Pi 4 (ARM): [PX4 ubuntu.sh](https://github.com/PX4/PX4-Autopilot/blob/main/Tools/setup/ubuntu.sh) plus ROS 2 Jazzy and MAVROS. No dependency on `px4io/px4-dev`; everything is built from Ubuntu 24.04 + PX4 tooling.

**Included:**
- PX4 dev environment (NuttX toolchain, Gazebo Harmonic, SITL tooling via `ubuntu.sh`)
- ROS 2 Jazzy desktop, `ros-dev-tools`, MAVROS, colcon
- Works on **Apple Silicon (M1/M2)** and x86_64

**PX4-Autopilot:** The image already has everything from `ubuntu.sh` (run in the Dockerfile at build time: NuttX + sim tools, no `--no-sim-tools`). You do **not** need to run `bash PX4-Autopilot/Tools/setup/ubuntu.sh` after cloning. The repo is cloned in postCreateCommand into a **Docker volume** (`astreo-px4-autopilot`) so the clone runs only when the volume is empty. The first time you create the container it can take ~10 minutes; later reopens/rebuilds reuse the volume and skip the clone. To force a fresh clone (e.g. after upgrading PX4 upstream), remove the volume: `docker volume rm astreo-px4-autopilot`, then reopen in container.

---

## Building the image on Apple Silicon (M1/M2)

Build the image yourself so you’re not relying on a pre-published base image:

```bash
cd /path/to/astreo
docker build --platform linux/arm64 -f .devcontainer/Dockerfile -t astreo-dev .
```

- `--platform linux/arm64` targets ARM64 (required on M1/M2 for native build).
- The Dockerfile fetches PX4’s `ubuntu.sh` and `requirements.txt` from GitHub; no local PX4 clone is needed at **build** time.
- First build can take a while (PX4 deps + Gazebo + ROS 2).

To use this pre-built image in the devcontainer instead of building from the Dockerfile, you can switch `devcontainer.json` to use `"image": "astreo-dev"` instead of `"build"`.

---

## Using the devcontainer

1. Open the **astreo** folder in Cursor and run **Reopen in Container** (or Command Palette: “Dev Containers: Reopen in Container”). The first time it will build the image, then clone PX4-Autopilot to `/root/PX4-Autopilot` (postCreateCommand).

2. Inside the container:
   ```bash
   source /opt/ros/jazzy/setup.bash
   cd /workspaces/astreo
   colcon build
   source install/setup.bash
   ```

3. **Run PX4 SITL + Gazebo** (in a terminal inside the container). PX4-Autopilot is already at `/root/PX4-Autopilot`:
   ```bash
   cd /root/PX4-Autopilot
   make px4_sitl gz_x500
   ```
   (Or `jmavsim` for the classic simulator.) In another terminal, launch the astreo stack and MAVROS as needed.

**QGroundControl on the host (e.g. Mac):** The devcontainer maps container ports to **different** host ports so QGC can connect without “address already in use”: GCS is **15550→14550**, onboard is **15540→14540**. In QGC: **Application Settings** → **Comm Links** → one UDP link. In **Server Addresses** add **`127.0.0.1:15550`** and click **Add Server**. Save and connect. Do **not** use “Listen on 14550” on the host—that conflicts with Docker; turn off AutoConnect for UDP and use only this link.

**QGC still “Disconnected” / “address already in use”:**

1. **Recreate the container** – Fully exit the dev container, then “Reopen in Container” so Docker uses the new mapping. In Docker Desktop the astreo container should show **15550:14550 (UDP)** and **15540:14540 (UDP)**.
2. **Use Server Address in QGC** – Add **127.0.0.1:15550** under **Server Addresses** in the UDP link (do not rely on listening on 14550).
3. **Ignore the Cursor “hybrid port forwarding” notice** – It only affects IDE TCP forwarding, not UDP or Docker.

**Test the path from your Mac:** With SITL running in the container, from a terminal on the **Mac** run: `pip install pymavlink && python3 scripts/test_gcs_connection.py` (from the astreo repo). If you see "Got HEARTBEAT", the path works and the problem is QGC link config (see checklist below). If "No heartbeat", the problem is Docker or PX4.

**QGC link checklist (must all be true):** Application Settings → Comm Links → your UDP link: **(1)** In "Server Addresses" the list shows **127.0.0.1:15550** (you clicked Add Server after typing it). **(2)** The link is **Connected** (toggle on / green). **(3)** AutoConnect for UDP is **off** so only this link is active.

If you only need to arm/takeoff without a GCS (e.g. for MAVROS), you can run in the PX4 shell: `param set NAV_DLL_ACT 0` and retry.

### SITL: "Arming denied: Resolve system health failures first"

If `commander arm` or `commander takeoff` fails with preflight warnings, try the following:

| Preflight failure | Cause | What to do |
|-------------------|--------|------------|
| **ekf2 missing data** | EKF2 has no sensor data yet (common in the first seconds after Gazebo starts). | Wait **5–10 seconds** after the sim is up so the Gazebo↔PX4 bridge can feed IMU/baro. Then try arming again. |
| **system power unavailable** | Simulated power/battery not reported as valid yet. | Same as above: wait a few seconds. If it persists, ensure you are using the default `gz_x500` world and model. |
| **No connection to the GCS** | PX4 is configured to require a ground station link to arm (`NAV_DLL_ACT` &gt; 0). | Either connect a GCS (e.g. QGroundControl on UDP 14550), or **disable the check** in the PX4 shell: `param set NAV_DLL_ACT 0` (then try arming again). |

For headless/automated runs (e.g. CI or MAVROS-only), run once in the PX4 shell after startup:

```bash
param set NAV_DLL_ACT 0
```

---

## References

- [PX4 Docker containers](https://docs.px4.io/main/en/test_and_ci/docker#px4_containers)
- [PX4 Ubuntu setup (ubuntu.sh)](https://docs.px4.io/main/en/dev_setup/dev_env_linux_ubuntu)
- [PX4 Dockerfile](https://github.com/PX4/PX4-Autopilot/blob/main/Tools/setup/Dockerfile)
- [PX4 devcontainer (reference)](https://github.com/PX4/PX4-Autopilot/blob/main/.devcontainer/devcontainer.json)
