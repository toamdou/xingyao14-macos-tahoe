# 实施清单 · 以星耀为母版

变量见 [作业书](README.md)。以下是候选开发和验收说明。现场状态以[差异表](DELTA.md)为准。计划中的产物都放在未来的星耀新版目录，每个阶段保留独立撤销入口。当前已完成基线与离线验证，未制作可安装新版。

|顺序|任务|前置条件|应交付的结果|停止点|
|---|---|---|---|---|
|0|B0|备份校验|原机清单、恢复演练、配置差异白名单|机主启动处理发生意外变化|
|1|G1、D1、M1、S1|B0|启动校验、桥兼容性报告、测试装载验证、板级合并稿|各项独立离线推进|
|2|G2|G1、V2 的版本兼容、旧用户态兼容|B82 与现役桌面组合|启动、显存或 GPU 故障|
|3|M2、V1/V2|M1、G2 或已证明兼容的 B78|完整 Metal 与媒体分两个事务|不能确认进程映射、出现挂死或 fence 丢失|
|4|S2|S1、G2|调度与 daemon 组合|回调不匹配、AC/DC 误判、温度异常|
|5|D2→D3→D4|D1、G2|成对显示驱动、DRR/Gamma、零拷贝与唤醒逐项验收|任何灰屏、黑屏、停帧、EDID 丢失|
|6|W、I、U、F、S3|每组都做基本回归，最后做长测|内置设备、扩展坞、长睡、驻留与功耗记录|需要自然睡醒或插拔的项目保持待验|
|7|A|核心稳定|控制中心和原生 Nahimic|不得通过 UI 弥补开机配置缺失|

## B0　保留母版和授权边界

运行 `bash "$A/offline.sh"`。检查 `资料/核查/离线复验.txt` 的旧基线，复验时写新文件。原盘定位基于内置盘和唯一正确的 OC 配置，旧记录 disk0s9 只能作线索。无界安装器写 disk0s2，禁止使用。确认星耀存在另一个 SYSTEM 分区。保留原有 `xyphx=74`、全部 `-xy*`、`-phxfbon`、`-phxfboff` 优先级、`phxfb2/3/4=0`、`-phxs0ix_no_rsmu`、`-phx_no_av1_cap`，原样保留配置里实际存在的项，不额外写入 off。EFI 不用替换的阶段要求配置字节相同。单独核对 `/var/root/Xingyao-R14`、R15 和指纹事务所需恢复材料，未经授权不读取受限位置。已有离线归档不包含完整在用 AuxKC。

## G1　先解决两个明确的 Build 拒绝点

1. 用 `python3 -B "$A/guards.py"` 复验两条原始算术判断与桥配对。它从现役同摘要 `bringup5.sh` 提取纯判断式，以合成变量运行，不执行原脚本。预期 B78 通过、B82 及未知版被旧条件拒绝，错误 MC、BAR、UMA、pitch、覆盖 PSP 或起址不符也拒绝。这个测试只覆盖两段，不涵盖完整 PSP 初始化。
2. `$X/R14/bringup5.sh:23–68` 需要面向候选复制。保持 `phx-fb-mc-base=549755813888`、`phx-fb-size=2147483648`、`phx-fb-aper-len=268435456` 的本机基线。核对 B82 仍发布相同单位和属性。HUBP0 的 0x3ac7、0x3aca、0x3acb 解出 stride 与 base。取 2880×4×1800 时扫描用 20736000 B，仍须用真实 pitch 验证末尾不侵入 0x13e0000，环和 fence 不越 0x1400000。保留 TMR 位置及 0x4a00000 大小、对齐、TOC、每步固件状态和失败即停。
3. 比较 `$K/PhxBringup_wujie14.cpp` 的 `newUserClient`、方法分派、PM OID 注册、SMU 13.0.4 和 VCN adopt。`PhxNativeABI_wujie14.h` 已验证与 d20ee21 相同，仍要看具体实现和 `mesboot claim` 返回。建立候选测试，只有验证过的 B82 载荷配正确布局才通过，其余反例继续失败。不得在原脚本上直接删白名单。同步处理 `$X/R14/extension/recover_vcn.sh:18` 的精确 78 判断，见 V2。
4. `full.sh` 来自 R11，禁止替换为含 `shutdown -r +4` 的上游版。`phxboot.sh` 来自 R14，保持 client、PM、M2 顺序。先拿 B78 在离线副本重演无变化升级，再以 B82 做候选，留存每个文件旧/新摘要。

