# 星耀 14 · Ryzen 7 H 255 · Radeon 780M

[R15 源码与升级说明](ports/Xingyao14/R15/) · [OpenUSB4 星耀分支](https://github.com/toamdou/OpenUSB4-Xingyao14-R7H255) · [版本索引](ports/Xingyao14/) · [English](README_EN.md)

适用机型为 **P916F-HPT-R**，显卡 `1002:1900`，32 GB 内存，三星 SDC4203 OLED，Intel AX210，ALC256。当前对照系统为 macOS Tahoe 26.7.6 `25G5511c`。**R15 已启动，WindowServer 已加载 Metal v62，内屏恢复 120 Hz 与 ColorSync 识别**。AV1 默认编码、无线连续互通和深睡仍有缺口，详见[实机验收](ports/Xingyao14/R15/AUDIT.md)。

## 2026-12-29 进度

| 模块 | 已在星耀上观察到 | R15 变更和验证重点 |
|---|---|---|
| 780M | v62 通过 M7C 15 项离屏合成、M15A 和 M15B 快速测试 | Build 78、Native Metal v62、PhxAccel 73BAA08D 和 AV1 编码插件。验证 1400/1200 MHz 动态策略与视频稳定性 |
| OLED | 内屏 ATNA40HQ01-0，2880×1800，HiDPI 约 120 Hz，AUX 亮度 | 保留面板时序、SSE 送显和 OLED 熄屏。长期零拷贝及外屏仍待验证 |
| 休眠 | 短时熄屏能恢复。历史上有 DarkWake 后未恢复桌面的记录 | PhxS0ix 22.2.1 校验本机 FADT，配合 xywake 识别 GPIO0、电源键和开盖。需验证 FullWake 和背光恢复 |
| CPU | 16 个逻辑 CPU 的 CPPC 能力已采样 | 启动保护通过后自动启用 PhxCLPC 和 pmChooseCPU，两种电源的空闲 EPP 均为 -1 |
| USB4 | 两路 NHI 自动模式，en3、en4 和雷雳网桥已注册。WD19TB 有冷启动记录 | 训练和低功耗链路保留隧道，拔坞后检查离线桥并请求复扫。仍需拔插和睡醒复测 |
| 无线 | ForbiddenItlwm 0.8.0，Wi-Fi 可用。蓝牙扫描出现 STATUS 718，服务循环退出 | 保留五项无线参数，提供可单独回退的 IntelBTPatcher 2.5.3 对照配置，观察蓝牙进程和耳机重连 |
| 音频 | ALC256 内放和麦克风可枚举 | VoodooHDA 与 IOAudioFamily 重复类、USB 音频仍待处理。原生 DSP 预览独立于升级包 |

## 使用范围

星耀专用代码在 [ports/Xingyao14](ports/Xingyao14/)。R15 对照 [无界 8c8753e](https://github.com/lhdswl/mechrevo-wujie14-macos-tahoe/tree/8c8753e4ad2c1f861e322485446452e81cc38b97)，依赖完成两项修复的 R14。根目录其余无界脚本及历史构建产物保留作参考。不要将无界 EC 地址、ALIB 功率表或显示时序直接写入星耀。

公开仓库提供源码和增量升级工具，R14 需要匹配的 [R13](ports/Xingyao14/R13/) 文件基线。个人 EFI、机器身份、原始日志和厂商校准文件未公开。首次启动前保留能独立启动的 R12 救援介质。

[旧版记录](README-R10-R11.md) · [无界历史说明](README-Wujie14.md) · [许可证](LICENSE) · [第三方署名](NOTICE) · [许可文件](LICENSES/)

## FT9365 与 AV1 增量 · 2026-12-29

**[下载 FT9365 一键安装包](https://raw.githubusercontent.com/toamdou/NativeTouchID/ft9365-port/FT9365.zip)** · 星耀 14 H 255、Tahoe、OpenCore 1.0.8、Lilu 和 `2808:1579` 首次安装适用。解压后双击 `Install-FT9365.command` 并授权，成功后手动重启，到「系统设置 → 触控 ID 与密码」录入指纹。驱动、服务和 `sudo` 一并配置。[适用范围、校验与回退](https://github.com/toamdou/NativeTouchID/blob/ft9365-port/STATUS-FT9365.md)。

[FT9365 分支](https://github.com/toamdou/NativeTouchID/tree/ft9365-port) 已在星耀验证系统设置录入、边缘阶段、锁屏解锁、一次未登记手指拒识和本地终端 `sudo` 指纹认证。PAM 保留密码回退。AV1 编码已在初始化 Metal 的进程内恢复自动注册，单独使用 VideoToolbox 仍有缺口。
