# kimera_ros2

Port do **Kimera-Semantics** (MIT-SPARK) de ROS 1 para **ROS 2 Humble**, com um
pipeline metric-semantic completo rodando em sensores reais (Intel RealSense
D435i): segmentação semântica 2D densa (**SegFormer/ADE20K**) → nuvem semântica →
**Kimera-Semantics** (mesh TSDF colorido por classe).

> Doc detalhada: [README_KIMERA_SEMANTICS_ROS2.md](README_KIMERA_SEMANTICS_ROS2.md)

## Pipeline

```
D435i RGB+depth ─► SegFormer (dense ADE20K, GPU) ─► /kimera/semantic_pointcloud ─► Kimera-Semantics ─► mesh semântico
                                                              (usa /tf: world_frame → câmera)
```

## Pacotes (`src/`)

Feitos/portados neste repositório:
- **`kimera_semantics`** — biblioteca core do Kimera-Semantics, migrada de
  catkin para `ament_cmake` (ADE20K: 151 labels).
- **`kimera_semantics_ros`** — nó ROS 2 ao vivo (`kimera_semantics_node`).
- **`kimera_semantic_seg`** — nó SegFormer (segmentação 2D densa) + launches +
  RViz + CSV de classes.

Dependências de terceiros (port ROS 2 do voxblox, incluídas para o workspace ser
auto-suficiente) — de [snt-arg/voxblox_ros2_minimal](https://github.com/snt-arg/voxblox_ros2_minimal),
com pequenas correções para Humble:
`voxblox`, `voxblox_msgs`, `voxblox_ros`, `voxblox_rviz_plugin`, `eigen_checks`,
`minkindr`, `minkindr_conversions`, `xmlrpcpp`.

## Requisitos
- Ubuntu 22.04 + ROS 2 Humble
- GPU NVIDIA (testado em RTX 4060) para a segmentação
- `libpcl-dev libopencv-dev libgtsam-dev libgoogle-glog-dev libgflags-dev protobuf-compiler`

## Build

```bash
git clone https://github.com/igorvieira10/kimera_ros2.git ~/kimera_ws
cd ~/kimera_ws
source /opt/ros/humble/setup.bash
colcon build
source install/setup.bash
```

## Ambiente Python da segmentação (venv — não vai no git)

O `seg_venv/` (torch+CUDA+transformers, ~5 GB) é ignorado pelo git; recrie-o:

```bash
cd ~/kimera_ws
python3 -m venv --without-pip --system-site-packages seg_venv
curl -sS https://bootstrap.pypa.io/get-pip.py | seg_venv/bin/python
seg_venv/bin/python -m pip install torch torchvision transformers "pillow>=10" "numpy>=1.24,<2"
touch seg_venv/COLCON_IGNORE
```
> Se não tiver `python3-venv`, o `--without-pip` + get-pip acima contorna a falta
> do `ensurepip`.

## Rodar (pipeline completo + RViz)

```bash
ros2 launch kimera_semantic_seg kimera_semantic_full.launch.py
```

Args úteis: `world_frame:=map`, `tsdf_voxel_size:=0.02`, `point_subsample:=1`,
`model_name:=nvidia/segformer-b4-finetuned-ade-512-512`, `max_depth:=3.0`,
`method:=merged`, `rviz:=false`. Veja a doc detalhada para tudo.

## Créditos
- [Kimera-Semantics](https://github.com/MIT-SPARK/Kimera-Semantics) — MIT-SPARK (BSD)
- [voxblox](https://github.com/ethz-asl/voxblox) — ETHZ ASL (BSD)
- Port ROS 2 do voxblox — [snt-arg/voxblox_ros2_minimal](https://github.com/snt-arg/voxblox_ros2_minimal)
- Segmentação: [SegFormer](https://huggingface.co/nvidia/segformer-b0-finetuned-ade-512-512) (NVIDIA) via HuggingFace Transformers