## G2　Bringup 与 GPUVM

首选核对签名的 `$M/build-out/phxs0ix/PhxBringup.kext`，候选沿用 `XY74Bringup.kext` 位置，检查 Info.plist 匹配及依赖。若需源码构建，先在独立副本补齐 `phxbringup-harness/build.sh` 所需 `PhxBringup.cpp`、`PhxNativeABI.h`、相邻 amd 头文件及 MacKernelSDK，当前仓库文件名和相对目录不同。不要把自编 UUID 冒充 A5CDB962。

用当前桌面固定负载比较 B78 与 B82 的 `phx_irq_stat`、`phx_vm_diag`、`phx_gcfault_stat`、`phxmmvm_stat`、IOP、音视频并发和睡醒。分辨 B79 的 IH 重置循环、B80 的每 VMID 延迟刷新、B81 的 2 MiB 叶表批处理和 B82 的 64 KiB–1 MiB PTE_FRAG。要求无新增挂死、超时、页表耗尽、坏页、失效提交。若失败按变量分离 TLB defer 与 frag，禁止在已有 fault 的会话继续压测。撤销同组 XY74Bringup、启动与媒体脚本，并核验 EB8E70E2 和 Build 78。

## M1 / M2　先让测试真正指向 v67

`offline.sh` 仅用 CLT 编译测试。手动生成独立测试目录时用以下命令，不会安装 bundle。

```bash
T=$(mktemp -d "$TMPDIR/metal.XXXXXXXX")
export CLANG_MODULE_CACHE_PATH="$T/modules"
make -C "$W/native-metal" BUILD_DIR="$T/build" test-m16 test-v65 test-v66 test-v67
BUNDLE="$M/build-out/native-metal/NVMTLDriver.bundle"
codesign --verify --strict "$BUNDLE"
dwarfdump --uuid "$BUNDLE/Contents/MacOS/NVMTLDriver"
otool -L "$BUNDLE/Contents/MacOS/NVMTLDriver"
nm -gU "$BUNDLE/Contents/MacOS/NVMTLDriver"
```

* 先确认 x86_64、minos 15.0、UUID 78FA130C、NVMTLDevice 类/元类导出，无 Vulkan、动态 LLVM、RADV 或翻译层依赖。`test_v67_metal32_metalfx.mm:30–51,510` 默认找 PhxNativeMTLDriver，正式树提供 NVMTLDriver 别名。检查 principalClass 能否接受 initWithAcceleratorPort，显式传入候选绝对路径，先记录实际加载镜像及类。若装载器不兼容，先修测试宿主或构建对应原生包。`--system` 在现役系统命中 v62，不能当 v67 成绩。检查每个程序的临时文件路径，重定向到此工作区再执行硬件测试。
* 功能顺序为 M7C 15/15、M15A、M15B quick、v63 回收、M16 六项、v65 五项、v66 三项、v67 五项、最小化与图标压力，最后跑真实 Chrome、视频和 MPS。记录 GPU fault 差值、应用退出、内存回收与 WS 响应。保留完整 Metal，不能屏蔽失败用例。上游成绩见 [版本表](../WUJIE-190221c.md)。
* 部署设计沿用 `$X/R15/install.py` 的事务思想，另做新版 BEFORE 清单。实际 `/Library/GPUBundles/NVMTLDriver.bundle` 为链接，目标见表 10。保留名单、别名、WS 启动时机，确认目标卷和写入方式，不碰封印系统卷。下一次经确认的正常启动核对 WindowServer 实际文件映射与 78FA130C。回退恢复 B0357A13、链接和旧名单。

## S1 / S2 / S3　调度与深睡分开

