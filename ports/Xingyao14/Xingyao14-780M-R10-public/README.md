# 星耀 14 · Radeon 780M · Tahoe R10

本机移植研究记录，基于 [无界 14 的 6c87fb6](https://github.com/lhdswl/mechrevo-wujie14-macos-tahoe/tree/6c87fb6a95618cb655228c01bf04a436c0a48a78)。验证平台为 P916F-HPT-R，Ryzen 7 H 255，Radeon 780M 1002:1900，子系统 1D05:E005，SDC4203 OLED。最后核对的系统为 macOS 26.7.4（25G424）。

**当前里程碑**　内屏可以登录并使用原生 Metal 3，HiDPI 和亮度可用，零拷贝关闭。已知问题包括面板信息与颜色配置缺失、偶发卡顿、发热、内放音质和 USB4。详见[整机核查与优先级](STATUS.md)。

## 内容

- [现场组件哈希](audit/components.tsv) 比较上游、R10 包与已安装可执行文件。not-read 表示只核对了安装包。不能从二进制相同推出加载参数、设备匹配和电源策略一致。
- [EFI 驱动清单](audit/kexts.tsv) 按实际顺序列出启用项。yes 表示过滤后的 kmutil 日志命中。unconfirmed 包含过滤器未覆盖的项目及无可执行文件的匹配配置，不能据此判定加载失败。
- [脱敏 OpenCore 对照](audit/oc-comparison.json) 供审阅。保存原状的启动参数涉及安全设置，切勿整段套用。
- graphics 和 Upstream 保存 PhxAccel 移植脚本、源码差异和许可。drivers 保存本机面板、I2C 恢复、电源键源码及音频和 USB 匹配配置。acpi 收录五张本机定制表的 DSL，已核对对应归档 AML 与现用文件一致。
- runtime 是移植涉及的脚本和服务定义。缺少外部程序、固件和完整资源，不能直接部署。脚本保留原安装目录和硬件操作，仅供审查。
- tools/inspect.sh 在本机桌面运行约一分钟，读取设备与功耗状态。输出含本地设备名，发布前应检查。

## 复核方法

在独立工作区检出上述提交。对 scripts/macos/build-out/ext-display/PhxAccel.kext/Contents/MacOS/PhxAccel 原始文件运行以下命令。输出路径必须不存在。仅用于离线核验，不会安装驱动。

    python graphics/port10.py INPUT OUTPUT

输入和预期输出 SHA-256 见 [PhxAccel-R10.txt](Upstream/PhxAccel-R10.txt)。已在固定提交上重建并与现场文件逐字节对照。源码差异相对于 scripts/macmini 目录，可在该目录用 git apply --check 核验。源码差异和二进制变更表达相同的接管条件，未从完整源码重编内核扩展。

PanelBridge 源码根据本机归档同步了 R10 的 PhxAccel UUID 条件。实际运行版来自原面板桥二进制的单处 UUID 修改，已重放并对上哈希。此处未验证源码编译产物与运行版完全一致。需要 Lilu、MacKernelSDK 和本机 EDID。可用以下命令生成仅供本地使用的头文件和匹配 plist。

    python tools/make_panel.py panel-edid.bin local

不要将生成物提交到 Git。未包含完整 EFI、SMBIOS 身份值、原始 EDID、VBIOS、驱动二进制、原始日志或一键安装包。不要用这个目录替换可启动 EFI。

## 来源与许可

见 [上游许可说明](Upstream/LICENSE)、[署名与通知](Upstream/NOTICE) 和 [PolyForm Noncommercial](Upstream/LICENSES/PolyForm-Noncommercial-1.0.0.txt)。PhxAccel 衍生部分受非商业条款约束。上游存在 Nullarc / NullMoth 衍生代码。面板目录附 Lilu 许可。保留各文件原声明，未给整套混合来源代码授予统一许可证。本机新增部分的公开授权范围由作者决定。
