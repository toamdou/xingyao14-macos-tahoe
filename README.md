# 星耀 14 · macOS Tahoe 26.x · Radeon 780M

[R72 睡眠驱动与电源脚本](ports/Xingyao14/R72) · [USB4 源码](https://github.com/toamdou/OpenUSB4-Xingyao14-R7H255) · [控制中心](https://github.com/toamdou/Xingyao14-ControlCenter)

R72 在 R68 上更新两份驱动，电源脚本绑定本次构建 UUID。尚待重启验收。下方 1.0 离线包保留 R48。

[下载 780M 全组件离线安装 ZIP](https://github.com/toamdou/xingyao14-macos-tahoe/releases/download/1.0/Xingyao14-All-R48-Offline-1.0.zip) · [安装与回退](Tahoe/README.md) · [星耀整机索引](https://github.com/toamdou/xingyao14-macos-tahoe)

**离线安装** · 完整解压 Release 的 Offline ZIP，双击包内 `Install.command`，授权一次即可。无需联网、开发工具或预装 Python。仓库根目录脚本仅接受同目录的离线 ZIP。

[当前驱动源码](ports/Xingyao14/) · [R38 授权维护记录](ports/Xingyao14/R38/) · [English](README_EN.md)

总包已内置各组件和预编译驱动，无需从其他仓库二次下载。

## 下载与仓库索引 · 1.0

| 组件与源码 | 离线安装包 | 版本说明 |
|---|---|---|
| [780M 全组件离线安装](https://github.com/toamdou/xingyao14-macos-tahoe) | [下载 ZIP](https://github.com/toamdou/xingyao14-macos-tahoe/releases/download/1.0/Xingyao14-All-R48-Offline-1.0.zip) | [发行记录](https://github.com/toamdou/xingyao14-macos-tahoe/releases/tag/1.0) |
| [OpenCore 1.0.8 加速版](https://github.com/toamdou/Xingyao14-OpenCore) | [下载 ZIP](https://github.com/toamdou/Xingyao14-OpenCore/releases/download/1.0/Xingyao14-EFI-R48-Offline-1.0.zip) | [发行记录](https://github.com/toamdou/Xingyao14-OpenCore/releases/tag/1.0) |
| [CPU 调试版 + AX210 Wi-Fi](https://github.com/toamdou/Xingyao14-OpenCore) | [下载 ZIP](https://github.com/toamdou/Xingyao14-OpenCore/releases/download/1.0/Xingyao14-CPU-R48-Offline-1.0.zip) | [发行记录](https://github.com/toamdou/Xingyao14-OpenCore/releases/tag/1.0) |
| [控制中心 47.0](https://github.com/toamdou/Xingyao14-ControlCenter) | [下载 ZIP](https://github.com/toamdou/Xingyao14-ControlCenter/releases/download/1.0/Xingyao14-App-R48-Offline-1.0.zip) | [发行记录](https://github.com/toamdou/Xingyao14-ControlCenter/releases/tag/1.0) |
| [FT9365 指纹 1.0.1](https://github.com/toamdou/NativeTouchID/tree/ft9365-port) | [下载 ZIP](https://github.com/toamdou/NativeTouchID/releases/download/1.0/Xingyao14-Touch-R48-Offline-1.0.zip) | [发行记录](https://github.com/toamdou/NativeTouchID/releases/tag/1.0) |
| [OpenUSB4 0.12.0 · R42](https://github.com/toamdou/OpenUSB4-Xingyao14-R7H255) | [下载 ZIP](https://github.com/toamdou/OpenUSB4-Xingyao14-R7H255/releases/download/1.0/Xingyao14-USB4-R48-Offline-1.0.zip) | [发行记录](https://github.com/toamdou/OpenUSB4-Xingyao14-R7H255/releases/tag/1.0) |
| [XYIntelBattery · Lilu 电池桥](https://github.com/toamdou/XYIntelBattery) | [下载 ZIP](https://github.com/toamdou/XYIntelBattery/releases/download/1.0/Xingyao14-Battery-R48-Offline-1.0.zip) | [发行记录](https://github.com/toamdou/XYIntelBattery/releases/tag/1.0) |
| [XingyaoAudio · macOS HAL](https://github.com/toamdou/nahimic-linux/tree/main/xingyao) | [下载 ZIP](https://github.com/toamdou/nahimic-linux/releases/download/1.0/Xingyao14-Audio-R48-Offline-1.0.zip) | [发行记录](https://github.com/toamdou/nahimic-linux/releases/tag/1.0) |

整机首次安装选第一行。只想让系统先显示桌面、连接 Wi-Fi 或排查黑屏，选 CPU 调试版。各组件独立维护，链接固定到同一发行批次。GitHub 自动生成的 Source code 压缩包不含完整预编译载荷。

## 适用范围

本批次面向星耀 14 P916F-HPT-R，Ryzen 7 H 255、Radeon 780M `1002:1900`、子系统 `1d05:e005`、SDC4203 OLED、AX210、ALC256。目标是 x86_64 的 macOS Tahoe 26.x（Darwin 25）。实机基线是 26.7.6 `25G5511c`。其他小版本需要分别验证，尤其是 AuxKC、显示和睡眠。不要套用到其他机型。

**这是预发行版。** 实机运行过核心二进制。新打包的完整安装流程、两套 EFI 在另一台机器上的首次启动尚未验证。安装前请准备可独立启动的救援 U 盘，另存当前 EFI、系统数据和 FileVault 恢复密钥。安装器不擦盘、不制作 macOS 安装介质、不自动重启。

### 安全影响与依赖

- **全离线安装**。每个 `Offline-1.0.zip` 都包含对应预编译组件、原生安装器和校验工具。完整解压，双击 `Install.command`，授权一次。无需联网、Xcode、Command Line Tools、Homebrew 或 Python。安装不会检查开发环境，也不会另装解释器。控制中心打开后在“驱动体检”中检查服务和应用内置的调度环境。调度工具随应用封装，不修改系统 Python。
- GPU 方案要求当前系统已关闭 SIP。发行 EFI 延用实验环境的 AMFI 放宽参数、调试参数和第三方内核扩展，降低系统安全性。安装器不会替你关闭 SIP。组件未经过 Apple 公证，部分 EFI 扩展没有 Apple 代码签名。务必在可信机器上核对公开的 SHA-256 再授权。
- 指纹组件仅在识别到唯一的 FT9365 时部署。若系统包含密码回退且没有自定义 `sudo_local`，会添加 `pam_tid` 用于本地 sudo。保留密码，指纹方案没有 Apple 安全隔区保证。音效仅适用于配套 48 kHz 内置扬声器。

## 一、先制作可启动的 EFI（已有星耀加速 EFI 可直接跳至第二节）

1. 下载 CPU 调试版 ZIP，解压后进入含 `Install.command` 的目录。可以从终端输入 `cd ` 后将目录拖入，再按回车。
2. 用 `shasum -a 256` 加 ZIP 路径核对 Release 的 `SHA256SUMS`。运行下列命令。导出目录必须尚不存在。导出不需要管理员授权，也不会写入系统盘。

```bash
bash Install.command --check
bash Install.command --export "$HOME/Desktop/EFI-Xingyao-CPU"
```

3. 在备用 U 盘上挂载空白 FAT EFI 分区，将导出目录复制到分区根目录并命名为 `EFI`。检查 `EFI/BOOT/BOOTx64.efi` 和 `EFI/OC/config.plist` 两条路径，避免嵌套两层 EFI。不要覆盖 Windows 或其他系统的启动目录。
4. 从固件启动菜单选择 U 盘并进入 macOS。先验证键盘、触控板和 AX210 联网。保留这只 U 盘直到内置磁盘完成独立启动。需要在另一块空白分区制作加速版时，用加速版包执行同一导出命令并改用新目录。先安装配套系统驱动，再用加速版启动。

每次新导出由 macserial 生成独立序列号和 MLB，同时生成 UUID 与 ROM。公开模板留空，不能直接拿模板启动。切换模式时若要沿用同一身份，请在本地将原 `PlatformInfo → Generic` 的这四项复制到新配置并运行 `./ocvalidate 路径/OC/config.plist`。不要上传填入身份后的目录。

从已运行的 Tahoe 写入 EFI 时，可以双击对应 EFI 包的 `Install.command`。支持空 EFI 和本系列已有的 XY74 布局，保留原身份与主要启动设置。其他布局、Vault、密码保护、不同 SMBIOS 或其他启动器占用时，请用导出方式分开部署。旧版自定义 ACPI、Kernel 补丁和其他个性化改动需要自行比对，更新会替换同名配置及驱动。不要把不同版本的 OC 文件混装。

## 二、安装完整驱动

1. 启动目标 macOS。解压第一行 **All** 总包。运行 `bash Install.command --probe`，仅核对清单、操作系统和硬件，不挂载 EFI。探测未覆盖所有固件差异。
2. 双击 `Install.command`，输入一次管理员密码。总包只读扫描内置盘 EFI，优先定位唯一已启用 XY74Bringup 和 `-phxfbon` 的星耀加速配置，不按卷名或分区号猜测。找到后更新对应驱动、板级 ACPI 和启动参数，保留原 OpenCore 引导程序、身份、其他系统目录及自定义配置。只有一份星耀 CPU 配置时可将其升级到加速版。空盘请先部署独立 EFI。多个同优先级目标时停止，核对 `diskutil list` 后可用 `bash Install.command --esp diskNsM` 指定目标，外置盘也需手动指定。
3. 总包离线部署加速版 OpenCore、780M 内核与用户态组件、Metal、VCN/AV1、调度和电源服务，以及匹配的 Wi-Fi、蓝牙、USB4、指纹、电池桥、音效和控制中心。缺少匹配的 AX210、双 NHI 或指纹传感器时跳过对应配置。使用本机 `kmutil` 重建并检查 AuxKC，避免分发另一台机器的内核集合。无需按 R15 到 R47 逐代升级。
4. 保存终端中的回退编号。确认写入成功后手动重启，并从刚才选定的磁盘启动。进入桌面等待至少 90 秒，再从“应用程序”打开 XingyaoControlCenter。按需授予系统权限，在系统设置中录入指纹。安装器不代替用户录入或清除指纹。

单独更新组件时解压对应 ZIP，操作入口相同。USB4、指纹和电池独立包会修改已有 OC 配置，需要官方或本系列 OpenCore 1.0.8 x64。单独安装控制中心不会自动补齐后台服务。EFI 独立包只部署启动文件，无法单独提供完整 Metal 加速。Wi-Fi 和蓝牙随 EFI 分发。

## 三、启动后检查

1.0 打包时，参考机器加载的 34 个第三方内核扩展全部与总包内对应的 x86_64 Mach-O UUID 匹配。该标识用于核对构建，不是设备 UUID。1.0 是发行批次，各驱动仍使用自己的内部版本号。

```bash
sysctl -n kern.bootargs
kmutil showloaded | grep -E 'PhxBringup|PhxAccel|PhxS0ix|PanelBridge|OpenUSB4|NativeTouchID|XYIntelBattery|ForbiddenItlwm'
ioreg -rc PhxBringup -d1 | grep phx-build
system_profiler SPDisplaysDataType
```

| 项目 | 预期与边界 |
|---|---|
| 加速版 | `xyphx=74` 与 `-phxfbon`。PhxBringup 为 Build 85、UUID 前缀 `C6D95BFA`，PhxAccel 为 `6E422A6A`。还要检查 Metal、实际窗口合成和睡眠唤醒。仅加载 kext 不能证明加速有效。 |
| CPU 调试版 | `-phxfboff`，无 `xyphx=74`、`-phxfbon` 或活动 PhxBringup。阻止 PhxAccel，使用固件帧缓冲及软件渲染。保留 AX210、蓝牙及 AWDL 参数。高刷、亮度控制、硬解和图形性能会受限。 |
| 调度与面板 | PhxS0ix 22.11.0、PanelBridge 1.6.0、PhxCPPC 1.0.3。零拷贝保持保护停用，外接显示需要额外板级验证。 |
| 无线与 USB4 | 先测试联网、蓝牙、实际 AirDrop 传输和可信扩展坞冷启动。AWDL 接口存在不能证明隔空投送速度，USB4 热插拔未完整验收。 |
| 电池与指纹 | 已观察到充电请求，持续停充与恢复还待验证。指纹需实测录入、锁屏解锁与密码回退。 |

**构建说明** · 控制中心 R47 已集成启动体检。PhxBringup Build 85 采用实机重启后载入的 `C6D95BFA`，启动、电源与 VCN 恢复脚本同步到 R48。R48 增加 SDC4203 显示恢复，R47 更新热管理和键盘唤醒，R45 更新 HAL，R44 更新电源键，R42 更新双 NHI。早期调频诊断曾返回 `-2`，仍需验证实际升降频。

## 四、回退和排障

- 失败时安装器尝试还原已备份目标。备份位于 `/private/var/root/Xingyao/编号`，不要公开。手动回退请使用同一安装包运行 `bash Install.command --undo 编号`。多次安装按最近一次开始逆序撤销。回退会覆盖此后对同名文件的修改，先另存改动。随后手动重启。
- 黑屏时先用 CPU 调试 U 盘启动同一系统，再回退，必要时恢复自己保存的 EFI。只恢复 EFI 不会同步还原 AuxKC、服务、应用和插件。
- 若 `kmutil` 失败，查看 `/var/log/phx-kmutil.log`。若发现保护标记或版本不匹配，先保留现场，避免强行清除保护。系统升级后重新核对兼容性。报告问题时只给出系统版本、设备型号、组件版本和错误摘要，请勿公开整份配置、日志或生物识别信息。

## 来源及许可

本项目基于 [无界移植工程](https://github.com/lhdswl/mechrevo-wujie14-macos-tahoe)、[OpenCorePkg 1.0.8](https://github.com/acidanthera/OpenCorePkg/releases/tag/1.0.8) 及各组件上游。OpenCore 工具由官方发行包提供。详见 [NOTICE](https://github.com/toamdou/xingyao14-macos-tahoe/blob/main/NOTICE) 和 [LICENSES](https://github.com/toamdou/xingyao14-macos-tahoe/tree/main/LICENSES)。部分图形组件受 PolyForm Noncommercial 限制。Copyright (c) 2026 NullMoth Systems (https://nullmothsystems.com)。第三方驱动和商标归相应权利人所有。
