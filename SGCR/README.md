# SGCR · Semantic-Guided Capacity Reallocation

轨迹开关 `--sger-ck3`、`--sger`、`--scer` 最多选一个，地图开关 `--sgcr` 独立。最终联合版 [SGER_CK3](../SGER_CK3/README.md) + SGCR 写入 `SEBA_SGER_CK3`。旧版 SEBA_SGER、SEBA_SCER 保留原路径。

语义引导高斯容量重分配。对应冻结实验 J3。[返回运行指南](../SEBA-SLAM/README.md)

```mermaid
flowchart TD
 A[RGB 全景分割] --> B[语义区域与跨视角支持]
 C[原版点云采样] --> D[锁定本次原生采样数]
 B --> E[区域重建需求]
 F[渲染残差与估计深度] --> E
 E --> G[在线等量位置替换]
 D --> G
 G --> H[原版建图与地图精修]
 H --> I[持续欠表达区域]
 H --> J[低贡献冗余高斯]
 I --> K[比较需求与回收代价]
 J --> K
 K --> L[原位迁移并清零对应优化器状态]
```

## 算法与预算

[语义缓存](semantic_store.py)按 RGB 文件名和帧号对齐。在线阶段只读取已到达的帧。Mask2Former 预测的分段 ID 属于单帧，跨视角通过重投影、类别与深度一致性建立支持关系。全局精修阶段可使用已完成跟踪的视图。

[区域需求](__init__.py)使用有效像素的残差总和除以有效像素数加 32，再乘以局部残差和跨视角支持度。在线阶段依据当前和至多两个较早视图的重投影证据调整原版抽样位置，最多涉及原始抽样数的约 40%，只接受需求更高的目标。缺少支持时保留原样。

精修阶段用同一视图前三次被抽中时的残差最小值识别持续误差，结合区域支持度选择局部峰值。根据空间邻近、可见性、覆盖、透明度及梯度选择可回收高斯。第 `min(5000, floor(5×总迭代数/8))` 步最多迁移累计原生采样量的 10%，要求归一化需求超过回收代价。迁移在原索引上更新属性和优化器状态。

**1× 的定义**是每次建图实际采样数与当次原版 Open3D 抽样数完全相等，精修迁移前后高斯数量相等。不额外增加高斯或优化轮次。原生增密和剪枝仍会随地图变化，独立运行的累计生成量、最终数量、时间和显存不保证逐项相等。消融时应单独报告这些资源指标。

## 使用

以下命令均在 SEBA-SLAM 内执行。模型为 [Mask2Former Swin Base COCO Panoptic](https://huggingface.co/facebook/mask2former-swin-base-coco-panoptic)。

```bash
python scripts/fetch_semantics.py --sgcr
python scripts/run_replica.py --scene office0 --prepare --sgcr
python scripts/run_replica.py --scene office0 --seed 43 --sgcr
python scripts/run_scannet.py --scene scene0059_00 --prepare --sgcr
python scripts/run_scannet.py --scene scene0059_00 --seed 43 --sgcr
```

下列命令可替代对应场景的 `--prepare`。在原始 RGB 上生成预测，ScanNet 的裁边由读取阶段执行。

```bash
python ../SGCR/prepare.py --imagedir prepared/data/Replica/office0/colors --model ../SGCR/models/mask2former-swin-base-coco-panoptic
```

缓存位于 `SGCR/cache/<场景>/0/`，包括 v7_metadata.json 和逐帧 npz。场景 log.txt 中的 `SGCR` 行记录在线替换数、精修迁移数和迁移前后高斯数。缺失预测会报错，不静默降级成 baseline。与 SGER 联用时同时传入两个开关。

四帧接口测试使用真实语义缓存及合成图像、几何，核对过在线位置和精修迁移结果。该小样不代表端到端渲染提升。
