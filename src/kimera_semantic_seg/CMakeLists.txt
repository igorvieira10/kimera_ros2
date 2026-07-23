cmake_minimum_required(VERSION 3.5)
project(kimera_semantic_seg)

find_package(ament_cmake REQUIRED)

# Python node is executed with the workspace venv interpreter (see launch),
# so we just install the scripts, launch files and config.
install(PROGRAMS
  scripts/segformer_node.py
  scripts/ade20k_meta.py
  DESTINATION lib/${PROJECT_NAME}
)

install(DIRECTORY launch config rviz
  DESTINATION share/${PROJECT_NAME}
)

ament_package()
