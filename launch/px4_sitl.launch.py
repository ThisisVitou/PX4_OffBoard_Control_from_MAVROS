#!/usr/bin/env python3
import os
from launch import LaunchDescription
from launch.actions import SetEnvironmentVariable, ExecuteProcess, TimerAction
from ament_index_python.packages import get_package_share_directory

def generate_launch_description():
    """
    Launch PX4 SITL with Gazebo using the local x500_depth model.
    Sets GZ_SIM_RESOURCE_PATH to prioritize local models over PX4-Autopilot defaults.
    """
    launch_action = []
    # Get the package directory
    package_dir = get_package_share_directory('offboard_mavros_controller_test')
    models_dir = os.path.join(package_dir, 'models')
    worlds_dir = os.path.join(package_dir, 'world')

    set_env = SetEnvironmentVariable(
            name='GZ_SIM_RESOURCE_PATH',
            value=f"{models_dir}:{worlds_dir}:{os.getenv('GZ_SIM_RESOURCE_PATH', '')}")
    
    launch_px4 = ExecuteProcess(
            cmd=['PX4_GZ_WORLD=tugbot_depot make px4_sitl gz_x500_depth'],
            cwd='/home/fishman/PX4-Autopilot',  # your PX4 path
            output='screen',
            shell=True)


    launch_action.append(set_env)
    launch_action.append(launch_px4)

    return LaunchDescription(launch_action)

