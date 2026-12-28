# Xingyao 14 R10.1 增量源码
R10 + 无界 6c87fb6。Hotfix/README.md 为使用说明。保留上游授权文件。未包含个人固件、EDID、OC、内核成品。prepare.py 在工作区根目录用同级 Xingyao14-780M-R10-public/runtime 生成 R10.1/Hotfix/runtime 中两项服务和 plist。修改后需重新生成 runtime.sha256。测试见 tests，service.py 参数为原 R10 zip。用自有 EDID 和 profile.py 生成 ICC。面板头文件用 R10 tools/make_panel.py 生成。面板使用 Lilu 1.7.3 和 MacKernelSDK。发布前复核上游许可证。
USB4 证据来自本机 SSDT24、SSDT27 以及 25G424 AppleThunderboltNHI 的 IOKitPersonalities_x86_64。GP19.NHI0 对应 GP11 和 XHC3.RHUB.PRT2，端口 1。NHI1 对应 GP12 和 XHC4.RHUB.PRT2，端口 2。U4PC 0x0F 不能证明 macOS 接手。原生两个匹配 15008086/8A008086 掩码 ff00ffff，类别 0880，不匹配 AMD 1668/1669 类别 0c0340。NHI.hpp 覆盖设备和 BAR 检查、能力解码，另有独立 Discovery.hpp 协议层，未实现隧道。参考 https://docs.kernel.org/admin-guide/thunderbolt.html
音频以 VoodooHDA-3.7.1-alpha/tranc 为输入，build-mac.sh 需 Xcode 和 MacKernelSDK。针对 E0051D05 的 ALC256 双声道音色与命名补丁。非 Nahimic，已交叉链接实验件，未做 macOS 内核加载与耳机切换验证。未改 S0i3、EC、风扇。控制中心暂为脚本菜单。

