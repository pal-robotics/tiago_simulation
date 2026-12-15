# TIAGo ROS 2 Simulation

This repository contains the launch files to simulate the TIAGo robot in ROS 2.

<img src="doc/media/tiago.png" title="TIAGo" width="300">

## Setup

### Prerequisites

1. Install ROS 2 Humble by following the [installation instructions](https://docs.ros.org/en/humble/Installation/Ubuntu-Install-Debians.html).

2. Update the apt package index and install needed packages

```bash
sudo apt-get update

sudo apt-get install git python3-vcstool python3-rosdep python3-colcon-common-extensions
```

> **Disclaimer**: In our testing environment, we've found out that the simulation is more reliable if we switch to Cyclone DDS. You can do this by installing it with `sudo apt install ros-humble-rmw-cyclonedds-cpp` and setting the `RMW_IMPLEMENTATION` environment variable: `export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp`. More information on working with different DDS implementations [here](https://docs.ros.org/en/humble/How-To-Guides/Working-with-multiple-RMW-implementations.html).
>
> We are still looking on the issues when working with Fast RTPS.


### Setting up the workspace

Create a workspace and clone all repositories:

```bash
mkdir -p ~/tiago_public_ws/src
cd ~/tiago_public_ws
vcs import --input https://raw.githubusercontent.com/pal-robotics/tiago_simulation/humble-devel/tiago_public.repos src
```

The [tiago_public.repos](https://github.com/pal-robotics/tiago_tutorials/blob/humble-devel/tiago_public.repos) file clones the TIAGo repositories together with all the PAL Robotics packages they depend on, so that their latest sources are used instead of the released binaries.

Install dependencies using rosdep

```bash
sudo rosdep init
rosdep update
rosdep install --from-paths src --ignore-src --rosdistro humble -y
```

Source the environment and build

```bash
source /opt/ros/humble/setup.bash
colcon build --symlink-install
```

Finally, before running any application you have to source the workspace

```bash
source ~/tiago_public_ws/install/setup.bash
```

Also, you can add it to your `.bashrc`

## Simulation

### Standalone

You can see all arguments that you can launch the simulation with using:

```bash
ros2 launch tiago_gazebo tiago_gazebo.launch.py --show-args
```

Launch gazebo simulation in an empty world:

```bash
ros2 launch tiago_gazebo tiago_gazebo.launch.py is_public_sim:=True world_name:=empty
```

<img src="doc/media/tiago_gazebo.png" title="TIAGo simulation" width="85%">

You can launch gazebo simulation using the omnidirectional base and PAL office gazebo world by executing:

```bash
ros2 launch tiago_gazebo tiago_gazebo.launch.py is_public_sim:=True world_name:=pal_office base_type:=omni_base
```

To move the robot you can use the following command from another terminal:

```bash
ros2 topic pub /mobile_base_controller/cmd_vel_unstamped geometry_msgs/msg/Twist "linear:
  x: 1.0
  y: 0.0
  z: 0.0
angular:
  x: 0.0
  y: 0.0
  z: 0.0"
```

The velocities can be modified by changing the values of *x* and *z*. If you start the sim with the arg `base_type:=omni_base` the robot can move sideways by changing the value of *y*.

To move the arm you could use one of the available motions, that can be checked with

```bash
ros2 service call /play_motion2/list_motions play_motion2_msgs/srv/ListMotions "{}"
```

and execute it with

```bash
ros2 run play_motion2 run_motion home
```

Alternatively, you could send a desired configuration to the arm via topic with the following command

```bash
ros2 topic pub /arm_controller/joint_trajectory trajectory_msgs/msg/JointTrajectory "header:
  stamp:
    sec: 0
    nanosec: 0
  frame_id: ''
joint_names:
  - arm_1_joint
  - arm_2_joint
  - arm_3_joint
  - arm_4_joint
  - arm_5_joint
  - arm_6_joint
  - arm_7_joint
points:
  - positions: [0.5, 0.5, 0.5, 0.5, 0.5, 0.5, 0.5]
    velocities: [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
    time_from_start:
      sec: 2
      nanosec: 0"
```  

### Simulation + Navigation 2

You can start the simulation and navigation together by using

```bash
ros2 launch tiago_gazebo tiago_gazebo.launch.py is_public_sim:=True navigation:=True
```

Then, you can send a goal:

- With rviz2

<img src="doc/media/rviz_send_goal.gif" title="Send goal with rviz2" width="85%">

- By using Navigation 2 API. For further information see [Navigation 2 Tutorials](https://navigation.ros.org/tutorials/index.html)

Then, goals can be sent in the same way.

### Simulation + Navigation 2 + SLAM

You can start the SLAM and navigation in simulation by using

```bash
ros2 launch tiago_gazebo tiago_gazebo.launch.py is_public_sim:=True navigation:=True slam:=True
```

### Simulation + MoveIt 2

To launch TIAGo simulation with MoveIt 2 you can use

```bash
ros2 launch tiago_gazebo tiago_gazebo.launch.py is_public_sim:=True moveit:=True
```

You can move the robot by:

- Launching rviz2

    ```bash
    ros2 launch tiago_moveit_config moveit_rviz.launch.py
    ```

    <img src="doc/media/rviz_execute_movement.gif" title="Movement with rviz2 and MoveIt 2" width="85%">

- Using MoveIt 2 API. For further information see [MoveIt 2 Tutorials](https://moveit.picknik.ai/humble/doc/tutorials/tutorials.html)

### Simulation + Navigation 2 + MoveIt 2

Finally, to launch all together:

```bash
ros2 launch tiago_gazebo tiago_gazebo.launch.py is_public_sim:=True base_type:=omni_base navigation:=True moveit:=True
```

To use private simulation you can avoid to set is_public_sim argument.
