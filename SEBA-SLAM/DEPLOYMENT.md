# CK3 部署

按仓库根目录 README 链接原版资源。数据和 outputs 分开，禁止在 data 软链接下运行会改写数据的预处理。已部署服务器使用 prepared/data/Replica 的 colors、depths、traj_tum.txt 和 gt_mesh_culled，ScanNet 使用 prepared/data/ScanNet 的六位帧名和按真实 ID 对应的有效 GT。TUM 读取 data/TUM_RGBD/processed。

新服务器从原始 ScanNet 建立独立视图可执行 `python scripts/prepare_scan.py --verify`，仅用于指定八场原始整数命名数据。已有视图应先核对清单，避免重建。Replica 复用准备好的独立副本，注意重建跨服务器链接。使用统一入口时按场景设置 --scene。TUM 主表排除 desk2。

服务器 2 可在 SEBA-SLAM 内执行 `source run_records/night01/env.sh` 加载原环境。新部署激活 hislam2，设置 OMP_NUM_THREADS、OPENBLAS_NUM_THREADS、MKL_NUM_THREADS 均为 2，监控解释器需安装 psutil。语义依赖可独立安装于 .predictor，完整 Omnidata 权重从本地加载。协议检查请传入干净的上游 76c833c，服务器 2 本地原版的 Replica 预处理文件有历史修改。

## 正式运行与资源记录

在 SEBA-SLAM 目录下，使用已激活的 hislam2 环境。首次部署下载模型，已有权重时跳过。正式执行器按场景自动准备缺失的缓存，每次只提交一组，遇到同名输出即拒绝运行。服务器 2 使用带 psutil 的 base Python 监控，子进程使用 PATH 中的 hislam2 Python。

```bash
python scripts/fetch_semantics.py --sger-ck3 --sgcr
# 新服务器按部署说明准备输入，已准备好的服务器无需重新生成
/root/miniconda3/bin/python scripts/record.py scannet --scene scene0059_00 --seed 43 --sger-ck3 --sgcr
```

数据集参数也可用 replica 或 tum。仅 CK3 去掉 --sgcr，仅 SGCR 去掉 --sger-ck3，baseline 不传模块参数。独立记录在 `run_records/ck3_final/<数据集>/seed_43/<模式>/<场景>/attempt_XX/`。普通 run_*.py 不采集整机性能。已存在缓存但没有对应生成计时，冷启动估计记缺失。
