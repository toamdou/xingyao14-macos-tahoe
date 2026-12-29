# R21 · 指纹重试与电池唤醒

本机增量，依赖 R20。指纹守护程序采用 NativeTouchID ft9365-port 34abd01。在 NativeTouchID-FT9365 中运行 `bash Tools/build-daemon-clang.sh ../R21/build`，本机签名 `codesign -fs - ../R21/build/ntidd`。Apply.command 仅适配已核对摘要的旧版服务，备份位置 `/var/root/Xingyao-R21`。服务正常退出后再启动，桥未接通时尝试重新启动系统生物识别服务。电池空闲睡眠从 1 分钟改到 15 分钟，保留 2 分钟熄屏及交流电策略。`bash Apply.command undo` 恢复。不能以 LAContext 的可用状态代替实际匹配结果。

TouchID.command 供本机终端交互，菜单使用系统 sudo 和已有 sudo_local。AppleScript 管理员弹框另走 Authorization Services，未全局替换授权规则。SSH、锁定状态和系统要求密码的场景不保证提供生物识别。

Wake.command 只在当前启动为 TPDD 增加第二唤醒 GPIO 8。`bash Wake.command undo` 或重启还原，回退 R21 前先撤销此项。不能据此推断 PS/2 键盘可以从整机睡眠唤醒。WakeAudit.command 只读检查。observe.swift 监听屏幕和整机电源通知，当前用户会话记录到 events.txt，不记录按键和指纹，`launchctl remove local.xingyao.r21observe` 停止。

观测到约 82 秒系统睡眠，软件空闲约 81.68 秒，S0i3 硬件驻留为零。USB3_0 与 USB3_1 全程阻塞。固件 XHC0/XHC1 的 _PS3 经 PPS3 只调用 M000 调试路径。XHC0 承载 FT9365，禁止 USB reset 或强制切断。EC 的 KBBL 读取用于 _Q11 通知，未证实可直接写入。上次 VCN 唤醒后环测试失败，保护标记阻止附加节电启动，零拷贝也因桌面保护退回 SSE。未清除这些标记。
