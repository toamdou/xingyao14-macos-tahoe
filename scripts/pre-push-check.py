#!/usr/bin/env python3
"""Fast local pre-push & pre-deploy hard gate for nullarc-wujie14.

Inspired by UniXNU/UniXNU-fuxi's scripts/pre-push-check.py:
  1. porting.toml & evidence/ integrity: validates all subsystem paths, evidence files,
     and codesign on staged kext/bundle artifacts.
  2. OpenCore config.sanitized.plist structural invariants:
     - plutil/plistlib clean parse & SMBIOS redaction (zero real serials/UUIDs/ROM)
     - SSDT-CPUR.aml disabled; IntelBTPatcher.kext disabled
     - revpatch=sbvmm (NEVER revpatch=cpuname)
     - VoodooInput.kext ordered BEFORE VoodooI2C.kext and VoodooI2CHID.kext
  3. All scripts/**/*.sh: bash -n syntax check + zero unbraced $VAR adjacent to non-ASCII/CJK chars
     (prevents macOS Bash 3.2 `set -u` unbound variable crashes on CJK punctuation).
  4. All scripts/**/*.py: py_compile syntax check.
  5. Host C/C++ ASan+UBSan unit tests (`make -C native-metal test-unit test-air-parse`) — zero skipped failures.
  6. Bundle hygiene (native-metal/build & scripts/macos/build-out/native-metal):
     - x86_64 architecture + LC_BUILD_VERSION minos 15.0 (NEVER 27.*)
     - ZERO Vulkan / RADV / LLVM / translator linkage (otool -L)
     - Exact exported ObjC principal class symbols (nm -gU)
     - codesign --verify --strict
     - Staged build-out UUID matches native-metal/build UUID
  7. Optional --hw mode: runs live hardware stress & release gates directly against staged bundle
     (test_minimize_stress in PWS + no-PWS modes, M9, M10A, M10B, verify_native_metal_release.sh --full --staged).
"""
import argparse
import json
import os
from pathlib import Path
import plistlib
import py_compile
import re
import subprocess
import sys

REPO_ROOT = Path(__file__).resolve().parents[1]
NM_DIR = REPO_ROOT / "native-metal"

CJK_UNBRACED_VAR_RE = re.compile(r"\$[A-Za-z_][A-Za-z0-9_]*[^\x00-\x7f]")
FORBIDDEN_LIBS_RE = re.compile(r"(libvulkan|libLLVM|libnvmtl_translate|radv|mesa)", re.IGNORECASE)


class GateFailure(RuntimeError):
    pass


def step(msg: str) -> None:
    print(f"\n==> {msg}", flush=True)


def run_cmd(cmd, cwd=None, env=None, capture=True) -> str:
    res = subprocess.run(
        [str(c) for c in cmd],
        cwd=str(cwd) if cwd else None,
        env=env,
        text=True,
        capture_output=capture,
    )
    if res.returncode != 0:
        out = ((res.stdout or "") + (res.stderr or "")) if capture else ""
        raise GateFailure(
            f"Command failed (rc={res.returncode}): {' '.join(map(str, cmd))}\n{out[-3000:]}"
        )
    return res.stdout if capture else ""


def check_porting_record() -> None:
    step("1. porting.toml & evidence/ integrity (UniXNU-fuxi style)")
    porting = REPO_ROOT / "porting.toml"
    if not porting.is_file():
        raise GateFailure("Missing porting.toml at repo root")
    text = porting.read_text(encoding="utf-8")
    if "schema_version = 1" not in text:
        raise GateFailure("porting.toml missing schema_version = 1")
    areas = re.findall(r'^id\s*=\s*"([^"]+)"', text, flags=re.M)
    required_areas = {
        "metal-driver", "kernel-gpuvm", "display-dcn",
        "vcn-codecs", "s0i3-sleep", "power-cppc", "efi-peripherals",
    }
    missing_areas = required_areas - set(areas)
    if missing_areas:
        raise GateFailure(f"porting.toml missing required areas: {sorted(missing_areas)}")

    # Verify all quoted paths in paths=[...], staged_bundle="...", and reference="..."
    path_refs = []
    for block in re.findall(r'paths\s*=\s*\[(.*?)\]', text, flags=re.S):
        path_refs.extend(re.findall(r'"([^"]+)"', block))
    staged_bundles = re.findall(r'^staged_bundle\s*=\s*"([^"]+)"', text, flags=re.M)
    ev_refs = re.findall(r'^reference\s*=\s*"([^"]+)"', text, flags=re.M)

    for rel in path_refs + staged_bundles + ev_refs:
        full = REPO_ROOT / rel
        if not full.exists():
            raise GateFailure(f"porting.toml references missing path: {rel}")

    for rel in staged_bundles:
        run_cmd(["codesign", "--verify", "--strict", REPO_ROOT / rel])

    ev_dir = REPO_ROOT / "evidence"
    ev_json_count = 0
    if ev_dir.is_dir():
        for jf in sorted(ev_dir.glob("*.json")):
            try:
                json.loads(jf.read_text(encoding="utf-8"))
            except Exception as exc:
                raise GateFailure(f"Invalid JSON in {jf.relative_to(REPO_ROOT)}: {exc}") from exc
            ev_json_count += 1
    if ev_json_count == 0:
        raise GateFailure("evidence/ must contain at least one verified JSON snapshot")
    print(
        f"  [PASS] porting.toml ({len(areas)} areas, {len(path_refs)} paths, "
        f"{len(staged_bundles)} signed bundles) & {ev_json_count} evidence JSON file(s)"
    )


