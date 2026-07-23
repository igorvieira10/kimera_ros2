/**
 * @file   ros_params.h
 * @brief  Helper functions to parse ROS params
 * @author Antoni Rosinol
 */

#pragma once

#include <string>

#include <rclcpp/rclcpp.hpp>

#include <glog/logging.h>

#include "kimera_semantics/common.h"
#include "kimera_semantics/semantic_integrator_base.h"

namespace kimera {

std::string getSemanticTsdfIntegratorTypeFromRosParam(rclcpp::Node* node);

std::string getSemanticLabelToColorCsvFilepathFromRosParam(rclcpp::Node* node);

SemanticIntegratorBase::SemanticConfig
getSemanticTsdfIntegratorConfigFromRosParam(rclcpp::Node* node);

}  // namespace kimera
