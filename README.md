# SEBA-SLAM

**Semantic-Guided Edge Rewiring and Budget-Conserving Gaussian Allocation**

基于 [HI-SLAM2](https://github.com/Willyzw/HI-SLAM2/tree/76c833c7d8ed474f0f3ba18056c1803e032a537f) 的轨迹与建图消融实验。启动目录为 [SEBA-SLAM](SEBA-SLAM/README.md)。轨迹侧有三个互斥版本，地图侧可以独立开关。各模块分别保存自己的模型和语义缓存。

- [SGER_CK3](SGER_CK3/README.md) 是最终轨迹模块，结合双向语义候选筛选和动态语义覆盖删边。与 SGCR 联合为 **SEBA_SGER_CK3**。
- [SCER（R57-A）](SCER/README.md) 根据原图已有邻居的语义覆盖程度，对重复类别证据降权。
- [SGER（R57-C）](SGER/README.md) 根据两端候选分布中的相对辨识度提名关联。
- [SGCR（J3）](SGCR/README.md) 在原生采样预算下重新分配高斯容量。

| 输出目录 | 轨迹侧 | 地图侧 | 追加参数 |
|---|---|---|---|
| baseline | 关 | 关 | 无 |
| SCER | SCER | 关 | `--scer` |
| SGER | SGER | 关 | `--sger` |
| SGCR | 关 | SGCR | `--sgcr` |
| SEBA_SCER | SCER | SGCR | `--scer --sgcr` |
| SEBA_SGER | SGER | SGCR | `--sger --sgcr` |
| SGER_CK3 | SGER_CK3 | 关 | `--sger-ck3` |
| SEBA_SGER_CK3 | SGER_CK3 | SGCR | `--sger-ck3 --sgcr` |

[实验任务单与验收规范](SEBA-SLAM/SEBA_FINAL_EXPERIMENT_PROTOCOL.md)采用 baseline、SGER_CK3、SGCR、SEBA_SGER_CK3 四组。SGER、SCER 及其联合版保留历史语义和目录。禁止重命名旧结果充当 CK3。

## 迁移到已安装 HI-SLAM2 的服务器

在包含 `HI-SLAM2/` 的父目录执行，先激活已能运行原版的环境。下列命令保留 Git 仓库，五个项目目录与 HI-SLAM2 同级。若目标已有同名路径，脚本会停止。

```bash
set -e
git clone https://github.com/zzl211chd/SEBA_FINAL.git
for d in SEBA-SLAM SCER SGER SGER_CK3 SGCR; do
  test ! -e "$d" && test ! -L "$d" || { echo "Already exists: $d"; exit 1; }
done
cp -a SEBA_FINAL/{SEBA-SLAM,SCER,SGER,SGER_CK3,SGCR} .
cd SEBA-SLAM
python scripts/link_hislam.py ../HI-SLAM2
python scripts/check_protocol.py ../HI-SLAM2
python demo.py --help
```

也可以直接留在克隆目录内，进入 `SEBA_FINAL/SEBA-SLAM` 后给两个脚本传入原版绝对路径。复用已安装的原生扩展，无需重新编译。需要从头构建时，在仓库根目录先执行 `git submodule update --init --recursive`，再看[上游安装说明](SEBA-SLAM/UPSTREAM.md)。

```text
workspace/
├── HI-SLAM2/                 原有安装
├── SEBA-SLAM/
│   ├── data -> ../HI-SLAM2/data
│   ├── pretrained_models/    droid.pth 和两个 Omnidata 权重链接
│   └── outputs/              本项目独立写入
├── SCER/{models,cache}/
├── SGER_CK3/{models,cache}/
├── SGER/{models,cache}/
└── SGCR/{models,cache}/
```

原版的权重、数据和结果均不修改。请先确认数据已经按原版预处理，预处理脚本会写入 data。新服务器如只有原始数据，请先在单独的数据副本上处理。不要把本项目的 outputs 链到原版。

[运行命令和评估协议](SEBA-SLAM/README.md) · [SCER](SCER/README.md) · [SGER](SGER/README.md) · [地图算法](SGCR/README.md) · [上游许可证](SEBA-SLAM/LICENSE)
