# R10 整机核查与适配顺序

专用 ESP 上的 OpenCore 配置、最近一次已记录的 macOS 启动、R10 ZIP 和无界提交 6c87fb6 分别取证。Windows 下读到的是上次 macOS 会话的落盘数据。安装包中存在、OC 启用、驱动加载和功能通过是四种不同状态。

## 先保留可启动版本

- 本机已能进入加速桌面。WindowServer 映射原生 NVMTLDriver，Metal 3 可见，累计 2390 次送显，挂死计数 0。计数不代表实测 FPS。R9 的灰屏在改变呈现方式、修正 gamma 门控和更新上游后消失，未隔离唯一根因。
- R10 的 XY74 是本机路径和启动标记。实际 PhxBringup 是 Build 75。PhxBringup、原生 NVMTLDriver、PhxCPPC、PhxS0ix、XHCILagFix 的可执行文件与上游相同。三种媒体插件只核对了包内文件。PhxAccel 保留原 UUID，但代码已改，用 -phxfbon 取代 phxfb-boot 一次性变量，-phxfboff 优先。写保护开启，不具备上游的一次性自动失效机制。
- 上游 framebuffer 的零拷贝初值为 0，后台策略可开启。星耀的启动脚本和 ctl 明确关闭，使用复制送显。面板桥 1.4.5 对齐新的 PhxAccel UUID，允许 gamma 修复路径；旧 DamageCopy、AGDC 跟踪、VBL 休眠补丁关闭。这个 gamma 处理调整驱动能力反馈，没有提供校色数据。
- 上游为 7840HS / 1002:15BF，参考系统 26.7.3。星耀为 H 255 / 1002:1900，Tahoe 26.7.4。上游模板 MacBookPro16,1，本机 16,2。保留星耀的 MMIO、Booter、ACPI、音频路径、USB 端口和电池补丁。历史上整体替换模板导致无法引导，不要为了参数相同重做此操作。

## EFI 审查

现场启用 33 个 Kernel Add 条目（含插件和无代码匹配项）、10 张 ACPI 表、5 个 UEFI 驱动。引用文件可读，启用项没有重复 bundle ID、已声明的第三方依赖缺失或后置。ocvalidate 1.0.8 静态检查通过，不能证明跨版本完全兼容。按 Darwin 25.6.0 的版本范围过滤并去掉注释差异，作者 15 条适用补丁均可在本机找到，包括 PAT。本机另有一条电池容量补丁。旧四条点击补丁未启用。

BrightnessKeys、IntelBTPatcher、PS2 插件中的 VoodooInput 和 PhxXhciKick 关闭。触控板使用 XY74I2C 内的 VoodooInput，USB 延迟改用 XY74XHCILagFix。EFI 目录还保留部分未引用旧文件，文件存在不代表重复加载。当前 Debug Target 为 0。详情见 audit 目录。

## 当前状态与验收条件

|优先级|项目|证据和判断|下一项验收|
|---|---|---|---|
|P0|安全基线|R10 有专用接管参数，R9 恢复脚本绑定旧快照|保留本机私有备份，恢复前核对最新安装记录、配置与 AuxKC，勿使用 R9 写入工具|
|P1|显示身份和颜色|SDC4203，EDID 描述 ATNA40HQ01-0，384 字节三块校验通过。PhxAMDFB 已匹配，2880×1800，逻辑 1440×900，实测时序约 119.655 Hz，AUX 写入成功。用户仍看不到显示信息及颜色配置|核对 IOFBDependentIndex=0、IODisplayConnect 下实际服务类和厂商产品号、EDID 发布、ColorSync 设备关联。现有采集仅匹配 AppleDisplay，不能排除 AppleBacklightDisplay。未核对所有用户 ICC 目录。不要套用无界屏幕配置|
|P1|流畅性和发热|末次 读数为 APU 19.989 W、GFX 54.75 °C、SoC 56 °C，负载未知。曾请求 GFXOFF，最近一次初始化采样 state=0、allows=0。关闭外接头后 hdmid 仍启动。均为线索|同亮度、电源和模式下比较空闲与滚动，记录 CPU、帧时间、GFXOFF 状态与 APU 功率。先量化 120 Hz 复制成本及后台唤醒，保留零拷贝关闭基线|
|P1|内放与设备名|VoodooHDA 3.7.1，控制器 1022:15E3，子系统 1D05:E005，ALC256 自定义节点。可播放，系统报告双声道，用户反馈音质差、命名不准。上游使用 SN6140 配合 SimpleHDA 和 AppleALC。未部署 Nahimic|获取实际设备名、扬声器与麦克风节点、EAPD、功放和插孔路径。双声道不能推断物理扬声器数量。将命名修复和音质验收分开。尚未找到本机可用的 macOS Nahimic 实现|
|P2|CPU、睡眠与风扇|PhxCPPC 1.0.3，16 线程 EPP 128 / 208 读回成功。PhxS0ix 21.5.0 已加载，但 ec_ready=0、S0i3 累计 0，未采用无界 DEEPIDLE，RSMU 自动路径关闭。Fn=firmware，XYTS 为空|确认本机 EC 与 GPIO 唤醒，分别测合盖耗电、面板恢复和待机驻留。此次 sleeps=0，不能用零计数证明已尝试深睡失败。风扇仍由固件管理|
|P2|媒体|VCN0 ring、创建与销毁测试通过，AV1 能力位已请求开启|逐项验证 H.264、HEVC、VP9、AV1 的实际硬解、硬编和浏览器调用，记录提交计数与功耗|
|P2|触控板与无线|TPDD 到 AppleMultitouchDevice 链路成立。ForbiddenItlwm 0.7.0 已加载，包记录 beta.4，BTLEAdvFixup 0.9.13 启用，IntelBluetoothFirmware 2.5.3 已加载|点击、长按、拖动、睡醒、蓝牙音频、AWDL、AirDrop、热点实测。不能据此宣称力度感应可用|
|P3|USB4 与外接|XHC0/1/3/4 均有 AppleUSBXHCIPCI。NHI0、NHI1 仅见 IOPCIDevice，Thunderbolt/USB4 报无硬件。phxfb2/3/4 均为 0|分别核对 NHI 驱动与连接管理器、两口 PCIe/DP 隧道和热插拔。USB 映射、USB-C DP Alt Mode 和 USB4 分开验收。HDMI 与双 DP 当前关闭|
|待补测|其余硬件|摄像头、指纹、读卡设备、耳麦、休眠后无线、NVMe 长时稳定性缺少本次端到端证据|逐件登记设备 ID、驱动绑定、实测结果。缺少记录不等同于故障|

硬件名称需区分 SMBIOS 产品名、CPU 营销名称、显示器名称与音频端点。现有日志只确认 GPU 显示为 AMD Radeon 780M，无法从过滤记录确认用户看到的错误字符串。不要直接改 SMBIOS 来修复音频或面板名称。
