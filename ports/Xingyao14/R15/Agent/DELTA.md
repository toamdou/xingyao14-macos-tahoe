# 从在跑的星耀反查无界 · 2026-12-29 16:31 CST

现场表 `资料/核查/实机-20261229-163101/` 是本节的证据。用 `inventory.py` 复采后以新目录记录变化。星耀一侧有本机实载、文件和配置备份三个层次。无界一侧只有公开模板、源码、打包产物和作者记录，没有对方机器的实时列表。不能给缺少二进制的第三方项目编造版本或判断一致。

## 1. 有多少项，差在哪里

* 星耀 Kernel/Add 共 39 项、启用 35，正式模板共 40 项、启用 30。按 XY74 别名和嵌套插件父路径归一后并集 51 项，详见表 02。星耀 35 个启用项里 30 个与 kmutil 实载对应，另有三个纯配置包和两个未见独立实载的入口。加上 AuxKC 中的 `com.luuumi.PhxAccel`，共 31 个第三方内核模块。表 01 有完整 UUID。不要按文件夹名搜索后就认定缺驱动。
* 星耀 ACPI 启用 11/13，无界 6/8。UEFI Drivers 为 5 对 4。Kernel/Patch 启用 25/32 对 24/27。表 05 的 48 行包含其他补丁组。表 06 的 23 项原始字段差值中有空白占位和数据类型差异，不能都算功能差异。
* 09 的 91 个路径中 57 个相同、9 个同位置内容不同、8 个仅星耀、17 个仅上游预期位置。含外屏文件作排除证据。`fw` 目录中这 15 个同名固件均与无界相同，`phxctl`、`mesboot`、`phx_av1` 也相同。无需替换。星耀 VBIOS、VFCT、EDID、板级数据另算。
* 11 的 357 个键中，335 个可在本机枚举，332 个与所查源码宏交集。星耀独有 `xingyao_oled`、`xingyao_scanout`、`xingyao_scanout_bytes_skipped`。另外 22 个只在源码侧直接匹配，其中 14 个是本次要处理的功能接口，其余 7 个是外屏 config/power/hw 和 1 个 headless 声明。不要为了凑齐数字打开外屏或 headless。

## 2. 逐项判读 OpenCore 和已加载驱动

|任务及星耀配置序号|星耀实例|无界模板差异|决定及原因|
|---|---|---|---|
|B 1–2|AppleMCEReporterDisabler 1.2 纯配置、Lilu 1.7.3|12、1|保留顺序，面板和外设依赖 Lilu|
|F 3|NativeTouchID 1.0.1|无|仅星耀。与现役 ntidd、FT9365、PAM 配套|
|W 4、6–8|BlueToolFixup 2.7.2、IntelBTPatcher 2.5.3 关、IntelBluetoothFirmware 2.5.3、XY74BT 即 BTLEAdvFixup 0.9.15|31、30 关、29、37|保留 AX210 组合及 -btleadv。历史无界记录是 AX200，不能按旧文档降级|
|D 5、15|BrightnessKeys 关、SMCLightSensor 1.3.9 开|BrightnessKeys 开，未列光感|保留星耀 ALS0 模拟与 OLED 热键，防止重复处理|
|B 9–14|IntelMKLFixup 1.0.0、NVMeFix 1.1.4、RestrictEvents 1.1.7、VirtualSMC 1.3.9、AMFIPass 1.4.1、SMCBatteryManager 1.3.9|首项无，其余分别 11、8、3、9、7|保留 MKL、CPU 名称、现有存储与电池修正，SMC 变更牵涉 FCC 补丁|
|U 16–17|USBToolBox 1.2.0 + UTBMap 1.1|USBToolBox + UTBDefault，USBPorts-Wujie14 关|本机端口地图涵盖指纹及蓝牙，保留|
|I 18–23|VoodooI2CServices、VoodooGPIO、XingyaoI2CRecovery、I2C 内的 VoodooInput、XY74I2C 2.9.1、VoodooI2CHID|无星耀恢复模块，输入排在 I2C 前|早期排序问题已处理。现役 VoodooInput 1.1.7 配置开启但未见独立实载，核对 AppleMultitouch 绑定和手势，勿重复注入|
|I 24–29|XingyaoPowerButton 开、PS2Controller 2.3.8、PS2 内 VoodooInput 关、Keyboard/Mouse/Trackpad 开|无电源键模块，Mouse/Trackpad 关|电源键模块未见独立实载。区分按键睡眠、GPIO 唤醒和用户活动，不按无界关闭 PS2|
|W 30|XY74WiFi 即 ForbiddenItlwm 0.8.0|38，另有 itlwm 和 AirportItlwm 均关|保留 `itlwm_he=1`、`-itlwmnowpa3` 和现有 sharing/speed 选项，实测两档差异|
|U 31、37、39|PhxXhciKick 关、XY74XHCILagFix 0.1.0、OpenUSB4 0.12.0|只配 XHCILagFix，与星耀可执行文件 SHA 相同|不重复修 XHCI。保留双 NHI 模式 5 和独立 OpenUSB4|
|A 32|VoodooHDA 3.7.1、XingyaoAudio HAL 6E39EEF5|AppleALC 与 SimpleHDA 同时列为开启|保留 ALC256 HPT 插孔、扬声器、DSP。两侧 layout-id 都表达 21，本机为小端 Data、模板为 Integer，不能据此判断 codec 通用|
|G 33|XY74Bringup 78|PhxBringup 82|二者均显示 1.0.0，用 UUID、摘要、IORegistry Build 识别|
|D 34、36|XY74SDC4203 纯配置 + XY74Panel 1.5.0|模板均无|与 AuxKC PhxAccel 成组，见 D1–D4|
|S 35、38|XY74CPPC 1.0.3、XY74Idle 22.2.1|CPPC SHA 相同、PhxS0ix 22.4.0 不同|只移调度差异，保留 P916F 主板部分|
|B/U 上游额外项|无|ECEnabler、ForgedInvariant、HoRNDIS 启用。DebugEnhancer、AMDRyzenCPUPowerManagement、SMCAMDProcessor 禁用|无本机需求证据，不引入第二条 CPU 电源路径或额外 USB 网络驱动|

