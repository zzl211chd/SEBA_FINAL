# SEBA_FINAL 实验运行与交付规范 v2 · CK3

## 0　论文实验任务单

当前暂停，未提交新任务。正式四组固定为 baseline、SGER_CK3、SGCR、SEBA_SGER_CK3。历史 SGER (K=2)、SCER 及对应联合版保留对照身份，不移动、不覆盖、不作为最终联合组。SGER_K3 是关闭语义删边的独立消融。旧实验任务单及进度记录在服务器版本备份中保留。

### 0.1　种子 43 进度

| 数据集 | baseline | SGER_CK3 | SGCR | SEBA_SGER_CK3 | 待完成 |
|---|---:|---:|---:|---:|---:|
| Replica | 8/8 | 0/8 | 8/8 | 0/8 | 16 |
| TUM | 4/4 | 0/4 | 4/4 | 0/4 | 8 |
| ScanNet | 3/8 | 3/8 | 3/8 | 0/8 | 23 |
| 总计 | 15/20 | 3/20 | 15/20 | 0/20 | 47 |

已有 33/80 组按输入、配置、版本、评估及验收记录复核后复用。历史数据位于 run_records/replica43、night01、k3_0059、k3_0207_0169。用数据集、场景、seed、模式联合去重，不能将 102 组历史产物全部计入主表。

| 场景 | 进度 | 下一步 |
|---|---|---|
| ScanNet 0059、0207、0169 | 每场 3/4 | 仅补 SEBA_SGER_CK3 |
| ScanNet 0106、0181、0000、0054、0233 | 每场 0/4 | 各跑四组 |
| Replica room0、room1、room2、office0–4 | 每场 2/4 | 补 CK3 和联合版 |
| TUM desk、room、xyz、long_office_household | 每场 2/4 | 补 CK3 和联合版，desk2 单列 |

每次完成验收后更新上表和剩余数，记录失败、重试、未触发及下一项。优先在已具备三组结果的 ScanNet 场景验证联合版。此表仅作计划，不自动派发。

### 0.2　复验与论文交付

| 编号 | 状态 | 内容 | 验收 |
|---|---|---|---|
| B1 | 待首轮 | Replica 种子 42、44，baseline 和最终联合版共 32 组 | 每次至多两组，仅质量 |
| B2 | 待 B1 | TUM 种子 42、44，两个模式共 16 组 | 先验证并发显存，不足退回串行，仅质量 |
| B3 | 待汇总 | 主矩阵 80 + 48 = 128 组，余 95 组 | Replica、TUM 主对比三种子均值和样本标准差。ScanNet 与消融为单种子 |
| C1 | 待复核 | 同场景 baseline、SGER_K3、SGER_CK3，核对提名、换边及删边差异 | 仅对可比场景报告增量 |
| C2 |
| C2 | [ ] 待设计冻结 | 三数据集 SGCR 语义机制归因，按 0.3 节做纯残差对照和预算核验 | 判断主张能否归因于语义，证据不足时补对照或收窄结论 |
| G1 | [ ] 中断 | llm01，Splat-SLAM Replica office0。新增 3 组中 SGER 与 J3_v1 已出结果，联合版中断；历史 baseline 待同协议核对 | 旧 SGER 不代替 CK3，汇齐四列，审计实际触发、边数、出生和迁移预算 |
| G2 | [ ] 待 G1 | Splat-SLAM，Replica 八场 × 原生 baseline、SGER_CK3、SGCR、联合版，种子 43 共 32 组，office0 同协议结果可复用 | 单列迁移差异与结果 |
| D1 | [ ] 随每批验收 | 资源与预算公平性。第 3–5 节的逐阶段时间、显存、FPS、创建及最终高斯、采样与迁移守恒 | 质量指标与资源代价并排报告，缺监控的组不入效率表 |
| D2 | [ ] 待汇总 | 几何重建、渲染帧集与失败分析。Replica 网格指标；ScanNet 关键帧差异和必要的同帧复核；按统一规则选成功、一般和退化案例 | 固定视角制作 RGB、误差、深度、轨迹与机制图，复用主实验产物 |
| D3 | [ ] 待核对 | SOTA 对比。区分官方报告值和本机复跑，核对输入模态、场景、对齐、尺度、评估帧与单位；协议不一致分表 | 形成可追溯来源表，算力不同不直接比较速度 |
| D4 | [ ] 待设计冻结 | 种子 43，Replica 2 场、ScanNet 2 场、TUM 1 场，约 20～30 组。核心超参数敏感性和同种子重复性。若提升接近运行波动，先重复配对测量；如需阈值结论，预定少量取值，仅改一个因素 | 单独标注探索性结果，不回选主表最优设置 |
| Z1 | [ ] 待收尾 | 逐表回查原始记录、公开复现命令、配置、代码及模型哈希、场景清单、失败记录、论文方法和图表名称 | 列出尚未支持的论断和限制，完成归档后结项 |

