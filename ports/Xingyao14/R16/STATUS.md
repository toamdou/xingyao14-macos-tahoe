# R16 已写入，待机主正常重启

2026-12-29。保留 config、NVRAM、ACPI、xyphx=74、-phxfbon、GOP 回退、原 PM/WS 顺序、三星桥、原 xywake、无线、USB4 和指纹。EFI 三个包、AuxKC 和 9 个运行目标已校验。AuxKC SHA256 1ced813d2974b99cf44972d54a5cae94d0edb87b975807f7ed563a7953be3e88。日志 install.log。Metal v67 单独安装，B78 显式路径 19 项及系统 5 项通过。无界 190221c 显示原版重编一致，依赖 luuumi-dev/nullarc e1bbe9d0bd872786c25cec5cfe0c41432ed5e4c7 的 iofam、re、phx_platform.h。星耀改版由 display-build.sh 和 pair.py 构建。

重启后登录并等保护期结束，从工作根目录执行 bash R16/postboot.sh。单独核对 WindowServer 实际映射、120/60、48 Hz 空闲与操作恢复、Gamma、亮度、媒体、自然睡醒、Wi-Fi 蓝牙、指纹与 USB4。继续 R15/Agent/TASKS.md。不要运行旧安装器或把旧 inventory 的归档当成当前 EFI。

回退须确认并 GUI 授权。在可用系统中从 R16 运行 bash System.command undo，恢复 13 项，再按需要 bash Metal.command undo。未自动重启。管理员备份 /var/root/Xingyao-R16/system 下保存 EFI.tar、runtime.tar、original.kc、changes/changes.plist 与编号原件。若无法启动，先用既有可启动恢复环境，按分区 UUID 和系统卷定位，离线恢复同组 EFI 三包、PhxAccel、原集合及运行文件，避免只换面板桥或覆盖其他系统分区。未做真实断电或无法启动恢复演练。
