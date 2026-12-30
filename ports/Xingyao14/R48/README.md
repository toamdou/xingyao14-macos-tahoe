# R48 · SDC4203 显示恢复

适用 P916F-HPT-R 的内置三星 OLED，沿用 XY74 的 GOP 接管和 VMID0 SSE。增量源码需要 R32、R40、R47 的完整本机工作区、MacKernelSDK、Lilu 1.7.3、私有 EDID 和无界 [ecebbb5](https://github.com/lhdswl/mechrevo-wujie14-macos-tahoe/tree/ecebbb55e3ab647289a4f5006836098800b598e7/scripts/macos/ext-display)。不适用于其他面板直接安装。

## 实机证据

* VBIOS 第一个 ATOM 对象为 0x3114，编码器 0x211e，DDC 0x90，HPD 1。驱动报告 AUX0、四通道、索引 3、DSC 关闭。OTG 总计 3080 × 1920，活动区 2880 × 1800。DTO 相位为 709633000，M/N 对应约 810 MHz 的符号时钟。启动时另读 DPCD 速率表，只有本机配置匹配时才允许深度显示恢复。
* 亮屏状态下 0x392d 为零。旧版在该值为零时跳过了恢复。当前检查 0x3935 至 0x3937、DET0 与 OTG0 时序。新显示时钟请求为 738 MHz。
* 本机寄存器快照、VBIOS、EDID、固件和生成的寄存器写入序列不随源码发布。`probe.py` 仅列出要读取的索引。`build.py` 生成面板桥和 Bringup。`link.py` 从本机采集的 `R48/tmp/live` 和上游时序步骤生成内屏恢复代码，保留 FIFO 和更新锁的瞬时操作。`replay.py` 离线回放快照及模拟训练。`package.py` 准备有版本检查的本机安装与回退入口。不要在已安装机器上重新生成。

## 运行边界

`xywake` 在睡眠通知时将全局状态保存在内存。只有先前匹配的独立内屏、显存窗口和 DET0 同时丢失、OTG0 和视频流都停止时才进入完整重建。外屏、硬件故障、零拷贝或缺少有效快照时跳过。保留原始 `resumeDisplay()` 和 VCN 服务。亮屏需要四通道同步、时序和扫描输出正常，随后走三星 AUX 亮度通道。没有加入无界 BOE 的 PWM 和主动切断面板 VDD 的操作。冷路径使用本机安装的 DMCUB 和 VBIOS，实际掉电后的训练、亮度与首帧仍须自然睡醒证据。

`/Users/Shared/gpu/xy48-off` 可阻止冷训练。`xy47-domain-off` 在下次初始化策略时限制 DCN 深睡深度。回退使用本机 `R48/Local.command undo`，会校验安装后文件和备份。R47 独立安装检查绑定旧 GPU 与面板版本，更新后使用 R48 检查。
