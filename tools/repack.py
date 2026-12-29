# SPDX-License-Identifier: GPL-2.0-only
"""Repack the stock XQ-AT72 58.1.A.5.530 boot payload without writing a device."""
from pathlib import Path
import argparse
import hashlib
import struct

parser = argparse.ArgumentParser()
parser.add_argument("stock", type=Path)
parser.add_argument("kernel", type=Path)
parser.add_argument("output", type=Path)
args = parser.parse_args()

stock = args.stock.read_bytes()
expected = "1d3800f1f2e11566b325fef316dfc91f2d6f83c2995e996471ae358056dc95d3"
if hashlib.sha256(stock).hexdigest() != expected:
    raise SystemExit("Expected the full original XQ-AT72 CN 58.1.A.5.530 boot image")
kernel = args.kernel.read_bytes()
u32 = lambda offset: struct.unpack_from("<I", stock, offset)[0]
if stock[:8] != b"ANDROID!" or u32(40) != 2:
    raise SystemExit("Expected Android boot header v2")
if kernel[56:60] != b"ARMd":
    raise SystemExit("Expected an uncompressed ARM64 Image")
page = u32(36)
def aligned(size):
    return (size + page - 1) // page * page

def padded(data):
    return data.ljust(aligned(len(data)), b"\0")

old_kernel, ramdisk, second = (u32(i) for i in (8, 16, 24))
recovery_dtbo, dtb = (u32(i) for i in (1632, 1648))
if second or recovery_dtbo:
    raise SystemExit("Unexpected second-stage or recovery DTBO payload")
ramdisk_start = page + aligned(old_kernel)
dtb_start = ramdisk_start + aligned(ramdisk)
ramdisk_data = stock[ramdisk_start:ramdisk_start + ramdisk]
dtb_data = stock[dtb_start:dtb_start + dtb]
if len(dtb_data) != dtb or not dtb_data.startswith(bytes.fromhex("d00dfeed")):
    raise SystemExit("Invalid original DTB")
header = bytearray(stock[:page])
struct.pack_into("<I", header, 8, len(kernel))
boot_id = hashlib.sha1()
for payload in (kernel, ramdisk_data, b"", b"", dtb_data):
    boot_id.update(payload)
    boot_id.update(struct.pack("<I", len(payload)))
header[576:608] = boot_id.digest().ljust(32, b"\0")
rebuilt = bytes(header) + padded(kernel) + padded(ramdisk_data) + padded(dtb_data)
if len(rebuilt) > len(stock):
    raise SystemExit("Image exceeds original partition image size")
try:
    with args.output.open("xb") as f:
        f.write(rebuilt)
except FileExistsError:
    raise SystemExit("Output already exists. Choose a new filename.")
print(f"kernel={len(kernel)} ramdisk={ramdisk} dtb={dtb} image={len(rebuilt)}")
