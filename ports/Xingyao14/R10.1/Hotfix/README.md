# 星耀 R10.1 服务更新
仅适用本机已加速 R10、25G424。解压，进入目录运行 bash Install.command，成功后正常重启一次。若提示正在启动，等桌面稳定后再运行。不写 EFI、NVRAM、GPU 二进制。bash Restore-R10.command 回退三个脚本，重启。备份在 /Library/Application Support/Xingyao101。不要与旧菜单栏同时调参。
默认 balanced 接电稳定后 EPP 160，电池 208。保留低电量、手动 EPP 和 Fn 优先。内屏模式跳过外屏轮询。bash Options.command 菜单中 cool 接电 EPP 192，自动 GPU 策略限 1200 MHz，可能降低性能。original 使用原功耗策略。
Wi-Fi 默认 auto 在 balanced/cool 下关闭 awdl0，尊重旧 ctl/awdl 明确 on/off。speed 强制关闭，sharing 开启以恢复 AirDrop。会影响接力与点对点功能。未替换 ForbiddenItlwm。WiFi-Test.command 使用网络流量分开测上下行，Health.command 采集一分钟传感器与送显计数，均在桌面生成本地报告。计数不代表游戏 FPS。测试结果分享前请检查隐私。
启动时保持 SSE 送显，保留 Metal。发现 WindowServer 90 秒后再关一次。仅选 trial 并确认才在已登录后临时开启至多 90 秒，off 请求退出。若内核硬锁或调度停滞定时器不能保证生效。无持久启用，建议不试。启动保护逻辑沿用 R10。
Install ICC 添加当前用户参考配置，需到显示器手动选 Xingyao SDC4203 OLED - EDID SDR。基于 EDID 的估算，未校色，无 HDR/LUT，未识别显示器时可能无法选择。Remove ICC 移除。面板内核候选另存。
本版本仅通过离线验证，未测 macOS 实际温降、帧时间、网速。
## 版本说明
本轮不开发控制中心。原 R10.1 已安装者不用重装，独立试验使用 ZeroCopy-90s 包。本次 Hotfix 相对首版更新 WiFi-Test.command 和说明，不改已安装的服务。Wi-Fi 默认自动策略下接电时也优先关闭 AWDL，sharing 可恢复共享，效果需看本机吞吐和丢包。当前不替换无线固件。若已安装首版，直接运行新版压缩包里的 WiFi-Test.command 即可。
