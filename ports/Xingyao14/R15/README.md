# 星耀 14 R15 · P916F-HPT-R

基于 [无界 8c8753e](https://github.com/lhdswl/mechrevo-wujie14-macos-tahoe/commit/8c8753e4ad2c1f861e322485446452e81cc38b97) 的运行时升级。适用于 Tahoe 25G5511c、H 255、780M 和 SDC4203。需要已完成 GPU 和面板修复的 [R14](../R14/)。EFI、AuxKC、PhxBringup 78、PhxAccel 73BAA08D、定制 PhxS0ix 22.2.1 和 OpenUSB4 保持原版。无需切换 EFI 启动项。

## 下一次启动

* 系统默认 NVMTLDriver 使用上游签名的 x86_64 v62 `B0357A13-6D8E-365A-8C8F-29C436759A74`，包含 v61 桌面合成优化、AIR 切片提取与着色器库摘要缓存。保留原有进程限制。替换可执行文件时用原子重命名，当前 WindowServer 继续使用原映射直到重启。
* 保留 GPU 和视频启动保护。开机至少 90 秒、保护标记清除、送显及 GPU 状态正常且温度有效后，默认启用 CLPC 和优选核模式 2。自动、性能、省电档均将 AC/DC 空闲 EPP 设为 `-1`。低电量模式、合盖或手动 EPP 保留静态回退。
* 默认均衡配置使用 GPU 模式 3。插电与电池的轻负载频率上限分别为 1400 和 1200 MHz，GFXOFF 延迟 40 和 30 ms，升频阈值 55，突发提交阈值 40，快速采样 50 ms。低功耗与合盖进入保守档。`/Users/Shared/gpu/ctl/r15-static` 存在时退出自动动态调度。
* `xywake` 在系统恢复后第 10、20 秒检查 WindowServer 单线程占用。达到 85% 时采样两秒，成功后取消第二次检查。仅保留最近一次 `/var/log/xingyao-wake-ws-last.txt`，权限 600。`ctl/spin-off` 可停用采样。沿用本机唤醒判断、OLED 与 AUX 逻辑，不写无界的面板寄存器。

### 长睡后内屏停在旧画面

12 月 29 日 14:26 的正常唤醒出现 `displayModeDidChange` 与 `enableAccelerator()`。14:27 合盖前出现 `displayModeWillChange`，14:31 和 14:45 的唤醒均有 `DidWake`，缺少对应的模式完成日志。14:45 的 HID 与 loginwindow 仍有活动，WindowServer 在约 23 秒记录 828 次 `Fallback GPU Display Pipe transaction submission failed`。这些记录早于指纹服务启用。

`Wake/安装.command` 是独立的 R15 增量，仅针对已核对的 PhxAccel `73BAA08D` 和原版 R15 `xywake`。沿用星耀的睡眠准备条件，在 `SystemHasPoweredOn` 接入无界 `8c8753e` 的 GPU 等待和 `edp-on.sh` 第 9 步的显示恢复调用。依次写 `debug.phxfb_wake=1`、`debug.nvaccelfb=9`，后者直接进入现有 `NVAccel::resumeDisplay()`。沿用 20 ms 采样和上游第 40、100 次采样仍无新增帧时的重试。没有移植 BOE 断电、冷训练或外屏流程。星耀没有可选的 `phx_userwake`，沿用原有用户活动处理。

实机已部署，待长睡复测。检查 `xywake` 日志的两项 errno、恢复前后帧数和内核 `GATES after resume`，并确认内屏可见锁屏且指针正常。编译及离线测试从 R15 目录执行。

```sh
clang -DXY_PANEL_RESUME -Wall -Werror -fblocks xywake.c -framework CoreFoundation -framework IOKit -o Wake/xywake
codesign -fs - Wake/xywake
clang -Wall -Werror Wake/test.c -o /tmp/xy-resume-test && /tmp/xy-resume-test
```

安装脚本校验随包二进制的 SHA-256，自编译时需另行核对。撤销 R15 前先执行 `sudo /bin/bash /var/root/Xingyao-R15/resume-display/apply.sh undo` 恢复原服务。

## 安装与恢复

在可信构建机运行 `bash build.sh 无界源码目录`，需要相邻 R13 事务工具和本机 R14 的 `esp.id`。`bash test.sh` 覆盖三档、双电源策略和线程阈值，`python3 -B test.py` 使用本机 R14 构建副本测试升级、失败恢复及回退。私有构建文件和诊断日志不进入 Git。

本机已执行 `安装R15.command`。`bash 安装R15.command verify` 检查安装及备份。`bash 安装R15.command undo` 恢复四项运行文件，随后手动重启。备份在 `/var/root/Xingyao-R15/runtime`。恢复到更早版本或重新使用 R14 安装工具前先撤销 R15。启动保护期间不执行安装或回退。

## 实机证据

星耀 x86_64 已通过上游六组单测、AIR 解析、M7C 15 项离屏合成、M15A 图形及 M15B 快速量化计算正确性测试。M7C 载入 SkyLight 31 和 QuartzCore 180 个函数。安装后未指定测试驱动路径，再次运行 M15A，dyld 确认加载系统路径 v62，GPU 挂死计数 0，故障状态 0。详见[重启后验收与缺口](AUDIT.md)。
