# P916F-HPT-R R24 待机握手候选

本机 R17 的 setPowerState 在睡眠类型 7 时只支持 ECS3。本机 SSDT16 中 Microsoft Modern Standby UUID 的 revision 0 返回 F9 01，函数 7/8 设置和清除 EC0.MSFL。8 还可能通知 GPP5.DEV0。PEP 的 _STA 取决于 M045 的系统识别，当前设备树未列出 PEP。通过 EC 设备请求绝对 AML 路径，实际可达性待实机确认。没有替换 _OSI。只有 _Q11、KBBL、MSFL 和功能位均符合预期才尝试进入，尝试过进入就配对退出。失败停用后续尝试。debug.xy24_pep=0 可禁止后续进入。

DSDT _Q11 根据 KBBL 的 0/1/2 发出 20/21/22 通知。GKBT/SKBT 访问不同的 16 位 KBST。未写亮度或计时字段。debug.xy24_kb 仅读当前档位。-1 表示未知或未执行。USB PMCSR 的 10000 代表未知。D3 是 PCI 状态，单独不能证明硬件驻留。参照 Linux drivers/platform/x86/amd/pmc/pmc.c 的 Pink Sardine 位表和 drivers/platform/x86/huawei-wmi.c 的 GLIV/SLIV，后者本机缺失。

patch.py 在私有 R17/S0ix 副本上生成源码，需现役工具链、本机签名和匹配的 UUID。Install.command 仅更新 EFI 的 XY74Idle，依赖 R16 校验及回退工具。本机记录器另行编译并替换 R23 的 observe 和源码，原文件和清单在 R24/before。Undo.command 供该现场恢复。执行 python3 -IB R24/audit.py 汇总自然睡醒。需验证新 UUID、进入退出 1/1、正驻留时间、USB 阻塞和物理灯光。未验证实机睡醒或回退。
