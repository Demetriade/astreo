# Astreo devcontainer: PX4 dev environment (same as RPi imaging) + ROS 2 Jazzy + MAVROS.
# Based on PX4's official setup: https://github.com/PX4/PX4-Autopilot/blob/main/Tools/setup/Dockerfile
# and https://docs.px4.io/main/en/test_and_ci/docker.html
# Build on M1/M2: docker build --platform linux/arm64 -f .devcontainer/Dockerfile -t astreo-dev .
FROM ubuntu:24.04

LABEL maintainer="astreo"

ENV DEBIAN_FRONTEND=noninteractive
ENV LANG=C.UTF-8
ENV LC_ALL=C.UTF-8
ENV DISPLAY=:99
ENV TERM=xterm
ENV TZ=UTC
ENV RUNS_IN_DOCKER=true

# SITL UDP ports (PX4 commonly uses these LOCAL ports inside container):
# - 18570: GCS link listens here (sends to remote 14550)
# - 14580: onboard/companion link listens here (sends to remote 14540)
# - 14280/13030: other links (optional)
EXPOSE 18570/udp
EXPOSE 14580/udp
EXPOSE 14280/udp
EXPOSE 13030/udp

# ---- PX4 development environment (mirrors ubuntu.sh for RPi imaging) ----
# Fetch PX4 setup scripts from upstream (no local PX4 clone required at build time).
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl \
    && curl -sSL -o /tmp/ubuntu.sh "https://raw.githubusercontent.com/PX4/PX4-Autopilot/main/Tools/setup/ubuntu.sh" \
    && curl -sSL -o /tmp/requirements.txt "https://raw.githubusercontent.com/PX4/PX4-Autopilot/main/Tools/setup/requirements.txt" \
    && chmod +x /tmp/ubuntu.sh \
    && apt-get clean && rm -rf /var/lib/apt/lists/*

# Run full PX4 env setup (NuttX + sim tools so SITL and Gazebo work).
# This is the same as running ubuntu.sh after cloning on bare Ubuntu; no need to run it again after the repo is cloned in the container.
RUN bash /tmp/ubuntu.sh

# Git safe.directory for mounted repos
RUN git config --global --add safe.directory '*'

# Xtensa path if present (x86_64 build)
ENV PATH="${PATH}:/opt/xtensa-esp-elf/bin"

# ---- ROS 2 Jazzy + MAVROS (astreo stack) ----
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && curl -sSL https://raw.githubusercontent.com/ros/rosdistro/master/ros.key -o /usr/share/keyrings/ros-archive-keyring.gpg \
    && echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/ros-archive-keyring.gpg] http://packages.ros.org/ros2/ubuntu $(. /etc/os-release && echo $UBUNTU_CODENAME) main" \
    | tee /etc/apt/sources.list.d/ros2.list > /dev/null \
    && apt-get clean && rm -rf /var/lib/apt/lists/*

RUN apt-get update && apt-get upgrade -y \
    && apt-get install -y --no-install-recommends \
    ros-jazzy-desktop \
    ros-dev-tools \
    ros-jazzy-mavros \
    ros-jazzy-mavros-msgs \
    python3-colcon-common-extensions \
    python3-rosdep \
    geographiclib-tools \
    && apt-get clean && rm -rf /var/lib/apt/lists/*

# GeographicLib datasets required by MAVROS (geoid/gravity/magnetic).
RUN /opt/ros/jazzy/lib/mavros/install_geographiclib_datasets.sh

RUN echo "source /opt/ros/jazzy/setup.bash" >> /etc/bash.bashrc

ENV ROS_DISTRO=jazzy

# PX4-Autopilot is cloned at /root/PX4-Autopilot by devcontainer postCreateCommand.
# From inside the container: cd /root/PX4-Autopilot && make px4_sitl gz_x500 (or jmavsim, etc.)
WORKDIR /root

CMD ["/bin/bash"]
