# R51 星耀 P916F-HPT-R 睡眠与三星 SDC4203 内屏恢复

参考 [无界 ecebbb55](https://github.com/lhdswl/mechrevo-wujie14-macos-tahoe/tree/ecebbb55e3ab647289a4f5006836098800b598e7/scripts) 与 [无界 Pro 308751a](https://github.com/pgeha/wujie14pro-phoenix-s0i3/tree/308751a683939a710eaf5e291c03e5cf39ca1934)。这是星耀专用的增量构建源码。依赖本机 R21、R28、R32、R42、R47、R48、R50 的构建目录与私有硬件数据。没有随附启动配置、寄存器快照、固件或安装包。

## 进入待机

* `kernel.py` 编译 EC0 下的三个无参方法，由 AML 构造微软 Modern Standby 的 UUID、revision 0 和空参数包，在固件中调用 PEP 的 `_DSM`。校验能力字节 F9 01 和功能 7、8 的 MSFL 读回。不替换 `_OSI`，不直接写无界 ERAX。
* OpenUSB4 在现有空闲端口判定后停异步事件，使用已有 Ring 0 请求路由睡眠并等待应答，随后才释放 DMA 资源和申请 IOPCIFamily D3。超时尝试恢复原请求字。SLPR 与 D3 请求结果分别记录，不重复调用 `_PS3`。两路均需实机核验。
* 保留 CPPC 归中、PMC OS_HINT、HPET、GPIO0 电源键、GPIO8 触控板和 IRQ1 键盘。使用 EC0.LIDS 采样，仅合盖时临时屏蔽 PM1 RTC，返回时恢复原 RTC 使能。限制 GPE 至本机 EC 0x0b。未搬用固定 PM1 电源键、通用 EC 查询排空、CMOS 写入或全局 pmset 修改。
* `services.py` 为新驱动 UUID 配套配置 board 深睡 64/127/1。旧会话仍遵守 R49 的保护文件。新策略通过 `xy51-domain-off` 或未完成的亮屏标记回退到 3/0。常开零拷贝始终关闭。

## 内屏与视频

`display.py` 复用 R48 本机生成的寄存器序列，保存 AUX、HPD、DCCG 和 HUBBUB 状态。验证四通道 8.1 Gbps、ASSR 和 VMID0 后通过面板桥独占 AUX，关闭 OLED，向接收端请求 D3，停止视频、链路、DIG 和 OTG。固件交接的邮箱与恢复程序的 CW4 地址不同，先确认邮箱所有权，再提交 PHY 关闭和 DMUB D3。若重新初始化邮箱失败，仅保留面板电源关闭路径，不能据此推定 PHY 或整域已下电。

`pipe.c` 区分已正常输出和需要重建的链路。丢失时重载 DMCUB、恢复时钟、校准、训练最多三次并准备黑底扫描面。保留 `resumeDisplay()`。有新帧后解锁、重新锁存 VMID0 地址，检查帧计数、EARLIEST、INUSE、通道状态和 OLED 使能。固件交接时 INUSE 为零，EARLIEST 高字为 0x80。重建后允许 INUSE 指向同一表面。未确认亮屏会保留失败标记。标记不能恢复当前已经失去输出的屏幕。

VCN 由独立服务在显示恢复后处理。干净启动仅对本机已记录的旧环超时允许一次重新初始化，保留启动失败保护。唤醒时区分完全失电与内核已上电的 0x101、0x105。环测试成功才重新接管。无需改变 GOP 接管或 AuxKC。

## 核验

按 `kernel.py`、`display.py`、`services.py`、`tests.py`、`package.py` 的顺序准备候选版本。仅适用于安装前基线。`audit.py` 在本机区分已部署和已加载，实载后要求当前启动的媒体回执。回退入口为本机 `R51/Local.command undo`。离线回放仅覆盖所列分支，实际驻留需检查 SMU、FCH 和设备阻塞记录，首帧仍需真实睡醒验证。
