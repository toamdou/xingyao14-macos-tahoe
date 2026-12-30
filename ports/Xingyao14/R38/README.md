# R38 本机指纹授权

FT9365 驱动接收系统的指纹匹配请求。普通管理员窗口由 SecurityAgent 决定是否提供生物识别。窗口没有提供指纹时，传感器不会收到相应请求。系统登录、安装器、Finder、浏览器和第三方应用各自决定可用的认证方式。

`LocalAuth.command` 仅支持清单固定的 R30、R33 至 R37 安装和回退。保留原始版本校验、权限、备份和回退顺序，旧包不能用于覆盖现役版本。先在用户会话核对清单，再通过本机终端 `sudo -k` 交给 PAM，管理员程序启动前再次校验。认证取消后直接结束。没有修改授权数据库、PAM、钥匙串或系统的远程会话限制。

本机部署到 R38 目录的是 `terminal.py` 和 `LocalAuth.command`。`route.py` 只更新已有 R37 维护入口，原件保存在 `R38/System.command.before`。`verify` 仅检查应用，无需提权。`install`、`undo` 在本机终端中发起，非终端 GUI 调用会打开一次终端。需要显式选择原 AppleScript 弹窗时可设置 `XY_SYSTEM_DIALOG=1`。`python3 -IB route.py undo` 还原入口。`test.py` 使用虚拟操作验证退出码和取消行为，拒绝非交互执行。以上均不会重启或触碰指纹服务。

本机 `R38/TouchID.command` 由 NativeTouchID 的 `Tools/FT9365/check.sh` 构建。自检结果与维护操作完全隔离，无法用自检得到管理员权限。
