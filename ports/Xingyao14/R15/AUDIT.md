# R15 重启后验收 · 2026-12-29

## 16:01 唤醒与电池亮度补测

短暂睡醒通知后 `forceWake` 和 `resumeDisplay` 均返回 0，管线 0 active=1、wsaaDefer=0，帧数 88274→88276，未发现显示提交失败。内核睡眠计数仍为 0，长睡和 S0i3 待测。

`SSDT-ALS0.aml` 的 `_ALI` 是固定的 300，`SMCLightSensor` 已加载。无法由此判断实体传感器是否存在。系统自动亮度关闭。16:01:08.782 CoreBrightness 读到 1.0 后按 `MagSafe` 电源策略设置 0.269314，`CBMagsafeReductionFactor` 从 1 变为 0.7，此时使用电池。16:01:09.114 才进入显示恢复调用。

实机单独执行 `sudo pmset -b lessbright 0`，逐项核对仅电池 `lessbright` 从 1 变为 0。此项也影响拔电时的亮度，可能增加耗电，未写入通用安装程序。恢复原设置用 `sudo pmset -b lessbright 1`。待电池供电下复测睡前及醒后亮度。

## 初次启动基线

对照无界 `8c8753e`。本次启动使用电池，约前六分钟的证据包括 52,975 行筛选后的统一日志、864 行内核环形缓冲、IORegistry、线程与电源采样。内核缓冲已滚动，早期启动事件以统一日志为准。原始日志留在实机。未主动触发睡眠、改变无线档或切换显示模式。

| 项目 | 实机结论 |
|---|---|
| 桌面 | WindowServer 映射文件的 inode、大小与系统 v62 二进制匹配，Metal 3。M7C 15/15、M15A、M15B quick 通过，GPU 挂死、GC fault、TLB 超时及送显失败均为 0。未复测全部第三方应用 |
| 内屏 | EDID `4c83:4203`，ColorSync 当前描述 `ATNA40HQ01-0`，物理尺寸 299.8×189.7 mm，1440×900 HiDPI，8 个驱动模式，双刷新率可用，实测 119.6–119.8 Hz。AUX 写入成功，采样只见一个亮度值。仍需目视验证按键、滑块和设置界面。`XYGammaFallback=No` 与 R12 相同，未验证 Gamma 曲线 |
| 帧延迟 | MSI、IRQ fence、SSE、VSYNC 已启用。一次快照记录 67,694 次 IRQ 唤醒和 16,322 次等待回退。VBL 迟到峰值 388.918 ms 自首次采样后未增长。该峰值不能等同于持续帧率。内屏零拷贝关闭，缺无界默认路径下的 RADV 热切换备份 |
| CPU/GPU | H 255 全部 16 线程就绪，CLPC、选核模式 2，AC/DC 空闲 EPP 均 -1。电池模式 3、1200 MHz、阈值 55、突发 40、快速采样 50 ms、GFXOFF 30 ms。插电 1400 MHz 未实测。屏幕共享和图形测试期间的功耗不代表空闲 |
| 视频 | 720p H.264、HEVC、VP9、AV1 分别硬解 36 帧。H.264、HEVC 各硬编 30 包。AV1 默认创建失败 `-12908`，显式注册后硬编 30 包，VCN 216→248，丢 fence 0。未验证 4K、10-bit、浏览器全链路 |
| 睡醒 | FADT、GPIO0、EC、xywake 就绪。睡眠计数 0。DCN/VCN 深睡、D3hot、HPET 修复和 RTC 唤醒过滤均关闭。缺少上游单信道 Wi-Fi 唤醒重连流程。保留本机 GPE 11，未套用无界 EC、CMOS 和面板断电序列 |
| 无线 | en0 有链路，蓝牙开启，进程启动一次。408 与 LE 多广播 152 各一次，共存请求失败 25 次，未见 718。速度档无 awdl0，AirDrop、接力、即时热点未通过验收 |
| USB4 与外设 | 双 NHI 网络控制器启动，未见 CNR 和无效 PCI 恢复。未做实际拔插。XHCILagFix 已加载，触控板有空描述符告警后启动。FHD 摄像头、ALC256 扬声器和麦克风已枚举，未录音录像。NVMe 有两条启动断言，SMART Verified，TRIM 开启。IOVersatile 仍报依赖问题 |

## AV1 复现

`R14/update.py` 把编码器安装在 `/Library/Video/Plug-Ins/PhxAV1VideoEncoder.bundle`。v62 在 `PhxMTLDevice.mm` 从 `PhxGPU/VideoPlugIns/PhxAV1VideoEncoder.bundle` 加载，实机该目录只有解码器。无界安装脚本在前一路径放符号链接。当前测试仅对进程内显式注册作验证，没有更改系统注册。

```sh
clang -fobjc-arc probe.m -framework ColorSync -framework CoreGraphics -framework Metal -framework Foundation -framework VideoToolbox -framework CoreMedia -framework CoreVideo -o /tmp/xy-probe
/tmp/xy-probe display
/tmp/xy-probe plain
/tmp/xy-probe metal
/tmp/xy-probe local
```

每次启动独立进程。`local` 成功只证明插件能工作。默认会话必须另测。外屏、控制中心与 Nahimic 沿用原定范围。

15:09 已经授权安装 `av1-path.sh`。三个文件的 SHA-256 和签名均通过，原始插件保留。v62 的 `metal` 测试自动注册成功，硬编 30 包，VCN 0→32，丢 fence 0。`plain` 直接调用 VideoToolbox 仍返回 `-12908`。`undo` 核对副本后移回备份目录。撤销 R14 之前先撤销此增量。

## IRQ 计数复核

Build 78 在等待期限内未观察到 IRQ epoch 变化时累加 `fallbacks`。等待上限为剩余请求时间和 4000 µs 中较短者。该计数不能直接换算为丢帧次数。14:46 启动后的两次电池快照间新增 6636 次唤醒、75 次回退，溢出和恢复均为 0。屏幕共享仍活跃，不能据此推断静置功耗。
