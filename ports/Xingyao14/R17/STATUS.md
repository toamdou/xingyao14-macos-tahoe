# R17 实机交接

控制中心 550372e 已签名安装，显示与零拷贝 → 屏幕与刷新率。DRR 通过 ctl/drr 由现役 phxcppcd 应用，首次写入走 GUI。开关读内核，刷新约 2 秒，daemon 一轮约 5–8 秒。未人工点击验证。强制 48 Hz 时 eff_mhz=48000、MIN/MAX=4800、CTRL=0x20003，已复位自动。未实测物理帧率，持续送显时未观测到自动降低。蓝通道临时曲线已恢复，硬件仍 bypass。限时直扫 2074 flips，0 faults，已恢复 SSE。禁止持久启用直到验证可见桌面和自然长醒。

AV1 直接 VTCompressionSessionCreate 在新进程返回 -12908。调用方包含 VTAV1.h 并使用 XYCreateAV1，先枚举再创建，可在纯 VideoToolbox 下硬编。未注入第三方应用。4K 8 位 H264 HEVC AV1、P010 HEVC AV1、并发 HEVC + AV1 各 30 个非空硬件输出包。未验证码流位深和解码像素。

XY74Idle 7E490B0E 已写内置 EFI。只更新 1900 VGA 的 PMCSR 与 D3 分类、2725 WLAN 和 14ee GPP6 分类。未打开 D3、EC 修改、DCN/VCN 强断电。正常重启后运行 bash R17/postboot.sh。无坞、带坞自然睡醒分别核对驻留增量、亮度、Wi-Fi 与 USB4。未自动重启或强制睡眠。

回退需确认。先 bash R17/Power.command undo 还原 BF838101，管理员备份 /var/root/Xingyao-R17。再按需撤销 R16。控制中心旧版在 R17/original.app，R17/new.app 交换后也是旧版。R17/swap.py 从工作根执行会交换应用，再执行会反向交换，须先核实版本。
