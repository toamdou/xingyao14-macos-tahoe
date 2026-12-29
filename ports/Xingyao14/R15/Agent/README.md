# P916F-HPT-R 移植作业书 · R15 至无界 190221c

**交接状态：可以做离线候选，还不能安装。** 机主要求保留为这台机器设计的整套开机处理。当前机器能启动是验收基准。任何变更如果需要改掉星耀接管逻辑、放宽启动保护或拆掉面板桥，该候选停止。禁止直接运行无界安装、回退、睡眠、pmset 或切换脚本。别动当前 EFI、NVRAM、AuxKC、SSV、服务、指纹库存。系统变更前另备当次完整状态、单独说明范围并取得明确确认，GUI 提权。禁止自动重启、强制睡眠。

**下一项工作是 G1 和 D1 的离线预检。** G1 先为星耀启动脚本建立 B78 正例和错误布局反例，D1 先证明现役桥如何识别旧二进制。M1 可以独立做测试装载器检查。不能从切换桌面或写 EFI 开始。下面的 B/G/M/S/D/V/W/U/I/F/A 编号与现场表及[实施清单](TASKS.md)配套。另读[原理、版本和测试细节](../WUJIE-190221c.md)及[本机差异判读](DELTA.md)。有冲突时以启动约束和新现场证据为准。

## 0. 路径和对照点

仅在黑苹果 `~/Desktop/780mmetal` 内写文件。系统文件只读。不要在开发机另建工作树。先从该目录执行以下命令，使用 bash，命令之间若失败立即停止检查原因。

```bash
set -euo pipefail
umask 077
cd "$HOME/Desktop/780mmetal"
export TMPDIR="$PWD/资料/核查" PYTHONDONTWRITEBYTECODE=1
X="$PWD/Xingyao/ports/Xingyao14"
A="$X/R15/Agent"
W="$PWD/Wujie"
K="$W/scripts/macmini"
M="$W/scripts/macos"
G=/Users/Shared/gpu
git -C "$W" status -sb
git -C "$W" rev-parse HEAD refs/baselines/r14 refs/baselines/r15
git -C Xingyao status -sb
bash "$A/offline.sh"
python3 -B "$A/inventory.py"
```

* `Wujie` 保持正式树 `190221c091b377fd38fe717d44ea03d75092db34`。`d20ee21` 是 R14 内核/媒体母版，至正式版 91 路径。`8c8753e` 是 R15 用户态母版，至正式版 84 路径。这两个集合重叠，不能相加。额外七项是编译器头、ACO 图形编译、Pipeline、图形编译测试、MTLB 解析头及实现、edp-on。上游重写过 main，使用两端文件树。星耀检出的 `0591e0f` 是文档改动前的源码对照点，不能充当全套已安装镜像。
* `$X` 是稀疏检出，含 R10.1 Drivers、R11、R13、R14、R15。R13 的 update.py 是事务引擎，R11 提供仍在使用的服务，旧目录名不等于过期。R14/build.sh 固定旧提交、摘要与补丁，R15/build.sh 依赖未跟踪的 esp.id。不得修改它们的断言来制作新版。`私有备份/R15回退链.tar.gz` 有已签名载荷和原脚本。`私有备份/R15运行脚本.tar.gz` 补充实机脚本和启动项，共 26 个文件。只解到工作区的临时副本。任何原始配置、日志、固件、校准和身份材料都不能进入 Git。
* `offline.sh` 在临时目录核验归档、重组 EFI、ocvalidate、检查桥、模拟安装/撤销/故障注入、测试旧策略和唤醒、跑 12 组上游纯逻辑测试，对 S0ix 四文件做三方试合并，测试合并后的 CLPC、H 255、FADT 及三星时序，最后只编译 M16/v65/v66/v67。退出即清理临时构建。它不会加载候选。`inventory.py` 生成新的 `资料/核查/实机-时间/README.md`，不覆盖旧基线。每次采集以脚本正常退出且有索引为准。若缺少归档、版本不符或权限不足，先解决证据缺口。

## 1. 现场表怎么用于决策

|表|证据来源|使用方式|
|---|---|---|
|01、02、03|kmutil 实载，指纹前 EFI 加现役配置和 NativeTouchID，正式版 custom-efi 与 build-out|先按 BundleID 找实载，再看注入序号及 SHA。序号从 1 起。仅 plist 不会有独立内核 UUID。无配对载荷表示上游没提供可比文件|
|04、05、06、07|ACPI/UEFI、补丁、所选 Quirks/Emulate/输出/设备属性、kern.bootargs|05 比较除注释、启用位外的内容并去除字符串两端空白。06 保留空白和类型差异。07 只展示两侧模板涉及的参数。未挂载当前 ESP，配置来源是已核验备份|
|08、09、10|launchctl、运行脚本/固件、实际安装位置及符号链接|服务同名不保证入口相同。09 以预期部署位置逐文件比较，未找到不等于功能缺失。10 的磁盘 UUID 不能代替已加载 UUID 或进程映射|
|11、12|sysctl 名称、源码宏和只读白名单、ctl、pmset|未枚举要看注册条件、启动时机及驱动版本。宏匹配只用于导航。读数按顺序采集，计数用同次开机的前后差值|
|13、14、15|git merge-file 临时输出、Mach-O 符号和入口、实机 SHA 反查星耀源码|0 冲突不证明板级正确。入口相同不证明成员布局相同。缺少相同源码时取已核验现役副本|

