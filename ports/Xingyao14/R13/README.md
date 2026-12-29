# R13 · 星耀 14 P916F 增量移植

基线为星耀 R12、Tahoe 26.7.6 `25G5511c`。移植来源为 [无界 5fc2e5b](https://github.com/lhdswl/mechrevo-wujie14-macos-tahoe/tree/5fc2e5b64d379fb09a1ce8948f9632d77f85582c) 和 [OpenUSB4 b48bd53](https://github.com/toamdou/OpenUSB4-Xingyao14-R7H255/commit/b48bd53)。旧版 `scripts/` 目录不代表本次编译输入。

## 机型差异

* **电源管理**　PhxS0ix 22.1 匹配 `XNG0001`，从 ACPI 设备读取 FACP，核对校验和、SystemIO 地址和长度。PM1 状态及使能为 `0x400/402`，PM Timer 为 `0x408`，GPE0 状态及使能为 `0x420/424`。`0x800` 属于 PM2。校验失败时退出，避免注册错误的 CPU 空闲回调。保留星耀 EC0._Q81、GPE 11 和 SSDT-XYIDLE，关闭无界 ERAX 映射及自动 RSMU。GPIO0 为 BTNS 电源键，新增 `-xynogpiowake` 可停用自动布防。保留原电源键驱动，未强制把所有 DarkWake 转为 FullWake。
* **H 255**　实测八个物理核的 CPPC highest 依次为 196、202、220、208、214、232、226、232。测试验证全空闲时先选逻辑 CPU 10，再避开繁忙线程的 SMT 同胞，选择 14、12。实际调度读取硬件能力。CLPC 与优选核默认模式 1，仅观测。启用模式 2 后，由 pmset 提供供电状态，暂停静态 EPP 覆写。用户指定 EPP 和低电量策略优先。
* **GPU**　使用上游 Build 77，星耀启动脚本继续核对 FB 地址和容量，保留 Build 74、75 回退。`race` 模式使用 1200 MHz 轻载上限、40 次提交阈值和 50 ms 衰减周期。保留现有 v57、面板、PhxAccel、VCN 服务与 SSE 路径。
* **USB4**　两路模式 5。仅在物理链路断开、对应桥仍有子节点时请求复扫。不会主动弹出整棵 NHI。睡眠和驱动停止继续使用原清理路径。
* **蓝牙对照**　R12 加载 BTLEAdvFixup 0.9.15，未设置 `-btleadv`。上游兼容工具在系统 bluetoothd 中找到四处匹配，无法据此证明运行时修补生效。`bt` 用星耀备份的 IntelBTPatcher 2.5.3 配合同版固件，并关闭 XY74BT，避免同时接管。保留 BlueToolFixup、配对、Wi-Fi 参数。可能影响 LE 广播和连续互通。用 `undo-bt` 单独恢复原配置。

## 构建与本机管理

在本目录执行 `bash build.sh /绝对路径/MacKernelSDK /绝对路径/无界仓库 /绝对路径/OpenUSB4 /绝对路径/FACP1.aml`。需要 macOS、Command Line Tools 和上文指定的源码版本。脚本运行 FADT 正反例、H 255 和上游调度测试、USB4 测试、签名检查并输出 `payload/`。使用 `python3 -B test_update.py /路径/旧版EFI/OC /路径/R12/Support` 演练安装、回退和注入故障，需另备下述本机文件。

本机包包含 `esp.id`、R12 的 ocvalidate、`bt/IntelBTPatcher.kext` 和 `SHA256SUMS`。它们与个人 EFI 分开保管。`管理.command` 调用 macOS 管理员认证，核对目标 ESP、旧二进制和运行脚本。`core` 更新三份 kext 与两份脚本。`upgrade` 同时执行 `core` 和 `bt`。备份保存在 `/var/root/Xingyao-R13`。工具不重启、不强制睡眠。脚本自动恢复捕获到的写入错误，无法保证突然掉电时恢复，需另备可启动介质。

## 启动后验收

2026-12-29 已在星耀执行 `upgrade`，安装器返回 0，目标 ESP 已卸载。重启前仍运行 R12。`核对安装.command` 比对 EFI、系统脚本和自动备份，恢复脚本的 755 权限。仅在两个组件仍处于安装状态时使用。升级前最后一次 15 分钟样本有 86 条蓝牙 718 重启记录。

1. 先运行 `bash 验收.command`，确认 Build 77、PhxS0ix 22.1、`XingyaoFADTVerified`、两路 NHI、GPU 无超时。蓝牙持续观察至少 15 分钟，再测试搜索、耳机和唤醒重连。
2. 保存工作，先测无坞关屏和睡醒，确认 `phxs0ix_sleeps` 增加、FullWake、背光和输入恢复。再测试接坞、拔坞一分钟、重插和睡醒。观察 CNR 是否停止，旧 SWUS 是否消失。
3. 基线稳定后可运行 `bash 管理.command schedule`，约 90 秒后核对 `phxs0ix_clpc=2`、`phxs0ix_choose_cpu=2`、`phx_pm_mode=3`。手动 EPP、低电量和启动保护可能延迟接管。
4. 需要回退时依次执行已安装部分的 `undo-schedule`、`undo-bt`、`undo-core`。若安装后文件又被改动，工具停止并保留备份。EFI 变更需正常重启才生效。
