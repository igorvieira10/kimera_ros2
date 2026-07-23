"""Full metric-semantic pipeline:

  D435i RGB+depth  ->  SegFormer (dense ADE20K)  ->  semantic PointCloud2
                                                       -> Kimera-Semantics (mesh)

Runs both the segmentation node and Kimera-Semantics (semantic color mode),
wired through /kimera/semantic_pointcloud with the matching ADE20K CSV.
"""

import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    seg_share = get_package_share_directory('kimera_semantic_seg')
    ks_share = get_package_share_directory('kimera_semantics_ros')
    csv = os.path.join(seg_share, 'config', 'ade20k_mapping.csv')
    default_rviz = os.path.join(seg_share, 'rviz', 'kimera_semantic.rviz')

    cloud_topic = '/kimera/semantic_pointcloud'

    args = [
        DeclareLaunchArgument('world_frame', default_value='odom'),
        DeclareLaunchArgument('device', default_value='cuda'),
        DeclareLaunchArgument('point_subsample', default_value='2'),
        DeclareLaunchArgument('max_depth', default_value='5.0'),
        DeclareLaunchArgument('tsdf_voxel_size', default_value='0.05',
                              description='Map resolution (m). 0.02 = 2cm.'),
        DeclareLaunchArgument(
            'model_name',
            default_value='nvidia/segformer-b0-finetuned-ade-512-512',
            description='SegFormer model; b1..b5 = mais preciso/lento.'),
        DeclareLaunchArgument('rviz', default_value='true',
                              description='Launch RViz2 with the preset config.'),
        DeclareLaunchArgument('rviz_config', default_value=default_rviz),
    ]

    rviz = Node(
        package='rviz2',
        executable='rviz2',
        name='rviz2',
        arguments=['-d', LaunchConfiguration('rviz_config')],
        output='screen',
        condition=IfCondition(LaunchConfiguration('rviz')),
    )

    seg = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(seg_share, 'launch', 'segformer.launch.py')),
        launch_arguments={
            'cloud_topic': cloud_topic,
            'device': LaunchConfiguration('device'),
            'point_subsample': LaunchConfiguration('point_subsample'),
            'max_depth': LaunchConfiguration('max_depth'),
            'model_name': LaunchConfiguration('model_name'),
        }.items(),
    )

    kimera = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(ks_share, 'launch', 'kimera_semantics.launch.py')),
        launch_arguments={
            'pointcloud_topic': cloud_topic,
            'world_frame': LaunchConfiguration('world_frame'),
            'semantic_csv': csv,
            'semantic_color_mode': 'semantic',
            'tsdf_voxel_size': LaunchConfiguration('tsdf_voxel_size'),
        }.items(),
    )

    return LaunchDescription(args + [seg, kimera, rviz])
