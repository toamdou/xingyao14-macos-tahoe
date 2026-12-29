# R18 · P916F

R17 Idle 7E490B0E 已实载。R18 安装后磁盘 AuxKC 5378f145b3fe9ab333c3ee6414bab3082b0021ca28d3b313d8f71560133d38f4，下一次正常启动应加载 EB116903。先等启动保护期结束，再从星耀工作目录执行 bash R18/verify.sh。新内核限制 XY Gamma 输入为 3×256 单调有界 16 位表，复用原 setGammaTable。电源任务启动后自动短测并还原，成功条件为 active=1 bypass=0 mode=2 后恢复线性。若已存在原生曲线则跳过测试。控制中心的提亮暗部是手动可选的 0.96 指数，不替换 ICC。未证明夜览自动同步。

实测持续零拷贝开启时驱动自动 120→48→120，drops 6→7、snaps 0→1，翻页 4021 无 fault。控制中心用模拟写入和真实 sysctl 读回验证请求状态。电源 64/3/1 仅 AX210/GPP6、HUBP blank + 显示空闲、VCN 断电，保留 GPE 2048、GPIO 1、面板时钟和原 xywake。睡醒由 /Users/Shared/gpu/r18-wake.txt 记录，需结合驻留增量确认，尚未自然睡醒。D3hot 涉及联网，失败时需本机回退。

AV1 新进程先 VTCopyVideoEncoderList 后可完成 4K 30 包编码、独立进程 30 帧硬解。直接创建仍为 -12908 和 AppleAVD -12911。无全局注入。sample.m 引用 R17/VTAV1.h，输出到私有 frames/。源码归档不含二进制、面板数据、EFI 标识、系统日志和原始备份。

回退须确认。先从工作根目录 bash R18/System.command undo，备份在 /var/root/Xingyao-R18，再按需回退 R17、R16。R18/swap.py 从根目录交换控制中心版本，先检查两端 UUID，R18/before.app 保留原副本。切勿单独更换显示桥或 AuxKC。
