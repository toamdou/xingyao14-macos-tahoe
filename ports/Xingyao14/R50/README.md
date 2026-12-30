# P916F-HPT-R 长睡与亮屏

本机增量生成器需要 R48 和 R49 构建目录。`build.py` 保留原始 `resumeDisplay()`，按整轮睡眠而非短时输入计时器决定是否恢复面板。`replay.py` 从生成的服务提取检查函数，模拟 54 轮 DarkWake，验证合盖时不促进完整唤醒、开盖只请求一次、8 秒释放断言、完整唤醒后退出。`package.py` 只用于从 R49 部署。不改变 EFI 或系统电源偏好。R49 的 `xy47-domain-off` 保留 DCN/VCN 3/0，暂停完整断流。R49 的本机诊断文件位置不变。

## 参考实现与缺口

按 [无界 ecebbb5](https://github.com/lhdswl/mechrevo-wujie14-macos-tahoe/tree/ecebbb55e3ab647289a4f5006836098800b598e7/scripts) 的执行顺序整理。

1. `macos/phxcppcd.sh` 约 692 行配置 OS_HINT、C-state、HPET、EC、GPE、GPIO、PCI、DCN 127 与 VCN 1。入睡前 `ext-display/phxs0ixd.c` 保存亮度，暂停轮询和无线，退回 VMID0，保存显示状态，暂停外屏后调用 `edpsuspend`。星耀固定 SSE，保留本机的启动保护。
2. `dmubboot.c:1021` 将接收端置 D3，停视频、链路、DIG、OTG、PHY、面板和 DMUB。内核 `PhxBringup_wujie14.cpp:4685` 配合时钟、IdleOpt、Z-state 和 DMCUB。只设置 127 不等于完成用户态关断。三星缺少经过实机确认的成对断电和重启路径。
3. `macmini/phxs0ix/PhxS0ix.cpp` 归中 CPPC、保存设备状态、准备唤醒源、发送 PMC 提示并读取驻留。星耀 SSDT16 的 PEP 能力查询返回错误，未确认 MSFL 进入退出。禁止照搬无界 EC 地址。按实际设备核实 USB4 路由休眠确认，再检查 PMC 阻塞项、SMU 与 FCH 计数。
4. [无界 Pro 308751a](https://github.com/pgeha/wujie14pro-phoenix-s0i3/blob/308751a683939a710eaf5e291c03e5cf39ca1934/src/PhxS0ix/PhxS0ix.cpp#L3499) 在 D3 前通过控制环请求 CS5.SLP 并等 CS6.SLPR。星耀现有 OpenUSB4 先释放环再请求 PCI D3。应由当前持有控制环的驱动负责握手，避免第二个驱动抢占和重复执行 _PS3。不能直接假设 USB3_0 槽位对应 NHI0。
5. `phxs0ixd.c:534` 在多个后台唤醒之间维持监听。`edp-on.sh:145` 检查 OTG、视频、BLON、DET，必要时重载 DMCUB、恢复时钟和全局状态、训练链路、黑底重建平面、请求新帧、执行 `edpkick` 锁存扫描地址再亮屏。星耀还要检查三星 AUX 回读。VM 和 DET 保留但视频流停止时，现有 R48 冷路径返回 -2；需单独恢复，不能直接对活跃流执行冷训练。
6. `edp-on.sh` 根据 VCN 电源状态选择恢复阶段。星耀旧服务对所有可读值使用 FROM=2。出现环读指针停滞时保留媒体故障保护。未完成实际硬件驻留、长睡亮屏和媒体恢复验收。
