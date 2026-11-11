# Copyright (c) 2024 PAL Robotics S.L. All rights reserved.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import os
from os import environ, pathsep
from ament_index_python.packages import get_package_prefix
from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument,
    OpaqueFunction,
    SetEnvironmentVariable,
    SetLaunchConfiguration,
)
from launch.conditions import IfCondition
from launch_pal.conditions import UnlessNodeRunning
from launch.substitutions import (
    LaunchConfiguration,
    AndSubstitution,
    NotSubstitution,
)
from launch_pal.include_utils import (
    include_scoped_launch_py_description,
)
from launch_pal.arg_utils import LaunchArgumentsBase
from dataclasses import dataclass
from launch_pal.robot_arguments import CommonArgs
from launch_ros.actions import Node
from tiago_description.launch_arguments import TiagoArgs
from launch_pal.actions import CheckPublicSim
from launch_pal.arg_utils import read_launch_argument


@dataclass(frozen=True)
class LaunchArguments(LaunchArgumentsBase):

    base_type: DeclareLaunchArgument = TiagoArgs.base_type
    has_screen: DeclareLaunchArgument = TiagoArgs.has_screen
    arm_type: DeclareLaunchArgument = TiagoArgs.arm_type
    arm_motor_model: DeclareLaunchArgument = TiagoArgs.arm_motor_model
    end_effector: DeclareLaunchArgument = TiagoArgs.end_effector
    ft_sensor: DeclareLaunchArgument = TiagoArgs.ft_sensor
    wrist_model: DeclareLaunchArgument = TiagoArgs.wrist_model
    camera_model: DeclareLaunchArgument = TiagoArgs.camera_model
    laser_model: DeclareLaunchArgument = TiagoArgs.laser_model

    navigation: DeclareLaunchArgument = CommonArgs.navigation
    advanced_navigation: DeclareLaunchArgument = CommonArgs.advanced_navigation
    slam: DeclareLaunchArgument = CommonArgs.slam
    docking: DeclareLaunchArgument = CommonArgs.docking
    moveit: DeclareLaunchArgument = CommonArgs.moveit
    world_name: DeclareLaunchArgument = CommonArgs.world_name
    namespace: DeclareLaunchArgument = CommonArgs.namespace
    tuck_arm: DeclareLaunchArgument = CommonArgs.tuck_arm
    is_public_sim: DeclareLaunchArgument = CommonArgs.is_public_sim
    rviz: DeclareLaunchArgument = CommonArgs.rviz
    gzclient: DeclareLaunchArgument = CommonArgs.gzclient
    gazebo_version: DeclareLaunchArgument = CommonArgs.gazebo_version


def generate_launch_description():

    # Create the launch description and populate
    ld = LaunchDescription()
    launch_arguments = LaunchArguments()

    launch_arguments.add_to_launch_description(ld)

    declare_actions(ld, launch_arguments)

    return ld


def start_gazebo(context, *args, **kwargs):
    world_name = read_launch_argument('world_name', context)
    gzclient = read_launch_argument('gzclient', context)
    gazebo_version = read_launch_argument('gazebo_version', context)
    is_public_sim = read_launch_argument('is_public_sim', context)
    advanced_navigation = read_launch_argument('advanced_navigation', context)
    docking = read_launch_argument('docking', context)

    if advanced_navigation == 'True' and is_public_sim == 'True':
        raise RuntimeError(
            "Advanced navigation is not supported in public simulation. "
            "Please set advanced_navigation to False."
        )
    if docking == 'True' and is_public_sim == 'True':
        raise RuntimeError(
            "Docking is not supported in public simulation. "
            "Please set docking to False."
        )

    packages = ['tiago_description', 'pmb2_description',
                'pal_hey5_description', 'pal_gripper_description',
                'pal_robotiq_description', 'omni_base_description',
                'pal_urdf_utils']

    model_path = get_model_paths(packages)

    if gazebo_version == 'gazebo':
        PATH = 'GZ_SIM_RESOURCE_PATH'
    else:
        PATH = 'GAZEBO_MODEL_PATH'

    if PATH in environ:
        model_path += pathsep + environ[PATH]

    gazebo_model_path_env_var = SetEnvironmentVariable(PATH, model_path)

    gazebo = include_scoped_launch_py_description(
        pkg_name='pal_gazebo_worlds',
        paths=['launch', 'pal_gazebo.launch.py'],
        env_vars=[gazebo_model_path_env_var],
        launch_arguments={
            "world_name":  world_name,
            "model_paths": packages,
            "resource_paths": packages,
            "gzclient": gzclient,
            'gazebo_version': gazebo_version,
        },
        condition=UnlessNodeRunning("gazebo")
    )

    return [gazebo]


