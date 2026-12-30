# SPDX-License-Identifier: GPL-2.0-only
"""Compare vendor symbol versions offline. Defaults to the tested .530 counts."""
import argparse
import os
import subprocess
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("symvers", type=Path)
parser.add_argument("modules", type=Path)
parser.add_argument("--android12", action="store_true", help="Use 4.19.157-perf+ and .44A defaults")
parser.add_argument("--target-count", type=int,
                    help="For a new port, use the number recorded on the original vendor partition")
args = parser.parse_args()
release = "4.19.157-perf+" if args.android12 else "4.19.125-perf+"
expected_refs = (3028, 89) if args.android12 else (3018, 89)
files = sorted(args.modules.resolve().rglob("*.ko"))
expected = 47 if args.target_count is None else args.target_count
if expected <= 0:
    raise SystemExit("Expected a positive module count")
if len(files) != expected:
    raise SystemExit(f"Expected {expected} .ko files, found {len(files)}")
if any(args.modules.rglob("*.ko.*")):
    raise SystemExit("Check the module directory for compressed or duplicate modules")


def symbols(option, path):
    proc = subprocess.run(
        ["modprobe", option, path], capture_output=True, text=True,
        env={**os.environ, "LC_ALL": "C"},
    )
    # kmod 29 reports ENOENT for modules with no exported symbol table.
    if proc.returncode and not (
        option == "--show-exports" and path.is_file()
        and "could not get symbols" in proc.stderr
        and "No such file or directory" in proc.stderr
    ):
        raise SystemExit(proc.stderr)
    for line in proc.stdout.splitlines():
        crc, name = line.split()
        yield name, int(crc, 16)


core = {}
for line in args.symvers.read_text().splitlines():
    crc, name, source, *_ = line.split()
    if source == "vmlinux":
        core[name] = int(crc, 16)
vendor = {}
for path in files:
    vermagic = subprocess.check_output(["modinfo", "-F", "vermagic", path], text=True)
    if vermagic.split() != f"{release} SMP preempt mod_unload modversions aarch64".split():
        raise SystemExit(f"Unexpected vermagic for {path.name}: {vermagic.strip()}")
    for name, crc in symbols("--show-exports", path):
        if vendor.setdefault(name, crc) != crc:
            raise SystemExit(f"Conflicting vendor CRCs for {name}")

core_refs = vendor_refs = errors = 0
for path in files:
    refs = list(symbols("--show-modversions", path))
    if not refs:
        raise SystemExit(f"No module version references found in {path.name}")
    for name, crc in refs:
        if name in core:
            core_refs += 1
        elif name in vendor:
            vendor_refs += 1
        if core.get(name, vendor.get(name)) != crc:
            print(f"{path.name}: missing or mismatched {name}")
            errors += 1
print(f"modules={len(files)} core={core_refs} vendor={vendor_refs} errors={errors}")
if errors or not core_refs:
    raise SystemExit("Missing or incompatible kernel symbol versions")
if args.target_count is None and (core_refs, vendor_refs) != expected_refs:
    raise SystemExit("Symbol versions or reference counts differ from the tested build")
