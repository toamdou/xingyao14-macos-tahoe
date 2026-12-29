# R28 星耀 14 P916F-HPT-R 候选源码

基于 [无界 650afcc](https://github.com/lhdswl/mechrevo-wujie14-macos-tahoe/commit/650afcc064744a8c124177919dbee8d5d17a148b)。本目录提供专机差异和测试源码。需要本机基线和私有构建目录才能组合，不能直接安装。未发布 EFI、固件、面板数据、身份、二进制、日志和授权材料。

* 对上游 scripts/macmini/phxs0ix/PhxS0ix.cpp、scripts/macmini/phxfb_wujie14.cpp 分别在所在目录用 `patch -p1` 应用 idle.patch、display.patch。继续使用 P916F.h、XNG0001 绑定、原有接管及停用逻辑。control.patch 适用于星耀现役 r20-policy.py。三份补丁回放已逐字节核对。
* runtime.py 合并星耀本地服务，依赖 baseline、payload、只读 selector 30 导出。保留 90 秒保护，按实际 16 线程能力动态选核。自动模式在电池上默认 7+1，节能模式 6+2，接电时恢复全核。控制中心配套提交 6cb6964。
* hdmi.py 从本机已适配 hdmid.sh 和 hdmimode.py 生成独立 HDMI 候选。固件路径、HPD、音频和实屏需分别验收。未通过板级验证时维持关闭。test-hdmi.py 使用合成 EDID 和本机计划模板。
* `bash test-policy.sh`、`bash test-gpu.sh` 使用模拟输入，test-apply.sh 还需要生成的调度守护脚本。dryrun.py 使用本机 payload/base.py 在临时目录演练回退。audit.py 依赖本机 upgrade.py 和配套清单，仅用于重启后实载验收。
* 实机 B82 独立进程加载 v77，v67–77 共 45 项通过。media.sh 通过 NV12/P010 布局、LRU、真实 IOSurface 映射与释放，未提交视频帧。旧系统 AV1 30 帧硬件编解码作为对照。新系统级驱动、睡眠驻留、锁屏、外屏及能耗尚待验证。
