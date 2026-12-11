# SPDX-FileCopyrightText: 2026 Haru Motoyama
# SPDX-License-Identifier: BSD-3-Clause

import launch
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
import launch_ros.actions
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    topic = DeclareLaunchArgument(
        'topic', description='記録するトピックの名前')
    output = DeclareLaunchArgument(
        'output', default_value='output.csv',
        description='書き出すCSVファイルのパス')

    logger = launch_ros.actions.Node(
        package='topic_csv_logger',
        executable='csv_logger',
        parameters=[{
            'topic': ParameterValue(
                LaunchConfiguration('topic'), value_type=str),
            'output': ParameterValue(
                LaunchConfiguration('output'), value_type=str),
        }],
        output='screen',
    )

    return launch.LaunchDescription([topic, output, logger])
