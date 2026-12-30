# SPDX-License-Identifier: GPL-2.0-only
"""Check the Xperia 1 II build layout, not runtime functionality."""
import struct
import sys
from pathlib import Path

out = Path(sys.argv[1])
mode = sys.argv[2]
if mode == "nova":  # Backward-compatible argument
    mode = "sukisu-nova"
if mode not in ("sukisu-nova", "baseline", "android12", "android12-baseline", "android12-port"):
    raise SystemExit("Unknown build target")
sukisu_nova = mode not in ("baseline", "android12-baseline")
expected_release = "4.19.157-perf+" if mode.startswith("android12") else "4.19.125-perf+"
with (out / "arch/arm64/boot/Image").open("rb") as f:
    header = f.read(64)
symbols = {}
for line in (out / "System.map").read_text().splitlines():
    address, _, name = line.split(maxsplit=2)
    symbols[name] = int(address, 16)
config = set((out / ".config").read_text().splitlines())
release = (out / "include/config/kernel.release").read_text().strip()
checks = {
    "ARM64": header[56:60] == b"ARMd",
    "release": release == expected_release,
    "PDX203": "CONFIG_MACH_SONY_PDX203=y" in config,
    "CONFIG_KSU": ("CONFIG_KSU=y" in config) == sukisu_nova,
    "module ABI": {"CONFIG_ARM64=y", "CONFIG_SMP=y", "CONFIG_PREEMPT=y",
                   "CONFIG_MODULE_UNLOAD=y", "CONFIG_MODVERSIONS=y"}.issubset(config),
    "optional features": not config.intersection({
        "CONFIG_KSU_FEATURE_ADBROOT=y", "CONFIG_KSU_DEBUG=y", "CONFIG_KPM=y",
        "CONFIG_KSU_SUSFS=y"
    }),
    "image size": struct.unpack_from("<Q", header, 16)[0] == symbols["_end"] - symbols["_text"],
    "isolated RTIC page": symbols["__bss_start"] <= symbols["selinux_state"]
        and symbols["selinux_state"] + 4096 == symbols["__bss_stop"] == symbols["idmap_pg_dir"],
    "RTIC offset": symbols["_end"] - symbols["selinux_state"] == 0x9000,
}
for hook in ("ksu_handle_stat", "ksu_handle_execveat"):
    checks[hook] = (hook in symbols) == sukisu_nova
failed = [name for name, ok in checks.items() if not ok]
if failed:
    raise SystemExit("Failed checks: " + ", ".join(failed))
label = "SukiSU Nova" if sukisu_nova else "baseline"
print(f"{label} {release}: layout and build checks passed")
