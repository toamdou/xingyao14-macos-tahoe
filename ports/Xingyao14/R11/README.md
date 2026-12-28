# 星耀 14 R11

P916F-HPT-R，Tahoe 26.7.6（25G5511c）。本目录提供增量源码与运行脚本，依赖原有 PhxAccel、用户态 GPU 插件及本机 EFI。保留 `MacBookPro16,2` 的身份结构，其他机器请用 OpenCorePkg 的 `macserial -m MacBookPro16,2 -n 1` 生成独立的序列号和 MLB，用 `uuidgen` 生成 SystemUUID，ROM 使用本机稳定的六字节网卡地址。不要复制他人身份。

* [双 NHI 移植](OpenUSB4/PHOENIX.md) 基于 [OpenUSB4 f038d2f](https://github.com/yuanshuai2017/OpenUSB4/tree/f038d2f)，保留 BSD-3-Clause 许可。启动验证只覆盖 OpenUSB4AMD 0.2.0，主动管理版独立构建。
* [S0i3](S0ix/) 对应 EC0、GPE 0x0B、_Q81。EC 初始化已确认，深睡驻留未测。
* [运行脚本](Runtime/) 适用于既有安装。Metal 3、ATNA40HQ01-0、2880×1800、HiDPI 120 Hz 已读回。零拷贝翻页递增，采样时故障和 GPU 挂起计数均为零。MSI 活跃且仍有回退。
* [配置生成](r11-profile.py) 依赖星耀已有驱动文件及正确的 NVRAM 布局。保留 ForbiddenItlwm 0.8.0、BTLEAdvFixup 0.9.15，启动参数为 `itlwm_he=1 -itlawdloff -itlawdlnollw -itlawdlnortgshare -itlwmnowpa3`。
