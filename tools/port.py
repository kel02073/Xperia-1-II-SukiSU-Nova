# SPDX-License-Identifier: GPL-2.0-only
"""Prepare an isolated PDX203 port and pack checked builds. No device writes."""
import argparse
import difflib
import gzip
import hashlib
import io
from pathlib import Path
import re
import struct
import subprocess
import sys
import tarfile
import zlib

from repack import STOCK_SHA256, repack, save

TOOLS = Path(__file__).resolve().parent
MODES = ("baseline", "sukisu-nova")
LIMIT = 128 * 1024 * 1024
STOCK_44A = "828ce32b3e2fe44c046d075e10e5fba4831fc6cdbf6e81431c988d2e119d1f59"
RELEASE_12 = b"4.19.157-perf+"
FEATURES = """CONFIG_KSU=y
# CONFIG_KSU_FEATURE_ADBROOT is not set
# CONFIG_KSU_DEBUG is not set
# CONFIG_KPM is not set
# CONFIG_KSU_SUSFS is not set
"""


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read_boot(path):
    if path.stat().st_size > LIMIT:
        raise SystemExit("Expected a single boot partition or boot SIN up to 128 MiB")
    if path.suffix.lower() != ".sin":
        return path.read_bytes()
    # Only read this member. Never unpack archive paths onto the host.
    with tarfile.open(path, "r:") as archive:
        parts = [f for f in archive if f.name != "boot.cms"]
        if (len(parts) != 1 or parts[0].name != "boot.000"
                or not parts[0].isfile() or parts[0].size > LIMIT):
            raise SystemExit("Expected a single boot.000 in a Sony boot SIN")
        return archive.extractfile(parts[0]).read()


def inspect(stock, release=b"4.19.125-perf+"):
    if len(stock) < 4096 or stock[:8] != b"ANDROID!" or stock[-64:-60] != b"AVBf":
        raise SystemExit("Expected a complete stock Android boot partition with AVB footer")
    size = struct.unpack_from("<I", stock, 8)[0]
    kernel = stock[4096:4096 + size]
    control = repack(stock, kernel)
    orig, vbmeta, length = struct.unpack_from(">QQQ", stock, len(stock) - 52)
    if not (len(control) == orig <= vbmeta and 256 <= length <= len(stock) - 64 - vbmeta
            and stock[vbmeta:vbmeta + 4] == b"AVB0" and control == stock[:orig]):
        raise SystemExit("Original kernel repack does not match the stock payload or AVB layout")
    if b"Linux version " + release + b" " not in kernel:
        raise SystemExit("Different kernel release. Review the source and ABI first.")
    text = embedded_config(kernel)
    required = {"CONFIG_ARM64=y", "CONFIG_MACH_SONY_PDX203=y",
                "CONFIG_MODVERSIONS=y", "CONFIG_MODULES=y", "CONFIG_SMP=y",
                "CONFIG_PREEMPT=y", "CONFIG_MODULE_UNLOAD=y"}
    if not required.issubset(text.splitlines()) or re.search(r"^CONFIG_K(SU|PM)=", text, re.M):
        raise SystemExit("Expected stock PDX203 config with module versioning")
    return text, control


def embedded_config(kernel):
    start = kernel.find(b"IKCFG_ST")
    end = kernel.find(b"IKCFG_ED", start + 8)
    if start < 0 or end < 0:
        raise SystemExit("No embedded IKCONFIG found")
    with gzip.GzipFile(fileobj=io.BytesIO(kernel[start + 8:end])) as gz:
        config = gz.read(1024 * 1024)
    if len(config) >= 1024 * 1024 or not config.endswith(b"\n"):
        raise SystemExit("Invalid or oversized IKCONFIG")
    return config.decode()


def settings(text):
    return {line for line in text.splitlines() if line.startswith("CONFIG_")
            and not line.startswith("CONFIG_CLANG_VERSION=")}


def check_android12_kernel(kernel, original, built, mode):
    if b"Linux version " + RELEASE_12 + b" " not in kernel:
        raise SystemExit("Expected a 4.19.157-perf+ kernel")
    expected = settings(original)
    if mode == "sukisu-nova":
        expected.add("CONFIG_KSU=y")
    actual = settings(embedded_config(kernel))
    if actual != settings(built) or actual != expected:
        raise SystemExit("Kernel settings differ from the target stock configuration and build mode")