def check_efi_invariants() -> None:
    step("2. OpenCore config.sanitized.plist structural & safety invariants")
    cfg_path = REPO_ROOT / "scripts" / "macos" / "custom-efi" / "config.sanitized.plist"
    if not cfg_path.is_file():
        raise GateFailure(f"Missing {cfg_path}")
    run_cmd(["plutil", "-lint", cfg_path])
    cfg = plistlib.loads(cfg_path.read_bytes())

    # ACPI invariants
    for a in cfg.get("ACPI", {}).get("Add", []):
        if a.get("Path") == "SSDT-CPUR.aml" and a.get("Enabled"):
            raise GateFailure("SSDT-CPUR.aml MUST remain Enabled=False on Phoenix 7840HS")

    # Kernel kext ordering & safety invariants
    kexts = cfg.get("Kernel", {}).get("Add", [])
    idx_voodoo_in = None
    idx_voodoo_i2c = None
    idx_voodoo_hid = None
    for i, k in enumerate(kexts):
        bp = k.get("BundlePath", "")
        en = bool(k.get("Enabled"))
        if bp == "IntelBTPatcher.kext" and en:
            raise GateFailure("IntelBTPatcher.kext MUST remain Enabled=False (conflicts with BTLEAdvFixup/BlueToolFixup)")
        if bp == "VoodooI2C.kext/Contents/PlugIns/VoodooInput.kext" and en:
            idx_voodoo_in = i
        elif bp == "VoodooI2C.kext" and en:
            idx_voodoo_i2c = i
        elif bp == "VoodooI2CHID.kext" and en:
            idx_voodoo_hid = i

    if idx_voodoo_in is None or idx_voodoo_i2c is None or idx_voodoo_hid is None:
        raise GateFailure(
            f"Missing enabled VoodooI2C stack entries: in={idx_voodoo_in} i2c={idx_voodoo_i2c} hid={idx_voodoo_hid}"
        )
    if not (idx_voodoo_in < idx_voodoo_i2c < idx_voodoo_hid):
        raise GateFailure(
            f"VoodooInput.kext (#{idx_voodoo_in}) MUST precede VoodooI2C.kext (#{idx_voodoo_i2c}) "
            f"and VoodooI2CHID.kext (#{idx_voodoo_hid})"
        )

    # boot-args invariants
    nv = cfg.get("NVRAM", {}).get("Add", {}).get("7C436110-AB2A-4BBB-A880-FE41995C9F82", {})
    boot_args = nv.get("boot-args", "")
    if "revpatch=sbvmm" not in boot_args:
        raise GateFailure("config.sanitized.plist boot-args missing revpatch=sbvmm")
    if "revpatch=cpuname" in boot_args:
        raise GateFailure("config.sanitized.plist boot-args MUST NOT contain revpatch=cpuname (Tahoe SIGBUS)")

    # SMBIOS redaction invariants
    generic = cfg.get("PlatformInfo", {}).get("Generic", {})
    if generic.get("MLB") != "REDACTED-MLB-17CHARS":
        raise GateFailure("config.sanitized.plist MLB is not redacted")
    if not str(generic.get("SystemSerialNumber", "")).startswith("REDACTED-"):
        raise GateFailure("config.sanitized.plist SystemSerialNumber is not redacted")
    if generic.get("SystemUUID") != "00000000-0000-0000-0000-000000000000":
        raise GateFailure("config.sanitized.plist SystemUUID is not zero-redacted")
    if generic.get("ROM") != b"\x00\x00\x00\x00\x00\x00":
        raise GateFailure("config.sanitized.plist ROM is not zero-redacted")

    print(
        f"  [PASS] config.sanitized.plist (VoodooInput #{idx_voodoo_in} < VoodooI2C #{idx_voodoo_i2c} < "
        f"VoodooI2CHID #{idx_voodoo_hid}, SSDT-CPUR=off, IntelBTPatcher=off, revpatch=sbvmm, SMBIOS redacted)"
    )


