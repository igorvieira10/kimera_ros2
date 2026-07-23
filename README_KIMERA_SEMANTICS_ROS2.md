# Kimera-Semantics — Port ROS 2 (Humble)

Port funcional do [Kimera-Semantics](https://github.com/MIT-SPARK/Kimera-Semantics)
(originalmente ROS 1) para ROS 2 Humble, rodando sobre o port ROS 2 do voxblox
([snt-arg/voxblox_ros2_minimal](https://github.com/snt-arg/voxblox_ros2_minimal)).

## O que foi portado

Camada de dependências (voxblox ROS 2), copiada e corrigida para Humble:
`voxblox`, `voxblox_msgs`, `voxblox_ros`, `voxblox_rviz_plugin`, `eigen_checks`,
`minkindr`, `minkindr_conversions`, `xmlrpcpp`.

Kimera-Semantics (feito neste port):
- `kimera_semantics` — biblioteca core (ROS-agnóstica), migrada de catkin_simple
  para `ament_cmake`.
- `kimera_semantics_ros` — **nó live** migrado para ROS 2: `semantic_tsdf_server`,
  `ros_params` (API `rclcpp` de parâmetros) e `kimera_semantics_node`
  (`rclcpp::init` + gflags/glog).

> Escopo: apenas o nó ao vivo. **Não** foram portados o `rosbag_data_provider`
> (usa API rosbag do ROS 1) nem o servidor/eval de simulação.

## Correções necessárias no stack voxblox (Humble)
- `minkindr` e `minkindr_conversions`: reescritos como `INTERFACE` libraries
  (o `ament_auto_add_library(... INTERFACE)` quebra no Humble).
- `voxblox_ros`: removido `find_package(backward_ros)` (indisponível);
  `cv_bridge/cv_bridge.hpp` → `.h`; adicionados deps diretos `tf2_eigen`,
  `tf2_geometry_msgs`, `visualization_msgs`.
- `kimera_semantics_ros`: link explícito de `libvoxblox.a` + protobuf com
  `--start-group/--end-group` (as libs transitivas estáticas do voxblox não são
  re-exportadas).

## Como compilar

```bash
cd ~/kimera_ws
source /opt/ros/humble/setup.bash
colcon build
source install/setup.bash
```

## Como rodar no seu robô

O nó consome um `PointCloud2` (no frame do sensor) e usa a `/tf` do robô para
obter a pose do sensor em relação a um frame fixo (`world_frame`). Produz um mesh
TSDF em `/kimera_semantics/mesh` (tipo `voxblox_msgs/msg/Mesh`, visualizável no
RViz com o plugin `voxblox_rviz_plugin`).

**Este robô já está configurado como default do launch** — os defaults apontam
para `/output` (nuvem XYZRGB filtrada da D435i, ~15 Hz, `D435i_color_optical_frame`)
e `world_frame:=odom`. Basta:

```bash
ros2 launch kimera_semantics_ros kimera_semantics.launch.py
```

Para trocar entrada/frame (ex.: usar o `map` corrigido do rtabmap):

```bash
ros2 launch kimera_semantics_ros kimera_semantics.launch.py \
    pointcloud_topic:=/output  world_frame:=map
```

> `odom` (default) é suave e não sofre saltos de loop-closure — melhor para a
> qualidade do TSDF. `map` dá consistência global, mas saltos do rtabmap podem
> "borrar" o mesh (o voxblox não recorrige o mapa em pose-graph).

Argumentos do launch:
- `pointcloud_topic` — tópico `PointCloud2` de entrada (default `/points`).
- `world_frame` — frame fixo publicado na sua `/tf` (default `odom`; use `map` se
  tiver SLAM/localização).
- `params_file` — YAML de parâmetros (default `config/kimera_semantics.yaml`).
- `semantic_csv` — CSV de mapeamento label↔cor (default `cfg/default_mapping.csv`).

### Pré-requisitos na sua `/tf`
Precisa existir a transformada `world_frame` → `frame_id da nuvem` no instante de
cada nuvem. Como seu robô já publica TF e odometria, normalmente basta apontar
`world_frame` para o frame certo (`odom` ou `map`).

## Pipeline metric-semantic completo (SegFormer 2D → Kimera)

Adicionado o pacote **`kimera_semantic_seg`**: um nó ROS2 que roda o SegFormer
(dense, ADE20K, 150 classes) sobre RGB+depth da D435i e publica uma **nuvem
semântica** (`/kimera/semantic_pointcloud`, cor = classe) + uma imagem de rótulos
(`/kimera/semantic_image`). O Kimera consome essa nuvem em modo `semantic`.

```
D435i RGB+depth → SegFormer (ADE20K) → /kimera/semantic_pointcloud → Kimera → mesh semântico
```

Inferência roda na GPU (RTX 4060) via um venv Python em `~/kimera_ws/seg_venv`
(torch+CUDA+transformers). O `voc_colormap` do nó e o CSV
`kimera_semantic_seg/config/ade20k_mapping.csv` são gerados da MESMA fonte
(`scripts/ade20k_meta.py`), garantindo que cor↔label batem no Kimera.

Rodar tudo de uma vez (já sobe o **RViz** com o preset):

```bash
ros2 launch kimera_semantic_seg kimera_semantic_full.launch.py
# args: world_frame:=odom device:=cuda point_subsample:=2 max_depth:=5.0
#       rviz:=false            # p/ não abrir o RViz
#       rviz_config:=/caminho  # p/ usar outro .rviz
```

O preset (`kimera_semantic_seg/rviz/kimera_semantic.rviz`) já mostra o mesh
semântico (`/kimera_semantics/mesh` via voxblox_rviz_plugin), a imagem de rótulos
(`/kimera/semantic_image`) e a nuvem semântica (display opcional, desligado por
padrão), com fixed frame `odom`.

Ou só a segmentação (debug/visualização):

```bash
ros2 launch kimera_semantic_seg segformer.launch.py
```

Validado ao vivo: SegFormer ~6-11 Hz, classes reais detectadas (floor, wall,
person, chair...), Kimera integrando sem crashes e publicando o mesh semântico.

> Ajustes feitos no core do Kimera p/ ADE20K: `kTotalNumberOfLabels` 21 → 151
> (common.h) e tolerâncias dos sanity-checks da matriz de confusão passaram a ser
> relativas à magnitude (semantic_integrator_base.cpp). Log de "unknown color"
> throttled (color.cpp).

### Requisitos do venv (uma vez)
Se precisar recriar: `python3 -m venv --without-pip --system-site-packages seg_venv`,
bootstrap do pip (get-pip.py), depois
`seg_venv/bin/python -m pip install torch torchvision transformers "pillow>=10" "numpy>=1.24,<2"`.
O `seg_venv/COLCON_IGNORE` impede o colcon de escanear o venv.

## Sensores crus (sem segmentação) — modo alternativo

Sem uma nuvem com cores semânticas, o Kimera funciona como **reconstrução TSDF
colorida** (a geometria/mesh é construída; os rótulos ficam "unknown"). É esperado
ver no log `Caught an unknown color` — é só o aviso de que a cor do ponto não está
no CSV. Mantenha `semantic_color_mode: color` no
`config/kimera_semantics.yaml`.

Quando você tiver segmentação, gere uma nuvem onde a **cor RGB de cada ponto
codifica o rótulo**, crie um CSV `name,red,green,blue,alpha,id` correspondente
(veja exemplos em `kimera_semantics_ros/cfg/`), aponte `semantic_csv` para ele e
troque `semantic_color_mode` para `semantic`.

## Parâmetros principais (`config/kimera_semantics.yaml`)
`tsdf_voxel_size`, `tsdf_voxels_per_side` (resolução), `max_ray_length_m`,
`method` (`fast`/`merged`), `update_mesh_every_n_sec`, `world_frame`,
`use_tf_transforms`, `semantic_color_mode`, `semantic_measurement_probability`.

## Validação feita
Build limpo dos 10 pacotes; teste ponta-a-ponta com TF estática + `PointCloud2`
sintética confirmou integração no TSDF (`Finished integrating ... have N blocks`)
e publicação contínua do mesh.
