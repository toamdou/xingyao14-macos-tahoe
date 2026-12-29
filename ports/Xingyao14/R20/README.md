# 星耀 14 P916F-HPT-R · R20

本机增量包基于 R19、Tahoe 25G5511c、B82、Metal v67 与星耀专用 R17 Idle、R18 面板和 AuxKC。保留 phxboot、NVRAM、EC、GPIO、RTC、HPET、面板时钟与 resumeDisplay。未采用上游 3ddd649 的图形更新。

在 ~/Desktop/780mmetal 下保留 R16 至 R19 专用载荷及 R20/before.app。使用对应的 XingyaoControlCenter 源码，运行 `mkdir -p R20/tmp`、`bash R20/build.sh`、`bash R20/pack.sh`、`python3 -IB R20/test.py`。打包在本机复用私有应用资源，公开仓库不含校准、EFI、签名成品或原始日志。已安装时请在独立副本构建，保留原包用于校验和撤销。

- package/Install.command 通过管理员授权备份到 /var/root/Xingyao-R20，替换控制中心与电源服务，将固定 EPP 改为自动。调度器就绪和附加节电读回失败时尝试还原。没有自动睡眠或重启操作。
- package/Undo.command 撤销本次增量并恢复原策略。必须先撤销 R20，再按需依次撤销 R18/System.command、R17/Power.command、R16/System.command、R16/Metal.command，旧版使用参数 undo。跨版本恢复前核对版本和备份。
- Audit.command 检查实载、AuxKC、Metal、服务和电源计数。EFI.command 依赖本机 R18/esp.id，仅核对 OC 配置摘要及四个驱动 UUID。Upstream.command 拉取上游差异，不合并。Power.command 按供电与刷新率分组，交流供电只报告插槽功率，电池放电时另算电池侧功率。
- 系统升级后先做 Audit 和 EFI 检查。版本、内核集合或启动脚本不符时保留现场，重新构建并验证匹配该系统的驱动和 AuxKC，不跨系统强刷旧集合。此增量包不支持裸机部署。
- 电源与性能页面提供 CLPC、优选核和附加节电。附加节电关闭为 0/0/0，显示与媒体为 0/3/1，加 AX210 为 64/3/1。手动 EPP、合盖、低电量及启动保护可使调度暂退至观测。电池自动策略空闲 C3、1200 MHz、10 ms，插电自动策略 1400 MHz、30 ms。
- 在 /Users/Shared/gpu 查看 r20-start.txt、r20-last.txt、r20-wakes.log。睡前采样有约一分钟误差。确认睡眠次数递增、最近驻留大于零，再检查 D3hot、DCN、VCN、显示、无线和电池变化。r18-power-off 表示保护停用，先排查故障。未验证自然长睡和电池时不宣称已通过。

## 本机入口

顶层 Install.command 和 Undo.command 统一处理 R20 与本次零拷贝增量。零拷贝补丁只自动接管本机已确认的那次自动保护记录，跳过其他停用记录。恢复时回到原先的 SSE 保护状态。ZeroCopy.command undo 可单独撤销补丁。原守护程序只在停帧一分钟时查一次 pending，现需图形队列连续一分钟有未完成工作且完成指针及最老围栏都不动。硬件故障、租约和窗口服务保护仍有效。bash test-stall.sh 可离线复测。

Recover.command 在当前系统、应用签名和内核基线匹配时，备份并重装电源管理及控制中心，保留策略文件。不会清除唤醒保护标志，不重装 EFI、内核集合或零拷贝服务。若系统构建号变化，请先核对差异，避免使用旧版系统文件。

控制中心对应提交 6f94a2e。本机 CLPC 与优选核均为 2，16 线程就绪。EFI、AuxKC、Metal、显示桥和实载检查通过，MetalFX 5/5，AV1 硬件回环 30 帧。应用、策略文件及脚本在隔离目录做了快照和恢复演练，未对在用系统做整机撤销。