def check_shell_scripts() -> None:
    step("3. Shell scripts: bash -n syntax + zero unbraced $VAR adjacent to non-ASCII/CJK")
    sh_files = sorted(
        p for p in (REPO_ROOT / "scripts").rglob("*.sh")
        if "build-out" not in p.parts
    )
    if not sh_files:
        raise GateFailure("No shell scripts found under scripts/")
    bad_cjk = []
    for p in sh_files:
        run_cmd(["bash", "-n", p])
        text = p.read_text(encoding="utf-8", errors="replace")
        for lineno, line in enumerate(text.splitlines(), 1):
            stripped = line.lstrip()
            if stripped.startswith("#"):
                continue
            for m in CJK_UNBRACED_VAR_RE.finditer(line):
                bad_cjk.append(f"{p.relative_to(REPO_ROOT)}:{lineno}: {m.group(0)!r}")
    if bad_cjk:
        raise GateFailure(
            "Found unbraced $VAR adjacent to non-ASCII/CJK characters (breaks macOS Bash 3.2 set -u):\n  "
            + "\n  ".join(bad_cjk)
        )
    print(f"  [PASS] {len(sh_files)} shell scripts passed bash -n and CJK-var hygiene")


def check_python_scripts() -> None:
    step("4. Python scripts: py_compile syntax check")
    py_files = sorted(
        p for p in (REPO_ROOT / "scripts").rglob("*.py")
        if "build-out" not in p.parts
    )
    for p in py_files:
        try:
            py_compile.compile(str(p), doraise=True)
        except py_compile.PyCompileError as exc:
            raise GateFailure(f"Python syntax error in {p}: {exc}") from exc
    print(f"  [PASS] {len(py_files)} python scripts compiled cleanly")


def check_unit_tests() -> None:
    step("5. Host C/C++ ASan+UBSan unit tests (test-unit + test-air-parse)")
    run_cmd(["make", "-C", NM_DIR, "-j8", "test-unit", "test-air-parse"])
    print("  [PASS] test_va_alloc, test_pm4_unit, test_gfx_pm4_unit, test_planner_unit, test_slab_unit, test_air_parse")


def _verify_one_bundle(bundle: Path, expected_cls: str, expected_exe: str) -> str:
    if bundle.is_symlink() or not bundle.is_dir():
        raise GateFailure(f"Bundle missing or symlink: {bundle}")
    binary = bundle / "Contents" / "MacOS" / expected_exe
    plist = bundle / "Contents" / "Info.plist"
    if binary.is_symlink() or not binary.is_file():
        raise GateFailure(f"Binary missing or symlink: {binary}")
    if plist.is_symlink() or not plist.is_file():
        raise GateFailure(f"Info.plist missing or symlink: {plist}")

    pc = run_cmd(["/usr/libexec/PlistBuddy", "-c", "Print :NSPrincipalClass", plist]).strip()
    exe = run_cmd(["/usr/libexec/PlistBuddy", "-c", "Print :CFBundleExecutable", plist]).strip()
    if pc != expected_cls or exe != expected_exe:
        raise GateFailure(f"Plist mismatch in {plist}: pc={pc!r} exe={exe!r}")

    bv = run_cmd(["otool", "-l", binary])
    if not re.search(r"cmd LC_BUILD_VERSION[\s\S]{0,160}minos 15\.0", bv):
        raise GateFailure(f"Binary {binary} does not target minos 15.0")

    libs = run_cmd(["otool", "-L", binary])
    if FORBIDDEN_LIBS_RE.search(libs):
        raise GateFailure(f"Forbidden library dependency in {binary}:\n{libs}")

    run_cmd(["codesign", "--verify", "--strict", bundle])

    syms_raw = run_cmd(["nm", "-gU", binary])
    syms = sorted(
        parts[2] for line in syms_raw.splitlines()
        if len((parts := line.split())) >= 3
    )
    expected_syms = sorted([
        f"_OBJC_CLASS_$_{expected_cls}",
        f"_OBJC_METACLASS_$_{expected_cls}",
    ])
    if syms != expected_syms:
        raise GateFailure(f"Unexpected exported symbols in {binary}: {syms} != {expected_syms}")

    uuid_out = run_cmd(["dwarfdump", "--uuid", binary])
    m = re.search(r"UUID:\s+([0-9A-Fa-f-]+)\s+\(x86_64\)", uuid_out)
    if not m:
        raise GateFailure(f"Binary {binary} is not x86_64 or missing UUID:\n{uuid_out}")
    return m.group(1)


