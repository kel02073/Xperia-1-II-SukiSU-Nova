"""Offline tests using miniature synthetic boot images. No firmware required."""
import argparse
import gzip
import io
from pathlib import Path
import struct
import sys
import tarfile
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import port


def fixture(board="PDX203"):
    raw = bytearray(5 * 4096)
    raw[:8] = b"ANDROID!"
    struct.pack_into("<III", raw, 36, 4096, 2, 11 << 25)
    struct.pack_into("<II", raw, 1644, 1660, 4)
    features = ["ARM64", "SMP", "PREEMPT", "MODULES", "MODVERSIONS",
                "MODULE_UNLOAD", "MACH_SONY_" + board]
    config = "".join(f"CONFIG_{feature}=y\n" for feature in features).encode()
    kernel = (bytes(56) + b"ARMd" + bytes(4) + b"Linux version 4.19.125-perf+ "
              + b"IKCFG_ST" + gzip.compress(config, mtime=0) + b"IKCFG_ED")
    struct.pack_into("<I", raw, 8, len(kernel))
    struct.pack_into("<I", raw, 16, 4)
    raw[8192:8196] = b"disk"
    raw[12288:12292] = bytes.fromhex("d00dfeed")
    payload = port.repack(raw, kernel)
    raw[:len(payload)] = payload
    raw[16384:16388] = b"AVB0"
    struct.pack_into(">4sIIQQQ", raw, len(raw) - 64, b"AVBf", 1, 0, 16384, 16384, 256)
    return bytes(raw)


class PortTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_control_and_configs(self):
        boot = self.root / "boot.img"
        boot.write_bytes(fixture())
        target = self.root / "target"
        args = argparse.Namespace(boot=boot, port=target)
        port.prepare(args)
        self.assertEqual((target / "control.img").read_bytes(), fixture()[:16384])
        self.assertNotIn("CONFIG_KSU=", (target / "baseline.config").read_text())
        self.assertIn("CONFIG_KSU=y", (target / "sukisu-nova.config").read_text())
        with self.assertRaises(FileExistsError):
            port.prepare(args)

    def test_sin(self):
        path = self.root / "boot.sin"
        for chunks in (1, 2):
            with tarfile.open(path, "w") as archive:
                for index in range(chunks):
                    info = tarfile.TarInfo(f"boot.{index:03d}")
                    info.size = len(fixture())
                    archive.addfile(info, io.BytesIO(fixture()))
            if chunks == 1:
                self.assertEqual(port.read_boot(path), fixture())
            else:
                with self.assertRaises(SystemExit):
                    port.read_boot(path)

    def test_invalid_input(self):
        good = fixture()
        for bad in (fixture("PDX206"), good[:-64], good.replace(b"ARMd", b"XXXX"),
                    good.replace(b"disk", b"xxxx"), good.replace(b"AVB0", b"xxxx")):
            with self.assertRaises(SystemExit):
                port.inspect(bad)

    def test_mixed_target(self):
        (self.root / "stock.img").write_bytes(fixture())
        (self.root / "stock.sha256").write_text("different firmware")
        with self.assertRaisesRegex(SystemExit, "differs from build input"):
            port.pack(argparse.Namespace(port=self.root, out=self.root))


if __name__ == "__main__":
    unittest.main()
