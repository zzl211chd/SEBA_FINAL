# SEBA-SLAM

**Semantic-Guided Edge Rewiring and Budget-Conserving Gaussian Allocation**

基于 [HI-SLAM2](https://github.com/Willyzw/HI-SLAM2/tree/76c833c7d8ed474f0f3ba18056c1803e032a537f) 的轨迹与建图消融实验。启动目录为 [SEBA-SLAM](SEBA-SLAM/README.md)。两个模块分别处理图约束和地图容量，模型及缓存互相独立。

| 运行模式 | 轨迹模块 [SGER](SGER/README.md) | 地图模块 [SGCR](SGCR/README.md) | 追加参数 |
|---|---|---|---|
| baseline | 关 | 关 | 无 |
| SGER | 开 | 关 | `--sger` |
| SGCR | 关 | 开 | `--sgcr` |
| SEBA | 开 | 开 | `--sger --sgcr` |

## 迁移到已安装 HI-SLAM2 的服务器

在包含 `HI-SLAM2/` 的父目录执行，先激活已能运行原版的环境。下列命令保留 Git 仓库，三个项目目录与 HI-SLAM2 同级。若目标已有同名路径，脚本会停止。

```bash
set -e
git clone https://github.com/zzl211chd/SEBA_FINAL.git
for d in SEBA-SLAM SGER SGCR; do
  test ! -e "$d" && test ! -L "$d" || { echo "Already exists: $d"; exit 1; }
done
cp -a SEBA_FINAL/{SEBA-SLAM,SGER,SGCR} .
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
├── SGER/{models,cache}/
└── SGCR/{models,cache}/
```

原版的权重、数据和结果均不修改。请先确认数据已经按原版预处理，预处理脚本会写入 data。新服务器如只有原始数据，请先在单独的数据副本上处理。不要把本项目的 outputs 链到原版。

[运行命令和评估协议](SEBA-SLAM/README.md) · [轨迹算法](SGER/README.md) · [地图算法](SGCR/README.md) · [上游许可证](SEBA-SLAM/LICENSE)