## 2. 真正的启动依赖图

```text
OC 原配置与 XY74 注入顺序 + 固件 GOP
  ├─ XY74Bringup → phx-build、MC、BAR、UMA
  ├─ XY74SDC4203 + XY74Panel → DDC/AUX/try120/OLED
  ├─ XY74CPPC + XY74Idle → 板型、FADT、CPPC、睡眠
  └─ AuxKC PhxAccel → PhxAMDFB → -phxfbon 显式接管 → hold
local.phxboot → 先开 user client → PM 三项写零并回读 → full.sh → bringup5
  → mesboot claim → NMXAccel 和 sysctl 就绪 → FB 准备 → IOP → FB armed
  → AGDC → SSE/VSYNC → WindowServer 名单 → 检查未提前打开面板 → release
  → 90 秒保护及送显检查 → local.vcnboot 实际执行 xy-media.sh
  → vcnboot.sh → AV1 能力发布 → xy-gating.sh → CG/GFXOFF
local.phxcppcd 独立运行，受时间、pending 和健康检查约束
local.xingyao.xywake 独立处理睡醒，媒体恢复由现役链协调
```

关键源码为 `$X/R14/phxboot.sh:8,32–74,82–123`、`$X/R11/Runtime/{full,xy-media,xy-gating}.sh`、`$X/R15/phxcppcd.sh:60–126,205–228,325–395`。`xyphx=74` 是星耀配置标识，B82 也要保留。启动入口、调度、显示、媒体和零拷贝脚本均检查它。禁止把 74 批量改成 82。

## 3. 故障分流与停止条件

|现象|首先核对|禁止误操作|
|---|---|---|
|没有 PhxAMDFB 或停留 GOP|实载 PhxAccel、AuxKC、启动参数优先级、hold、XY74Panel 双 UUID|禁止靠写一次性 phxfb-boot 或反复启动试错|
|桌面无透明、PM guard failed|phxboot 本轮日志中先开 client 再注册三个 PM OID，查看 pending 和 off 的来源|禁止手删保护标记、手动重跑 phxboot|
|Xingyao layout rejected|Build 白名单、真实 FB 布局、HUBP 扫描面和 PSP TMR|禁止跳过校验或复用无界显存常数|
|窗口系统黑屏或重启|NMXAccel 注册与 sysctl 的先后、FB=1→IOP=1→FB=3、AGDC、WS 提前打开、NVMTL 别名|禁止强杀 WindowServer 或直接换裸 native|
|只有 60 Hz、颜色和亮度失效|XYDDCReady、EDID、桥运行时 UUID、try120、总行数|先恢复原生 120 与双档，再看 DRR|
|长睡旧画面、键鼠仍活|按同次唤醒对齐内核 gate、IOP、deflash、xywake 和 WindowServer 错误|禁止增加自拟 resumeDisplay 判据或强制睡眠|
|视频编码器创建失败|区分 plain/metal/local、插件路径、cap、VCN 提交、MMVM 和 fence|禁止把能力位当成功或强行复位 VCN|

## 4. 事务边界

每个任务在 `$X` 下单独的新版目录开发，保留旧目录和上游工作树不变。先准备离线输入清单和候选清单，记录原路径、链接目标、SHA、UUID、owner、mode、依赖、备份、恢复顺序与缺失项。采用 `$X/R13/update.py` 事务及 `$X/R14/update.py` 的 AuxKC 预构建模式。先在副本模拟已有安装、重复执行、每阶段中断及回退，不能把待部署集合当成当前集合。真实写入之前取得明确批准，重新定位内置 OC，核对完整 EFI、Data 运行时、AuxKC、LaunchDaemon 与独立救援入口。没有可用救援路径时停在离线阶段。

每组交付必须写明下一次启动如何确认实际生效。失败先停止后续任务，按事务清单逆序恢复；引导失败从独立介质还原同组 EFI、AuxKC 与运行时。保留当前 R15 的 Wake、AV1、亮度以及指纹。`指纹前EFI.tar.gz` 单独使用会丢失当前指纹驱动配置。归档核验不能替代真实启动恢复测试。

每次交接在私有工作区记录以下字段，禁止用“已同步”替代“已验收”。

```text
任务号 / 状态（未开始、离线通过、已部署待启动、硬件通过、阻塞、已回退）
母版提交 / 现役摘要 / 候选摘要 / 变更路径 / 仍保持的机主处理
前置任务 / 复现命令 / 预期 / 观测 / 现场表路径 / 同次启动计数差
失败阶段 / 回退材料与演练结果 / 是否需要明确授权 / 下一个可执行动作
```
