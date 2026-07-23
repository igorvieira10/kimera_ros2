cmake_minimum_required(VERSION 3.5)
project(kimera_semantics_ros)

if(NOT CMAKE_CXX_STANDARD)
  set(CMAKE_CXX_STANDARD 17)
endif()

find_package(ament_cmake REQUIRED)
find_package(rclcpp REQUIRED)
find_package(sensor_msgs REQUIRED)
find_package(Eigen3 REQUIRED)
find_package(glog REQUIRED)
find_package(gflags REQUIRED)
find_package(Protobuf REQUIRED)
find_package(kimera_semantics REQUIRED)
find_package(voxblox REQUIRED)
find_package(voxblox_ros REQUIRED)
find_package(voxblox_msgs REQUIRED)

# voxblox / voxblox_ros are static libs whose downstream (transitive) link
# dependencies are not re-exported by the upstream ROS 2 port. Pull in the
# voxblox core archives (+ protobuf) explicitly. --start-group/--end-group
# resolves the circular reference between libvoxblox.a and libvoxblox_proto.a.
set(VOXBLOX_CORE_LIBS
  -Wl,--start-group ${voxblox_LIBRARIES} -Wl,--end-group
  protobuf::libprotobuf)

set(dependencies
  rclcpp
  sensor_msgs
  kimera_semantics
  voxblox
  voxblox_ros
  voxblox_msgs
)

add_library(${PROJECT_NAME}
  src/ros_params.cpp
  src/semantic_tsdf_server.cpp
)
target_include_directories(${PROJECT_NAME} PUBLIC
  "$<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/include>"
  "$<INSTALL_INTERFACE:include>"
  ${EIGEN3_INCLUDE_DIRS}
)
target_link_libraries(${PROJECT_NAME} glog::glog gflags)
ament_target_dependencies(${PROJECT_NAME} ${dependencies})

add_executable(kimera_semantics_node src/kimera_semantics_node.cpp)
ament_target_dependencies(kimera_semantics_node ${dependencies})
target_link_libraries(kimera_semantics_node
  ${PROJECT_NAME} ${VOXBLOX_CORE_LIBS} glog::glog gflags)

install(TARGETS ${PROJECT_NAME}
  EXPORT export_${PROJECT_NAME}
  ARCHIVE DESTINATION lib
  LIBRARY DESTINATION lib
  RUNTIME DESTINATION bin)

install(TARGETS kimera_semantics_node
  DESTINATION lib/${PROJECT_NAME})

install(DIRECTORY include/
  DESTINATION include)

install(DIRECTORY launch config cfg rviz
  DESTINATION share/${PROJECT_NAME}
  OPTIONAL)

ament_export_targets(export_${PROJECT_NAME} HAS_LIBRARY_TARGET)
ament_export_include_directories(include)
ament_export_dependencies(${dependencies} Eigen3 glog)

ament_package()