* 按 `offline.sh` 的三方顺序，ours 为 `$X/R14/S0ix`，base 为 `d20ee21:scripts/macmini/phxs0ix`，theirs 为 `$K/phxs0ix`。临时合入 cpp、策略头、Info.plist 和 C 单测，四项文本冲突均为零。现役到目标 cpp 为 +90/-75，策略头 +149/-10。审查版本号、P916F.h、FADT 校验、pmDispatch 注册与卸载、PM 端口、EC0 和 H 255 反馈，拒绝覆盖板级代码。保留 16 线程 CAP1 识别和 BG 限制。用 `S0ix/build.sh <MacKernelSDK>` 仅在候选副本构建，签名、检查依赖，另记候选 UUID。
* `$X/R15/phxcppcd.sh` 在现有 pmset 分支里合并 `$M/phxcppcd.sh` 的 down hold 和打包策略。新增控制仅在相应节点已注册后读回。AC/DC、手动 EPP、低电量、合盖、唤醒、`r15-static` 全部补模拟测试。保留 `test.sh` 旧版 40/30 基准，候选另测 30/10 和 1500/3500。模式稳定后对比任务延迟、写入次数、CC6、能耗，失败先回退 daemon 与 XY74Idle，CPPC 不换。
* 两侧 S0ix 都有 `did == 0x15bf`，本机源码 2104/2125 位于 VGA PMCSR 和 D3hot 分类。它们没有阻止已加载的 1900 GPU 正常工作。不得全局替换。0x40 对应上游 AX200 2723 及指定上游桥，星耀 AX210 2725 要重新走 PCI 拓扑。0x02 又可能涉及 USB4。先取无坞正常睡醒基线，再分域验证。只有 `sleeps` 与 S0i3 硬件驻留同时增长、睡醒恢复和电量证据吻合才可报告深睡。AC/DC、短长和带坞各自记录。

## D1　内屏适配的二进制前置条件

1. 从现役 PhxAccel `73BAA08D`、面板桥 `E8BF8B59` 和新 `99A62EB5` 三者开始。`guards.py` 证明现役使用持续接管，新版仍含一次性 phxfb-boot。保留机主设计。`port14.py` 旧输入和地址不能复用。候选隔离实现同一接管逻辑，并验证 off 优先、无 on 留 GOP、有 on 接管、无需变量写入。若无法证明，暂停显示升级。
2. 表 14 对照了 14 个 PhxAMDFB 符号的前 29 字节，全部存在，变化 5 个。`start` 137b0→14100，`measureRefresh` 14d70→15780，`vblFire` 13470→13d30，两个 `setGammaTable` 17560→18030 和 18100→19290（十六进制）。每次自编后重取符号。DDC 两个短跳、显示模式、亮度、stop、power、连接等均须核对完整指令边界和调用约定。
3. R10.1 源码 `routeVblank` 期望的入口与归档桥内字符串相符，与两版实际 vblFire 序言都不同。现役 `-xyvblnosleep` 跳过该路由，维持现状，不能把它误判成必须启用的功能。若将来单独研究，先重证 timer/deadline 成员位置和 stopping 分支。`-xynodamagecopy`、`-xyagdctraceoff` 也继续保留。
4. 保留 `$X/R14/panel.py` 的双引用校验意图，候选同时检查 LC_UUID、静态常量及栈上两段构造结果。旧桥的摘要、0x5030 与 0x2497/2489 只用于当前回归。`phxaccel-harness/build.sh` 引用的 accel/nvrm-accel.cpp、phxfb.cpp、phxagdc.cpp 及 iofam/re 目录未按脚本布局交付。需先定位相符依赖和源码再构建，禁止用占位头伪造 ABI。更新候选 Wake 校验，当前 `$X/R15/Wake/apply.sh:35` 只认旧 UUID。

## D2 / D3 / D4　默认开机的实现条件

