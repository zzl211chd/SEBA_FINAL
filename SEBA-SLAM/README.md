# SEBA-SLAM · 运行与评估

[部署](../README.md) · [SCER](../SCER/README.md) · [SGER](../SGER/README.md) · [SGCR](../SGCR/README.md) · [原版文档](UPSTREAM.md)

```mermaid
flowchart LR
 A[原版 RGB 流与标定] --> B[HI-SLAM2 前端]
 B --> C[关键帧与图约束]
 C --> D[最终全局 BA]
 E[SGER_CK3 或 SCER 或 SGER 或关闭] -->|等量重连| D
 B --> F[在线高斯建图]
 D --> G[地图精修]
 F --> G
 H[SGCR 可选] -->|等量采样| F
 H -->|原位迁移| G
 G --> I[原版轨迹与渲染评估]
 I --> J[原版 TSDF 与网格评估]
```

轨迹开关 `--sger-ck3`、`--sger`、`--scer` 最多选一个，地图开关 `--sgcr` 独立。最终联合版 [SGER_CK3](../SGER_CK3/README.md) + SGCR 写入 `SEBA_SGER_CK3`。旧版 SEBA_SGER、SEBA_SCER 保留原路径。

[实验任务单](SEBA_FINAL_EXPERIMENT_PROTOCOL.md) · [部署说明](DEPLOYMENT.md)

## 输入

所有命令均在 `SEBA-SLAM/` 执行。使用已部署的原版环境，保留其 CUDA 扩展、evo、LPIPS 权重等依赖。先运行 `python scripts/check_protocol.py ../HI-SLAM2`。检查失败时请核对本机原版版本及配置，避免混用不同协议。

| 数据集 | 需要的原版或已处理目录 |
|---|---|
| Replica | `prepared/data/Replica/office0/{colors,depths,traj_tum.txt}` 及 `prepared/data/Replica/gt_mesh_culled/office0.ply`，其他场景同理 |
| ScanNet | `prepared/data/ScanNet/scene0059_00/{color,calib.txt,traj.txt}`，保留原版场景筛选 |
| TUM | `data/TUM_RGBD/processed/freiburg1_desk/{colors,calib.txt,traj_tum.txt}`，也支持 `data/TUM/<场景>/` 同样内容 |

ScanNet 若原始名称未补零，需要先在独立输入副本按真实 ID 补零排序并从 pose 重建按 ID 对齐的有效轨迹，保留全部 RGB，只跳过无效 GT。统一入口优先读取 prepared 视图并拒绝错序。所有组使用同一份输入与 GT，输入变化后重建各自缓存。

## 准备语义预测

仅 baseline 可跳过整节。语义生成可用单独的 Python 环境，需已有 PyTorch、torchvision、Pillow、NumPy、OpenCV。采用实验使用的 Transformers 版本。SLAM 运行环境需 SciPy、OpenCV 和 Pillow。权重下载脚本校验固定版本的 SHA-256。离线服务器可复制已下载的各模块的 models 目录。

```bash
python -m pip install 'transformers==4.44.2' safetensors
python scripts/fetch_semantics.py --scer --sger --sger-ck3 --sgcr
python scripts/run_replica.py --scene office0 --prepare --scer
python scripts/run_replica.py --scene office0 --prepare --sger-ck3 --sgcr
python scripts/run_scannet.py --scene scene0059_00 --prepare --sger-ck3 --sgcr
python scripts/run_tum.py --scene freiburg1_desk --prepare --sger-ck3 --sgcr
```

`--prepare` 只生成语义缓存，不启动 SLAM。按需单独使用任一开关。去掉 `--scene 名称` 即处理该数据集的全部入选场景。缓存位于各模块的 `cache/<场景>/<起始帧>/`，不随 seed 重复生成。程序按输入绝对路径、文件名和帧数检查，再复用缓存。如果原地替换 RGB、模型或改变裁剪参数，先移走对应场景旧缓存再生成。预测只使用输入 RGB。

## 正式运行与资源记录

在 SEBA-SLAM 目录下，使用已激活的 hislam2 环境。首次部署下载模型，已有权重时跳过。正式执行器按场景自动准备缺失的缓存，每次只提交一组，遇到同名输出即拒绝运行。服务器 2 使用带 psutil 的 base Python 监控，子进程使用 PATH 中的 hislam2 Python。