### 0.3　机制归因预案与验收边界

归因预选 Replica room0、office1、office3，ScanNet 0059、0181、0000，TUM desk、room。开跑前冻结，统一种子 43。仅复用同协议结果，每场仅新增一组 Residual-only，共 8 组。仅对所测子集作结论。

- **C1**　复用关闭 SGCR 的 baseline、SGER_K3、SGER_CK3 结果，汇总候选总数、实际换边、净收益、边跨度、触发率及 ATE。报告完整轨迹模块相对基线的效果，无法单独量化语义相对几何重连的贡献。
- **C2**　baseline、Residual-only、SGCR，关闭所有轨迹模块。纯残差不引入语义、分割、SLIC 或预先经语义筛选的位置。保持原版采样、优化步数、时机、预算上限和可比几何可见性检查。逐次核对出生数、迁移守恒及实际移动数，比较同帧误差、PSNR、SSIM、LPIPS 和机制触发。若去除语义也改变区域聚合方式，结论限于完整语义方案相比纯残差的增量。
- **互补性**　计算 SEBA_SGER_CK3 − SGER_CK3 − SGCR + baseline，按场景和种子配对，不能跨版本混报。
- **泛化**　第二系统使用自身原生 baseline、相同评估帧规则和预算。核对已有 baseline 的代码、seed、迭代、输入与指标来源，无法核对则补跑。记录适配改动、未触发场景及失败。单一 office0 只能说明迁移试验表现。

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

三数据集先统一 43，仅 Replica 和 TUM 主实验两组补 42、44，不能按结果择优。未指定种子仅用于原版默认复核，记 null，单独汇总。记录 Python、NumPy、PyTorch、Open3D 全局种子和 SGCR 内部 43 + 帧号采样规则。固定种子仍可能有 GPU 非确定性。不得把单次结果称为多种子稳定性。

## 3　串行调度和计时

1. 仅首轮 43 执行本条串行性能要求，复验按第 0 节复验约定。每次只启动一个数据集、一个场景、一个 seed、一个模式。按场景和 seed 配对跑完四组。首轮顺序 baseline → SGER_CK3 → SGCR → SEBA_SGER_CK3，后续场景可事先固定循环轮换以平衡热机影响。上一组的子进程、评估、网格融合和写盘全部完成，显存回落后才启动下一组。整个队列持有独占锁，禁止同时预测、训练、跑其他实验或压缩大型结果。
2. 启动前检查磁盘、GPU UUID、驱动、功耗上限、温度、空闲显存、后台进程、CPU 配额和线程数。记录 Python、CUDA、PyTorch、Open3D、evo 版本及配置、模型哈希。若预计空间不足暂停，不删除原始结果。每次用全新输出目录，已有 traj_full.txt 可能触发上游跳过，禁止把跳过或断点续跑计为完整性能。
3. 所需语义缓存按场景独立串行生成，计入模型加载、推理和写盘。SGER_CK3、SGCR 各测一次并保留原始耗时、峰值和缓存大小。联合版复用相同缓存。无实测生成成本时冷启动栏填缺失，不算零。模型下载、环境搭建和公共数据准备不计入算法耗时。
4. 每个阶段用单调时钟计秒，另记带时区的开始结束时间。分别记 T_seg_edge、T_seg_map、T_demo、T_evo、T_TSDF、T_recon 和整条批处理墙钟 T_batch。T_demo 从启动 demo.py 到退出，包含初始化、前端、后端、精修、原生渲染评估及保存。若要报纯 SLAM 时间，用同一套内部计时点，GPU 阶段边界同步，另报跟踪、最终 BA、精修和渲染评估。没有内部计时就填缺失，不能用 demo 总耗时冒充跟踪速度。
5. 缓存命中端到端耗时为 T_batch，包含融合同评估。冷启动估算 = T_batch + 该组所需语义生成时间之和，明确标注为估算，不重复计缓存读取。冷启动峰值取各串行阶段峰值最大值，不能相加。吞吐量用 RGB 总帧数 / 对应秒数，明确分母是 demo、纯 SLAM 还是跟踪。所有开销相对同场同 seed baseline 报绝对值和增幅。
6. 用独立监控进程自启动前至末个子进程退出后每 1 秒采样 NVML 或 nvidia-smi。保留时间、阶段、PID 树、整卡已用 MiB、任务进程合计显存、利用率、温度、功耗、主机内存与 CPU；另记 cgroup CPU 限流增量。记录启动前空闲基线、采样峰值、均值和样本数。进程合计须按同一采样时刻相加再取峰值。整卡峰值、进程峰值、PyTorch allocated/reserved 分列，不能互换。短时尖峰可能漏采。监控丢失或有并发干扰的结果不进效率表。

### 正式运行与资源记录

