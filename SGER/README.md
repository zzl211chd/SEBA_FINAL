# SGER · Semantic-Guided Edge Rewiring

轨迹开关 `--sger-ck3`、`--sger`、`--scer` 最多选一个，地图开关 `--sgcr` 独立。最终联合版 [SGER_CK3](../SGER_CK3/README.md) + SGCR 写入 `SEBA_SGER_CK3`。旧版 SEBA_SGER、SEBA_SCER 保留原路径。

语义引导图边重构。对应冻结实验 R57-C。[返回运行指南](../SEBA-SLAM/README.md)

```mermaid
flowchart TD
 A[关键帧 RGB] --> B[SegFormer 类别及置信度]
 B --> C[全图与四象限类别直方图]
 D[原版图及双向匹配] --> E[几何可行的长跨度候选]
 E --> F[双端标准化相似度]
 C --> F
 F --> G[逐帧保留前两名并取并集]
 G --> H[联合计算增边和删边的信息净收益]
 H -->|接受| I[一对换一对]
 H -->|无合格替换| J[保留原图]
 I --> K[原版第二轮全局 BA]
 J --> K
```

## 算法

1. [预测](prepare.py)按 HI-SLAM2 的输入尺寸裁剪和缩放 RGB，将 SegFormer 的 logits 双线性插值到 BA 网格，再计算类别与置信度。仅用 RGB 预测，未使用数据集语义真值。
2. [候选筛选](candidates.py)对置信度低于 0.35 的像素置零权重。全图和 2×2 分区分别统计 150 类加权频率，开平方后串联并计算余弦相似度。按每个端点的候选分布标准化，取两端较小的标准分。每个关键帧提名最多两条边，取并集后单帧度数可能大于二。
3. [信息评分](score.py)使用匹配有效性、位姿与逆深度雅可比，通过 Schur 消元计算正则化位姿信息矩阵。固定前十个位姿用于评分。删除损失超过新增收益的 10% 时跳过该配对，联合替换的归一化 log-det 净增益必须大于数值容差。实际换边数由候选、删除池及停止规则共同决定。
4. [接入点](../SEBA-SLAM/hislam2/track_backend.py)保留第一轮 4 步 BA，在第二轮 8 步更新前替换双向边。每次验证新旧边集和总数。无有效替换则保留原图。语义决定候选，几何参与可行性检查和净收益评分。

## 使用

先按[主文档](../SEBA-SLAM/README.md)配置原版环境。以下命令均在 SEBA-SLAM 内执行。

```bash
python scripts/fetch_semantics.py --sger
python scripts/run_replica.py --scene office0 --prepare --sger
python scripts/run_replica.py --scene office0 --seed 43 --sger
python scripts/run_scannet.py --scene scene0059_00 --prepare --sger
python scripts/run_scannet.py --scene scene0059_00 --seed 43 --sger
```

直接生成单场景语义时可用下列命令代替对应的 `--prepare`。ScanNet 必须带裁边参数，Replica、TUM 不带。

```bash
python ../SGER/prepare.py --imagedir prepared/data/ScanNet/scene0059_00/color --cropborder 12 --model ../SGER/models/segformer-b0-ade20k
```

模型使用 [NVIDIA SegFormer B0 ADE20K](https://huggingface.co/nvidia/segformer-b0-finetuned-ade-512-512)。缓存位于 `SGER/cache/<场景>/0/`。运行期间需预留图评分的临时磁盘及 CPU 内存。检查场景 log.txt 中的 `SGER` 行可查候选数、替换数和最终有向边数。

已在 office0 冻结输入上复核 135 对语义候选、35 对新增及删除边。该测试未覆盖重新运行前端产生不同关键帧时的结果。