### 固件约束

星耀使用 `SSDT-EC`、`USBX`、`ACAD-PSR`、`XINGYAO-CPUR/ALIB/HOTKEY/THERMAL`、`XYIDLE`、`ALS0`、`PNLF`、`USB-Reset`。无界用合并 EC-USBX、HPET-PS2K、ADP1、ALIB、DEEPIDLE、USB-Reset。唯一同名的已启用 USB-Reset 文件摘要也不同。保留星耀 WLAN _DSM、ACAD _PSR、ALIB XHFX 和 _Q0A/_Q0B 包装。无界 PIC/TMR/RTC0/HPET/PS2K 与 ADP1 重命名不能独立套用。

两侧 Kernel/Patch 前 27 条去除占位空白后逐项内容匹配。第 24、25 条旧 PAT 的启用选择相反，26、27 的 15.0+ 选择相同。先看 MinKernel/MaxKernel，不能推断当前系统使用旧 PAT。星耀第 28 项专门保留超过设计容量的实际 FCC，29–32 触控板实验项全关。保留星耀 `DisableVariableWrite=true`、`AllowRelocationBlock=true`、`EnableWriteUnprotector=false`、`FixupAppleEfiImages=true`、`SyncRuntimePermissions=true` 和已有启动画面参数。无界模板反向设置这五项，与其一次性接管逻辑有关的写变量能力尤其不能照搬。不得覆盖平台身份和其他系统的启动路径。

## 3. 运行时的九个实质文件差异

|实际文件|星耀行为|移植动作|
|---|---|---|
|bringup5.sh|R14 只接受 74/75/77/78，核对 HUBP 和内存|G1 单独证明 B82 布局后增加明确组合|
|full.sh|R11 删去了无界第 12 行四分钟自动重启看门狗|保留现役，禁止引回 shutdown|
|phxboot.sh|R14 先注册 PM，再准备 GPU、WS 与 90 秒保护|不替换，连同 phx-native-windowserver、名单和 pending 保留|
|phxcppcd.sh|R15 处理 AC 来源、热反馈、零拷贝租约、AV1、无线及修复入口|只合并 S2、D3 的新项|
|hdmi/hdmid.sh|R14 专用，服务本次不在运行|排除外屏，不运行上游 hdmid_wait|
|vcnup/vcn_up.sh|从 kern.bootargs 查 phxdebug，避免依赖 NVRAM|保留，核对 FROM 分支|
|vcnup/vcnboot.sh|核对 MC 基址和 hang，失败置 off|保留保护及 xy-media 调度|
|vcnup/vcnwake.sh|校验 8 位十六进制读数并统一大小写|保留，按电源状态区分恢复|
|vcnup/recover_vcn.sh|R14/extension 的 safe() 限定 B78，pending/活跃 VT 时拒绝|V2 适配 B82 后移入新版冷恢复|

星耀独有的 8 项为 `hdmi/vbios.bin`、`xy-{devices,display,gating,media,spin}.sh`、`xywake`、`zcperm.sh`。表 15 证明 `xywake` 与 R15/Wake 产物一致，不能用最初 R15 未启用 XY_PANEL_RESUME 的版本覆盖。`xy-gating.sh` 与 R11 只差尾部空行，仍保留原字节。上游额外 17 项中 edp-on、phxs0ixd、phx_userwake 仅提取可移植逻辑，BOE plan、外屏工具排除，pmwatch、诊断和 VCN 生成工具不属于常驻依赖。