在 SEBA-SLAM 目录下，使用已激活的 hislam2 环境。首次部署下载模型，已有权重时跳过。正式执行器按场景自动准备缺失的缓存，每次只提交一组，遇到同名输出即拒绝运行。服务器 2 使用带 psutil 的 base Python 监控，子进程使用 PATH 中的 hislam2 Python。

```bash
python scripts/fetch_semantics.py --sger-ck3 --sgcr
# 新服务器按部署说明准备输入，已准备好的服务器无需重新生成
/root/miniconda3/bin/python scripts/record.py scannet --scene scene0059_00 --seed 43 --sger-ck3 --sgcr
```

数据集参数也可用 replica 或 tum。仅 CK3 去掉 --sgcr，仅 SGCR 去掉 --sger-ck3，baseline 不传模块参数。独立记录在 `run_records/ck3_final/<数据集>/seed_43/<模式>/<场景>/attempt_XX/`。普通 run_*.py 不采集整机性能。已存在缓存但没有对应生成计时，冷启动估计记缺失。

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

新增审计材料写到 `run_records/<batch>/<dataset>/<seed>/<mode>/<scene>/attempt_01/`，每次重试递增。以下由执行器或独立记录流程提供，并非上游默认生成。

| 审计文件 | 内容 |
|---|---|
| manifest.json、commands.txt | 版本、部署差异、硬件、环境、完整命令、开关、输入路径与哈希、seed、冷暖缓存、起止时间、退出码 |
| frames.csv、matches.csv | RGB 索引与时间戳、GT 有效性、ATE 实际配对、关键帧和两套渲染帧标记 |
| console.log、stages.csv、resources.csv | 完整标准输出及错误、各子阶段起止和耗时、原始性能采样及异常 |
| mechanisms.json | SGER_CK3 或旧版轨迹模块 候选数、实际换边对数、前后有向边数、是否回退；SGCR 原生与实际采样、在线替换、精修迁移前后数量、迁移数、累计创建和最终高斯数 |
| artifacts.csv、summary.json | 产物相对路径、文件数、大小、校验状态，质量和资源指标、验收结论、失败原因和重试关联 |

未开启模块记 N/A；开启但未触发记 0 并解释。未记录的值记缺失，不能伪造。所有轨迹版本 均应同时满足双向成对替换和前后边数相等。SGCR 1× 指逐次实际出生采样等于当次原生抽样，精修原位迁移不增加数量。另报包含原生增密的累计创建、剪枝及最终数量。最终高斯数核对 3dgs_final.ply 的 vertex 数。禁止把 1× 解释成不同运行的最终数量一定相同。

## 5　评价与交付

- ATE 使用同一版本 evo_ape tum，-vas 做 Sim(3) 对齐，核对时间匹配容差 0.01 s 及有效配对。保留米制原始 RMSE，主表统一 cm。ScanNet 使用第 1 节有效 GT，Replica/TUM 使用 traj_tum.txt。ATE 变化率 = 100 × (方法 − baseline) / baseline，**负号代表改善**。基线为 0 时只报绝对差。
- PSNR 用 dB 差值，SSIM、LPIPS 报原值与绝对差，进度表 LPIPS 另报相对变化百分比。PSNR、SSIM 越高越好，ATE、LPIPS 越低越好。Replica 另报原生 mean_l1，缺 GT 深度时不能把默认 0 写成完美深度。Replica 的 TSDF 体素 0.006 m、权重 2，用同次 Sim(3) 对齐后与裁剪网格评估，保留 mean precision、mean recall、recall 原始值和单位。ScanNet 体素 0.015 m，权重 5、10。
- 验收要求所有子进程退出码为 0、精修步数符合配置、轨迹长度和时间戳正确、配对符合预期、文件可读、指标有限、模块开关与预算可核查。质量、机制、性能分别判定通过与否。失败、OOM、监控中断或异协议重跑均单列，禁止挑最好的一次。修复参数变化影响可比性时整组重测。
- 每次询问进度只报已完成数/总数、当前场景与方法、阶段、帧数/总帧、显存、异常及预计剩余时间。跟踪进度不等于全流程进度。单场四组齐后给下表，方法值后括号写相对 baseline 的变化。未完成写“待测”。
- 每批交付实验摘要 Markdown、逐场 CSV、分数据集均值 CSV、资源与机制 CSV、失败及重试清单、原生产物和审计目录索引。先按相同 seed 和场景做配对，再等权平均各场景；多 seed 先算每个 seed 的数据集均值，再报跨 seed 均值及样本标准差。平均逐场百分比与均值变化率分列。注明覆盖数、改善/退化数、最大退化。残缺批次只报共同完成子集，禁止冒充全量。三数据集分开汇总。
- 每场报告四组质量、耗时、显存和预算。变化百分比先逐场对同 seed baseline 计算，再对已配对场景取算术平均，保留覆盖数。联合版另与两个单模块对比。