```bash
python scripts/fetch_semantics.py --sger-ck3 --sgcr
# 新服务器按部署说明准备输入，已准备好的服务器无需重新生成
/root/miniconda3/bin/python scripts/record.py scannet --scene scene0059_00 --seed 43 --sger-ck3 --sgcr
```

数据集参数也可用 replica 或 tum。仅 CK3 去掉 --sgcr，仅 SGCR 去掉 --sger-ck3，baseline 不传模块参数。独立记录在 `run_records/ck3_final/<数据集>/seed_43/<模式>/<场景>/attempt_XX/`。普通 run_*.py 不采集整机性能。已存在缓存但没有对应生成计时，冷启动估计记缺失。

## 直接调用批处理入口

以下为四组参数示例，正式计时使用上面的执行器。旧版开关仍可复现旧路径。

```bash
python scripts/run_replica.py --scene office0 --seed 43
python scripts/run_replica.py --scene office0 --seed 43 --sger-ck3
python scripts/run_replica.py --scene office0 --seed 43 --sgcr
python scripts/run_replica.py --scene office0 --seed 43 --sger-ck3 --sgcr
```

ScanNet 与 TUM 使用相同开关。以下是联合版的单场景例子。

```bash
python scripts/run_scannet.py --scene scene0059_00 --seed 43 --sger-ck3 --sgcr
python scripts/run_tum.py --scene freiburg1_desk --seed 43 --sger-ck3 --sgcr
```

完整数据集的原版调用方式如下。默认不额外设置全局 seed。

```bash
python scripts/run_replica.py
python scripts/run_scannet.py
python scripts/run_tum.py
```

也可使用原版 `python demo.py` 的参数并附加开关。直接运行 demo 时 `--output` 由调用者指定，批处理脚本负责分目录、evo 及后处理。示例见模块文档。

## 输出与复现

```text
outputs/
├── Replica/
│   ├── seed/                     未传 --seed
│   └── seed_43/
│       ├── baseline/
│       ├── SCER/
│       ├── SEBA_SCER/
│       ├── SGER/
│       ├── SGCR/
│       ├── SEBA_SGER/
│       ├── SGER_CK3/
│       └── SEBA_SGER_CK3/
│           ├── meshes/
│           └── office0/
├── ScanNet/                      相同层次
└── TUM/                          相同层次
```

场景目录保留原版 `log.txt`、`intrinsics.npy`、`traj_kf.txt`、`traj_full.txt`、`3dgs_final.ply`、`renders/`、`psnr/`、`ape.txt` 等。语义事件写入已有日志，临时图与预算记录不留在场景输出。默认沿用上游已存在轨迹时跳过重跑的行为。重复实验应使用新 seed 或先归档同名结果。指定 seed 会设置 Python、NumPy、PyTorch、Open3D 的随机源，CUDA 并行运算仍可能存在非确定性。SGCR 延用 J3 局部采样序列 `43 + 帧号`。

| 协议 | Replica | ScanNet |
|---|---|---|
| 输入与相机 | colors、depths、calib/replica.txt | color、逐场景 calib.txt，裁边 12 |
| ATE | traj_tum.txt 对 traj_full.txt | traj.txt 对 traj_full.txt |
| 对齐 | evo_ape tum -vas，RMSE × 100 为 cm | 同左 |
| PSNR / SSIM / LPIPS | psnr/after_opt/final_result.json | psnr/after_opt/final_result_kf.json |
| TSDF | 0.006，权重 2.0，evo.zip、evo/、对齐网格和重建评估 | 0.015，权重 5.0 和 10.0，保留两份网格 |

ScanNet 保留 0000、0054、0059、0106、0169、0181、0207、0233 的原版筛选规则。两个批处理脚本均按场景做算术平均。TUM 是本仓库补充的入口，沿用实验 tum_config.yaml 与原版 demo，输出轨迹、渲染和 evo 结果，不把它标作官方 TUM 批测协议。

## 核验边界

上游固定在 [76c833c](https://github.com/Willyzw/HI-SLAM2/tree/76c833c7d8ed474f0f3ba18056c1803e032a537f)。核验脚本比较运行脚本去掉开关和路径包装后的语法树、评估与预处理源码、关键配置及 DROID 权重，并检查 48 种输出路由及轨迹互斥。它不能替代真实场景的数值复现。正式消融前应在同一环境用一个场景核对原版和 baseline 的产物清单、评估帧和指标波动。
