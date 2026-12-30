# R57 · HPT 睡眠、双 NHI 与 EC 待机通知

本机 H255、SDC4203、AX210、双 NHI 1668/1669。参考无界 ecebbb55 和无界 Pro 308751a。两份参考的 USB4 拓扑均与本机不同。

* 本机 58 条历史记录中 57 条包含有效的 v3 驻留数据。软件待机合计 6816380102 微秒，SMU 和 FCH 的硬件驻留均为零。全部记录的槽 9、10 非零，单凭表内标签无法区分 xHCI 和 NHI。两次失败中四个 xHCI 和两个 NHI 的睡前 PMCSR 低位均为 3。D3 本身不足以证明进入 S0i3。
* 54 轮双路 D0 读回正常。加入路由器 SLP 后的两轮均出现 IOPCIFamily 请求 D0 而两路仍读回 3，随后 OpenUSB4 停止。旧记录没有保留 SLPR 应答，尚不能证明是哪一步导致故障。撤回 SLP，保留空口、无隧道、无子设备、DMA 环闲置和系统 PCI 电源管理检查。唤醒最多额外等待 50 ms，检查 D0 和内存解码后才允许映射。没有写 BAR、强行复位或重复调用 _PS3。
* SSDT24 的两条 PPS3 分别调用 ALIB(0x14,1/2)，SSDT31 将其转为 RSMU 0x61。AML 存在不能证明 macOS 调用顺序。无界 Pro 使用单路 SLP、主动 D3 和 BAR 恢复。星耀没有验证该顺序。两机 SDMA HALT 虽相同，本机故障时 SCRATCH5 bit 7 已置位，未写 SDMA 或打开 GFXOFF。
* SSDT16 的 PEP 功能 7/8 设置和清除 EC0.MSFL，退出还可能通知 GPP5.DEV0。复用能力、返回值和原值校验，从 OS_HINT 解耦。旧两轮成功执行该对通知仍无硬件驻留，因此通知成功不能代表风扇停转。FNS0/1 和 TEMP 仅在 IOService 电源回调边缘读，保持 EC 控扇。没有在关中断路径调用 AML。
* BSP 从空闲返回后只检查本机已使能的 EC GPE 11 和 PM1 电源键、RTC。保留 GPIO0、GPIO8、IRQ1。media 和 board 默认检查停止的 HPET，合盖时临时屏蔽 RTC 并恢复原使能，可能延后定时维护。safe 或显式 shallow 保留 RTC。没有更改 pmset、系统认证、启动接管、面板或零拷贝。
* 当前各档均保留 R56 浅睡，OS_HINT、额外 D3hot、DCN、VCN 均为 0。控制中心旧档位名称不代表实际断电参数。R57 未实现双路 USB4 深睡握手，不能声称已经进入 S0i3。xy57_edges 提供单轮 FCH 48 MHz 时间戳变化，未变化记 0、不一致记 -1。没有有效 SMU 表时保留 unavailable。不要据此推测整个睡眠期间的风扇转速。

构建依赖本机 R42/R51/R56。依次执行 build.py、test.py 和 package.py。test.py 需要私有历史 cycles.jsonl 与固定窗口的 NHI 内核日志。安装校验特定 R56 基线，保留 EFI 和三个替换目标备份。回退使用本机 R57/Local.command undo，重启加载。真实唤醒、待机耗电与风扇表现尚待运行记录确认。
