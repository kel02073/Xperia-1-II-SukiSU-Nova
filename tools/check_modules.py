# SPDX-License-Identifier: GPL-2.0-only
"""Compare symbol versions for the 47 XQ-AT72 CN .530 vendor modules offline."""
import argparse
import os
import subprocess
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("symvers", type=Path)
parser.add_argument("modules", type=Path)
args = parser.parse_args()
files = sorted(args.modules.resolve().rglob("*.ko"))
if len(files) != 47:
    raise SystemExit(f"Expected 47 uncompressed .ko files, found {len(files)}")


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
    for name, crc in symbols("--show-exports", path):
        if vendor.setdefault(name, crc) != crc:
            raise SystemExit(f"Conflicting vendor CRCs for {name}")

core_refs = vendor_refs = errors = 0
for path in files:
    for name, crc in symbols("--show-modversions", path):
        if name in core:
            core_refs += 1
        elif name in vendor:
            vendor_refs += 1
        if core.get(name, vendor.get(name)) != crc:
            print(f"{path.name}: missing or mismatched {name}")
            errors += 1
print(f"modules={len(files)} core={core_refs} vendor={vendor_refs} errors={errors}")
if errors or (core_refs, vendor_refs) != (3018, 89):
    raise SystemExit("Symbol versions or reference counts differ from the tested build")
