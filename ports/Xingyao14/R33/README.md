# R33 睡醒重连和自然登录回归

本机在 R32 的基础上只替换 `xywake` 和 `xy-wifi-wake`。R32 原包仍按原哈希封存，EFI 没有二次修改。R33 先核对 R32 的安装后状态和设备保护，再备份到 `/var/root/Xingyao-R33/wake`。`R33/pair.py verify` 核对当前文件，`R33/audit.py` 另查加载版本。撤销必须按 R33、R32 顺序，在本机分别执行 `bash Local.command undo` 和 `bash System.command undo`。

## 无线

在星耀工作根建立 `R33/tmp`，设置 `S=Xingyao/ports/Xingyao14/R33`。在已有 R32 生成目录上依次执行 `python3 -IB "$S/network.py"`、`python3 -IB "$S/test-network.py"`、`python3 -IB "$S/pack.py"` 和 `python3 -IB R33/pair.py test`。仅在尚未安装 R33 时执行打包。使用 R33 目录的 `Local.command` 安装。

睡前通过 AirportItlwm 仅选择原已关联的接口，子进程异步尝试保留 CoreWiFi 当前配置对象。配置不落盘，不记录网络名或凭据。睡眠撤销或新一轮睡眠会取消旧任务。唤醒后先给系统 1.5 秒自恢复时间，第一轮尝试原网络，其后由系统自动选择。配置来不及取得时退回通用自动加入。已联网、无线关闭、父进程退出、`wifi-rejoin-off` 存在均停止尝试。不会切断当前 SSH 或主动关闭再打开无线。`profile.m` 仅测试当前网络是否有可用的内存对象，`test-network.py` 用模拟对象验证 8 种情况。真实睡醒、网络变更和异常启动恢复仍需验证。

## 诊断

- `events.py` 汇总自然熄屏时长、误报次数及命中到登录窗口解锁的时间差。时间相关性不能排除其他同时使用的认证方式。
- `panel.py` 核对四通道 DPCD、OTG 和 AUX 亮度。熄屏或启动保护期间跳过主动采样。物理画面仍需现场核对。
- `helpers.py` 只读扫描当前用户的 Safari GPU、编解码及图标服务。识别无界旧包、星耀事务备份路径和 inode 变化。显式 `--refresh-stale` 会在空闲检查后向仍映射旧文件的助手请求退出，可能中断网页或播放。自动检查从不传此参数。
- `video.py 10` 按需观察十秒。显示格式、位深、分辨率、提交速率和队列停滞，不把提交次数当成实际帧率。`--codecs` 运行合成 4K 测试，要求六种编解码活动全部出现。
- `vp9.py` 生成 1080p 色条并逐帧比较 NV12 和 P010 两个平面的全部有效字节。`R33/tmp/ffmpeg` 来自 PyPI `imageio-ffmpeg 0.6.0` 的 Intel macOS wheel，已核对包和可执行文件摘要。仅在工作目录使用，未安装到系统。

`prepare.py` 扩展本机已有的一次性登录审计。启动保护通过并确认实载版本后运行 `after.py --run`，输出保存在本机 `R28/tmp/next-boot.log`。出现内核不匹配、故障计数、熄屏、温度过高或电量不足时停止。没有自动重启、锁屏或发起睡眠。

旧内核下已验证 H.264、HEVC、AV1 各 30 帧 4K 硬编硬解，六阶段各增加 32 次提交。VP9 8 位和 10 位各 30 帧硬解与软件参考完全一致。10 位测试不涵盖 HDR 映射。新版内核需要重新验收。
