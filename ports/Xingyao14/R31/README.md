# 星耀 14 对照无界的功能缺口与 R31 候选

对照 [无界 ecebbb5](https://github.com/lhdswl/mechrevo-wujie14-macos-tahoe/tree/ecebbb55e3ab647289a4f5006836098800b598e7) 的 `porting.toml` 七组工程、README、EFI、实际服务和 WujieBar。基线为星耀 R28 系统文件、R29 控制中心、R30 指纹服务。核对时仍在运行 B82 和 Idle 22.4。下表中的缺口按行为判断，不能从提交数量、驱动名称或单项跑分推导全栈完成度。候选尚未安装。

## 优先处理的差异

|功能|无界实现|星耀现状与验收要求|
|---|---|---|
|长睡后重新点亮内屏|`ext-display/phxs0ixd.c`、`edp-on.sh` 对 OTG、链路、背光、DET 判断，必要时冷训练，先出帧再开背光|`xywake` 有 GPU 等待、`resumePair`、翻页计数和显示保护。缺少三星屏对应的链路失效分支、完整冷训练和出帧后亮屏验收。`NVAccel::resumeDisplay()` 已逐字核对。锁屏白屏根因仍未知，不能复用 BOE 寄存器序列|
|睡前送显与恢复次序|睡前排空零拷贝、暂停外屏、存显示状态。唤醒协调 VCN、MMHUB、VMID、送显和亮屏|星耀分散在 `xywake`、`xy-media.sh`、`r18-power.sh`、`zcperm.sh`。没有等效的全断电事务。零拷贝因停帧保护停用，保留 SSE。需要逐阶段确认 fence、画面和音视频|
|深睡模式与驻留|`phxcppcd.sh` §7 切换 s0i3/shallow/display，结合 `phxs0ixd` 和 ACPI|`board/media/safe` 控制电源域，含义不同。历史合盖样本 S0i3 为 0，本次启动无新样本。先核对 PEP、MSFL、PMC、DISPLAY、VDD、XHC、NHI 与真实输入，再评估 RTC、HPET。不得关闭系统睡眠规避|
|唤醒后无线恢复|`phxs0ixd.c` 保存网络配置引用、取消过期任务、等待链路、自动加入、异常启动恢复|星耀有 AWDL 偏好、Wi-Fi 手动修复后端，无同等重连守护。需区分用户主动关闭、自然重连、连续睡醒和远程会话。不能照搬强制断网和固定 en0|
|DRR 空闲延时|`phxcppcd.sh` §5a 按电源独立设电池 400 ms、插电 600 ms|R28 电池关联 16 线程就绪和虚拟核策略，插电或降级回到 1500 ms。旧内核电池实读 1500 ms。R31 已分离策略，待实载测 120→48→120 Hz、光标、视频、音频和锁屏|
|CPU 与 GPU 电池启动|前 60 秒 CPU 和图形均按快速启动处理，启动中缓存特性探测|星耀有 60 秒 EPP 和 90 秒保护，GPU 策略等待保护期。不能提前覆盖机主 GOP 和 PM 顺序。守护进程仍有多次 fork，需量化 CPU 唤醒次数|
|调度和节能档|§1 各档 EPP、选核和 SMT，§4 动态上限和快速 GFXOFF|自动档主要参数已接入。sprint、eco 电池 EPP 有差异。H255 按排名自动 7+1，节能 6+2。B85、Idle 22.7、PhxAccel 和新版电源键待重启核 UUID，不能把旧内核读数当作新版表现|
|单 HDMI 与双 USB-C DP|`hdmid.sh` 多实例、EDID、驱动显示头、唤醒重建、音频|单 HDMI 有 EDID、时序和回退代码，但需 `xy-hdmi-verified`，现场未放行。DP 脚本存在，入口只允许单 HDMI。多屏扩展、镜像、音频和热插拔均未验收，USB4 数据链路另计|
|外屏空闲等待|`hdmid_wait` 减少空闲进程创建|R28 用 shell 轮询。R31 候选按 `phxfb1_config` 的 online 字段核对，原工具读取的 `nvaccel_heads_online` 在对照的两个内核源文件中均未注册。`phxfb1_hw` 实际经 `hwState()` 读 MMIO，不能宣称零寄存器访问|
|外屏 DDC/CI|§13b 与 WujieBar 外屏亮度桥|星耀 `hdmid` 有 VCP 亮度和音量后端，缺少控制中心到后端的完整连接。只在已验证外屏上测试，不向内屏写 DDC|
|无线链路低功耗|§10 AX200 ASPM L1.2，§12 RSMU AC/DC|星耀 AX210 的 D3hot 掩码 64 与运行时 ASPM 不同。没有同等动态开关。RSMU 交固件，不能写入 7840HS 的功率表|
|视频健康与故障采样|`vcnup/diag/vcnwatch.sh` 队列停滞采样，§13 修复和 WujieBar 实时编解码跟踪|星耀有卡死检查、冷恢复和提交计数，未部署同等环形队列快照、实时编解码 HUD 和 Safari 助手恢复。宜用按需诊断，避免在主界面增加常驻数据或直接结束用户进程|
|诊断和维护入口|WujieBar 修复视频、图标、无线，`pmwatch.sh`|星耀有部分修复后端，R29 精简后缺少对应入口。图标缓存清理和蓝牙恢复脚本不在常规控制路径。R31 提供按需功耗采样，未触发修复操作|
|Metal 应用工具|Cycles MetalRT、二进制归档、RADV A/B 切换|有原生 Metal 与测试，常用目录未见等效一键 A/B 工具。R31 补 Cycles 启动入口，未安装 Blender，尚未验证真实渲染。保留现有回退方式|

## 已接入与板级差异

- 核对 R28 包时，NVMTLDriver、PhxBringup、PhxVADriver、AMDRadeonVADriver2、AV1 编解码两个组件与上游产物一致。PhxMediaExtensions 的 AV1 扩展已注册，`phx_av1` 已部署。旧内核下通过的编解码、Vision 和 Metal 测试见 [R28](../R28/FEATURES.md)。VP9、HDR、第三方应用、长期并发与睡醒组合仍需实测。
- 调度、DRR、Gamma、TLB、连续分配、SMU 和零拷贝同步七个策略头对照一致。CLPC、选核、MSI、延迟 TLB、温度反馈、AWDL、VCN 档位和挂起记录都有入口。功能能否生效还取决于设备、守护进程及故障保护。
- EFI 对照中 `VoodooInput` 先于 I2C 主体，GPIO、I2CHID、XHCILagFix、OpenUSB4 已加载。无界启用 HoRNDIS，星耀未启用该 USB 网络驱动。ECEnabler、BrightnessKeys、ForgedInvariant 也有配置差异，需要按 EC 读数、热键和时钟行为判断。星耀 ALC256、三星 OLED、FT9365、ACPI 端口、GPIO 0 和电池插件均按本机处理。`revpatch=sbvmm` 已避开 cpuname 补丁。已有热点配置工具，AirDrop、接力与 iPhone 热点连接仍需对端验证。
- 不照搬 `takeBootArming`、单次 NVRAM 接管、CMOS 追踪、无界 EC/GPE、DCN 127 和 VCN 断电。保留 `xyphx=74`、`-phxfbon`、`-phxfboff`、启动保护、原密码回退与 64/3/0。无界的低功耗数字不代表星耀的测量结果。

## 候选与复测

在星耀工作根目录设置 `export TMPDIR="$PWD/R31/tmp"` 后执行 `bash Xingyao/ports/Xingyao14/R31/test.sh R28/payload`。脚本只在临时目录生成候选并使用模拟状态，不触发睡眠或修改系统。`prepare.py` 接受 R28 原始 payload 和空输出目录，按 SHA-256 校验后生成两个脚本及等待程序。应用到系统前仍需处理 R28 审计和回退的文件指纹依赖。候选不改外屏放行条件。

`bash pmwatch.sh 1 5` 每秒采样一次，共五次。`bash cycles.sh` 启动本机 Blender。功耗工具来自无界 `scripts/macos/runtime/phxctl/pmwatch.sh`，Cycles 入口参考 `scripts/macos/launch_blender_cycles_metal.sh`，许可见 [MIT.txt](MIT.txt)。