本次运行中的服务为 phxboot、phxcppcd、vcnboot、xywake、ntidd 和用户控制中心。hdmid、zc90、zcperm 未在运行，不能单凭此认定故障。phxboot 的 launchd 字典相同但脚本不同。vcnboot 的实际入口是 `xy-media.sh`。只读检查 `launchctl print system/local.vcnboot`，不能直接 kickstart。

## 4. 读数与新版目标的逐项差值

|项目|本机 AC 快照|无界正式树或目标|解释|
|---|---|---|---|
|CLPC / choose / idle EPP|2 / 2 / -1、-1，16/16 就绪|继续保留；新增 choose_pack、choose_bg_smt、clpc_down_hold_us|当前没有这三个键。电池与插电分别 3500/1500 µs|
|GPU 调度|3、1400、55/40/50、CG/GFXOFF=1、40 ms|同档延迟 30 ms，电池从 30 降到 10 ms|此次确认插电档已选择，尚未证明能耗改善|
|IRQ / VM|MSI 开，4000 µs，994214 wakes / 214033 fallbacks，无溢出|B82 默认 25000 µs，新增 phx_tlb_defer 和 phx_vm_frag|watchdog 受剩余时间限制；计数不能当丢帧率|
|内存|物理 UMA 2048 MiB，BAR 256 MiB，VM 预算读数 24576 MiB，wired_mb 4559|无界物理 UMA 512 MiB|三个口径分开，禁止把进程预算当物理帧缓冲|
|提交与故障|head0 150791，失败 0，hang 0，GC/MMVM fault 0，TLB timeout 0，stale-ack 8984|对比同一开机增量|surface_gpu_timeouts=1、phxagdc_refused=149 需对照时间轴，不能声称所有异常清零|
|送显|SSE/VSYNC/IOP async/FB async 均 1，surface_gpu_on=0、zerocopy=0|新增 VMID15 重同步|异步提交、host surface 同步和扫描零拷贝是三个开关|
|显示控制|已具备固定双档和 deflash|新增 phxfb_drr、_auto、_hz、_idle_hz、_idle_ms、_stat，phxfb_gamma、_stat，phxfb_deflash_autoresume|合计九项。Gamma 默认开、DRR 上游初值关，星耀最终验收后默认自动|
|媒体|cap=1、HEVC=1、VCN 1240 次、丢 fence 0|新版四件套、IOSurface 导入与冷恢复|cap 由 xy-media 和 phxcppcd 二次发布。`-phx_no_av1_cap` 是启动阶段约束。保留并排查 plain 创建|
|睡眠|sleeps=0、s0i3_total_us=0，wake_flags=163|上游有深驻留证据|blockers=none 或一次亮屏不等于本机已进入深睡|

`$M/phxcppcd.sh:641–655` 是**上游特定模式**的写入策略。下表将它与星耀读数直接比较，不能把这一组命令复制过来。

|debug 后缀|星耀|无界 s0i3 档|处理|
|---|---:|---:|---|
|phx_deep_idle_resume / phxs0ix_cstate / oshint|1/2/1|1/2/1|保持。idle_cstate 是另一项|
|gpe_mask / only / clear|2048/0/0|51464/1/1|保留 EC0 GPE 11，开盖来自 _Q81|
|gpio_wake / pin|1/0|7/0|不强改极性、边沿|
|ec_drain / ec_mods|0/0|1/11|不套无界 EC 命令|
|trace_cmos / phx_wake_cmos|0/0|127/0|禁写追踪字节|
|hpetfix / no_rtc_wake|0/0|1/条件开启|先追踪唤醒源|
|d3hot / phx_pm_dcn_s0i3 / phx_pm_vcn_s0i3|0/0/0|64/127/1|分别做 PCI、电源域和恢复评审|
|lps0 / pc6_en / aspm_l12 / acpi_ps3|0/0/0/0|0/0/0/0|无新增需求|
|rsmu_auto|0|上游内核初值 1|保持固件所有权，跳过 daemon 的 rsmu_send|

## 5. 旧故障怎样带到下一版

* R10 进度条后均匀灰屏时仍有 5995 帧，故障窗口内零拷贝在翻页且 faults=0。后来同时改 SSE 和 Gamma 门控，未能分离唯一原因。首次候选必须保留可见登录桌面、SSE 和原色验收，不能凭计数放行。
* R12 曾把 PM1、定时器、GPE0 的 0x400/402、408、420/424 错用成 0x800 系列。0x800 是 PM2。当前 R14 分支已经做 FADT 保护。不要把旧诊断重新报成当前故障。R12 的蓝牙 718 重启、WD19TB 拔出后的 CNR 和 SWUS 仍作为回归场景。
* R14 冷启 client 注册问题和面板 UUID 双引用都已修复。R15 已能跑 M7C/M15A/M15B quick、四解两编及初始化 Metal 的 AV1 编码。历史 -12908 单独复测。参考 `资料/现场` 的两个历史报告和 [R15 启动核验](../AUDIT.md)。历史报告中的旧探针、完整日志和旧目录已清理，不能照原路径执行。
