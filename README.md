# Offboard MAVROS Controller Prototype

Student: Saroeun Norakvitou (Intern) Direct Mentor: Yong Ann Voeurn (PhD Candidate) Supervisor: Prof. Doyun Lee — Georgia Southern University ROS Distribution: ROS 2 Humble | Simulator: Ignition Gazebo 8.11 (Harmonic)

A ROS2 package for testing offboard control of PX4-based vehicles using MAVROS middleware. This package provides nodes to communicate with PX4 autopilots via MAVProxy and execute offboard control commands.

Map, Launch files, World are from the source folder of PX4 autopilots and are now bundled in this package for easy distribution.

## Overview

This package demonstrates how to:
- Set up MAVROS communication with PX4 autopilot
- Implement offboard control modes
- Send trajectory and control commands to PX4 vehicles
- Test vehicle telemetry and state management

## Installation & Setup

### 1. Install ROS2 Humble

Follow the official [ROS2 Humble installation guide](https://docs.ros.org/en/humble/Installation.html).

### 2. Install MAVROS and Dependencies

```bash
sudo apt-get update
sudo apt-get install ros-humble-mavros ros-humble-mavros-extras
sudo apt-get install ros-humble-ros-gz-bridge
```

### 3. Install MicroXRCE Agent

Follow the [PX4 ROS2 User Guide](https://docs.px4.io/main/en/ros2/user_guide.html#installation-setup) for installation.

Quick install:
```bash
git clone https://github.com/eProsima/Micro-XRCE-DDS-Agent.git
cd Micro-XRCE-DDS-Agent
mkdir build && cd build
cmake .. && make && sudo make install
```

### 4. Install and Build PX4-Autopilot

```bash
cd ~
git clone https://github.com/PX4/PX4-Autopilot.git --recursive
cd PX4-Autopilot
bash ./Tools/setup/ubuntu.sh

# Build for SITL
make px4_sitl_default gazebo-classic
```

For more details, see [PX4 Development Setup](https://docs.px4.io/main/en/dev_setup/building_px4.html).

### 5. Clone and Build This Package

```bash
cd ~/ros2_ws/src
git clone <this-repo-url> offboard_mavros_controller_test
cd ~/ros2_ws
colcon build --packages-select offboard_mavros_controller_test
source install/setup.bash
```

### Package Directory Structure

After building, the package installs resources to `~/ros2_ws/install/offboard_mavros_controller_test/share/`:

```
offboard_mavros_controller_test/share/
├── launch/
│   └── simulation.launch.py          # Main unified launch file
├── config/
│   ├── params.yaml
│   └── ros_gz_bridge.yaml            # Topic bridge configuration
├── world/
│   └── tugbot_depot.sdf              # Gazebo world definition
└── models/
    ├── drone_x500/                   # Drone models
    │   ├── px4vision/
    │   ├── x500_depth/
    │   └── x500_lidar_3d/
    └── sensors/                      # Sensor models
        ├── lidar_3d_v2/
        └── OakD-Lite/
```

These resources are automatically discovered by ROS2 and Gazebo when you use the launch file.

## Quick Start

### Automatic Setup (Recommended)

All components (MicroXRCE Agent, PX4 SITL, MAVROS, and offboard nodes) are started with a single command:

```bash
# Build the package first (if not already done)
cd ~/ros2_ws
colcon build --packages-select offboard_mavros_controller_test
source install/setup.bash

# Launch everything
ros2 launch offboard_mavros_controller_test simulation.launch.py
```

This unified launch file automatically:
- Starts the MicroXRCE Agent (DDS bridge)
- Launches PX4 SITL simulator with Gazebo using bundled models and world
- Initializes MAVROS communication bridge
- Loads your offboard control node
- Sets up environment variables for model/world discovery

**Launch Arguments** (optional customization):

```bash
# Use a different drone model (x500_depth, x500_lidar_3d, px4vision)
ros2 launch offboard_mavros_controller_test simulation.launch.py model:=x500_lidar_3d

# Use different offboard node (offboard_node or my_offboard_node)
ros2 launch offboard_mavros_controller_test simulation.launch.py offboard_node:=my_offboard_node

# Specify custom PX4-Autopilot location
ros2 launch offboard_mavros_controller_test simulation.launch.py \
    px4_autopilot_dir:=/custom/path/to/PX4-Autopilot
```

### Manual Setup (Advanced)

If you prefer to run components separately:

#### 1. Start the MicroXRCE Agent

In a terminal, run:

```bash
MicroXRCEAgent udp4 -p 8888
```

#### 2. Launch PX4 SITL

In another terminal:
```bash
cd ~/PX4-Autopilot
# For x500_depth model
make px4_sitl gz_x500_depth
```

When launching for the first time or changing models, PX4 may ask for GPS configuration. Use QGroundControl or set these parameters:

```bash
param set NAV_DLL_ACT 0
param set NAV_RCL_ACT 0
param set COM_RCL_EXCEPT 4
```

#### 3. Launch MAVROS

In a third terminal:
```bash
ros2 launch mavros px4.launch fcu_url:=udp://:14540@localhost:14557
```

This establishes the communication bridge between ROS2 and PX4.

#### 4. Launch Offboard Control Node

In a fourth terminal:
```bash
source ~/ros2_ws/install/setup.bash
ros2 run offboard_mavros_controller_test offboard_node
```

Or use the alternative node:
```bash
ros2 run offboard_mavros_controller_test my_offboard_node
```

### Model Variants

The package includes three drone model configurations:
- **x500_depth**: X500 quadrotor with depth camera (OAK-D Lite)
- **x500_lidar_3d**: X500 quadrotor with 3D LiDAR
- **px4vision**: X500 quadrotor with RGB camera (basic)

Select the model when launching:
```bash
ros2 launch offboard_mavros_controller_test simulation.launch.py model:=x500_lidar_3d
```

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



## Troubleshooting

### Launch File Won't Start
**Error:** `No such file or directory: 'MicroXRCEAgent'`
- **Solution:** Install MicroXRCE Agent. See Installation & Setup section.

**Error:** `Package 'offboard_mavros_controller_test' not found`
- **Solution:** Ensure you've sourced the setup file: `source ~/ros2_ws/install/setup.bash`

### PX4 SITL Fails to Start
**Error:** `make: PX4-Autopilot: No such file or directory`
- **Solution:** PX4-Autopilot not found at default location. Use:
  ```bash
  ros2 launch offboard_mavros_controller_test simulation.launch.py \
      px4_autopilot_dir:=/path/to/your/PX4-Autopilot
  ```

**Error:** Models not found in Gazebo
- **Solution:** Verify bundled models are installed correctly:
  ```bash
  ros2 pkg prefix offboard_mavros_controller_test
  # Should show a valid path
  ls $(ros2 pkg prefix offboard_mavros_controller_test)/share/offboard_mavros_controller_test/models/
  ```

### MAVROS Connection Issues
**Error:** `MAVROS: Cannot connect to autopilot`
- **Solution:** 
  1. Verify PX4 SITL is running and listening on port 14540: `netstat -tuan | grep 14540`
  2. Ensure firewall allows UDP: `sudo ufw allow 14540/udp`
  3. Check MicroXRCE Agent is running: `pgrep -f MicroXRCEAgent`

**Error:** `FCU: TIMEOUT` messages in MAVROS output
- **Solution:** PX4 simulator may be slow to start. Wait a few seconds before launch completes.

### Offboard Mode Not Engaging
- Ensure vehicle has GPS lock (automatic in simulation)
- Check vehicle status with: `ros2 topic echo /vehicle_status`
- Verify offboard setpoints are being published: `ros2 topic echo /fmu/in/trajectory_setpoint`

### Model-Specific Issues
**x500_lidar_3d doesn't work:**
- Ensure Gazebo packages include LiDAR plugin support
- Check PX4 Ignition Gazebo compatibility

**Camera topics not appearing:**
- Verify the bundled camera sensor models are present in models/sensors/
- Check Gazebo logs for sensor initialization errors: `rm -rf ~/.gazebo/logs && ros2 launch ...`

### Gazebo Display Issues
**Error:** Gazebo window shows black or doesn't appear
- **Possible causes:** GPU drivers, display server issues
- **Solutions:**
  1. Enable dummy video device: `export LIBGL_ALWAYS_INDIRECT=1` before launch
  2. Use headless Gazebo: Add `headless:=1` to launch file (if supported)
  3. Update GPU drivers: `sudo apt-get install nvidia-driver-XXX`

### Network/Port Conflicts
**Error:** `Address already in use` for port 14540/14557
- **Solution:** Kill existing PX4 processes:
  ```bash
  pkill -f px4
  pkill -f gazebo
  sleep 2 && ros2 launch offboard_mavros_controller_test simulation.launch.py
  ```

### Additional Mapping/SLAM (Optional)

For RTABMap + Fast-LIO, see the manual commands at the end of this README. Note: Fast-LIO is not supported with current 3D LiDAR models.
