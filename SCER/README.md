# SCER · Semantic Coverage-Aware Edge Rewiring

轨迹开关 `--sger-ck3`、`--sger`、`--scer` 最多选一个，地图开关 `--sgcr` 独立。最终联合版 [SGER_CK3](../SGER_CK3/README.md) + SGCR 写入 `SEBA_SGER_CK3`。旧版 SEBA_SGER、SEBA_SCER 保留原路径。

语义覆盖感知图边重构，对应 R57-A。[运行指南](../SEBA-SLAM/README.md) · [另一轨迹版本 SGER](../SGER/README.md) · [地图模块 SGCR](../SGCR/README.md)

## 算法思想

已有图中的多条边可能反复关联同类区域。SCER 在候选提名时降低这些类别的贡献，随后由几何信息评分决定是否等量换边。这里的覆盖指相邻关键帧的类别分布重合程度，不直接度量三维表面可见面积。

```mermaid
flowchart TD
 A[关键帧 RGB] --> B[SegFormer 类别与置信度]
 B --> C[全局和四象限类别描述符]
 D[原版图邻居] --> E[累计各类别的全局分布重合]
 C --> E
 E --> F[逐类别折扣后计算内积]
 C --> F
 G[几何可行候选] --> H[每帧提名至多两对并取并集]
 F --> H
 H --> I[联合评估添加与移除的信息净收益]
 I -->|接受| J[等量替换双向边]
 I -->|无可接受替换| K[保留原图]
 J --> L[第二轮全局 BA]
 K --> L
```

1. [语义预测](prepare.py)按原版裁剪和缩放，预测 150 类 ADE20K 标签。置信度低于 0.35 的像素权重置零。将全局和四个象限的加权类别频率分别归一化、开平方，组成五个空间单元的描述符。记全局单元为 $g_i$，全部单元为 $X_i$。
2. [候选提名](candidates.py)将原图的每对双向边计一次，对两端都累计类别重合。对任一空间单元 $b$ 和类别 $c$ 使用同一个类别折扣。

$$
C_i(c)=\sum_{j\in\mathcal N(i)}g_i(c)g_j(c),\qquad
Y_i(b,c)=\frac{X_i(b,c)}{(1+C_i(c))^{1/4}}
$$

$$
s_{ij}=\sum_{b,c}Y_i(b,c)Y_j(b,c)
$$

折扣后直接取内积，不再做余弦归一化。每个端点从几何可行候选中提名最多两对，取并集后单帧关联数可能超过两条。覆盖在本轮提名前由原图计算一次。

3. [换边评分](score.py)与 SGER 一致。对有效匹配构建位姿与逆深度雅可比，Schur 消元后计算正则化位姿信息矩阵的归一化 log-det。删除代价超过新增收益的 10% 时跳过，联合净收益须大于数值容差。语义决定提名，几何参与可行性和最终替换。
4. [接入点](../SEBA-SLAM/hislam2/track_backend.py)保留第一轮 4 步 BA，在第二轮 8 步 BA 前调用所选轨迹模块。新增和删除成对执行，核验有向边数及边集，未接受替换时保留原图。

## 操作

按[部署说明](../README.md)安装后，在 SEBA-SLAM 目录执行。SCER 在自己的 models 和 cache 目录下工作，无需安装 SGER。模型为 [SegFormer B0 ADE20K](https://huggingface.co/nvidia/segformer-b0-finetuned-ade-512-512)。

```bash
python scripts/fetch_semantics.py --scer
python scripts/run_replica.py --scene office0 --prepare --scer
python scripts/run_replica.py --scene office0 --seed 43 --scer
```

联合建图时，先补齐同一输入的 SGCR 缓存。

```bash
python scripts/fetch_semantics.py --sgcr
python scripts/run_replica.py --scene office0 --prepare --sgcr
python scripts/run_replica.py --scene office0 --seed 43 --scer --sgcr
```

ScanNet 请先核对 RGB 数值顺序和有效 GT。批处理会将 12 像素裁边传给 SCER。TUM 使用项目扩展协议。

```bash
python scripts/run_scannet.py --scene scene0059_00 --prepare --scer
python scripts/run_scannet.py --scene scene0059_00 --seed 43 --scer
python scripts/run_tum.py --scene freiburg1_desk --prepare --scer
python scripts/run_tum.py --scene freiburg1_desk --seed 43 --scer
```

也可以直接运行预测器，以下命令替代上述 ScanNet 的准备步骤。

```bash
python ../SCER/prepare.py --imagedir prepared/data/ScanNet/scene0059_00/color --cropborder 12 --model ../SCER/models/segformer-b0-ade20k
```

缓存为 `SCER/cache/<场景>/<起始帧>/`。批处理单模块输出为 `outputs/Replica/seed_43/SCER/office0/`，联合输出为 `outputs/Replica/seed_43/SEBA_SCER/office0/`。核对 log.txt 的 SCER 行、候选数量、实际替换对数和有向边总数。禁止与 --sger 同时运行。另一联合版本 SGER + SGCR 写入 `SEBA_SGER/`。

## 核验范围

Replica 八场冻结输入的候选清单均与 R57-A 一致，office0 的 144 对候选以及最终 35 对新增和删除边逐对一致。这是历史输入上的实现一致性验证，完整运行仍需独立验收。
