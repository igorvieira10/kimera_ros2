/**
 * @file   ros_params.cpp
 * @brief  Helper functions to parse ROS 2 params
 * @author Antoni Rosinol
 */

#include "kimera_semantics_ros/ros_params.h"

#include <string>
#include <vector>

#include <rclcpp/rclcpp.hpp>

#include <glog/logging.h>

#include "kimera_semantics/common.h"
#include "kimera_semantics/semantic_integrator_base.h"

namespace kimera {

namespace {
template <typename T>
T getParamOr(rclcpp::Node* node, const std::string& name, const T& default_value) {
  if (!node->has_parameter(name)) {
    node->declare_parameter(name, default_value);
  }
  T value = default_value;
  node->get_parameter(name, value);
  return value;
}
}  // namespace

std::string getSemanticTsdfIntegratorTypeFromRosParam(rclcpp::Node* node) {
  // Get semantic tsdf integrator type, by default using "fast"
  // (could be "merged").
  return getParamOr<std::string>(node, "method", "fast");
}

std::string getSemanticLabelToColorCsvFilepathFromRosParam(rclcpp::Node* node) {
  return getParamOr<std::string>(
      node, "semantic_label_2_color_csv_filepath", "semantics2labels.csv");
}

SemanticIntegratorBase::SemanticConfig
getSemanticTsdfIntegratorConfigFromRosParam(rclcpp::Node* node) {
  SemanticIntegratorBase::SemanticConfig semantic_config;

  // Get semantic meas prob
  const double semantic_measurement_probability = getParamOr<double>(
      node,
      "semantic_measurement_probability",
      static_cast<double>(semantic_config.semantic_measurement_probability_));
  semantic_config.semantic_measurement_probability_ =
      static_cast<SemanticProbability>(semantic_measurement_probability);

  // Get semantic color mode
  const std::string color_mode =
      getParamOr<std::string>(node, "semantic_color_mode", "color");
  if (color_mode == "color") {
    semantic_config.color_mode = ColorMode::kColor;
  } else if (color_mode == "semantic") {
    semantic_config.color_mode = ColorMode::kSemantic;
  } else if (color_mode == "semantic_probability") {
    semantic_config.color_mode = ColorMode::kSemanticProbability;
  } else {
    LOG(FATAL) << "Unknown semantic color mode: " << color_mode;
  }

  // Get semantic map
  semantic_config.semantic_label_to_color_ =
      kimera::make_unique<SemanticLabel2Color>(
          getSemanticLabelToColorCsvFilepathFromRosParam(node));

  // ROS 2 integer arrays come back as int64_t; cast down to SemanticLabel.
  const std::vector<int64_t> dynamic_labels = getParamOr<std::vector<int64_t>>(
      node, "dynamic_semantic_labels", std::vector<int64_t>{});
  semantic_config.dynamic_labels_.clear();
  for (const auto& label : dynamic_labels) {
    semantic_config.dynamic_labels_.push_back(
        static_cast<SemanticLabel>(label));
  }

  return semantic_config;
}

}  // namespace kimera
