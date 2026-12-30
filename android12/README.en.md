# Sony Xperia 1 II XQ-AT72 (Mainland China) · Android 12 · 58.2.A.10.44A-R12C · SukiSU Nova

[简体中文](README.md) | **English**

We tested this build only on the **XQ-AT72 (pdx203) running mainland China firmware 58.2.A.10.44A-R12C**. Check the full firmware version first. For a different build, follow the [Android 12 porting guide](../docs/porting-58.2.A.xxx.en.md) with the stock boot image and drivers from your target firmware.

[Download the tested Android 12 boot image](https://github.com/kel02073/Xperia-1-II-SukiSU-Nova/releases/tag/android-12-58.2.A.10.44A-R12C-sukisu-nova#user-content-english-android-12) · [Choose a firmware version](../README.en.md) · [SukiSU Nova Manager v3.0.0](https://github.com/SukiSU-Nova/SukiSU-Nova/releases/tag/v3.0.0)

## Device tests

| Item | Result |
| --- | --- |
| Device | Unlocked bootloader, slot A (`boot_a`). Android 12 finished booting. |
| Kernel | `4.19.157-perf+`. The running configuration matched the one embedded in the image. |
| SukiSU Nova | `CONFIG_KSU=y`, kernel version code `30201`, manager v3.0.0 |
| Permissions | In an authorized ADB shell, `su -c id` returned `uid=0`. SELinux was enforcing. |
| Optional features | KPM, SUSFS, debugging and ADB Root were disabled. The build also left preinit disabled. |

Testing covered only the items above. Slot B, other firmware, full hardware functionality, app root grants, module compatibility and long-term stability still need verification. This build leaves battery behavior and display refresh rates unchanged.

The release file is `Sony-Xperia-1-II-XQ-AT72-CN-Android-12-58.2.A.10.44A-R12C-SukiSU-Nova-boot.img` (46,460,928 bytes). Verify the download against this SHA-256 digest.

```text
9536d0576e9b99b1f5572c8740f78d84f2352d7163ebf859f574b8ca2972da64
```

## Sources and patches

We have yet to confirm an exact Sony source match for the mainland China `.44A` firmware. We therefore cannot guarantee that this kernel contains every vendor fix from that firmware. The build script fetches the following sources by full commit ID.

| Source | Role |
| --- | --- |
| [Sony 58.2.A.7.93 import hosted by LineageOS · 9c94df1](https://github.com/LineageOS/android_kernel_sony_sm8250/tree/9c94df1459a777c7b6887daa87ee82fe5ea678eb) | Kernel base with the PDX203 configuration |
| [Second commit in the same repository · 690c0e7](https://github.com/LineageOS/android_kernel_sony_sm8250/tree/690c0e7e004276985b1659b3f02d175057685c22) | Supplies only `techpack/camera`, `techpack/display` and `techpack/video`. All other kernel files come from the base commit. |
| [SukiSU Nova · 4bec532](https://github.com/SukiSU-Nova/SukiSU-Nova/tree/4bec532dd447e2852aa8932afa768255350c103a) | Built-in SukiSU Nova kernel component, checked out under the branch name `builtin` |
| [Mainland China .44A input configuration](sukisu-nova.config) | Stock IKCONFIG with SukiSU Nova options appended. Only the compiler version and `CONFIG_KSU` changed among assigned configuration values after building. |

Android 11 and 12 use the same [kernel patch](../patches/sukisu-nova-kernel.patch) and [SukiSU Nova compatibility patch](../patches/sukisu-nova-compat.patch). The kernel patch adjusts the GSI export declarations and RTIC page layout and adds manual hooks. Do not apply the baseline patch again. Android 12 uses its own source tree, configuration, driver checks and packaging command. It retains the stock `.44A` ramdisk and DTB.

## Build environment

We used Ubuntu 22.04 x86_64, Clang 14, GNU AArch64 binutils 2.38 and Python 3.10. On WSL 2, work on the Linux filesystem and avoid spaces in build paths. Run the commands below in Bash.

```bash
sudo apt update
sudo apt install -y git ca-certificates build-essential bc bison flex clang-14 \
  binutils-aarch64-linux-gnu gcc-aarch64-linux-gnu libssl-dev libelf-dev \
  python3 openssl rsync cpio xz-utils libncurses-dev kmod
git clone https://github.com/kel02073/Xperia-1-II-SukiSU-Nova.git
cd Xperia-1-II-SukiSU-Nova
export PATH="/usr/lib/llvm-14/bin:$PATH"
```

## Build the mainland China .44A kernel

```bash
unset PORT_DIR
export BUILD_ROOT="$PWD/build"
JOBS=8 bash build.sh android12
```

Each run creates a separate directory and prints the path to `Image` at the end. To use local Git mirrors, set `EDO_REMOTE` to the absolute path of the repository containing both kernel commits and `SUKISU_NOVA_REMOTE` to the repository containing the pinned SukiSU Nova commit. If you see a warning about a missing `arch/arm64/boot/dts/` directory, confirm that the script exits successfully and the layout checks pass. This project builds only `Image` and uses the stock DTB during packaging.

## Check the drivers and package the boot image

Prepare the original `boot_X-FLASH-ALL-2389.sin` or the complete stock boot partition image, plus `vendor/lib/modules` from the same firmware. The [porting guide](../docs/porting-58.2.A.xxx.en.md) explains how to collect the drivers. The SHA-256 digest below covers the entire 100,663,296-byte stock boot partition. For SIN input, the tool reads the `boot.000` member first.

```text
828ce32b3e2fe44c046d075e10e5fba4831fc6cdbf6e81431c988d2e119d1f59
```

Replace `XXXXXXXX` with the directory suffix from your build. Set the paths to your stock boot file and vendor module directory. The packaging command runs the driver checks automatically.

```bash
OUT="$BUILD_ROOT/android12.XXXXXXXX/out"
BOOT=/path/to/boot_X-FLASH-ALL-2389.sin
MODULES=/path/to/vendor/lib/modules
python3 tools/pack_44a.py "$BOOT" "$OUT" "$MODULES" "$BUILD_ROOT/boot-44A-local.img"
```

The tool checks the stock digest, the result of repacking the original kernel, the build layout, the embedded configuration and module interfaces. The tested build returned `modules=47 core=3028 vendor=89 errors=0`. The original boot v2 header still reports an OS major version of 11. The tool preserves this value and every other header field except kernel size and boot ID.

Repacking the original tested kernel reproduces the release asset byte for byte. A fresh build can have a different digest because of timestamps, paths, embedded headers and automatically generated module signing keys. Use the release SHA-256 only to verify the original download.

The tool refuses to overwrite an existing file and never writes to a device. **The modified boot image lacks the stock AVB footer and signature and may fail to boot.** Before testing, keep a separate copy of the complete stock boot image, back up personal data and confirm that you can restore the phone. The release excludes the stock restore image, drivers and APK.
