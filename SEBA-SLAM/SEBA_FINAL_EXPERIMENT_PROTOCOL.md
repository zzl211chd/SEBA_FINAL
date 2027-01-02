# SEBA_FINAL 实验任务单与验收规范 v3 · CK3 + SGCR

## 0　主实验进度

**暂停中，未发起新实验。** 完整运行共 176 组，已完成 33 组（18.75%），待完成 143 组。先补 ScanNet 0059、0207、0169 的联合版。运行前核对磁盘、环境和第 3 节命令。历史输出保留原路径。

论文中的 **SEBA** 固定为 **SGER_CK3 + SGCR（J3）**。唯一结果标识为数据集、场景、seed、模式。每场每个指定 seed 都跑以下四组。

| 顺序 | 模式目录 | 轨迹 | 地图 | 参数 |
|---|---|---|---|---|
| 1 | baseline | 关 | 关 | 无 |
| 2 | SGER_CK3 | CK3 | 关 | `--sger-ck3` |
| 3 | SGCR | 关 | J3 | `--sgcr` |
| 4 | SEBA_SGER_CK3 | CK3 | J3 | `--sger-ck3 --sgcr` |

| 数据集 | 场景 | 种子 | 总组数 | 已完成 | 剩余 |
|---|---:|---|---:|---:|---:|
| Replica | 8 | 43、42、44 | 96 | 16 | 80 |
| TUM | 4 | 43、42、44 | 48 | 8 | 40 |
| ScanNet | 8 | 43 | 32 | 9 | 23 |
| 合计 | 20 | | 176 | 33 | 143 |

### 0.1　逐场勾选

每格按 **baseline、SGER_CK3、SGCR、SEBA_SGER_CK3** 排列。✅ 已有通过历史验收的质量结果，□ 待做，△ 待复核，× 失败，— 不安排。性能单独验收。新结果按第 4 节验收后再打勾，同时更新汇总、失败记录、对应 attempt 路径及下一项。

| 数据集 | 场景 | 43 | 42 | 44 |
|---|---|---|---|---|
| Replica | room0 | ✅ □ ✅ □ | □ □ □ □ | □ □ □ □ |
| Replica | room1 | ✅ □ ✅ □ | □ □ □ □ | □ □ □ □ |
| Replica | room2 | ✅ □ ✅ □ | □ □ □ □ | □ □ □ □ |
| Replica | office0 | ✅ □ ✅ □ | □ □ □ □ | □ □ □ □ |
| Replica | office1 | ✅ □ ✅ □ | □ □ □ □ | □ □ □ □ |
| Replica | office2 | ✅ □ ✅ □ | □ □ □ □ | □ □ □ □ |
| Replica | office3 | ✅ □ ✅ □ | □ □ □ □ | □ □ □ □ |
| Replica | office4 | ✅ □ ✅ □ | □ □ □ □ | □ □ □ □ |
| TUM | freiburg1_desk | ✅ □ ✅ □ | □ □ □ □ | □ □ □ □ |
| TUM | freiburg1_room | ✅ □ ✅ □ | □ □ □ □ | □ □ □ □ |
| TUM | freiburg2_xyz | ✅ □ ✅ □ | □ □ □ □ | □ □ □ □ |
| TUM | freiburg3_long_office_household | ✅ □ ✅ □ | □ □ □ □ | □ □ □ □ |
| ScanNet | scene0059_00 | ✅ ✅ ✅ □ | — | — |
| ScanNet | scene0207_00 | ✅ ✅ ✅ □ | — | — |
| ScanNet | scene0169_00 | ✅ ✅ ✅ □ | — | — |
| ScanNet | scene0106_00 | □ □ □ □ | — | — |
| ScanNet | scene0181_00 | □ □ □ □ | — | — |
| ScanNet | scene0000_00 | □ □ □ □ | — | — |
| ScanNet | scene0054_00 | □ □ □ □ | — | — |
| ScanNet | scene0233_00 | □ □ □ □ | — | — |

