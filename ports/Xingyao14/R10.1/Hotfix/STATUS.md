# 本机硬件证据与验收边界
* Intel AX210 8086:2725 在 XY74WiFi 的 PCI 匹配表中。与 0.7.0-beta.4 Tahoe 的 ForbiddenItlwm 二进制 16,307,184 字节一致，Mach-O UUID BCFBCC7B-D104-3619-A1AA-6AA1ADBF13DD 在上次已加载列表中。旧 beta.2 包仍在磁盘，OC 未启用。当前参数无旧 -itlawdl*。WiFi-Test.command 可一次记录协商速率、信号噪声、网关 ICMP、接口错误和分开测速。协商速率不代表实测吞吐。网关禁 ICMP 时忽略丢包。未确定 AWDL 是否主因，不能据此断言提速。
* 780M 1002:1900。保留 PhxAccel 的 Metal、原 Gamma 回退与 OLED 亮度。内屏 EDID 挂接限定已核对的 PhxAccel UUID 和 IOFBDependentIndex 0。两个入口在第 14 字节前都有条件分支，仅走短跳转。EDID 能力与色彩管理、校色是三项独立验收。无硬件 LUT 或 HDR 保证。
* H255 16 线程 CPPC 在 R10 实测有 EPP=128/208 回读。APU 19,989 mW 是单点。未改 EC、风扇曲线、TDP 或 S0i3。上次 ec_ready=0，s0i3_total_us=0。触控板有 AppleMultitouch 链路，日志不能确认点击和手势，本轮未替换触控板。
* 音频已交叉编译 VoodooHDA_BL 25 个工程文件，另外生成 kmod 入口，使用同一份项目 IOAudioFamily 头、LLVM 20 合并和宿主 Mach-O 封装工具。构造与析构表各 15 项。尚未由 macOS 内核验证重定位和接管。四个相比原版新增的外部符号为 bcopy、bzero、strncat、strncpy。不能保证音质或耳机切换，非原厂 Nahimic。不要与原 VoodooHDA 同时加载。
* USB4 双路固件已核对。Discovery.hpp 实现配置读取请求、回复校验、端口枚举、单跳适配器配对和超时/断开处理。tests/discovery.cpp 是模拟报文，未连接到 XYNHI。仍缺 DMA 环、中断、连接管理、带宽/路径和热插拔授权。不能当 USB4 驱动安装。协议参考 Linux v6.14 drivers/thunderbolt/ctl.c、tb_msgs.h、tb_regs.h。
* 没有写入实际 EFI。桌面包与内核实验件独立。禁止把私有 Lab 目录或个人固件发布到公共仓库。源码未包含原始 EDID。
