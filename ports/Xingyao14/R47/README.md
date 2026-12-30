# P916F-HPT-R R47

本机工作区增量构建，依赖 R35、R43、R44、R46 及 MacKernelSDK。先复制 R43 的 idle 到 R47，执行 idle.py，重新构建并签名，再执行 wake.py 和 services.py。package.py 需要已签名 R47 控制中心及旧版安装材料。保留原接管流程。部署后下次正常启动加载新驱动。

* EC0.THMM 使用本机 DSDT 定义的 ALIB 0x0c，按 FTVL、ACIN、DPTC 和 CLPC 选择。xy47_target 为方法参数，不代表固件已接受三个功率限制。禁止套用其他机器的 SMU 邮箱。
* KBC0 使用本机已观察的 IRQ1 路由，唤醒读取状态端口，不读取按键内容。GPIO0 和 GPIO8 继续使用已有保护。键盘灯只访问 HPT 的 KBBL，写前核对 ACPI 值，恢复前检查仍处于关闭档。参考 [STX 的 Rust 工具](https://github.com/dwdcth/mechrevo-xingyao14-linux-tweaks/tree/dd40f0f/tools/mechrevo-ctl)，两机 EC 版本不能互换。
* board 深睡申请 DCN 127 和 VCN 1，浅睡清零。保留 SSE、原始 resumeDisplay 和三星 AUX 首帧处理。完整断电后的三星冷训练尚未解决，不使用 BOE 参数。真实驻留和唤醒未验收。
* `/Users/Shared/gpu/` 中 `xy47-lamp-off` 跳过下次键盘灯熄灭，`xy47-domain-off` 在下次初始化策略时退到 3/0，`xy47-thermal-off` 请求恢复固件档位。`Local.command undo` 使用本机安装备份。