历史记录位于 `run_records/replica43`、`night01`、`k3_0059`、`k3_0207_0169`。已核对 Seed 43 的 baseline 15 组、SGER_CK3 3 组、SGCR 15 组及联合版 0 组的汇总和主要文件。原有 102 组中的旧 SGER、SCER、旧联合版、K3 和额外 desk2 不计入主表。汇总前再对照输入、评估帧和版本。历史 CK3 三组缺冷启动耗时，保留缺失标记。

### 0.2　执行顺序

| 编号 | 进度 | 工作与约束 |
|---|---|---|
| A1 | 9/12 | ScanNet 0059 → 0207 → 0169，每场只补联合版，先核验首组双模块事件和性能采样 |
| A2 | 0/20 | ScanNet 0106 → 0181 → 0000 → 0054 → 0233，每场四组 |
| A3 | 16/32 | Replica 43，每场补 CK3 和联合版 |
| A4 | 8/16 | TUM 43，每场补 CK3 和联合版。首轮共 33/80，余 47 组，串行记录性能 |
| B1 | 0/64 | Replica 42、44 各 32 组，同 seed 四组全做。每批并行 2 组，共 32 批，仅质量 |
| B2 | 0/32 | TUM 42、44 各 16 组，四组全做。每批并行 2 组，共 16 批，仅质量 |
| B3 | 待汇总 | 四组分别报告各场景三种子的均值及样本标准差。数据集先在每个 seed 内等权平均场景，再对三轮均值求均值和样本标准差。ScanNet 标明 seed 43 单次结果 |

按阶段估算空间。当前 Replica 每个模式完整八场约 6.5 GiB，仅剩余 80 组 Replica 就约需 65 GiB。开跑前按实际用量复核长序列、缓存和余量，空间不足暂停，禁止自动删除历史结果。

### 0.3　机制归因与补充实验（不计入 176 组）

沿用原定子集，不根据本轮胜负更换场景。统一 seed 43、完整流程、相同输入与评估，复用同协议主表。该子集属于开发后分析，不能称为独立测试集。

| 数据集 | 归因场景 | C1 已有 K3 | C1 待补 K3 | C2 待补 Residual-only |
|---|---|---:|---:|---:|
| Replica | room0、office1、office3 | 0 | 3 | 3 |
| TUM | desk、room | 0 | 2 | 2 |
| ScanNet | 0059、0181、0000 | 1 | 2 | 3 |
| 合计 | 8 场 | 1 | 7 | 8 |

- **C1 轨迹侧**　关闭 SGCR，比较 baseline、SGER_K3、SGER_CK3。核对候选数、换边数、前后边数、实际删除集合及 ATE、RPE 和渲染变化。K3 保留语义提名，消融的是动态语义删边。两次完整运行若候选或前端不同，只报告版本差异。缺少边列表时不声称删除集合一致。已有 0207、0169 的 K3 可作补充观察，单列。
- **C2 地图侧**　关闭所有轨迹模块，比较 baseline、Residual-only、SGCR。纯残差对照禁止语义、分割、SLIC 或语义预筛选，保持采样预算、优化时机、步数及可见性要求可比。验收逐次出生数、精修迁移守恒和同帧渲染质量。若区域聚合也有差异，限定归因范围。
- **C3 联合贡献**　复用四组，对每项原始指标计算联合版减去两个单模块再加 baseline 的配对交互差，同时报告联合版相对两个单模块的变化。单列 CK3 的 PSNR 退化和 SGCR 是否弥补，避免只报告 ATE。
- **运行准备**　C1 和 C2 合计预计新增 15 组。K3 在服务器 2 有独立入口，正式归因前核对其配置和日志。Residual-only 统一入口尚未实现，先冻结实现和验收规则，再补准确命令。禁止用旧 K=2 或关闭 SGCR 冒充对照。

