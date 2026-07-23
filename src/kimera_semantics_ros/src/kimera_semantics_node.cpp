/**
 * @file   kimera_semantics_node.cpp
 * @brief  Main for Kimera-Semantics (ROS 2)
 * @author Antoni Rosinol
 */

#include <memory>
#include <string>
#include <vector>

#include <rclcpp/rclcpp.hpp>

#include <gflags/gflags.h>
#include <glog/logging.h>

#include "kimera_semantics_ros/semantic_tsdf_server.h"

int main(int argc, char** argv) {
  rclcpp::init(argc, argv);

  google::InitGoogleLogging(argv[0]);
  google::InstallFailureSignalHandler();

  // Strip ROS 2 specific arguments (e.g. --ros-args ... -p foo:=bar) before
  // handing what remains to gflags, otherwise gflags aborts on unknown flags.
  std::vector<std::string> non_ros_args = rclcpp::remove_ros_arguments(argc, argv);
  std::vector<char*> gflags_argv;
  gflags_argv.reserve(non_ros_args.size());
  for (auto& arg : non_ros_args) {
    gflags_argv.push_back(const_cast<char*>(arg.c_str()));
  }
  int gflags_argc = static_cast<int>(gflags_argv.size());
  char** gflags_argv_ptr = gflags_argv.data();
  google::ParseCommandLineFlags(&gflags_argc, &gflags_argv_ptr, false);

  // Allow undeclared parameters so YAML/CLI params reach the voxblox and
  // kimera getters that declare-then-read on demand.
  rclcpp::NodeOptions options;
  options.allow_undeclared_parameters(true);
  options.automatically_declare_parameters_from_overrides(true);
  auto node = std::make_shared<rclcpp::Node>("kimera_semantics", options);

  kimera::SemanticTsdfServer server(node.get());

  rclcpp::spin(node);
  rclcpp::shutdown();

  return EXIT_SUCCESS;
}