def declare_actions(
    launch_description: LaunchDescription, launch_args: LaunchArguments
):
    # Set use_sim_time to True
    set_sim_time = SetLaunchConfiguration('use_sim_time', 'True')
    launch_description.add_action(set_sim_time)

    # Shows error if is_public_sim is not set to True when using public simulation
    public_sim_check = CheckPublicSim()
    launch_description.add_action(public_sim_check)

    launch_description.add_action(OpaqueFunction(function=start_gazebo))

    robot_name = 'tiago'

    public_navigation_launch = include_scoped_launch_py_description(
        condition=IfCondition(AndSubstitution(
            LaunchConfiguration('is_public_sim'), LaunchConfiguration('navigation'))
        ),
        pkg_name='tiago_gazebo',
        paths=['launch', 'navigation_public_sim.launch.py'],
        launch_arguments={
            'world_name': launch_args.world_name,
            'slam': launch_args.slam,
            'use_sim_time': LaunchConfiguration('use_sim_time'),
            'rviz': launch_args.rviz,
            'base_type': launch_args.base_type,
        },
    )
    launch_description.add_action(public_navigation_launch)

    private_navigation_launch = include_scoped_launch_py_description(
        condition=IfCondition(AndSubstitution(
            NotSubstitution(LaunchConfiguration('is_public_sim')),
            LaunchConfiguration('navigation'))
        ),
        pkg_name='tiago_gazebo',
        paths=['launch', 'navigation_private_sim.launch.py'],
        launch_arguments={
            'namespace': launch_args.namespace,
            'camera_model': launch_args.camera_model,
            'base_type': launch_args.base_type,
            'laser_model': launch_args.laser_model,
            'docking': launch_args.docking,
            'slam': launch_args.slam,
            'advanced_navigation': launch_args.advanced_navigation,
            'use_sim_time': LaunchConfiguration('use_sim_time'),
            'rviz': launch_args.rviz,
        },
    )
    launch_description.add_action(private_navigation_launch)

    move_group = include_scoped_launch_py_description(
        pkg_name='tiago_moveit_config',
        paths=['launch', 'move_group.launch.py'],
        launch_arguments={
            "robot_name": robot_name,
            "use_sim_time": LaunchConfiguration("use_sim_time"),
            "namespace": launch_args.namespace,
            "base_type": launch_args.base_type,
            "arm_type": launch_args.arm_type,
            "end_effector": launch_args.end_effector,
            "ft_sensor": launch_args.ft_sensor
        },
        condition=IfCondition(LaunchConfiguration('moveit')))

    launch_description.add_action(move_group)

    robot_spawn = include_scoped_launch_py_description(
        pkg_name='tiago_gazebo',
        paths=['launch', 'robot_spawn.launch.py'],
        launch_arguments={
            'robot_name': robot_name,
            'base_type': launch_args.base_type,
            'gazebo_version': launch_args.gazebo_version,

        }
    )

    launch_description.add_action(robot_spawn)

    tiago_bringup = include_scoped_launch_py_description(
        pkg_name='tiago_bringup', paths=['launch', 'tiago_bringup.launch.py'],
        launch_arguments={
            "use_sim_time": LaunchConfiguration("use_sim_time"),
            "arm_type": launch_args.arm_type,
            "arm_motor_model": launch_args.arm_motor_model,
            "laser_model": launch_args.laser_model,
            "camera_model": launch_args.camera_model,
            "base_type": launch_args.base_type,
            "wrist_model": launch_args.wrist_model,
            "ft_sensor": launch_args.ft_sensor,
            "end_effector": launch_args.end_effector,
            "has_screen": launch_args.has_screen,
            "is_public_sim": launch_args.is_public_sim,
            'gazebo_version': launch_args.gazebo_version,
        }
    )

    launch_description.add_action(tiago_bringup)

    tuck_arm = Node(package='tiago_gazebo',
                    executable='tuck_arm.py',
                    emulate_tty=True,
                    output='both',
                    condition=IfCondition(LaunchConfiguration('tuck_arm')))

    launch_description.add_action(tuck_arm)

    return


def get_model_paths(packages_names):
    model_paths = ""
    for package_name in packages_names:
        if model_paths != "":
            model_paths += pathsep

        package_path = get_package_prefix(package_name)
        model_path = os.path.join(package_path, "share")

        model_paths += model_path

    return model_paths
