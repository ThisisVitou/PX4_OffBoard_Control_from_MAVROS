# Offboard MAVROS Controller Test

A ROS2 package for testing offboard control of PX4-based vehicles using MAVROS middleware. This package provides nodes to communicate with PX4 autopilots via MAVProxy and execute offboard control commands.

## Overview

This package demonstrates how to:
- Set up MAVROS communication with PX4 autopilot
- Implement offboard control modes
- Send trajectory and control commands to PX4 vehicles
- Test vehicle telemetry and state management

## Prerequisites

Before using this package, ensure you have the following installed:

1. **ROS2** (recommend Humble or later)
2. **MAVROS** package (`ros-humble-mavros`, `ros-humble-mavros-extras`)
3. **MicroXRCE Agent** for DDS bridging
4. **PX4 Autopilot** source code (for running SITL simulator)
5. **QGroundControl** (optional, for monitoring)

## Running PX4 SITL Simulator

Before launching MAVROS, start the PX4 simulator in a dedicated terminal:

```bash
cd /PX4-Autopilot
make px4_sitl gz_x500
```

This launches the PX4 SITL (Software In The Loop) simulator with the X500 quadrotor model using Gazebo.

## Quick Start

This package requires three main components running simultaneously:

### 1. Start the MicroXRCE Agent

In a terminal, run:
```bash
MicroXRCEAgent udp4 -p 8888
```

This agent bridges ROS2 DDS with PX4, enabling communication between your ROS2 nodes and the PX4 autopilot.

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

### 3. Run the Offboard Control Node

In a third terminal:
```bash
source ~/ros2_ws/install/setup.bash
ros2 run offboard_mavros_controller_test offboard_node
```

Or for the alternative node:
```bash
ros2 run offboard_mavros_controller_test my_offboard_node
```

## Nodes

### offboard_node.py
Main offboard control node for PX4 vehicle command execution.

### my_offboard_node.py
Alternative offboard control implementation for testing purposes.

## Testing

Run the test suite:
```bash
cd ~/ros2_ws
colcon test --packages-select offboard_mavros_controller_test
```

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

## References

- [ROS2 Documentation](https://docs.ros.org/en/humble/)
- [MAVROS GitHub](https://github.com/mavlink/mavros)
- [PX4 Offboard Control](https://docs.px4.io/main/en/ros/external_position_estimation.html)
- [PX4 Simulation with SITL](https://docs.px4.io/main/en/simulation/sitl.html)
