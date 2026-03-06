"""Launch MAVROS (SITL by default), control and behavior nodes."""

import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.launch_description_sources import AnyLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    mavros_share = get_package_share_directory("mavros")
    px4_launch = os.path.join(mavros_share, "launch", "px4.launch")

    return LaunchDescription([
        DeclareLaunchArgument(
            "fcu_url",
            default_value="udp://:14540@127.0.0.1:14580",
            description="MAVROS FCU URL: bind 14540, connect to PX4 SITL on 14580.",
        ),
        DeclareLaunchArgument("mission", default_value="square",
                             description="Mission: square | takeoff | move_local"),
        DeclareLaunchArgument("altitude_m", default_value="2.0"),
        DeclareLaunchArgument("square_size_m", default_value="3.0"),
        DeclareLaunchArgument("hold_s", default_value="2.0"),
        DeclareLaunchArgument("start_delay_s", default_value="2.0"),
        DeclareLaunchArgument("mavros_prefix", default_value="mavros"),
        IncludeLaunchDescription(
            AnyLaunchDescriptionSource(px4_launch),
            launch_arguments={"fcu_url": LaunchConfiguration("fcu_url")}.items(),
        ),
        Node(
            package="control",
            executable="control_node",
            name="control_node",
            output="screen",
            parameters=[{
                "setpoint_rate_hz": 20.0,
                "prestream_s": 1.2,
                "post_land_delay_s": 2.0,
                "mavros_prefix": LaunchConfiguration("mavros_prefix"),
            }],
        ),
        Node(
            package="behavior",
            executable="behavior_node",
            name="behavior_node",
            output="screen",
            parameters=[{
                "mission": LaunchConfiguration("mission"),
                "altitude_m": LaunchConfiguration("altitude_m"),
                "square_size_m": LaunchConfiguration("square_size_m"),
                "hold_s": LaunchConfiguration("hold_s"),
                "start_delay_s": LaunchConfiguration("start_delay_s"),
            }],
        ),
    ])
