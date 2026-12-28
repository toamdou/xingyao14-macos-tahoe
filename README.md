# 星耀 14 · Radeon 780M · macOS Tahoe

[星耀移植目录](ports/Xingyao14/) · [R10 安装基线与差异](ports/Xingyao14/Xingyao14-780M-R10-public/) · [R10.1 详细进度](ports/Xingyao14/R10.1/STATUS.md) · [无界 14 原版说明](README-Wujie14.md)

本仓库基于 [lhdswl 的无界 14 项目](https://github.com/lhdswl/mechrevo-wujie14-macos-tahoe/tree/6c87fb6a95618cb655228c01bf04a436c0a48a78)，适配星耀 14 P916F-HPT-R、Ryzen 7 H 255、Radeon 780M（1002:1900）和三星 SDC4203 OLED。验证系统为 macOS Tahoe 26.7.4（25G424）。

**[R11 实测与源码](ports/Xingyao14/R11/)** 在 Tahoe 26.7.6（25G5511c）进入 Metal 3 桌面，内屏识别为 ATNA40HQ01-0，HiDPI 120 Hz。两路 USB4 NHI 均返回能力值，系统信息仍未显示 USB4 总线。下表保留 R10 系列历史记录。上游的跑分、外接屏和深睡数据仅适用于作者的无界 14。

## 星耀修改了什么

| 模块 | 改动和验证结果 |
|---|---|
| [GPU 接管](ports/Xingyao14/Xingyao14-780M-R10-public/graphics/) | 在上游 PhxAccel 基础上改用 -phxfbon 启动，保留 NVRAM 写保护，-phxfboff 优先。失去原方案一次性变量自动失效的保护。R10 修正 Gamma 能力反馈后能登录，灰屏未隔离唯一根因。 |
| [面板](ports/Xingyao14/R10.1/Drivers/Panel/) | 保留 AUX 亮度和 120 Hz 时序适配。新版尝试从 PhxAMDFB 子类返回内屏 EDID，提供 SDR 参考 ICC 生成器。尚未证实正确识别和色彩管理。 |
| [零拷贝](ports/Xingyao14/R10.1/ZeroCopy/) | 默认 SSE 送显且保留 Metal。已安装 R10.1 后可手动试用 90 秒。初试未见异常，硬锁时定时退出可能失效。 |
| [功耗和无线](ports/Xingyao14/R10.1/Hotfix/) | 调整 16 线程 CPPC 策略和外屏轮询，AX210 沿用 ForbiddenItlwm beta.4，增加 AWDL 策略与测速。发热、卡顿及网速仍待量化，未实现真 S0i3。 |
| [音频](ports/Xingyao14/R10.1/Drivers/Audio/) | 改用本机 ALC256 引脚配置，新增扬声器 DSP 候选与设备命名修正。未移植 Nahimic，未验证耳机切换。 |
| [USB4](ports/Xingyao14/R10.1/Drivers/USB4/) | 核对 AMD 双 NHI、ACPI 端口映射，实现只读前端和离线协议测试。未接通硬件收发环和设备隧道。 |
| [ACPI](ports/Xingyao14/Xingyao14-780M-R10-public/acpi/) 与 [输入设备](ports/Xingyao14/Xingyao14-780M-R10-public/drivers/) | 星耀电源、热键、电池、USB 映射、I2C 恢复和电源键适配。触控板多点链路已加载，完整点击和手势待验证。 |

## 使用范围

星耀修改集中在 ports/Xingyao14。根目录其他脚本和配置保留上游机型的实现，请勿整包套用。R10.1 服务更新依赖已运行的 R10，不能从纯 CPU 桌面独立安装 GPU。公开仓库不附个人 EFI、面板原始数据、VBIOS 或实机日志。

[上游许可证](LICENSE) · [署名与第三方条款](NOTICE) · [许可文件](LICENSES/)
