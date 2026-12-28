# 星耀 14 USB4 硬件探测版 0.2.0

基于 OpenUSB4 `f038d2f`。`make test-amd` 生成 `build/OpenUSB4AMD.kext`，单独链接 Phoenix 前端。默认的 `make` 仍生成 Intel 驱动。不要同时加载 XYNHI。`-openusb4_off` 会阻止探测。

只匹配星耀 `1d05:e005`、类 `0c0340` 的 `1022:1668` 功能 5 和 `1022:1669` 功能 6。`python3 collect-amd.py` 在加载前后均可采集 PCI 拓扑。SSDT24 将 GP11、XHC3.PRT2、NHI0 关联到固件端口 1，将 GP12、XHC4.PRT2、NHI1 关联到固件端口 2。两个桥的设备 ID 均为 `1022:14ef`。固件端口号不直接用作路由器的 lane adapter 编号。

`AMDPMCSR` 低两位才表示 PCI D 状态。`not-D0` 或 `memory-disabled` 会跳过 MMIO。`capabilities-read` 仅说明能力寄存器及环 0 选项可读。`AMDSbOsc` 仅检查方法是否存在。控制环已启用时应先确定所有者，未启用也不代表系统已获得控制权。

R11 内置版不申请 USB4 控制权，不写 PCI 或 MMIO，不创建雷雳总线。SSDT27 中平台级 `_OSC` 即使仅查询也可能改变 DDEP，因此探测阶段仅检查方法和 U4PC 声明。

## 主动管理实验分支

实机 R11 的 NHI0 和 NHI1 均返回 `REG_CAPS=3`、`PMCSR=0`、`Command=6`、`U4PC=15`、MSI 索引 1。TX0、RX0 未启用。`check-p916f.py` 可用 IOService.plist 与 SSDT24、SSDT27 离线交叉核对。`p916f-read.c` 为本次实机固定 BDF 和 BAR 的用户态只读工具，依赖系统已有的诊断权限，不接受任意地址，不访问读取即清除的通知寄存器。其他机器或不同资源分配下不要直接使用。

主动版先用 PDF 作为 SOF，未取得主路由器头时才回退到零 SOF。只在路由器返回有效配置并发现物理端口后发布拓扑。单跳 PCIe 路径先检查四个 Hop、两端适配器和端口配置位，再逐项写入和回读。失败时逆序尝试恢复这七项，无法确认恢复则暂停新隧道。测试覆盖这七项的 21 个读写故障位置。控制权协商、路由器配置和链路绑定不在该回滚范围内。`adapters-enabled` 只说明寄存器读回通过，仍需验证下游 PCI 设备和实际 I/O。只在隔离环境使用可信外设，当前没有设备级授权界面。

`make amd-lab` 单独生成 `build/PhoenixLab/OpenUSB4.kext`，没有装入 R11。它与上游 Intel 版共用类名及 bundle ID，不能共存。只有实验参数 `-xyusb4cm` 才能匹配，PCIe 隧道另受 `-xyusb4pcie` 控制。未实机验证，不建议加入正式 EFI。该分支要求 D0、BAR0 长度 512 KiB、MSI 索引 1、能力值 3、所有环和中断掩码空闲及两级授权。未实现 AMD 雷雳网络、独立 USB3 或 DP 隧道，尚需验证 DMA 映射、中断、路由器读回、隧道授权策略、异常回滚和睡醒恢复。

在线实测两次间隔 100 ms，三个环的 TX/RX 均未启用。环 0 保留 RAW、8 项、256 字节 RX 帧和 RX 指针 7。DMA_MISC、中断掩码、向量分配均为零。GP11、GP12 各保留一条次级总线，普通和预取窗口均关闭，DLLLA 为零。实验版在链路就绪而子设备缺失时向 IOPCIFamily 请求扫描，并分别报告链路、资源窗口和 PCI 子设备状态。空端口数据不足以判定热插拔失败。
