# 星耀 14 对照无界功能清单

按用户最新优先级，先完成 README 和提交中能在本机验证的功能。外屏依赖项单列，其他模块独立推进。基准 ecebbb5，原仓库整理后共 14 个提交。README 版本表仍写 v69、B84、22.4、8 槽，应逐项核实源代码、产物和实载。已完成分组安装，待重启核对实载。

| 来源 | 在星耀上的检查重点 | 目前证据和下一项 |
|---|---|---|
| 9656453、README §1 | 原生 Metal、MPS、Vision、MetalRT、Metal 3.2、二进制归档 | extra-metal.sh 通过 M12F 非 live、M15A、M15B quick、M16，仍需系统切换后 Vision 实时 OCR、Blender 与真实应用 |
| 8cdd5de | v68、Gamma v2、启动验收 | 保留三星 LUT、线性旁路与原接管，重启后测夜览、ICC、DRR、HiDPI、锁屏、窗口合成及连续翻页 |
| 3ddd649、a05a671 | B84 连续内存退避、v69 IOSurface、v70 ImageIO/VFX | v77 独立进程覆盖，须对照桌面内存、白屏和系统进程缓存错误 |
| 31b0b5b、1511cfe、3da0f23 | B85、v71–72、CLPC、400ms DRR、Zen 4 | 电池 180/152，插电 1500us 和电池 4000us，保留 H255 门禁；待实载验证 deferred TLB、GFXOFF、温度、响应及电池 A/B |
| ad1eb7e | v73、虚拟 E 核、WujieBar 温和后台策略、NHI1 | 选核按实测 CPPC，另测应用优先级复原。ports.py 只读确认 XHC0/1/3/4 与 NHI0/1 并存；不得将 raw_metrics[10] 仅凭名称归给 XHC1，也不能直接推定本机 NHI1 是根因 |
| d30fc9f | v74、VCN 16 槽 | 映射及释放通过。待新驱动 H264/HEVC、VP9 解码、AV1、P010、HDR 元数据、多路并发、Safari、睡醒和丢 fence 检查 |
| f256130、8bbb574、650afcc | v75–77 内存复用、MSAA、回调顺序、命令合并 | v67–77 共 45 项通过，仍需系统级和长时间回归 |
| 8234cd8 | v78 同 BPE、StageSnapPool、FastDrawTag、动态调频 | 独立进程 4 项通过。电池动态突发 1500 MHz，race-max 解除上限，仍保留温控门禁。控制中心 e552a33 |
| ecebbb5 | v79 WindowServer 合成和堆复用 | 8 轮合成复现、384 次交替绘制、回写、GPU 健康检查通过。锁屏白屏仍待实屏验证 |
| 星耀输入 | GPIO 0、PS/2、TPDD | 电源键 96 组和显示恢复 12 组策略测试通过。wake-trace.py 只关联本次启动事件，不判定画面内容 |
| README §4 | S0i3、CC6、RTC、睡醒 | 分开记录 PMC 驻留、MSFL、USB/USB4、触控板键盘、AX210 和 VCN。无新睡眠样本，保留 64/3/0 保护 |
| README 外设、工具 | Wi-Fi、蓝牙、AirDrop、个人热点、音频、输入延迟、诊断与回退 | 实载 ForbiddenItlwm 0.8.0、BTLEAdvFixup 0.9.15、BlueToolFixup 2.7.2、XHCILagFix 0.1.0、OpenUSB4 0.12.0。保留 AX210、ALC256、FT9365；核对开机加速与 90 秒保护、故障记录、熔断、系统信息稳定性。禁止照搬无界声卡及 EC |
| 后置实物 | HDMI、USB-C DP、多屏 | 留存 EDID、SCDC 和音频离线测试；有设备再做 HPD、链路、音频、扩展镜像、热插拔和睡醒。保持 USB4 数据，其他项目独立验收 |

系统文件切换后、内核仍为 B82 时的复测。Vision --live 三轮通过，OCR 3/3。codecs.py 对 H264、HEVC、AV1 各完成 4K 30 帧硬编硬解，VCN 每阶段增加 32 次提交。R19 的 makeframes 同样链接进程内发现对象后连续五次通过。第三方宿主和重启后组合另验。postboot.py 的 --prepare 仅用于准备下一次用户登录的单次只读实载审计，依赖私有安装目录，当前机器已经准备。
