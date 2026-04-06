#!/usr/bin/env python3

from geometry_msgs.msg import PoseStamped
from mavros_msgs.msg import State
from mavros_msgs.srv import CommandBool, SetMode


import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
import math


class OffboardControl(Node):
    """OFFBOARD mode control node."""

    def __init__(self):
        super().__init__('offb_node_py')

        # Current state
        self.current_state = State()
        self.current_pose = PoseStamped()
        self.pose_received = False          # Flag to know if we got a pose

        # State subscriber
        self.state_sub = self.create_subscription(State, '/mavros/state', self.state_cb, 10)

        self.local_pos_sub = self.create_subscription(
            PoseStamped, '/mavros/local_position/pose', self.local_pos_cb, qos_profile_sensor_data)

        # Local position publisher
        self.local_pos_pub = self.create_publisher(
            PoseStamped, '/mavros/setpoint_position/local', 10)
        
        # Service clients
        self.arming_client = self.create_client(CommandBool, '/mavros/cmd/arming')
        self.set_mode_client = self.create_client(SetMode, '/mavros/set_mode')

        # Wait for services
        self.get_logger().info('Waiting for MAVROS services...')
        self.wait_for_services()
        self.get_logger().info('MAVROS services are ready!')

        # Setpoint publishing MUST be faster than 2Hz
        self.timer = self.create_timer(1.0 / 20.0, self.timer_callback)

        self.waypoints = [
            self.create_waypoint(0.0, 0.0, 0.0, 0),    # wp1 (Ground)
            self.create_waypoint(0.0, 0.0, 2.0, 0),    # wp2 (Takeoff)
            self.create_waypoint(5.0, 0.0, 2.0, 0),    # wp3
            self.create_waypoint(5.0, 0.0, 2.0, 90),   # wp4 (Turn)
            self.create_waypoint(5.0, 3.0, 2.0, 90),   # wp5
            self.create_waypoint(5.0, 3.0, 2.0, 180),  # wp6 (Turn)
            self.create_waypoint(0.0, 3.0, 2.0, 180)   # wp7
        ]
        self.current_wp_index = 0

        # Control variables
        self.setpoint_counter = 0
        self.last_req_time = self.get_clock().now()
        self.offboard_requested = False
        self.arm_requested = False

    def create_waypoint(self, x, y, z, yaw_degrees=0.0):
            wp = PoseStamped()
            wp.pose.position.x = float(x)
            wp.pose.position.y = float(y)
            wp.pose.position.z = float(z)
            
            # Convert yaw to quaternion
            yaw_rad = math.radians(yaw_degrees)
            wp.pose.orientation.x = 0.0
            wp.pose.orientation.y = 0.0
            wp.pose.orientation.z = math.sin(yaw_rad / 2.0)
            wp.pose.orientation.w = math.cos(yaw_rad / 2.0)
            
            return wp

    def local_pos_cb(self, msg):
        self.current_pose = msg
        self.pose_received = True          # Mark that we have a valid pose

    def get_distance_to_target(self):
        target = self.waypoints[self.current_wp_index].pose.position
        current = self.current_pose.pose.position
        
        dx = target.x - current.x
        dy = target.y - current.y
        dz = target.z - current.z
        
        return math.sqrt(dx**2 + dy**2 + dz**2)
    
    def get_yaw_error(self):
        target_q = self.waypoints[self.current_wp_index].pose.orientation
        current_q = self.current_pose.pose.orientation
        
        target_yaw  = math.atan2(2*(target_q.w*target_q.z + target_q.x*target_q.y), 
                                1 - 2*(target_q.y**2 + target_q.z**2))
        current_yaw = math.atan2(2*(current_q.w*current_q.z + current_q.x*current_q.y), 
                                1 - 2*(current_q.y**2 + current_q.z**2))
        
        error = abs(target_yaw - current_yaw)
        if error > math.pi:
            error = 2*math.pi - error
        return error

    def state_cb(self, msg):
        """State callback."""
        self.current_state = msg

    def wait_for_services(self):
        """Wait for all services to be available."""
        while not self.arming_client.wait_for_service(timeout_sec=1.0):
            self.get_logger().info('Waiting for arming service...')

        while not self.set_mode_client.wait_for_service(timeout_sec=1.0):
            self.get_logger().info('Waiting for set_mode service...')

    def set_mode(self, mode: str):
        """Set flight mode asynchronously."""
        req = SetMode.Request()
        req.custom_mode = mode
        self.set_mode_client.call_async(req)

    def arm(self):
        """Arm the vehicle asynchronously."""
        req = CommandBool.Request()
        req.value = True
        self.arming_client.call_async(req)

    def land(self):
        """Command the vehicle to land by switching to AUTO.LAND mode."""
        req = SetMode.Request()
        req.custom_mode = 'AUTO.LAND'
        future = self.set_mode_client.call_async(req)
        rclpy.spin_until_future_complete(self, future, timeout_sec=2.0)
        if future.done():
            self.get_logger().info('Land command sent')
        else:
            self.get_logger().warn('Land command timed out')

    def timer_callback(self):
        """Execute the main control loop callback."""
        # Wait for Flight Controller connection
        if not self.current_state.connected:
            return

         # --- Wait for a valid pose before proceeding ---
        if not self.pose_received:
            # Publish the first waypoint (ground) to keep the stream alive
            self.local_pos_pub.publish(self.waypoints[0])
            return

        # Send a few setpoints before starting OFFBOARD mode
        if self.setpoint_counter < 100:
            self.local_pos_pub.publish(self.waypoints[0])
            self.setpoint_counter += 1
            return

        current_time = self.get_clock().now()
        time_since_last_req = (current_time - self.last_req_time).nanoseconds / 1e9

        # Try to enable OFFBOARD mode
        if self.current_state.mode != 'OFFBOARD' and time_since_last_req > 5.0:
            self.set_mode('OFFBOARD')
            if not self.offboard_requested:
                self.get_logger().info('OFFBOARD mode requested')
                self.offboard_requested = True
            self.last_req_time = current_time

        # Try to arm the vehicle
        elif not self.current_state.armed and time_since_last_req > 5.0:
            self.arm()
            if not self.arm_requested:
                self.get_logger().info('Arming requested')
                self.arm_requested = True
            self.last_req_time = current_time

        # Check distance and progress waypoints if flying
        if self.current_state.mode == 'OFFBOARD' and self.current_state.armed:
            distance = self.get_distance_to_target()
            acceptance_radius = 1.5  # 1 meter acceptance radius 

            if distance < acceptance_radius:
                self.get_logger().info(f'Distance to target: {distance:.2f} m')
                self.get_logger().info(f'Waypoint {self.current_wp_index} reached!')
                if self.current_wp_index < len(self.waypoints) - 1:
                    self.current_wp_index += 1
                else:
                    self.get_logger().info('Mission Complete. Landing...')
                    self.land()
                    return # Stop publishing waypoints after landing sequence starts

        # Continue publishing the active setpoint
        self.local_pos_pub.publish(self.waypoints[self.current_wp_index])


def main(args=None):
    rclpy.init(args=args)

    try:
        offboard_control = OffboardControl()

        # Wait for FCU connection
        offboard_control.get_logger().info('Waiting for FCU connection...')
        while rclpy.ok() and not offboard_control.current_state.connected:
            rclpy.spin_once(offboard_control, timeout_sec=0.1)

        offboard_control.get_logger().info('FCU connected! Starting OFFBOARD control...')

        rclpy.spin(offboard_control)

    except KeyboardInterrupt:
        offboard_control.get_logger().info('OFFBOARD control interrupted by user')
        offboard_control.get_logger().info('Landing...')
        offboard_control.land()
    except Exception as e:
        print(f'An error occurred: {e}')
        if 'offboard_control' in locals():
            offboard_control.get_logger().info('Landing due to error...')
            offboard_control.land()
    finally:
        if 'offboard_control' in locals():
            offboard_control.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()