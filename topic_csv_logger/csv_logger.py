# SPDX-FileCopyrightText: 2026 Haru Motoyama
# SPDX-License-Identifier: BSD-3-Clause

import csv
import os
import sys

from rcl_interfaces.msg import ParameterDescriptor
import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy
from rosidl_runtime_py.convert import message_to_ordereddict
from rosidl_runtime_py.utilities import get_message

from topic_csv_logger.flatten import flatten


class CsvLogger(Node):

    def __init__(self):
        super().__init__('csv_logger')
        any_type = ParameterDescriptor(dynamic_typing=True)
        self.declare_parameter('topic', '', any_type)
        self.declare_parameter('output', 'output.csv', any_type)
        self.topic = str(self.get_parameter('topic').value).strip()
        self.output = str(self.get_parameter('output').value).strip()

        self.ok = False
        self.file = None
        self.writer = None
        self.header = None
        self.count = 0
        self.waited = 0.0

        if not self.topic:
            self.get_logger().error('parameter "topic" is required')
            return
        if not self.topic.startswith('/'):
            self.topic = '/' + self.topic

        try:
            path = os.path.abspath(os.path.expanduser(self.output))
            os.makedirs(os.path.dirname(path), exist_ok=True)
            self.file = open(path, 'w', newline='', encoding='utf-8')
        except OSError as e:
            self.get_logger().error(f'cannot open output file: {e}')
            return
        self.output = path
        self.writer = csv.writer(self.file, lineterminator='\n')

        self.ok = True
        self.timer = self.create_timer(0.5, self.find_topic)

    def find_topic(self):
        """トピックが現れるまで待ち、型を調べてサブスクライブする"""
        for name, types in self.get_topic_names_and_types():
            if name != self.topic:
                continue
            if len(types) > 1:
                self.get_logger().warn(
                    f'{name} has several types {types}, using {types[0]}')
            self.timer.cancel()
            try:
                msg_type = get_message(types[0])
            except (AttributeError, ModuleNotFoundError, ValueError) as e:
                self.get_logger().error(
                    f'cannot load message type {types[0]}: {e}')
                self.ok = False
                rclpy.try_shutdown()
                return
            qos = QoSProfile(depth=100,
                             reliability=ReliabilityPolicy.BEST_EFFORT)
            self.create_subscription(msg_type, self.topic, self.callback, qos)
            self.get_logger().info(
                f'recording {self.topic} ({types[0]}) to {self.output}')
            return

        self.waited += 0.5
        if self.waited == 5.0:
            self.get_logger().warn(f'waiting for {self.topic} to appear')

    def callback(self, msg):
        stamp = self.get_clock().now().nanoseconds / 1e9
        row = flatten(message_to_ordereddict(msg))
        if self.header is None:
            self.header = list(row.keys())
            self.writer.writerow(['time'] + self.header)
        self.writer.writerow(
            [f'{stamp:.6f}'] + [row.get(k, '') for k in self.header])
        self.file.flush()
        self.count += 1

    def close(self):
        if self.file is not None:
            self.file.close()
            text = f'saved {self.count} rows to {self.output}'
            if rclpy.ok():
                self.get_logger().info(text)
            else:
                # Ctrl+Cのあとはログを/rosoutに送れないので直接表示する
                print(f'[csv_logger]: {text}', file=sys.stderr)


def main():
    rclpy.init()
    node = CsvLogger()
    if node.ok:
        try:
            rclpy.spin(node)
        except (KeyboardInterrupt, ExternalShutdownException):
            pass
    status = 0 if node.ok else 1
    node.close()
    node.destroy_node()
    rclpy.try_shutdown()
    return status