def prepare(args):
    stock = read_boot(args.boot)
    android12 = getattr(args, "android12", False)
    text, control = inspect(stock, RELEASE_12 if android12 else b"4.19.125-perf+")
    p = args.port
    p.mkdir(mode=0o700, parents=True, exist_ok=False)
    (p / "stock.img").write_bytes(stock)
    (p / "stock.sha256").write_text(f"{sha(stock)}  stock.img\n")
    (p / "control.img").write_bytes(control)
    (p / "stock.config").write_text(text)
    (p / "baseline.config").write_text(text)
    (p / "sukisu-nova.config").write_text(text + FEATURES)
    if android12:
        (p / "android12").write_text("4.19.157-perf+\n")
        reference = (TOOLS.parent / "android12/sukisu-nova.config").read_text().removesuffix(FEATURES)
    else:
        reference = (TOOLS.parent / "configs/baseline.config").read_text()
    diff = difflib.unified_diff(reference.splitlines(True), text.splitlines(True),
                                ".44A stock" if android12 else "tested .530 baseline", "target stock")
    (p / "config.diff").write_text("".join(diff))
    print(f"Stock SHA-256: {sha(stock)}")
    print("Control payload matches. Review config.diff and confirm the firmware manually.")
    if android12:
        if sha(stock) != STOCK_44A:
            print("Untested target. The stock image differs from the tested .44A build.")
    elif sha(stock) != STOCK_SHA256:
        print("Untested target. The stock image does not match the tested .530 build.")


def pack(args):
    p, out = args.port, args.out.resolve()
    stock = read_boot(p / "stock.img")
    expected = f"{sha(stock)}  stock.img\n"
    if any((d / "stock.sha256").read_text() != expected for d in (p, out)):
        raise SystemExit("Stock image or target directory differs from build input")
    android12 = (p / "android12").is_file()
    original, _ = inspect(stock, RELEASE_12 if android12 else b"4.19.125-perf+")
    if (p / f"{args.mode}.config").read_bytes() != (out / "input.config").read_bytes():
        raise SystemExit("Selected build mode or config differs from build input")
    subprocess.run(["sha256sum", "-c", "build.sha256"], cwd=out, check=True)
    target = args.mode
    if android12:
        target = "android12-baseline" if args.mode == "baseline" else "android12-port"
    subprocess.run([sys.executable, TOOLS / "check.py", out, target], check=True)
    cmd = [sys.executable, TOOLS / "check_modules.py", out / "Module.symvers", args.modules]
    if android12:
        cmd.append("--android12")
    if sha(stock) not in (STOCK_SHA256, STOCK_44A):
        cmd.extend(["--target-count", str(args.count)])
    elif args.count != 47:
        raise SystemExit("The tested firmware requires all 47 modules")
    subprocess.run(cmd, check=True)
    kernel = (out / "arch/arm64/boot/Image").read_bytes()
    if android12:
        check_android12_kernel(kernel, original, (out / ".config").read_text(), args.mode)
    image = repack(stock, kernel)
    save(args.output, image)
    print(f"{sha(image)}  {args.output}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(required=True)
    prep = sub.add_parser("prepare", help="Extract a stock boot and target configs")
    prep.add_argument("boot", type=Path)
    prep.add_argument("port", type=Path, help="New local directory")
    prep.add_argument("--android12", action="store_true", help="Require a 4.19.157-perf+ PDX203 boot")
    prep.set_defaults(run=prepare)
    build = sub.add_parser("pack", help="Audit and pack one PORT_DIR build")
    build.add_argument("port", type=Path)
    build.add_argument("mode", choices=MODES)
    build.add_argument("out", type=Path, help="Build output directory containing System.map")
    build.add_argument("modules", type=Path)
    build.add_argument("output", type=Path)
    build.add_argument("--count", type=int, required=True, help="Expected count from vendor")
    build.set_defaults(run=pack)
    args = parser.parse_args()
    try:
        args.run(args)
    except (OSError, EOFError, tarfile.TarError, zlib.error, UnicodeError,
            subprocess.CalledProcessError) as error:
        raise SystemExit(str(error)) from error


if __name__ == "__main__":
    main()
