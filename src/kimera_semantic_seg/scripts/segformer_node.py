#!/usr/bin/env python3
"""SegFormer dense semantic segmentation -> semantic PointCloud2 for Kimera.

Subscribes to aligned RGB + depth (+ camera_info), runs SegFormer (ADE20K, 150
classes) per pixel, and publishes a PointCloud2 where each point's RGB encodes
the semantic class (per the shared VOC palette / CSV that Kimera loads).

Also publishes a colored label image for visualization.

Run with the workspace venv python so torch/transformers are available, e.g.:
  ~/kimera_ws/seg_venv/bin/python segformer_node.py --ros-args -p ...
"""

import argparse
import os
import sys

import numpy as np

# Sibling module (installed next to this script).
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ade20k_meta  # noqa: E402


def image_to_np(msg):
    enc = msg.encoding
    if enc in ("rgb8", "bgr8"):
        ch, dt = 3, np.uint8
    elif enc == "mono8":
        ch, dt = 1, np.uint8
    elif enc in ("16UC1", "mono16"):
        ch, dt = 1, np.uint16
    elif enc == "32FC1":
        ch, dt = 1, np.float32
    else:
        raise ValueError("Unsupported image encoding: " + enc)
    itemsize = np.dtype(dt).itemsize
    arr = np.frombuffer(msg.data, dtype=dt)
    arr = arr.reshape(msg.height, msg.step // itemsize)
    arr = arr[:, : msg.width * ch]
    if ch > 1:
        arr = arr.reshape(msg.height, msg.width, ch)
        if enc == "bgr8":
            arr = arr[:, :, ::-1]
    return arr


def depth_edge_mask(depth, valid, ratio, dilation):
    """Flag flying-pixel / edge-bleed pixels at depth discontinuities.

    A pixel is an edge if, between two *valid* neighbours, the depth jump
    exceeds `ratio * depth` (relative, since stereo error grows with range).
    Optionally dilates the edge mask by `dilation` pixels to strip the skirt
    of interpolated points around a discontinuity.
    Returns a boolean mask (True = edge/flying pixel to discard).
    """
    h, w = depth.shape
    edge = np.zeros((h, w), dtype=bool)
    thr = ratio * depth

    # Horizontal neighbours.
    both = valid[:, 1:] & valid[:, :-1]
    dh = np.abs(depth[:, 1:] - depth[:, :-1])
    eh = both & (dh > np.maximum(thr[:, 1:], thr[:, :-1]))
    edge[:, 1:] |= eh
    edge[:, :-1] |= eh

    # Vertical neighbours.
    both = valid[1:, :] & valid[:-1, :]
    dv = np.abs(depth[1:, :] - depth[:-1, :])
    ev = both & (dv > np.maximum(thr[1:, :], thr[:-1, :]))
    edge[1:, :] |= ev
    edge[:-1, :] |= ev

    for _ in range(int(dilation)):
        e = edge.copy()
        e[1:, :] |= edge[:-1, :]
        e[:-1, :] |= edge[1:, :]
        e[:, 1:] |= edge[:, :-1]
        e[:, :-1] |= edge[:, 1:]
        edge = e
    return edge


def dump_csv_and_exit():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dump-csv", dest="csv")
    args, _ = parser.parse_known_args()
    if args.csv:
        n = ade20k_meta.write_csv(args.csv)
        print("Wrote {} rows to {}".format(n, args.csv))
        sys.exit(0)


def main():
    dump_csv_and_exit()  # handle --dump-csv without importing ROS/torch

    import rclpy
    from rclpy.node import Node
    import message_filters
    from sensor_msgs.msg import Image, CameraInfo, PointCloud2, PointField

    import torch
    import torch.nn.functional as F
    from PIL import Image as PILImage
    from transformers import (
        AutoImageProcessor,
        AutoModelForSemanticSegmentation,
    )

    # label -> (r,g,b), row 0 = unknown = white, rows 1..150 = ADE classes.
    label_palette = np.array(ade20k_meta.build_label_palette(), dtype=np.uint32)

    cloud_dtype = np.dtype({
        "names": ["x", "y", "z", "rgb"],
        "formats": ["<f4", "<f4", "<f4", "<f4"],
        "offsets": [0, 4, 8, 16],
        "itemsize": 20,
    })

    class SegformerNode(Node):
        def __init__(self):
            super().__init__("segformer_semantic_node")
            self.declare_parameter("rgb_topic", "/camera/data_throttled_image")
            self.declare_parameter(
                "depth_topic", "/camera/data_throttled_image_depth")
            self.declare_parameter(
                "camera_info_topic", "/D435i/color/camera_info")
            self.declare_parameter(
                "cloud_topic", "/kimera/semantic_pointcloud")
            self.declare_parameter("label_image_topic", "/kimera/semantic_image")
            self.declare_parameter(
                "model_name", "nvidia/segformer-b0-finetuned-ade-512-512")
            self.declare_parameter("device", "cuda")
            self.declare_parameter("depth_scale", 0.001)  # 16UC1 mm -> m
            self.declare_parameter("min_depth", 0.2)
            self.declare_parameter("max_depth", 5.0)
            self.declare_parameter("point_subsample", 1)  # keep every Nth pixel
            self.declare_parameter("publish_label_image", True)
            self.declare_parameter("sync_slop", 0.10)
            # Depth-discontinuity (flying-pixel / edge-bleed) filter.
            self.declare_parameter("edge_filter_enabled", True)
            self.declare_parameter("edge_max_step_ratio", 0.03)  # jump > 3% of depth
            self.declare_parameter("edge_dilation", 1)           # extra px around edges

            g = lambda n: self.get_parameter(n).value  # noqa: E731
            self.depth_scale = float(g("depth_scale"))
            self.min_depth = float(g("min_depth"))
            self.max_depth = float(g("max_depth"))
            self.subsample = max(1, int(g("point_subsample")))
            self.publish_label_image = bool(g("publish_label_image"))
            self.edge_filter_enabled = bool(g("edge_filter_enabled"))
            self.edge_max_step_ratio = float(g("edge_max_step_ratio"))
            self.edge_dilation = max(0, int(g("edge_dilation")))

            dev = g("device")
            if dev == "cuda" and not torch.cuda.is_available():
                self.get_logger().warn("CUDA not available, falling back to CPU")
                dev = "cpu"
            self.device = dev

            model_name = g("model_name")
            self.get_logger().info("Loading SegFormer '%s' on %s ..."
                                   % (model_name, self.device))
            self.processor = AutoImageProcessor.from_pretrained(model_name)
            self.model = AutoModelForSemanticSegmentation.from_pretrained(
                model_name).to(self.device).eval()
            self.get_logger().info("SegFormer ready.")

            self.K = None
            self.create_subscription(
                CameraInfo, g("camera_info_topic"), self.info_cb, 10)

            self.cloud_pub = self.create_publisher(
                PointCloud2, g("cloud_topic"), 5)
            self.PointField = PointField
            self.PointCloud2 = PointCloud2
            self.Image = Image
            if self.publish_label_image:
                self.label_pub = self.create_publisher(
                    Image, g("label_image_topic"), 5)

            rgb_sub = message_filters.Subscriber(self, Image, g("rgb_topic"))
            depth_sub = message_filters.Subscriber(self, Image, g("depth_topic"))
            self.sync = message_filters.ApproximateTimeSynchronizer(
                [rgb_sub, depth_sub], queue_size=5, slop=float(g("sync_slop")))
            self.sync.registerCallback(self.cb)
            self.get_logger().info("Waiting for synced RGB+depth ...")

        def info_cb(self, msg):
            k = np.array(msg.k, dtype=np.float64).reshape(3, 3)
            self.K = (k[0, 0], k[1, 1], k[0, 2], k[1, 2])

        @torch.no_grad()
        def segment(self, rgb):
            pil = PILImage.fromarray(rgb)
            inputs = self.processor(images=pil, return_tensors="pt").to(
                self.device)
            logits = self.model(**inputs).logits
            up = F.interpolate(
                logits, size=(rgb.shape[0], rgb.shape[1]),
                mode="bilinear", align_corners=False)
            return up.argmax(dim=1)[0].to(torch.uint8).cpu().numpy()

        def cb(self, rgb_msg, depth_msg):
            if self.K is None:
                self.get_logger().warn("No camera_info yet; skipping frame",
                                       throttle_duration_sec=5.0)
                return
            try:
                rgb = image_to_np(rgb_msg)
                depth_raw = image_to_np(depth_msg)
            except ValueError as e:
                self.get_logger().error(str(e))
                return

            classes = self.segment(rgb)              # (H,W) uint8 class idx
            labels = classes.astype(np.uint16) + 1   # Kimera label = idx+1

            depth_m = depth_raw.astype(np.float32) * self.depth_scale
            H, W = depth_m.shape
            fx, fy, cx, cy = self.K

            if self.subsample > 1:
                s = self.subsample
                depth_m = depth_m[::s, ::s]
                labels = labels[::s, ::s]
                H, W = depth_m.shape
                fx, fy = fx / 1.0, fy / 1.0  # intrinsics unchanged (pixel coords scaled below)

            us = np.arange(W)
            vs = np.arange(H)
            uu, vv = np.meshgrid(us, vs)
            if self.subsample > 1:
                uu = uu * self.subsample
                vv = vv * self.subsample

            valid = (depth_m > self.min_depth) & (depth_m < self.max_depth) & \
                    np.isfinite(depth_m)

            # Drop flying pixels / edge-bleed at depth discontinuities.
            n_before = int(valid.sum())
            if self.edge_filter_enabled:
                edge = depth_edge_mask(depth_m, valid,
                                       self.edge_max_step_ratio,
                                       self.edge_dilation)
                valid = valid & ~edge
            n_after = int(valid.sum())
            removed = n_before - n_after
            pct = (100.0 * removed / n_before) if n_before else 0.0
            self.get_logger().info(
                "cloud: %d pts (edge-filter removed %d, %.1f%%)"
                % (n_after, removed, pct),
                throttle_duration_sec=2.0)

            z = depth_m[valid]
            u = uu[valid].astype(np.float32)
            v = vv[valid].astype(np.float32)
            lab = labels[valid]

            x = (u - cx) / fx * z
            y = (v - cy) / fy * z

            rgb_u32 = label_palette[lab]  # (N,3) uint32
            packed = (rgb_u32[:, 0] << 16) | (rgb_u32[:, 1] << 8) | rgb_u32[:, 2]
            rgb_f = packed.astype(np.uint32).view(np.float32)

            n = z.shape[0]
            structured = np.zeros(n, dtype=cloud_dtype)
            structured["x"] = x
            structured["y"] = y
            structured["z"] = z
            structured["rgb"] = rgb_f

            self.publish_cloud(structured, rgb_msg.header)
            if self.publish_label_image:
                self.publish_label(classes, rgb_msg.header)

        def publish_cloud(self, structured, header):
            PF = self.PointField
            msg = self.PointCloud2()
            msg.header = header
            msg.height = 1
            msg.width = structured.shape[0]
            msg.fields = [
                PF(name="x", offset=0, datatype=PF.FLOAT32, count=1),
                PF(name="y", offset=4, datatype=PF.FLOAT32, count=1),
                PF(name="z", offset=8, datatype=PF.FLOAT32, count=1),
                PF(name="rgb", offset=16, datatype=PF.FLOAT32, count=1),
            ]
            msg.is_bigendian = False
            msg.point_step = 20
            msg.row_step = 20 * structured.shape[0]
            msg.is_dense = True
            msg.data = structured.tobytes()
            self.cloud_pub.publish(msg)

        def publish_label(self, classes, header):
            palette = np.array(ade20k_meta.build_label_palette(),
                               dtype=np.uint8)
            colored = palette[classes.astype(np.uint16) + 1]  # (H,W,3)
            img = self.Image()
            img.header = header
            img.height = colored.shape[0]
            img.width = colored.shape[1]
            img.encoding = "rgb8"
            img.is_bigendian = 0
            img.step = colored.shape[1] * 3
            img.data = np.ascontiguousarray(colored).tobytes()
            self.label_pub.publish(img)

    rclpy.init()
    node = SegformerNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
