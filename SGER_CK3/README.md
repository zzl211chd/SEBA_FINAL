# SGER_CK3 · 语义引导的图边重分配

在第二轮全局 BA 前执行。每个关键帧根据双向标准化辨识度提名至多 3 对候选，取并集。沿用信息增益筛选新增边，在几何零贡献的可删集合中，逐步选择语义覆盖损失最小的边。每次调整后更新覆盖量，并复核联合信息增益与双向边数守恒。这里的 K 限制单端提名数，全图换边数由实际准入决定。

```mermaid
flowchart LR
 A[RGB 语义预测] --> B[双向提名 K=3]
 B --> C[几何信息增益]
 A --> D[动态覆盖损失]
 C --> D
 D --> E[等量换边与复核]
 E --> F[全局 BA]
```

在同级 SEBA-SLAM 下使用统一入口。以下展示语义准备和联合运行，单模块两步都去掉 --sgcr。

```bash
python scripts/run_scannet.py --scene scene0059_00 --prepare --sger-ck3 --sgcr
python scripts/run_scannet.py --scene scene0059_00 --seed 43 --sger-ck3 --sgcr
```

预测分别位于 SGER_CK3/cache 和 SGCR/cache。输出为 outputs/ScanNet/seed_43/SGER_CK3 或 SEBA_SGER_CK3 下的场景目录。检查事件 sger 的 variant、candidates、swaps、before 和 after。SGCR 另核验采样及迁移守恒。

## 正式运行与资源记录

在 SEBA-SLAM 目录下，使用已激活的 hislam2 环境。首次部署下载模型，已有权重时跳过。正式执行器按场景自动准备缺失的缓存，每次只提交一组，遇到同名输出即拒绝运行。服务器 2 使用带 psutil 的 base Python 监控，子进程使用 PATH 中的 hislam2 Python。

```bash
python scripts/fetch_semantics.py --sger-ck3 --sgcr
# 新服务器按部署说明准备输入，已准备好的服务器无需重新生成
/root/miniconda3/bin/python scripts/record.py scannet --scene scene0059_00 --seed 43 --sger-ck3 --sgcr
```

数据集参数也可用 replica 或 tum。仅 CK3 去掉 --sgcr，仅 SGCR 去掉 --sger-ck3，baseline 不传模块参数。独立记录在 `run_records/ck3_final/<数据集>/seed_43/<模式>/<场景>/attempt_XX/`。普通 run_*.py 不采集整机性能。已存在缓存但没有对应生成计时，冷启动估计记缺失。
