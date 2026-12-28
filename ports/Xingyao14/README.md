# 星耀 14 · Radeon 780M
基于上游 6c87fb6 的 H 255 移植。上游默认脚本仍面向无界 14。本目录为源码与差异记录，不含整机 EFI 和个人面板数据。

| 组件 | 状态 |
|---|---|
| [R11](R11/) | Tahoe 26.7.6 已启动，双 NHI 探测、显示识别、持续零拷贝与星耀 S0i3 适配。下方为历史版本。 |
| [R10 基线](Xingyao14-780M-R10-public/README.md) | 已进入 Metal 加速桌面，亮度可调。保留 NVRAM 写保护与 -phxfbon。 |
| [面板](R10.1/Drivers/Panel) | 最新反馈仍为 Unknown Display，未确认新版桥是否加载。需用自己的 EDID 运行基线 tools/make_panel.py。 |
| [零拷贝](R10.1/ZeroCopy) | 用户初试未见异常，默认仍关闭。仅供已安装 R10.1 的桌面手动测试。 |
| [USB4](R10.1/Drivers/USB4) | 系统仍无法识别。控制器前端和离线协议测试尚未打通硬件隧道。 |
| [音频](R10.1/Drivers/Audio) | ALC256 音色处理候选，未实机验证。 |
| [服务与无线](R10.1/Hotfix/README.md) | CPPC 与 AWDL 策略。温度、帧时间和网速改善待验证。 |

[详细范围](R10.1/STATUS.md) · [上游许可](../../LICENSE)

在此目录执行 R10.1/prepare.py 可从基线重建部分服务。公开版不含 ICC，使用 R10.1/Drivers/Panel/profile.py 从个人 EDID 本地生成。不要将生成物提交到仓库。
