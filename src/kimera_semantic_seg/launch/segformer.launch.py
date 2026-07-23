"""Launch the SegFormer dense-semantic node using the workspace venv python.

Publishes /kimera/semantic_pointcloud (color = ADE20K class) and
/kimera/semantic_image (colored labels for RViz).
"""

import os

from ament_index_python.packages import get_package_prefix
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, ExecuteProcess
from launch.substitutions import LaunchConfiguration


def generate_launch_description():
    prefix = get_package_prefix("kimera_semantic_seg")
    script = os.path.join(prefix, "lib", "kimera_semantic_seg",
                          "segformer_node.py")
    default_venv = os.path.expanduser("~/kimera_ws/seg_venv/bin/python")

    args = [
        DeclareLaunchArgument("venv_python", default_value=default_venv,
                              description="Python interpreter with torch/transformers."),
        DeclareLaunchArgument("rgb_topic",
                              default_value="/camera/data_throttled_image"),
        DeclareLaunchArgument("depth_topic",
                              default_value="/camera/data_throttled_image_depth"),
        DeclareLaunchArgument("camera_info_topic",
                              default_value="/D435i/color/camera_info"),
        DeclareLaunchArgument("cloud_topic",
                              default_value="/kimera/semantic_pointcloud"),
        DeclareLaunchArgument("device", default_value="cuda"),
        DeclareLaunchArgument("max_depth", default_value="5.0"),
        DeclareLaunchArgument("point_subsample", default_value="2"),
        DeclareLaunchArgument("edge_filter_enabled", default_value="true"),
        DeclareLaunchArgument("edge_max_step_ratio", default_value="0.03"),
        DeclareLaunchArgument("edge_dilation", default_value="1"),
        DeclareLaunchArgument(
            "model_name",
            default_value="nvidia/segformer-b0-finetuned-ade-512-512"),
    ]

    node = ExecuteProcess(
        cmd=[
            LaunchConfiguration("venv_python"), script,
            "--ros-args",
            "-p", ["rgb_topic:=", LaunchConfiguration("rgb_topic")],
            "-p", ["depth_topic:=", LaunchConfiguration("depth_topic")],
            "-p", ["camera_info_topic:=", LaunchConfiguration("camera_info_topic")],
            "-p", ["cloud_topic:=", LaunchConfiguration("cloud_topic")],
            "-p", ["device:=", LaunchConfiguration("device")],
            "-p", ["max_depth:=", LaunchConfiguration("max_depth")],
            "-p", ["point_subsample:=", LaunchConfiguration("point_subsample")],
            "-p", ["edge_filter_enabled:=", LaunchConfiguration("edge_filter_enabled")],
            "-p", ["edge_max_step_ratio:=", LaunchConfiguration("edge_max_step_ratio")],
            "-p", ["edge_dilation:=", LaunchConfiguration("edge_dilation")],
            "-p", ["model_name:=", LaunchConfiguration("model_name")],
        ],
        output="screen",
    )

    return LaunchDescription(args + [node])
