"""Launch Kimera-Semantics (ROS 2) live node.

Subscribes to a (semantically-colored) PointCloud2 and uses /tf to look up the
sensor pose relative to `world_frame`, producing a TSDF mesh (topic: `mesh`).

Wire it to your robot by pointing `pointcloud_topic` at your cloud and
`world_frame` at a fixed frame your robot publishes over /tf (e.g. odom/map).
"""

import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    pkg_share = get_package_share_directory('kimera_semantics_ros')
    default_params = os.path.join(pkg_share, 'config', 'kimera_semantics.yaml')
    default_csv = os.path.join(pkg_share, 'cfg', 'default_mapping.csv')

    args = [
        DeclareLaunchArgument(
            'pointcloud_topic', default_value='/output',
            description='Input PointCloud2 (XYZRGB) topic, in the sensor frame. '
                        'Robot default: /output (filtered D435i cloud).'),
        DeclareLaunchArgument(
            'world_frame', default_value='odom',
            description='Fixed TF frame the map is built in. Robot default: '
                        'odom (smooth); use map for rtabmap-corrected global.'),
        DeclareLaunchArgument(
            'params_file', default_value=default_params,
            description='YAML parameter file for the node.'),
        DeclareLaunchArgument(
            'semantic_csv', default_value=default_csv,
            description='CSV mapping semantic label <-> RGBA color.'),
        DeclareLaunchArgument(
            'semantic_color_mode', default_value='color',
            description='Mesh coloring: "color" (point RGB) or "semantic" '
                        '(color by class). Use "semantic" with the seg node.'),
        DeclareLaunchArgument(
            'tsdf_voxel_size', default_value='0.05',
            description='Map voxel size in meters (smaller = higher resolution, '
                        'much more memory/CPU). 0.05=5cm, 0.02=2cm.'),
    ]

    node = Node(
        package='kimera_semantics_ros',
        executable='kimera_semantics_node',
        name='kimera_semantics',
        output='screen',
        parameters=[
            LaunchConfiguration('params_file'),
            {
                'world_frame': LaunchConfiguration('world_frame'),
                'semantic_label_2_color_csv_filepath':
                    LaunchConfiguration('semantic_csv'),
                'semantic_color_mode':
                    LaunchConfiguration('semantic_color_mode'),
                'tsdf_voxel_size': ParameterValue(
                    LaunchConfiguration('tsdf_voxel_size'), value_type=float),
            },
        ],
        remappings=[
            # voxblox creates the sub as "<node_name>/pointcloud"; the remap
            # LHS must be the fully-qualified name (leading slash) to match.
            ('/kimera_semantics/pointcloud',
             LaunchConfiguration('pointcloud_topic')),
        ],
    )

    return LaunchDescription(args + [node])
