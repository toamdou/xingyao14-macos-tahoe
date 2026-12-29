# Xingyao 14 · Ryzen 7 H 255 · Radeon 780M

[中文](README.md) · [R14 sources](ports/Xingyao14/R14/) · [Phoenix USB4](https://github.com/toamdou/OpenUSB4-Xingyao14-R7H255)

The target is the P916F-HPT-R with GPU `1002:1900`, SDC4203 OLED, AX210 and ALC256 running Tahoe 26.7.6 `25G5511c`. R12 ran Native Metal v57 with HiDPI near 120 Hz and registered both USB4 network controllers. Long idle wake, Bluetooth scan restarts and dock removal remain under investigation.

R14 stages PhxS0ix 22.2.1, Build 78, Native Metal v60, the SDC4203 bridge and VCN codec bundles from [Wujie d20ee21](https://github.com/lhdswl/mechrevo-wujie14-macos-tahoe/tree/d20ee21b058b013347272bbdc51ecb50bfa772d3). R14 requires matching R13 files. Opening a PhxBringup client before checking power controls restored WindowServer Metal acceleration on the second boot. The panel still ran at 60 Hz without EDID. A separate fix updates both halves of the accelerator UUID in the panel bridge's runtime comparison. Panel identification, brightness, frame pacing and wake tests are pending. Hardware decoding of 36 frames per codec (H.264, HEVC, VP9, AV1) passed on the earlier R12 session.

[Archived Wujie documentation](README-Wujie14-EN.md) · [License](LICENSE) · [Notices](NOTICE)
