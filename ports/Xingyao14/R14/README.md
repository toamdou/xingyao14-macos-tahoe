# 星耀 14 P916F-HPT-R · R14

2026-12-29，Tahoe 26.7.6 `25G5511c`。上游为 [无界 d20ee21](https://github.com/lhdswl/mechrevo-wujie14-macos-tahoe/tree/d20ee21b058b013347272bbdc51ecb50bfa772d3)，USB4 延续 [星耀 85e8a04](https://github.com/toamdou/OpenUSB4-Xingyao14-R7H255/tree/85e8a04)。已从 R13 文件基线安装并复核 35 个目标，增量另核对 3 个目标，其中调度脚本再次更新。控制中心、音效驱动不变，本轮跳过外屏测试。

## 首次启动与 GPU 修复

R14 首次启动已核对四个核心 UUID、FADT 和 GPIO0。桌面缺少壁纸和透明效果。`/var/log/phxboot.log` 显示 `phx_pm_gfxoff`、`phx_pm_cg` 和 `phx_pm_mode` 均未注册，触发 `PM guard failed`。Build 78 在 `newUserClient()` 注册这些参数。实机打开客户端后三项均可读，管理员读取 HUBP0 得到 `0xb3f`，行宽 2880。

新版 `phxboot.sh` 先打开客户端，再设置并回读三项保护值。仅原始 R14 遇到上述故障时使用 `修复GPU.command`，它核对脚本、日志和保护文件时间，将旧脚本与事务清单备份到 `/var/root/Xingyao-R14/gpu-fix`，保留 R13 回退路径。本机已执行。需正常重启后检查 WindowServer 的 Metal 插件映射、送显计数、实际桌面效果及深睡。已打开内屏的会话中不要手动重跑 `phxboot.sh`。

## 第二次启动与内屏修复

12:06 启动已确认 WindowServer 映射 NVMTLDriver，系统报告 Metal 3，90 秒保护期结束时内屏累计送显 1452 次。PhxAMDFB 只测到 60 Hz，时序为 3080×3840，双刷新率关闭，未发布 EDID。系统仍有 1440×900 HiDPI，但显示器身份、色彩配置和亮度调节异常。采样中 VBL 最大迟到 67.902 ms，不能仅据此推断卡顿原因。

原始 R14 只改了 UUID 常量区，`verifiedPhxAccel` 在栈上构造的两段 64 位值仍指向旧版。`panel.py` 同步两处并核对实际 PhxAccel 的 LC_UUID。仅原始 R14 需要 `修复内屏.command`，本机已执行，备份在 `/var/root/Xingyao-R14/panel-fix`。重启后核对 `XYDDCReady`、三星 EDID、`debug.xingyao_scanout` 和系统色彩配置。调节一次亮度后检查 `XingyaoAUXBrightnessWriteOK` 和目标亮度变化，并目视确认屏幕明暗。已有 ICC 文件保留。

## 本机差异

| 模块 | 已部署 | 仍需确认 |
|---|---|---|
| PhxS0ix 22.2.1 | 本机 FADT 校验、PM1 `400/402`、计时器 `408`、GPE `420/424`，均为十六进制。EC0、GPIO0、睡前 CPPC 复位和电池自适应 CC6 | 核对运行时 FADT、PM1、GPE0 和驻留时间。保持无界 ERAX、自动 RSMU 及 CMOS 写跟踪关闭 |
| xywake | 移植 phxs0ixd 的睡前 PM 暂停、唤醒保护和健康记录。仅在检测到新睡眠周期、开盖且有电源键或开盖证据时请求用户活动。2 秒无帧进展时对 IODisplayWrangler 请求一次恢复 | 未照搬 BOE 的 PWM、eDP 重训及 DCN `127` 全断电。需验证 OLED 首帧和长待机。内核硬锁时用户态无法恢复 |
| PhxBringup 78 | 冷启动期间暂停门控，窗口系统启动及 VCN 初始化后沿用星耀门控流程。保留 2 GiB UMA、256 MiB BAR 和 `0x8000000000` MC 基址 | 实测 GFXOFF、卡顿、GPU IRQ 等待和低功耗 |
| 调度 | PhxCPPC 1.0.3、H 255 优选核、SoC 温度反馈、三档 CLPC、交流空闲 EPP `-1`、Race-to-Idle 交流 1100 MHz / 电池 900 MHz、低电量回退 | 首次启动 CLPC 与选核为观测档。交流和电池应分别对比能耗与延迟 |
| 内屏 | PhxAccel `73BAA08D` 与针对该 UUID 更新的面板桥。原厂 SDC4203 EDID、AUX、3080×1920 总时序，保留 `-phxfbon` 和 `-phxfboff` 优先级 | 60/120 模式切换、HiDPI、亮度和色彩需实测。上游 60 Hz 模式更新帧周期，不能据此认定面板物理时钟改变。零拷贝和局部复制仍关闭 |
| Metal、视频 | Native Metal v60 `A996EA1E`、两份 VA 驱动、AV1 解码及编码插件。两次 VCN 卡死采样、120 秒冷却，发现视频 XPC 服务时暂缓，保留现有睡醒恢复 | M15A、M15B 已在星耀编译，尚未在 R14 GPU 上运行。硬编需验证输出和 VCN 提交 |
| AX210 | IntelBTPatcher 2.5.3 对照，保留五个 Wi-Fi 参数和配对。可选 BTLEAdvFixup 0.9.15、AWDL 与热点档 | 先排查 408 和 718，再分开测试广播、AirDrop、耳机重连、接力、热点。两套补丁互斥 |
| 触控板 | 唯一启用的 VoodooInput 提前至 XY74I2C 前，保留 GPIO、I2CRecovery、HID 和 PS2 顺序 | 冷启动、手势和睡醒恢复 |

## 本轮日志与测试

以下数据来自 **R12 内核**。管理员 `dmesg` 742 行，启动至约 10:24 的统一日志 1,575,122 行。原始内容仅保留在私有诊断目录。

* AX210 共 276 组相同顺序。读取版本 408 早于扫描 718 约 190–248 ms，厂商命令 `FD3C` 报错早 29–57 ms，LE 多广播初始化失败早 19–25 ms。HIDShim 在 718 后 0–4 ms 退出，USB 端点 `81` 在其后 1–5 ms 中止。这里均相对 718 计时。另有 2,780 条 BTCOEX_PROFILE 失败。未证明 USB 中止或 Wi-Fi 共存是最初原因。
* IOVersatile 在内核报告 `OSBundleLibraries missing/invalid type` 156 次。AVFoundation 跳过无数据样本，VP9 注册补充解码器后，AV1、VP9、H.264、HEVC 四条 1280×720 样本各解出 36 帧，硬件属性均为真，VCN 提交分别增加 38、37、37、38，丢 fence 为 0。不能推广到所有浏览器、4K 或 10-bit 播放。
* AGDC 记录中 4 次 `0x711` 平面缩放查询获答，17 次未获答。345,625 次 VBL 平均迟到约 220 µs，最大 15.269 ms。IRQ 唤醒 462,547 次，等待回退 104,961 次，溢出与挂死处置均为 0。回退表示限定等待期间没有观察到 IRQ 代次变化。
* YMTC PC41Q 有两条启动断言，TRIM 开启、SMART Verified，未发现足以确认其造成历史唤醒卡死的证据。FHD Camera `3277:00d1` 有 3 次控制端点 stall，FocalTech `2808:1579` 仅确认枚举。AppleMultitouch 报空描述符后仍记录 Successfully started。
* 星耀 x86_64 执行无界 `native-metal` 的 `make test-unit`，六组通过，覆盖显存分配、PM4、图形命令、规划、内存池和着色器缓存。另通过 VCN DPB 八项 ASan/UBSan、H 255 优选核、FADT 正反例、OpenUSB4 离线测试和安装故障注入。以上不能代替硬件睡醒和负载实测。

## 构建和使用

准备完下述构建产物和本机文件后，在可信构建机执行 `bash manifest.sh` 生成 SHA256SUMS。校验清单用于检查传输和文件完整性。

在独立工作目录用绝对路径运行 `bash build.sh SDK目录 无界目录 USB4目录 FACP1.aml XY74Panel.kext`。最后一个参数为原版星耀 1.5.0。R14 仅接受指定 R13 文件版本，依赖私有 `esp.id`、OpenCore 1.0.8 的 `ocvalidate` 和本机 SHA256SUMS。构建脚本从相邻 R13 目录取事务工具，主程序重建并检查 AuxKC 中的 PhxAccel UUID 和原有扩展清单。`test_update.py` 使用本地历史目录副本和模拟内核集合，实机安装另外调用 kmutil。

本机已执行 `安装升级.command` 和 `扩展.command`，无需重复执行。启动后等待 `/var/db/phxboot.pending` 和 `/var/db/vcnboot.pending` 消失，再执行 `bash 验收.command`。`bash 验收.command media` 还会使用相邻 R14-Diagnostics 中的本机测试程序及四条样本。`arm-once.sh` 注册一次性用户登录采样，下一次启动登录时移除自己的 LaunchAgent 文件，约 15 分钟内每 10 秒记录状态到 `~/Library/Logs/Xingyao-R14/`。不阻止睡眠，睡眠会拉长采样时间。`底层采集.command` 另需管理员授权，原始日志和 IORegistry 不要提交。

先测无坞熄屏、短睡、长睡、键盘、电源键、合盖与开盖。核对驱动计数、FullWake、桌面首帧和亮度，再测 WD19TB 拔出、等待一分钟、重插及睡醒。避免在启动保护期或存在未保存工作时测试。

| 可选操作 | 命令 | 撤销 |
|---|---|---|
| 均衡、性能、省电三选一 | `bash 管理.command schedule`、`sprint` 或 `eco` | `bash 管理.command undo-schedule` |
| 隔空投送或个人热点二选一 | `bash 扩展.command airdrop` 或 `bash 扩展.command hotspot` | `bash 扩展.command undo-wireless` |
| 触控板排序、视频恢复与调度增量 | `bash 扩展.command extend` | `bash 扩展.command undo-extend` |
| 恢复到 R13 的对应文件 | `bash 管理.command verify` 可核对主安装 | `bash 管理.command undo-upgrade` |

切换档位先撤销原档。无线档会移除三个禁用 AWDL 的参数，保留 `itlwm_he=1` 和 `-itlwmnowpa3`，可能影响联网，重启后生效。系统升级前撤销 BLE 测试。按表从上往下撤销实际启用项，备份在 `/var/root/Xingyao-R14`。若需回到 R12，再按 [R13](../R13/) 的蓝牙和核心回退步骤操作。EFI、AuxKC 和运行时需要配套，无法进桌面时须从独立救援环境恢复。