| 编号 | 状态 | 内容 | 验收 |
|---|---|---|---|
| G1 | [ ] 中断 | llm01，Splat-SLAM Replica office0。新增 3 组中 SGER 与 J3_v1 已出结果，联合版中断；历史 baseline 待同协议核对 | 旧 SGER 不代替 CK3，汇齐四列，审计实际触发、边数、出生和迁移预算 |
| G2 | [ ] 待 G1 | Splat-SLAM，Replica 八场 × 原生 baseline、SGER_CK3、SGCR、联合版，种子 43 共 32 组，office0 同协议结果可复用 | 单列迁移差异与结果 |
| D1 | [ ] 随每批验收 | 资源与预算公平性。第 3–5 节的逐阶段时间、显存、FPS、创建及最终高斯、采样与迁移守恒 | 质量指标与资源代价并排报告，缺监控的组不入效率表 |
| D2 | [ ] 待汇总 | 几何重建、渲染帧集与失败分析。Replica 网格指标；ScanNet 关键帧差异和必要的同帧复核；按统一规则选成功、一般和退化案例 | 固定视角制作 RGB、误差、深度、轨迹与机制图，复用主实验产物 |
| D3 | [ ] 待核对 | SOTA 对比。区分官方报告值和本机复跑，核对输入模态、场景、对齐、尺度、评估帧与单位；协议不一致分表 | 形成可追溯来源表，算力不同不直接比较速度 |
| D4 | [ ] 待设计冻结 | 种子 43，Replica 2 场、ScanNet 2 场、TUM 1 场，约 20～30 组。核心超参数敏感性和同种子重复性。若提升接近运行波动，先重复配对测量；如需阈值结论，预定少量取值，仅改一个因素 | 单独标注探索性结果，不回选主表最优设置 |
| Z1 | [ ] 待收尾 | 逐表回查原始记录、公开复现命令、配置、代码及模型哈希、场景清单、失败记录、论文方法和图表名称 | 列出尚未支持的论断和限制，完成归档后结项 |

## 1　ScanNet 开跑前必检

服务器上八场的 RGB 和 pose 均以未补零的整数命名。demo.py 在 mono_stream 中按字符串排序，并在 save_trajectory 中从文件名取时间戳。官方 preprocess_scannet.py 对 pose 按字符串排序后用枚举索引写 GT。因而旧轨迹第 2 行（从 0 计）可对应原始帧 10，时间列却是 2。只改图片名或只排序旧 traj.txt 都会留下错配。scene0000_00/color 还含 .ipynb_checkpoints，不能交给原版读取器。

本机原始 pose 逐帧核查如下。所有场景的 RGB ID 连续且与原始 pose ID 集合一致。有效位姿平移按字典序与旧 GT 一致，按真实数值顺序检查则每场仅前两行一致。

| 场景 | 全部 RGB | 剔除无效 GT | 预期 ATE 配对 |
|---|---:|---:|---:|
| scene0000_00 | 5578 | 0 | 5578 |
| scene0054_00 | 6629 | 9 | 6620 |
| scene0059_00 | 1807 | 20 | 1787 |
| scene0106_00 | 2324 | 0 | 2324 |
| scene0169_00 | 2034 | 14 | 2020 |
| scene0181_00 | 2349 | 11 | 2338 |
| scene0207_00 | 1988 | 0 | 1988 |
| scene0233_00 | 7643 | 3 | 7640 |
| **合计** | **30352** | **57** | **30295** |

