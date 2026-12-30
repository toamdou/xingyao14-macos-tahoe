# 星耀 14 当前源码

[安装与下载](../../README.md) · [历史版本快照](https://github.com/toamdou/xingyao14-macos-tahoe/tree/ac623e267c664e3549c7b68c72be97df43f03e27/ports/Xingyao14)

`Current/R28/src` 保留 PhxAccel 和早期唤醒源码。`Current/R44/src/button`、`Current/R47/idle` 和 `Current/R48/panel` 包含电源键、睡眠和面板代码。面板源码需要从匹配的本机 SDC4203 EDID 生成 panel-edid.hpp。`Current/runtime` 和 `Current/LaunchDaemons` 是总包的服务实现。

`Current/R48/bringup` 对应当前实载 C6D95BFA，配套 R48 运行脚本。B85 的上游基础见 [ecebbb5](https://github.com/lhdswl/mechrevo-wujie14-macos-tahoe/tree/ecebbb5/scripts/macmini)。`R38` 是旧维护包授权路径的源码记录，当前安装请用仓库根目录或发行包入口。源码目录需要外部 SDK 和上游依赖，不保证逐字节复现发行包。
