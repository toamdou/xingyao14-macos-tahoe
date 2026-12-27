# Required & Recommended Kexts for AMD Phoenix/Hawk Point (RDNA 3)

This document lists the required and recommended third-party OpenCore kernel extensions (kexts) to boot macOS Tahoe 26 (Darwin 25) on AMD Ryzen 7040/8040 (Phoenix, Hawk Point) laptops and mini PCs with the nullarc graphics driver. The reference machine is a Firebat U6C (Ryzen 7 H 255); other machines are untested.

> [!IMPORTANT]
> To keep this repository focused and lightweight, third-party precompiled binaries are not bundled. Download official release builds directly from the upstream repositories listed below.

---

## 1. Core System Kexts (Mandatory)

| Kext | Purpose | Official Release Repository |
| :--- | :--- | :--- |
| **Lilu.kext** | Essential kernel patching engine required by all other kexts. | [acidanthera/Lilu](https://github.com/acidanthera/Lilu/releases) |
| **VirtualSMC.kext** | Emulates Apple SMC chip. Its `SMCBatteryManager` plugin gives the battery readout on laptops. | [acidanthera/VirtualSMC](https://github.com/acidanthera/VirtualSMC/releases) |
| **RestrictEvents.kext** | Blocks unwanted system events and enables Tahoe OTA/update compatibility (`revpatch=sbvmm`, `revcpu=0`). **Do NOT enable `revpatch=cpuname` on macOS Tahoe** — it triggers APFS `_apfs_vnop_verify` `SIGBUS` crashes in `AppleSystemInfo` after long uptime / S0i3 (Acidanthera #2575). | [acidanthera/RestrictEvents](https://github.com/acidanthera/RestrictEvents/releases) |
| **AMFIPass.kext** | Keeps apps that check AMFI working while the `amfi=0x80` boot-arg (needed to load nullarc into WindowServer) relaxes it; pair with `-amfipassbeta` on Tahoe. | [acidanthera/AMFIPass](https://github.com/acidanthera/AMFIPass/releases) |

---

## 2. Graphics & Power Drivers (This Project — Prebuilt Signed Artifacts Included)

| Kext / Bundle | Purpose | Staged Path in Repo (`scripts/macos/build-out/`) |
| :--- | :--- | :--- |
| **PhxBringup.kext** (Build 74, UUID `9FD7FD21`) | OpenCore EFI kext (`EFI/OC/Kexts/`, needs `phxdebug=1`). Loads GPU firmware via PSP, powers up GFX/VCN/MMHUB, runs MES scheduler, per-process GPUVM, GFX GL2 stale-IB fix (`debug.phx_gfx_acquire=3`), exact per-queue VMID isolation (`qUsed`), and GFXOFF-safe cached `gcFaultStat()`. | `scripts/macos/build-out/phxs0ix/PhxBringup.kext` (source: `scripts/macmini/PhxBringup_wujie14.cpp`) |
| **PhxAccel.kext** (UUID `60C0AB41`) | `/Library/Extensions` (rebuilt into AuxKC via `kinst.sh`). Provides `NMXAccel`, `PhxAMDFB` (4-head DCN 3.1.4 zero-copy, HiDPI `DSCL0`, `brightness-probe` 1:1 slider sync), and `PhxAGDC` display control. | `scripts/macos/build-out/ext-display/PhxAccel.kext` (source: `scripts/macmini/{phxfb,phxagdc,nvrm_accel}_wujie14.cpp`) |
| **PhxS0ix.kext** (v21.5.0, UUID `6EF7C702`) + **PhxCPPC.kext** (1.0.3, UUID `DC01E5A8`) | OpenCore EFI kexts for True Hardware S0i3 deep sleep, adaptive battery C2/CC6, battery cold-boot RSMU ALIB fix, and Zen 4 CPPC EPP scaling. | `scripts/macos/build-out/phxs0ix/PhxS0ix.kext` & `scripts/macos/build-out/phxcppc/PhxCPPC.kext` (`custom-efi/Kexts/PhxCPPC.kext`) |
| **NVMTLDriver.bundle** (`PhxNativeMetal` M0–M10B `v36`, UUID `44FBB1D7`, Zero Vulkan) | Clean-room native GFX11.0.3 Metal 3 driver (Geekbench 7 `31,304`, full `WindowServer`, M10A Unified Memory, M10B persistent `PhxMTLBinaryArchive` + MetalRT dynamic `[[intersection]]` callbacks + 32-bit `extended_limits` masks; Blender 4.5.18 Cycles MetalRT & SW-BVH bit-exact). Installed via `switch_metal_driver.sh --upgrade-ws`. | `scripts/macos/build-out/native-metal/NVMTLDriver.bundle` (source: `native-metal/`) |
| **WujieBar.app** (UUID `48096E1B`) + `phxcppcd.sh` | Native x86_64 menu-bar control center + root power/health daemon (zero-GFXOFF hang flight-recorder, 60s battery boot-burst boost, 90s boot canary awareness). | `apps/WujieBar/WujieBar.app` & `scripts/macos/phxcppcd.sh` (installer: `scripts/macos/install_wujiebar.sh`) |

> [!NOTE]
> **ACPI Path Compatibility (`SBRG` vs `LPC0`)**: The bundled `ACPI/SSDT-*.aml` files match MECHREVO WUJIE 14's AMI BIOS DSDT (`_SB.PCI0.SBRG`, `_SB.PLTF.C000..C00F`). On other Ryzen 7040/8040 laptops whose DSDT uses `_SB.PCI0.LPC0` (or already defines `HPET`/`ADP1`/`ALIB`), adapt the external paths in `SSDT-EC-USBX` / `SSDT-HPET-PS2K` / `SSDT-ADP1` / `SSDT-ALIB` to your own dumped DSDT rather than loading WUJIE 14's `.aml` verbatim. `SSDT-CPUR.aml` is intentionally disabled in `config.sanitized.plist` because Phoenix defines CPU objects in BIOS `SSDT2` and Dortania's B550/A520 `SSDT-CPUR.aml` hangs `LPC0` boards at PCI.

---

## 3. Audio, Input & Peripherals

| Kext | Purpose | Official Release Repository |
| :--- | :--- | :--- |
| **AppleALC.kext** | Audio codec layouts (`layout-id` in `DeviceProperties`). macOS Tahoe no longer ships `AppleHDA.kext`, so analog audio also needs it restored (for example with OpenCore Legacy Patcher); nullarc does not ship it. | [acidanthera/AppleALC](https://github.com/acidanthera/AppleALC/releases) |
| **VoodooI2C.kext** | I2C bus driver for modern laptop trackpads and touchscreens. | [VoodooI2C/VoodooI2C](https://github.com/VoodooI2C/VoodooI2C/releases) |
| **VoodooI2CHID.kext** | Satellite driver for I2C HID precision trackpads (multitouch gestures). | [VoodooI2C/VoodooI2C](https://github.com/VoodooI2C/VoodooI2C/releases) |
| **BrightnessKeys.kext** | Automatic handling of ACPI brightness keys (F-keys). | [acidanthera/BrightnessKeys](https://github.com/acidanthera/BrightnessKeys/releases) |
| **USBPorts.kext** | Custom codeless USB port map tailored for your motherboard controller. | Map using [USBToolBox](https://github.com/USBToolBox/tool) or CorpNewt's USBMap |

---

## 4. Networking (Hardware-Dependent)

| Kext | Target Hardware | Official Release Repository |
| :--- | :--- | :--- |
| **ForbiddenItlwm.kext** + **BTLEAdvFixup.kext** | **Recommended for Intel AX200 AirDrop & Instant Hotspot on macOS Tahoe** (`ForbiddenItlwm 0.7.0-beta.4+` + `BTLEAdvFixup 0.9.13+` with `BlueToolFixup.kext` + `IntelBluetoothFirmware.kext`, replacing `AirportItlwm`/`itlwm` and disabling `IntelBTPatcher` to avoid Lilu multiroute conflicts; fixes `beta.2` Intel LAR / stale-queue Wi-Fi dropouts). | [retropineaple/ForbiddenItlwm](https://github.com/retropineaple/ForbiddenItlwm/releases) |
| **AirportItlwm.kext** / **itlwm.kext** | Intel Wi-Fi cards (e.g. AX200 / AX210, legacy non-AWDL alternative). | [OpenIntelWireless/itlwm](https://github.com/OpenIntelWireless/itlwm/releases) |
| **IntelBluetoothFirmware.kext** + **IntelBTPatcher.kext** | Intel Bluetooth adapters. On Tahoe use a build with Tahoe support (2.5.1 or newer, e.g. [lshbluesky/IntelBluetoothFirmware](https://github.com/lshbluesky/IntelBluetoothFirmware/releases)) together with `BlueToolFixup.kext` from BrcmPatchRAM. | [OpenIntelWireless/IntelBluetoothFirmware](https://github.com/OpenIntelWireless/IntelBluetoothFirmware/releases) |
| **LucyRTL8125Ethernet.kext** | Realtek 2.5GbE Ethernet controllers. | [Mieze/LucyRTL8125Ethernet](https://github.com/Mieze/LucyRTL8125Ethernet/releases) |

---

## 5. Reference OpenCore Configuration

A clean reference configuration with dummy SMBIOS values is provided at:
👉 [`Sample.plist`](Sample.plist)

> [!WARNING]
> Before booting, generate your own unique SMBIOS identifiers (`SystemSerialNumber`, `MLB`, `SystemUUID`) using [GenSMBIOS](https://github.com/corpnewt/GenSMBIOS) with model `MacBookPro16,1`. Never use public or shared serial numbers.
