# Xingyao 14 · Ryzen 7 H 255 · Radeon 780M

[中文](README.md) · [R13 sources](ports/Xingyao14/R13/) · [Phoenix USB4](https://github.com/toamdou/OpenUSB4-Xingyao14-R7H255)

The target is the P916F-HPT-R with GPU `1002:1900`, SDC4203 OLED, AX210 and ALC256 running Tahoe 26.7.6 `25G5511c`. R12 is the last verified desktop boot. It runs Native Metal v57 with HiDPI near 120 Hz and registers both USB4 network controllers. Long idle wake, Bluetooth scan restarts and dock removal remain under investigation.

R13 ports PhxS0ix 22.1 and Build 77 from [Wujie 5fc2e5b](https://github.com/lhdswl/mechrevo-wujie14-macos-tahoe/tree/5fc2e5b64d379fb09a1ce8948f9632d77f85582c). It validates this board's FADT, keeps its own EC and panel settings and exposes optional dynamic CPU and GPU policies. Offline tests passed. Hardware validation is pending. Use the board-specific incremental tools with a matching R12 system and a separate bootable recovery copy.

[Archived Wujie documentation](README-Wujie14-EN.md) · [License](LICENSE) · [Notices](NOTICE)