1. 保持 HI-SLAM2/data 只读。建议在 SEBA-SLAM/prepared/data/ScanNet/<scene>/ 下建立独立输入视图。color/ 只放有效 RGB 软链接，按原始整数 ID 补足六位，例如 000000.jpg、000001.jpg、000002.jpg、000010.jpg。排除隐藏文件、目录及非图像条目。保留真实 ID，遇到缺号、重复号、断链或无法解码先停查。
2. 按原始整数 ID 查找 pose/<id>.txt。核对矩阵为有限 4×4 相机到世界位姿、末行正确、旋转正交且行列式接近 +1（容差 1e−4）。按 ID 写 gt_valid_tum.txt，每行依次为 id tx ty tz qx qy qz qw。只去除无效 GT，不丢 RGB，不补零位姿，不重编号。保存无效 ID 和原因。calib.txt 复用原标定并核对 intrinsic_color.txt。
3. 让批处理、demo、两套语义预测和 evo 实际使用上述同一视图。若保留原版文件名，视图内 traj.txt 链至 gt_valid_tum.txt。不得继续指向旧 data/ScanNet/<scene>/traj.txt。按需在隔离工作目录映射 data/ScanNet，或只改输入路径包装。运行前展开命令核对，统一入口优先读取 prepared 视图，正式执行器检查输入哈希。
4. 保存帧清单（流索引、源 ID、原路径、补零名、GT 有效性、语义缓存索引）和 SHA-256。断言字符串排序等于数值排序，抽查 0、1、2、9、10、99、100、末帧和无效 GT 两侧。旧顺序语义缓存隔离后重建。四组的帧清单、标定、有效 GT 哈希必须一致。
5. 完成后检查 traj_full.txt 时间列严格递增、与输入 ID 逐项一致。ATE 实际匹配 ID 必须等于有效 GT ID 集合，数量见表。旧乱序结果只作诊断。论文中明确披露统一时序和无效 GT 过滤，称为修复输入后的原版算法对照，不声称逐字复刻原始文件顺序。

## 2　实验矩阵与输入

下表含历史兼容开关，主实验仅使用第 0 节指定的四组。

工作目录 /root/autodl-tmp/SEBA-SLAM，环境 hislam2，使用同一张 RTX 4090 D。上游参考 76c833c，SEBA_FINAL 起始版本 ac3daef。每批记录实际 Git 提交、部署差异及修改文件哈希。原始代码、数据、历史结果不覆盖。模型只使用 RGB 预测，不读语义 GT。

| 模式 | 开关 | 输入约束 |
|---|---|---|
| baseline | 无 | 不加载语义模块或预测 |
| SGER_CK3 | --sger-ck3 | 双向提名和动态语义覆盖删边 |
| SEBA_SGER_CK3 | --sger-ck3 --sgcr | 两个独立缓存 |
| SGER | --sger | 仅 SegFormer ADE20K |
| SCER | --scer | 仅 SegFormer ADE20K |
| SGCR | --sgcr | 仅 Mask2Former COCO Panoptic |
| SEBA_SGER | --sger --sgcr | 复用两单模块各自相同的缓存 |
| SEBA_SCER | --scer --sgcr | 复用两单模块各自相同的缓存 |

| 数据集 | 范围 | 配置及输入 | 精修 | 论文渲染指标来源 |
|---|---|---|---:|---|
| Replica | room0–2、office0–4，各 2000 帧 | replica_config.yaml，calib/replica.txt，裁边 0；prepared/data/Replica 下 colors、depths、traj_tum.txt，GT 深度仅评估 | 2000 | final_result.json |
| ScanNet | 上表 8 场全序列 | scannet_config.yaml，逐场标定，裁边 12，按第 1 节 | 26000 | final_result_kf.json |
| TUM | freiburg1_desk、freiburg1_room、freiburg2_xyz、freiburg3_long_office_household | tum_config.yaml，data/TUM_RGBD/processed 下 colors、calib.txt、traj_tum.txt，保留时间戳，裁边 0 | 8000 | final_result.json |

