# SPDX-License-Identifier: GPL-2.0-only
"""Check and repack the XQ-AT72 CN Android 12 .44A build offline."""
import argparse
from pathlib import Path
import subprocess
import sys
import tarfile
import zlib

from port import RELEASE_12, STOCK_44A, TOOLS, check_android12_kernel, inspect, read_boot, sha
from repack import repack, save


def pack(args):
    stock = read_boot(args.boot)
    if sha(stock) != STOCK_44A:
        raise SystemExit("Expected the original XQ-AT72 CN 58.2.A.10.44A-R12C boot")
    original, _ = inspect(stock, RELEASE_12)
    out = args.out
    subprocess.run([sys.executable, TOOLS / "check.py", out, "android12"], check=True)
    subprocess.run([sys.executable, TOOLS / "check_modules.py", out / "Module.symvers",
                    args.modules, "--android12"], check=True)
    kernel = (out / "arch/arm64/boot/Image").read_bytes()
    check_android12_kernel(kernel, original, (out / ".config").read_text(), "sukisu-nova")
    image = repack(stock, kernel)
    save(args.output, image)
    print(f"{sha(image)}  {args.output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("boot", type=Path, help="Full stock boot image or single-part boot SIN")
    parser.add_argument("out", type=Path, help="Output directory from build.sh android12")
    parser.add_argument("modules", type=Path, help="Original vendor/lib/modules directory")
    parser.add_argument("output", type=Path, help="New boot image filename")
    try:
        pack(parser.parse_args())
    except (OSError, EOFError, tarfile.TarError, zlib.error, UnicodeError,
            subprocess.CalledProcessError) as error:
        raise SystemExit(str(error)) from error
