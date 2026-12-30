# 星耀 14 R32 增量移植

基线为 R28 封存包、R29 应用和 R30 ntidd，功能对照见 [R31](../R31/README.md)。安装、重启加载、自然事件及实物验收各自独立。仓库不包含本机 EDID、EFI、固件、打包文件及日志。

## 内屏和睡醒

SDC4203 的旧桥会在 `originalDisplayPower(true)` 返回后直接写亮度。这时 PhxAMDFB 可能仍在等新帧。新版只在帧缓冲调用 `backlightWrite` 时恢复 AUX，沿用上游新帧锁存和 250 ms 兜底。失败后最多补两次，每次间隔 25 ms，再次熄屏或电源代次改变就退出。恢复时记录 `XingyaoWakeDPCD` 的 0x202–0x204，读失败为 0xffffffff。四通道的两组状态各应满足 `& 0x77 == 0x77`，第三字节 bit 0 为对齐。未做冷训练，未改 `resumeDisplay()`、GOP 或接管顺序。锁屏亮着时白屏与熄屏后恢复必须分别观察。

`xywake` 在系统睡眠前采集 VCN、MMVM 和当前无线接口状态，必要时请求暂停零拷贝。唤醒后按 1、4、16 秒采样，由已有媒体服务执行受保护的恢复。睡前已联网且唤醒后断开时才尝试系统自动加入，最多三次。使用 AirportItlwm 的实际 BSD 接口，Wi-Fi 关闭或已恢复连接时退出。`wifi-rejoin-off` 禁用重连。未实现上游定向网络配置缓存和异常开机重连。用户态关闭零拷贝请求无法证明队列彻底排空。

`debug.xy32_pep_stage` 的 -1 表示未观察到对应路径，0 为睡眠回调，1 检查 MSFL，2 检查 _DSM 掩码，3 尝试进入，4 确认进入，5 确认退出。对照 `xy24_entered`、`xy24_exited`、`xy24_usb`、`phxs0ix_blockers` 和 `phxs0ix_s0i3_last_us`。固件握手本身不能证明 S0i3 驻留。浅睡关闭 OS_HINT 和三个电源域请求，深睡跟随 board/media/safe。没有替用户禁用系统睡眠。AX210 运行时开关仅在上游端口、总线、设备、D0、LTR 和 L1SS 核对后修改端点 Link Control，默认没有请求。未在远程无线会话试写。

## 调度、显示与维护

合入 R31 的 DRR 400/600 ms、电源采样、Cycles 启动环境和低开销 HDMI 等待。新增 sprint/eco 的电池 EPP 表、VCN 队列停滞采样。`/Users/Shared/gpu/xyctl status` 和 `video` 只读，其他命令见不带参数的帮助。策略请求由相应服务应用，写入请求不代表实载成功。显示头按 HDMI 1、DP 2、DP 3 分开，分别验证权限和启动参数。DP 不再使用固定时序兜底。没有现场端口确认时不放行硬件操作。多屏、DP 音频、DDC/CI 和 USB4 并发尚待实测。

## 构建和回退

在星耀工作根设置 `S=Xingyao/ports/Xingyao14/R32`，建立 `R32/tmp` 和 `R32/payload`，将 Lilu 1.7.3 源码放在 `R32/tmp/Lilu-master`，设置 `export TMPDIR="$PWD/R32/tmp"`。需要本机 R28 原件、MacKernelSDK、R21 FADT 及私有 SDC4203 EDID。顺序执行以下命令仅构建和检查，不触发睡眠或外屏上电。`seal.py` 同时备份并更新一次性登录审计分派器，R28 封存文件保持不变。

```bash
bash "$S/build.sh" R32
python3 -IB "$S/kernel.py" R32
python3 -IB "$S/panel.py" R32
python3 -IB "$S/runtime.py" R32
bash "$S/test.sh" R32
python3 -IB "$S/test-dp.py" R32
python3 -IB "$S/seal.py" R32
python3 -IB R32/install.py test
```

`R32/System.command install` 需本机授权。固定 10 项运行文件和两个 EFI 驱动，备份到 `/var/root/Xingyao-R32`。回读使用 `verify`，回退使用 `undo`。撤销 R28 前须先撤销 R32 和 R29。不热替换正在运行的服务或内核。下次自然登录后查看 `R28/tmp/next-boot.log` 和 `R32/audit.py` 的结果。检查旧版零拷贝保护、实际按键、超过两分钟熄屏后的指纹和密码回退、屏幕画面、睡醒后视频及无线。保留远程连接，不自动触发这些事件。

## 12 月 30 日更新

R32 已在 P916F 上完成安装、备份和 12 项回读，等待自然重启。兼容原机单独的同信道实验时，要求 `config.before-wifi149.plist` 精确匹配 R28，重新生成仅多一个 `-itlawdlnocoexmulti` 的预期配置，逐字节核对并通过 `ocvalidate`，不改写配置。新增 IODisplayWrangler 的 `kIOGeneralInterest` 被动通知。系统的 BSD 锁屏通知名称带 `sessionagent`。

R30 服务在旧内核下有一次自然熄屏 756 秒、PS/2 活动、亮屏、指纹命中和系统解锁的连续记录。命中后约 184 毫秒收到系统解锁通知。没有实屏画面证据，未发生系统深睡。该事件不计入 R32 内核验收。
