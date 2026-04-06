# Offboard MAVROS Controller Prototype

Student: Saroeun Norakvitou (Intern) Direct Mentor: Yong Ann Voeurn (PhD Candidate) Supervisor: Prof. Doyun Lee — Georgia Southern University ROS Distribution: ROS 2 Humble | Simulator: Ignition Gazebo 8.11 (Harmonic)

A ROS2 package for testing offboard control of PX4-based vehicles using MAVROS middleware. This package provides nodes to communicate with PX4 autopilots via MAVProxy and execute offboard control commands.

Map, Launch files, World are from the source folder of PX4 autopilots. I'll push another version with everything inside.

## Overview

This package demonstrates how to:
- Set up MAVROS communication with PX4 autopilot
- Implement offboard control modes
- Send trajectory and control commands to PX4 vehicles
- Test vehicle telemetry and state management

## Prerequisites

Before using this package, ensure you have the following installed:

1. **ROS2** (recommend Humble)
2. **MAVROS** package (`ros-humble-mavros`, `ros-humble-mavros-extras`)
3. **MicroXRCE Agent** for DDS bridging
4. **PX4 Autopilot** source code (for running SITL simulator)
5. **QGroundControl** (optional, for monitoring)

*** for PX4 and MircorXRCE Agent (https://docs.px4.io/main/en/ros2/user_guide#installation-setup) for this instruction for the setup.

For Rtab-map and Fast_Lio
1. **Fast_Lio** 
2. **Rtap-map**

## Quick Start

This package requires three main components running simultaneously:

### 1. Start the MicroXRCE Agent

In a terminal, run:

```bash
MicroXRCEAgent udp4 -p 8888
```

### 2. Launch MAVROS and Connect to PX4

In another terminal, run:
```bash
ros2 launch mavros px4.launch fcu_url:=udp://:14540@localhost:14557
```
This command:
- Launches the MAVROS node
- Sets up communication with PX4 on UDP port 14540 (receiver)
- Connects to localhost on port 14557 (sender)
- Enables MAVLink bridging between PX4 simulator and ROS2

### 3. Launch PX4 SITL

```bash
cd /PX4-Autopilot
make px4_sitl gz_x500
#base drone
```
if you launch the simulation for the first time or you change the model, it will ask for GPS, either you open QGroundControl or set that command to run without GPS.

Run it on the same terminal as the px4_sitl
```bash
param set NAV_DLL_ACT 0
param set NAV_RCL_ACT 0
param set COM_RCL_EXCEPT 4
```

This launches the PX4 SITL (Software In The Loop) simulator with the X500 quadrotor model using Gazebo.


This agent bridges ROS2 DDS with PX4, enabling communication between your ROS2 nodes and the PX4 autopilot.

### Run the Offboard Control Node

In a third terminal:
```bash
source ~/ros2_ws/install/setup.bash
ros2 run offboard_mavros_controller_test offboard_node
```

Or for the alternative node:
```bash
ros2 run offboard_mavros_controller_test my_offboard_node
```

### Running with Rtap-map
1. Start the MicroXRCE Agent
2. Launch MAVROS and Connect to PX4
3. Launch PX4 SITL with gz_x500_depth

```bash
PX4_GZ_WORLD="Use the existing map from PX4_autopilot" make px4_sitl gz_x500_depth
```

in another terminal

```bash
#bridge topic from gazebo to ros2 topic
ros2 run ros_gz_bridge parameter_bridge /world/tugbot_depot/model/x500_depth_0/link/camera_link/sensor/IMX214/image@sensor_msgs/msg/Image[gz.msgs.Image /world/tugbot_depot/model/x500_depth_0/link/camera_link/sensor/IMX214/camera_info@sensor_msgs/msg/CameraInfo[gz.msgs.CameraInfo /depth_camera@sensor_msgs/msg/Image[gz.msgs.Image /model/x500_depth_0/odometry_with_covariance@nav_msgs/msg/Odometry[gz.msgs.OdometryWithCovariance
/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock

```
```bash
#publish camera position 
ros2 run tf2_ros static_transform_publisher 0 0 0 -1.5707 0 -1.5707 x500_depth_0/base_link camera_link
```
```bash
#run Rtap-map
ros2 launch rtabmap_launch rtabmap.launch.py     rtabmap_args:="--delete_db_on_start"     rgb_topic:=/world/tugbot_depot/model/x500_depth_0/link/camera_link/sensor/IMX214/image     depth_topic:=/depth_camera     camera_info_topic:=/world/tugbot_depot/model/x500_depth_0/link/camera_link/sensor/IMX214/camera_info     frame_id:=x500_depth_0/base_link     approx_sync:=true     qos:=2     visual_odometry:=true     use_sim_time:=true
```



## Note
- There are no 3D Lidar in the PX4 autopilot folder, for this prototype you can't test mapping with Fast_Lio
## Troubleshooting

### Connection Issues
- Verify PX4 simulator is running and listening on port 14540
- Check firewall settings allow UDP traffic
- Ensure MicroXRCE Agent is running before launching MAVROS

### MAVROS Launch Fails
- Check that the px4.launch file exists in mavros_extras
- Verify the FCU URL format: `udp://:14540@localhost:14557`
- Review MAVROS logs for detailed error messages

### Offboard Mode Not Engaging
- Ensure vehicle has GPS lock (in simulation, this happens automatically)
- Check that MAVROS is successfully connected to PX4
- Verify offboard mode is enabled in PX4 configuration
