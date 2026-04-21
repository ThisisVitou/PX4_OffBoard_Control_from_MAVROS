#!/usr/bin/env python3

import sys
import select
import termios
import tty
import threading
import time

import rclpy
from rclpy.node import Node

from geometry_msgs.msg import Twist
from mavros_msgs.msg import State
from mavros_msgs.srv import CommandBool, SetMode

# Key mapping configuration (x, y, z, yaw)
MOVE_BINDINGS = {
    'w': (1.0, 0.0, 0.0, 0.0),   # Move Forward (Pitch Down)
    's': (-1.0, 0.0, 0.0, 0.0),  # Move Backward (Pitch Up)
    'a': (0.0, 1.0, 0.0, 0.0),   # Move Left (Roll Left)
    'd': (0.0, -1.0, 0.0, 0.0),  # Move Right (Roll Right)
    'q': (0.0, 0.0, 0.0, 1.0),   # Yaw Left
    'e': (0.0, 0.0, 0.0, -1.0),  # Yaw Right
    'r': (0.0, 0.0, 1.0, 0.0),   # Move Up (Altitude)
    'f': (0.0, 0.0, -1.0, 0.0),  # Move Down (Altitude)
}

class ManualControl(Node):
    """Manual control node for testing with Velocity setpoints."""

    def __init__(self):
        super().__init__('manual_control_node')

        # Current state
        self.current_state = State()

        # State subscriber
        self.state_sub = self.create_subscription(State, '/mavros/state', self.state_cb, 10)

        # Velocity publisher
        self.vel_pub = self.create_publisher(
            Twist, '/mavros/setpoint_velocity/cmd_vel_unstamped', 10)
        
        # Service clients
        self.arming_client = self.create_client(CommandBool, '/mavros/cmd/arming')
        self.set_mode_client = self.create_client(SetMode, '/mavros/set_mode')

        # Wait for services
        self.get_logger().info('Waiting for MAVROS services...')
        self.wait_for_services()
        self.get_logger().info('MAVROS services are ready!')

        # Control variables
        self.setpoint_counter = 0
        self.last_req_time = self.get_clock().now()
        self.offboard_requested = False
        self.arm_requested = False

        # Target Velocity variables
        self.target_x = 0.0
        self.target_y = 0.0
        self.target_z = 0.0
        self.target_yaw = 0.0
        
        # Last keypress time to implement auto-hover on release
        self.last_key_time = time.time()
        self.key_timeout = 0.15 # seconds

        # Setpoint publishing MUST be faster than 2Hz
        self.timer = self.create_timer(1.0 / 20.0, self.timer_callback)

        # Terminal settings for reading keys
        self.settings = termios.tcgetattr(sys.stdin)
        
        # Start keyboard reader thread
        self.key_thread = threading.Thread(target=self.keyboard_reader_thread, daemon=True)
        self.key_thread.start()
        
        msg =   """
                --- Manual Velocity Control Started ---
                Hold keys to move, release to hover!

                Directional Pad:
                        W (Forward)
                A (Left)   S (Back)   D (Right)

                Height & Yaw:
                R (Up)       Q (Yaw Left)
                F (Down)     E (Yaw Right)

                Press Ctrl+C to quit (and trigger land)
                ---------------------------------------
                """
        self.get_logger().info(msg)

    def get_key(self):
        tty.setraw(sys.stdin.fileno())
        rlist, _, _ = select.select([sys.stdin], [], [], 0.05)
        if rlist:
            key = sys.stdin.read(1)
        else:
            key = ''
        termios.tcsetattr(sys.stdin, termios.TCSADRAIN, self.settings)
        return key

    def keyboard_reader_thread(self):
        speed = 2.0      # m/s
        turn_speed = 1.0 # rad/s
        
        while rclpy.ok():
            key = self.get_key()
            if key in MOVE_BINDINGS.keys():
                x, y, z, th = MOVE_BINDINGS[key]
                self.target_x = x * speed
                self.target_y = y * speed
                self.target_z = z * speed
                self.target_yaw = th * turn_speed
                self.last_key_time = time.time()
            elif key == '\x03': # Ctrl+C
                break

    def state_cb(self, msg):
        """State callback."""
        self.current_state = msg

    def wait_for_services(self):
        """Wait for all services to be available."""
        while not self.arming_client.wait_for_service(timeout_sec=1.0):
            pass
        while not self.set_mode_client.wait_for_service(timeout_sec=1.0):
            pass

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
        if not self.current_state.connected:
            return

        # Auto-hover safety: decay velocities to zero if no key is held
        if time.time() - self.last_key_time > self.key_timeout:
            self.target_x = 0.0
            self.target_y = 0.0
            self.target_z = 0.0
            self.target_yaw = 0.0

        twist_msg = Twist()
        twist_msg.linear.x = self.target_x
        twist_msg.linear.y = self.target_y
        twist_msg.linear.z = self.target_z
        twist_msg.angular.z = self.target_yaw

        # Send a few setpoints before starting OFFBOARD mode
        if self.setpoint_counter < 100:
            self.vel_pub.publish(twist_msg)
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

        # Publish the active velocity setpoint constantly
        self.vel_pub.publish(twist_msg)

def main(args=None):
    rclpy.init(args=args)
    manual_control_node = ManualControl()
    try:
        rclpy.spin(manual_control_node)
    except KeyboardInterrupt:
        manual_control_node.get_logger().info('MANUAL control interrupted by user')
        manual_control_node.get_logger().info('Landing...')
        manual_control_node.land()
    except Exception as e:
        print(f'An error occurred: {e}')
        if 'manual_control_node' in locals():
            manual_control_node.get_logger().info('Landing due to error...')
            manual_control_node.land()
    finally:
        if 'manual_control_node' in locals():
            # Restore terminal settings!
            termios.tcsetattr(sys.stdin, termios.TCSADRAIN, manual_control_node.settings)
            manual_control_node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()
    