TUM 为项目扩展。服务器还有 desk2，必须显式传 --scene，避免默认多跑。全序列从 0 开始，不截帧、不跳帧、不用快照。沿用原版默认 buffer = min(1000, N // 10 + 150)。不因方法不同更换参数、迭代数、标定或阈值。

三数据集先统一 43，Replica 和 TUM 每个场景四组均补 42、44，不能按结果择优。未指定种子仅用于原版默认复核，记 null，单独汇总。记录 Python、NumPy、PyTorch、Open3D 全局种子和 SGCR 内部 43 + 帧号采样规则。固定种子仍可能有 GPU 非确定性。不得把单次结果称为多种子稳定性。

## 3　首轮串行计时与双路质量复验

1. 仅首轮 43 执行本条串行性能要求，复验按第 0 节复验约定。每次只启动一个数据集、一个场景、一个 seed、一个模式。按场景和 seed 配对跑完四组。首轮顺序 baseline → SGER_CK3 → SGCR → SEBA_SGER_CK3，后续场景可事先固定循环轮换以平衡热机影响。上一组的子进程、评估、网格融合和写盘全部完成，显存回落后才启动下一组。整个队列持有独占锁，禁止同时预测、训练、跑其他实验或压缩大型结果。
2. 启动前检查磁盘、GPU UUID、驱动、功耗上限、温度、空闲显存、后台进程、CPU 配额和线程数。记录 Python、CUDA、PyTorch、Open3D、evo 版本及配置、模型哈希。若预计空间不足暂停，不删除原始结果。每次用全新输出目录，已有 traj_full.txt 可能触发上游跳过，禁止把跳过或断点续跑计为完整性能。
3. 所需语义缓存按场景独立串行生成，计入模型加载、推理和写盘。SGER_CK3、SGCR 各测一次并保留原始耗时、峰值和缓存大小。联合版复用相同缓存。无实测生成成本时冷启动栏填缺失，不算零。模型下载、环境搭建和公共数据准备不计入算法耗时。
4. 每个阶段用单调时钟计秒，另记带时区的开始结束时间。分别记 T_seg_edge、T_seg_map、T_demo、T_evo、T_TSDF、T_recon 和整条批处理墙钟 T_batch。T_demo 从启动 demo.py 到退出，包含初始化、前端、后端、精修、原生渲染评估及保存。若要报纯 SLAM 时间，用同一套内部计时点，GPU 阶段边界同步，另报跟踪、最终 BA、精修和渲染评估。没有内部计时就填缺失，不能用 demo 总耗时冒充跟踪速度。
5. 缓存命中端到端耗时为 T_batch，包含融合同评估。冷启动估算 = T_batch + 该组所需语义生成时间之和，明确标注为估算，不重复计缓存读取。冷启动峰值取各串行阶段峰值最大值，不能相加。吞吐量用 RGB 总帧数 / 对应秒数，明确分母是 demo、纯 SLAM 还是跟踪。所有开销相对同场同 seed baseline 报绝对值和增幅。
6. 用独立监控进程自启动前至末个子进程退出后每 1 秒采样 NVML 或 nvidia-smi。保留时间、阶段、PID 树、整卡已用 MiB、任务进程合计显存、利用率、温度、功耗、主机内存与 CPU；另记 cgroup CPU 限流增量。记录启动前空闲基线、采样峰值、均值和样本数。进程合计须按同一采样时刻相加再取峰值。整卡峰值、进程峰值、PyTorch allocated/reserved 分列，不能互换。短时尖峰可能漏采。监控丢失或有并发干扰的结果不进效率表。

### 3.1　首轮 43，串行正式入口

以下为运行模板，文档本身不启动任务。在服务器 2 进入项目目录，加载原环境。仅首次缺权重时才执行 `python scripts/fetch_semantics.py --sger-ck3 --sgcr`。首轮由 record.py 自动准备缺失缓存，按模块记录生成成本，勿预先重复生成。

```bash
cd /root/autodl-tmp/SEBA-SLAM
source run_records/night01/env.sh
# 下一项，仅 0059 联合组。通过验收后再换 0207、0169。
/root/miniconda3/bin/python scripts/record.py scannet --scene scene0059_00 --seed 43 --sger-ck3 --sgcr
```

四组命令模板以尚未跑过的 0106 为例。仅对缺失项逐条提交，先核验上一组退出码与产物。已有目录会拒绝复用。Replica 使用 `replica --scene room0`，TUM 使用 `tum --scene freiburg1_desk`。

```bash
/root/miniconda3/bin/python scripts/record.py scannet --scene scene0106_00 --seed 43
/root/miniconda3/bin/python scripts/record.py scannet --scene scene0106_00 --seed 43 --sger-ck3
/root/miniconda3/bin/python scripts/record.py scannet --scene scene0106_00 --seed 43 --sgcr
/root/miniconda3/bin/python scripts/record.py scannet --scene scene0106_00 --seed 43 --sger-ck3 --sgcr
```

监控解释器需有 psutil，子进程使用 PATH 中的 hislam2 Python。记录目录为 `run_records/ck3_final/<数据集>/seed_43/<模式>/<场景>/attempt_XX/`。若历史缓存无生成计时，冷启动标缺失，不能按零计。

### 3.2　42、44 双路质量复验

Replica 和 TUM 各自按 42、44 顺序执行。每批同数据集、同种子、同模式，两个不同场景同时运行。两路都退出再进入下一批，整台服务器最多同时两组。共 96 组、48 批，不纳入性能表。按已测峰值尽量高低配对。TUM 单任务峰值较高，双路能否同时容纳需实测。发生 OOM 时暂停后续批次，保留日志与成功结果，失败项单独重试。

**禁止直接恢复旧的 night01/paired.py**，它只调度旧版两组。record.py 和 collect_result.py 限定首轮 43。下面的 Bash 函数逐次提交一个模式，保留命令、退出码与事件，不启动性能监控。先核对两个缓存，确认与 43 输入一致。普通入口可能跳过已有轨迹，所以先检查同名输出。下例每次调用完成一对场景的四种模式。

```bash
cd /root/autodl-tmp/SEBA-SLAM
source run_records/night01/env.sh

run_seba_quality() (
  set -eu
  case "$1" in replica) dataset=Replica ;; tum) dataset=TUM ;; *) exit 2 ;; esac
  case "$3" in 42|44) ;; *) exit 2 ;; esac
  case "$4" in
    baseline) flags=() ;;
    SGER_CK3) flags=(--sger-ck3) ;;
    SGCR) flags=(--sgcr) ;;
    SEBA_SGER_CK3) flags=(--sger-ck3 --sgcr) ;;
    *) exit 2 ;;
  esac
  dest="outputs/$dataset/seed_$3/$4/$2"
  [[ ! -e "$dest" && ! -L "$dest" ]] || { echo "已有输出 $dest"; exit 1; }
  parent="$PWD/run_records/ck3_quality/$dataset/seed_$3/$4/$2"
  mkdir -p "$parent"
  export SEBA_RECORD
  SEBA_RECORD=$(mktemp -d "$parent/attempt_XXXXXXXX")
  cmd=(python "scripts/run_$1.py" --scene "$2" --seed "$3" "${flags[@]}")
  printf '%q ' "${cmd[@]}" > "$SEBA_RECORD/commands.txt"
  rc=0
  "${cmd[@]}" > "$SEBA_RECORD/console.log" 2>&1 || rc=$?
  echo "$rc" > "$SEBA_RECORD/exit_code.txt"
  echo "$SEBA_RECORD"
  exit "$rc"
)
run_seba_pair() (
  set -eu
  case "$1" in replica|tum) ;; *) exit 2 ;; esac
  case "$2" in 42|44) ;; *) exit 2 ;; esac
  [[ "$3" != "$4" ]] || exit 2
  for scene in "$3" "$4"; do
    python "scripts/run_$1.py" --scene "$scene" --prepare --sger-ck3 --sgcr
  done
  for mode in baseline SGER_CK3 SGCR SEBA_SGER_CK3; do
    run_seba_quality "$1" "$3" "$2" "$mode" & first=$!
    run_seba_quality "$1" "$4" "$2" "$mode" & second=$!
    a=0; b=0
    wait "$first" || a=$?
    wait "$second" || b=$?
    if (( a || b )); then
      echo "暂停 $mode，退出码 $a / $b" >&2
      exit 1
    fi
  done
)
# 分别示例，按阶段单独调用，勿在多个终端同时提交
run_seba_pair replica 42 room0 office0
# run_seba_pair tum 42 freiburg1_room freiburg2_xyz
```

每个 seed 内 Replica 八场分四对，TUM 四场分两对，各场只出现一次。以上函数负责双路提交与留痕，失败后仅用 run_seba_quality 补缺失组，先隔离失败输出。跨批自动续跑和质量汇总尚待适配 CK3，原有质量脚本没有完整的 CK3 双模块检查。完成后按第 4 节单独核验，不以退出码独自判定通过。

## 4　原生产物和独立审计文件

原版结果路径固定为 `outputs/<Replica|ScanNet|TUM>/<seed_43|seed_42|seed_44|seed>/<baseline|SGER_CK3|SGCR|SEBA_SGER_CK3>/<scene>/`。场景名保留完整名称。模式目录的 meshes/ 与场景并列。不要把分析 CSV、监控文件、语义缓存或额外图像混进原生产物。

| 范围 | 必须保留的原生产物 |
|---|---|
| 每场每组 | log.txt、intrinsics.npy、traj_kf.txt、traj_full.txt、3dgs_final.ply、ape.txt |
| 原生渲染 | renders/image_after_opt/ 下六位帧号 JPG；renders/depth_after_opt/ 下对应 PNG；psnr/after_opt/final_result.json 和 final_result_kf.json |
| Replica 追加 | evo.zip、evo/（含 alignment_transformation_sim3.npy）、tsdf_mesh_w2.0.ply、tsdf_mesh_w2.0_aligned.ply、eval_recon_w2.0.txt、同级模式目录 meshes/<scene>.ply |
| ScanNet 追加 | tsdf_mesh_w5.0.ply、tsdf_mesh_w10.0.ply、模式目录 meshes/<scene>_w5.0.ply 和 <scene>_w10.0.ply |
| TUM | 保留公共项；当前扩展入口不强制 TSDF、evo.zip 或网格评估 |

按源码检查图像和深度文件索引成对一致。普通渲染集为从 0 开始每 5 帧、关键帧、末帧的去重并集，并非全部输入帧。关键帧指标来自单独的 viewpoint 渲染过程。记录两套实际评估帧 ID 和数量，不能仅凭 renders 文件数反推关键帧结果。四组关键帧不一致时保留原生结果，披露帧集差异，补充同一固定帧集评估另表展示。不能从已有均值推算交集结果。

Seed 43 新增审计材料写到 `run_records/<batch>/<dataset>/<seed>/<mode>/<scene>/attempt_01/`，保留所有重试。以下由执行器或独立记录流程提供，并非上游默认生成。

| 审计文件 | 内容 |
|---|---|
| manifest.json、commands.txt | 版本、部署差异、硬件、环境、完整命令、开关、输入路径与哈希、seed、冷暖缓存、起止时间、退出码 |
| frames.csv、matches.csv | RGB 索引与时间戳、GT 有效性、ATE 实际配对、关键帧和两套渲染帧标记 |
| console.log、stages.csv、resources.csv | 完整标准输出及错误、各子阶段起止和耗时、原始性能采样及异常 |
| mechanisms.json | SGER_CK3 或旧版轨迹模块 候选数、实际换边对数、前后有向边数、是否回退；SGCR 原生与实际采样、在线替换、精修迁移前后数量、迁移数、累计创建和最终高斯数 |
| artifacts.csv、summary.json | 产物相对路径、文件数、大小、校验状态，质量和资源指标、验收结论、失败原因和重试关联 |

未开启模块记 N/A；开启但未触发记 0 并解释。未记录的值记缺失，不能伪造。所有轨迹版本 均应同时满足双向成对替换和前后边数相等。SGCR 1× 指逐次实际出生采样等于当次原生抽样，精修原位迁移不增加数量。另报包含原生增密的累计创建、剪枝及最终数量。最终高斯数核对 3dgs_final.ply 的 vertex 数。禁止把 1× 解释成不同运行的最终数量一定相同。

### 4.1　按组验收清单

| 检查项 | 通过条件 |
|---|---|
| 身份及输入 | 数据集、场景、seed、模式、实际命令和配置一致，完整处理全部 RGB，未使用快照或旧轨迹。核对缓存、输入清单与 GT |
| 质量 | 第 4 节原生产物齐全、可读且非空，轨迹有限、ATE 配对数正确，两套渲染 JSON 完整，指标有限，精修步数分别为 Replica 2000、TUM 8000、ScanNet 26000 |
| 机制 | baseline 不含激活事件。CK3 检查 sger.variant 为 SGER_CK3 且 before 等于 after。SGCR 检查 map_save.native 等于 actual、sgcr.before 等于 after。联合版须同时通过两项。检查累计、剪枝及最终顶点数。零换边须区分无可行候选与模块未加载 |
| 首轮 43 | 查 performance.json、resources.csv、stages.csv、events.jsonl 和 summary.json。核查返回码、有效采样、外部干扰、阶段耗时、任务峰值与 PyTorch 峰值。旧记录无 performance_valid 时按原始采样复核。效率不合格不混入性能均值 |
| 复验 42、44 | 查 commands.txt、console.log、exit_code.txt、events.jsonl，逐项验收原生产物、输入配对及机制；另保存质量汇总和核验记录。无需显存与耗时，性能栏标 N/A |
| 失败与重试 | 暂停该项，记录原因、已完成帧和 attempt。保留失败结果并隔离后再重跑，禁止覆盖已验收目录。验收完成后才更新任务单 |

## 5　评价与交付

- ATE 使用同一版本 evo_ape tum，-vas 做 Sim(3) 对齐，核对时间匹配容差 0.01 s 及有效配对。保留米制原始 RMSE，主表统一 cm。ScanNet 使用第 1 节有效 GT，Replica/TUM 使用 traj_tum.txt。ATE 变化率 = 100 × (方法 − baseline) / baseline，**负号代表改善**。基线为 0 时只报绝对差。
- PSNR 用 dB 差值，SSIM、LPIPS 报原值与绝对差，进度表 LPIPS 另报相对变化百分比。PSNR、SSIM 越高越好，ATE、LPIPS 越低越好。Replica 另报原生 mean_l1，缺 GT 深度时不能把默认 0 写成完美深度。Replica 的 TSDF 体素 0.006 m、权重 2，用同次 Sim(3) 对齐后与裁剪网格评估，保留 mean precision、mean recall、recall 原始值和单位。ScanNet 体素 0.015 m，权重 5、10。
- 验收要求所有子进程退出码为 0、精修步数符合配置、轨迹长度和时间戳正确、配对符合预期、文件可读、指标有限、模块开关与预算可核查。质量、机制、性能分别判定通过与否。失败、OOM、监控中断或异协议重跑均单列，禁止挑最好的一次。修复参数变化影响可比性时整组重测。
- 每次询问进度只报已完成数/总数、当前场景与方法、阶段、帧数/总帧、显存、异常及预计剩余时间。跟踪进度不等于全流程进度。单场四组齐后给对比表，方法值后括号写相对 baseline 的变化。未完成写“待测”。
- 每批交付实验摘要 Markdown、逐场 CSV、分数据集均值 CSV、资源与机制 CSV、失败及重试清单、原生产物和审计目录索引。先按相同 seed 和场景做配对，再等权平均各场景；多 seed 先算每个 seed 的数据集均值，再报跨 seed 均值及样本标准差。平均逐场百分比与均值变化率分列。注明覆盖数、改善/退化数、最大退化。残缺批次只报共同完成子集，禁止冒充全量。三数据集分开汇总。
- 每场报告四组质量、耗时、显存和预算。变化百分比先逐场对同 seed baseline 计算，再对已配对场景取算术平均，保留覆盖数。联合版另与两个单模块对比。