* D2 第一次显示联测保持 SSE。`PanelRefresh.hpp::try120` 要在原 measureRefresh 前完成 3079/3839 条件、1800 有效行、57–63 Hz 检查，再切 1919，复测 114–126 Hz，失败恢复。随后原 FB 记录 `fNativeRefreshMilliHz` 和 `fVTotal`。这一步失败会使 DRR 按错误原生值计算。保留 Samsung DDC、HiDPI、AUX 与 OLED 控制。要求肉眼可见登录页、8 模式、120/60 和调光可用。
* D3 新 Gamma 两个入口已不是旧空实现。桥 `fixGamma` 仅在两处都匹配旧空实现时回退，不能强行覆盖新版 LUT。先测默认曲线与夜览，再独立接 DRR。把 ctl/drr、drr-hz、持久化选择并入星耀 daemon 的保护期后分支。验收后首次默认写自动档，已有明确关闭选择优先。验证 120 和 60 两个模式空闲 1500 ms 到 48 及首帧恢复，实测 OTG 计数、暗阶、视频和颜色。`-phxnodrr` 与 `-phxnogamma` 是诊断选项，修改前需授权。
* D4 `displayPower` 在桥内仍调用原函数。保留上游 250 ms 零新帧恢复和原 `resumeDisplay()`，核对 `phxs0ixd.c:865` 的 10×50 ms 与 30×50 ms 逻辑，只有一个 xywake 协调。不要再装第二个守护进程。先对比自然短醒和长醒，再单独测试 VMID15。当前 R15 脚本 80–90 行会撤销无有效租约的零拷贝，另有 zc90、zcperm 和 zerocopy-off。不能只改 ctl 文件冒充直扫。先验证地址、关屏重建与连续翻页，再统一试验和持久化逻辑。任何灰屏立即退回 SSE 基线。显示组撤销需还原对应桥、PhxAccel、AuxKC、xywake 和控制配置。

## V1 / V2　VA 和 AV1

表 10 中两份 VA、解码链接、编码实体与自动发现副本逐项处理。两份编码器在不同位置，必须同时验证版本和链接关系。沿用 `$X/R15/probe.m` 分开启动 plain、metal、local，记录创建码、硬件属性、输出回读、提交和丢 fence。补齐 8/10 位和 4K。VCN 输入布局测试包含 256 B 对齐直通与错位回退，禁止强开 SUB256。不要移除启动期 `-phx_no_av1_cap`。

恢复模块以星耀 `safe()` 为母版，移入上游 `runtime/vcnup/recover_vcn.sh:105–162` 冷断电 FROM=1 和非冷状态分支。保留重复 stuck、无活动 VT、120 秒冷却、pending/off、pm_state 与明确 Build 校验。按模拟 0x105、0x106、0xffffffff、读取失败、VT 忙、挂起事务、未知版本逐项验收，不能直接执行 `--force`。回退为四件套、附加注册位置、脚本和 off 状态的同一快照。

## W / I / U / F / A　板级回归

* W 以本机 AX210 与 sharing 档为基线。参考 `phxs0ixd.c:108–370` 的 CoreWiFi profile、世代取消、自动加入和异常退出恢复。仅在本机实际需要时移入 xywake，尊重用户关闭，禁止为试验中断当前 SSH。蓝牙查 408、FD3C、LE 152、718 时序与 PID 连续 15 分钟，验发现、耳机、AirDrop、接力和热点。保留原配对。
* I 核对 `347D:7853`、VoodooInput 顺序、GPIO、I2CRecovery、PS2。以实际 registry 绑定、点击、手势、按键、开盖用户活动与首帧验收。确认电源键不会醒后再次要求睡眠。
* U 对比 `$X/R11/OpenUSB4` 和独立 `OpenUSB4-fork` 的 Phoenix 分支，先判定与 AA06304E 对应的构建。不可套用早期 A22CBF08 结论。分别测双 NHI 冷插、重插、存储校验与网卡；拔 WD19TB 后观察至少一分钟，核对旧桥退出、CNR、SWUS 2000 ms 和重插后新 registry ID，最后做自然带坞睡醒。不纳入 HDMI、USB-C DP 和外屏。
* F 保留 `2808:1579`、`/usr/local/libexec/ntidd --sensor ft9365`、系统设置、锁屏、sudo 和密码回退。不得 reset、触摸后 clearStall、重放失败写帧、清槽或并发独占探测。禁止为测试删除现有指纹。
* A 保留星耀 VoodooHDA、HAL、XYAudio 与校准，最后验 IOAudioControl、扬声器、耳机、麦克风、蓝牙音频和唤醒。控制中心最后接入已验收的控制项及遥测，不接管 daemon。另核查摄像头首帧及 NVMe 断言、TRIM 和 SMART。失败按原项目回退，禁止整包移入无界外设。