def check_bundles() -> None:
    step("6. Metal bundle hygiene (minos 15.0, x86_64, zero-Vulkan, symbols, codesign, UUID sync)")
    build_nv = NM_DIR / "build" / "NVMTLDriver.bundle"
    build_phx = NM_DIR / "build" / "PhxNativeMTLDriver.bundle"
    stage_nv = REPO_ROOT / "scripts" / "macos" / "build-out" / "native-metal" / "NVMTLDriver.bundle"

    u_phx = _verify_one_bundle(build_phx, "PhxMTLDevice", "PhxNativeMTLDriver")
    u_nv = _verify_one_bundle(build_nv, "NVMTLDevice", "NVMTLDriver")
    u_stage = _verify_one_bundle(stage_nv, "NVMTLDevice", "NVMTLDriver")
    if u_nv != u_stage:
        raise GateFailure(
            f"Staged bundle UUID mismatch: build={u_nv} vs scripts/macos/build-out={u_stage} "
            "(sync build/NVMTLDriver.bundle -> scripts/macos/build-out/native-metal/)"
        )
    print(f"  [PASS] PhxNativeMTLDriver.bundle UUID={u_phx}")
    print(f"  [PASS] NVMTLDriver.bundle (build == staged) UUID={u_nv}")


def check_hw_gates() -> None:
    step("7. Live hardware stress & 4-gate staged release verification")
    staged = NM_DIR / "build" / "PhxNativeMTLDriver.bundle"
    run_cmd(["make", "-C", NM_DIR, "-j8", "test-minimize-stress", "test-m9", "test-m10a", "test-m10b", "test-m11a", "test-m11b"])

    for no_pws in ("0", "1"):
        env = dict(os.environ)
        env["PHX_GFX_FLUSH_NO_PWS"] = no_pws
        out = run_cmd([NM_DIR / "build" / "test_minimize_stress", staged, "160"], env=env)
        for line in out.splitlines():
            if line.startswith("[test_minimize_stress") or line.startswith("STATUS:"):
                print(f"  {line}")

    for name, bin_name in [
        ("M9 Features", "test_m9_features"),
        ("M10A Unified Memory", "test_m10a_unified_memory"),
        ("M10B Cache & RT IFT", "test_m10b_cache_and_rt_ift"),
        ("M11A MPS SDPA/BF16/Math", "test_m11a_mps_sdpa"),
        ("M11B RDNA 3 WMMA GEMM", "test_m11b_wmma_gemm"),
    ]:
        run_cmd([NM_DIR / "build" / bin_name, staged])
        print(f"  [PASS] {name}")

    out = run_cmd(["bash", REPO_ROOT / "scripts" / "macos" / "verify_native_metal_release.sh", "--full", "--staged"])
    summary = [l.strip() for l in out.splitlines() if "汇总:" in l]
    print(f"  [PASS] verify_native_metal_release.sh --full --staged ({summary[-1] if summary else 'OK'})")


def main() -> int:
    parser = argparse.ArgumentParser(description="Pre-push & pre-deploy hard gate for nullarc-wujie14")
    parser.add_argument("--hw", action="store_true", help="Also run live GPU stress and 4-gate staged verification")
    args = parser.parse_args()
    try:
        check_porting_record()
        check_efi_invariants()
        check_shell_scripts()
        check_python_scripts()
        check_unit_tests()
        check_bundles()
        if args.hw:
            check_hw_gates()
    except GateFailure as exc:
        print(f"\n[GATE FAILED] {exc}", file=sys.stderr)
        return 1
    print("\nALL PRE-PUSH GATES PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
