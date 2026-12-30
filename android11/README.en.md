# Sony Xperia 1 II XQ-AT72 (Mainland China) · Android 11 · 58.1.A.5.530-R29B · SukiSU Nova

[简体中文](README.md) | **English**

We tested this build only on the **XQ-AT72 (pdx203) running mainland China firmware 58.1.A.5.530-R29B**. Check the full firmware version first. For a different build, follow the [Android 11 porting guide](../docs/porting-58.1.A.5.xxx.en.md) with the stock boot image and drivers from your target firmware.

[Download the tested Android 11 boot image](https://github.com/kel02073/Xperia-1-II-SukiSU-Nova/releases/tag/android-11-58.1.A.5.530-R29B-sukisu-nova#user-content-english-android-11) · [Choose a firmware version](../README.en.md) · [SukiSU Nova Manager v3.0.0](https://github.com/SukiSU-Nova/SukiSU-Nova/releases/tag/v3.0.0)

## Device tests

| Build | Results on the same XQ-AT72 |
| --- | --- |
| Baseline without SukiSU Nova | Android finished booting. The running kernel's version information matched the test image. |
| SukiSU Nova | Android finished booting with `CONFIG_KSU=y` in the running kernel configuration. SELinux was enforcing and SukiSU Nova Manager v3.0.0 opened successfully. |

Both builds ran on slot A with the bootloader unlocked. **App root grants, module operation and long-term stability remain unverified.**

The release file is `Sony-Xperia-1-II-XQ-AT72-CN-Android-11-58.1.A.5.530-R29B-SukiSU-Nova-boot.img` (46,379,008 bytes). Verify the download against this SHA-256 digest.

```text
6ef6460ee0341cec180a9c4015cf4426b9b08ec4256970dc2ac75d21940ee5eb
```

## Sources and patches

| Upstream | Pinned commit | Role |
| --- | --- | --- |
| [Sony kernel-copyleft](https://github.com/sonyxperiadev/kernel-copyleft/tree/fe1c3e7a4fa9c6f7c3dea872d1f9b16a74a4fa35) | `fe1c3e7`, 58.1.A.5.xxx | Sony kernel base for both builds |
| [SukiSU Nova](https://github.com/SukiSU-Nova/SukiSU-Nova/tree/4bec532dd447e2852aa8932afa768255350c103a) | `4bec532`, builtin | SukiSU Nova kernel component |

We have yet to confirm an exact Sony source match for the mainland China .530 firmware. Both builds use the PDX203 configuration, adjust the GSI exported symbol declarations and place the isolated RTIC page inside the BSS region cleared at boot, just before the boot page tables. The distance from `selinux_state` to the end of the kernel was `0x9000` in both the tested images and the stock kernel. Earlier builds that failed to boot also used a different linker, so we cannot isolate a single cause.

- Use the [baseline patch](../patches/baseline.patch) with the [baseline configuration](../configs/baseline.config).
- The [SukiSU Nova kernel patch](../patches/sukisu-nova-kernel.patch) includes the baseline changes and adds manual hooks. Use it with the [SukiSU Nova compatibility patch](../patches/sukisu-nova-compat.patch) and [SukiSU Nova configuration](../configs/sukisu-nova.config). Do not apply the baseline patch a second time.
- The SukiSU Nova build keeps kernel version code `30201` and disables KPM, SUSFS and ADB Root. [SukiSU Nova Manager v3.0.0](https://github.com/SukiSU-Nova/SukiSU-Nova/releases/tag/v3.0.0) has its own APK version code, `35000`.

## Build environment

We used Ubuntu 22.04 x86_64, Clang 14 and GNU AArch64 binutils 2.38. On WSL 2, keep the source and output on the Linux filesystem. Start in a clean directory with enough free space and avoid spaces in build paths.

```bash
sudo apt update
sudo apt install -y git ca-certificates build-essential bc bison flex clang-14 \
  binutils-aarch64-linux-gnu gcc-aarch64-linux-gnu libssl-dev libelf-dev \
  python3 openssl rsync cpio xz-utils libncurses-dev
git clone https://github.com/kel02073/Xperia-1-II-SukiSU-Nova.git
cd Xperia-1-II-SukiSU-Nova
export PATH="/usr/lib/llvm-14/bin:$PATH"
```

## Build the mainland China .530 kernel

```bash
unset PORT_DIR
JOBS=8 bash build.sh sukisu-nova
```

To build the baseline without SukiSU Nova, run `JOBS=8 bash build.sh baseline`. Each run creates separate source and output directories. The script checks the kernel release, board, SukiSU Nova symbols, ARM64 image size and RTIC layout, then prints the path to `Image`. These checks cannot guarantee that the phone will boot.

Set `BUILD_ROOT` to choose the output root. If you have local copies of the upstream Git repositories, set `SONY_REMOTE` and `SUKISU_NOVA_REMOTE` to their respective absolute paths. The script fetches the pinned commits and leaves out uncommitted changes. Build timestamps, generated module signing keys and build metadata can change the resulting binary.

## Optional stock driver check

If you have extracted all 47 uncompressed `.ko` files from the matching vendor partition, check their `vermagic` and symbol versions with the command below. Install Ubuntu's `kmod` package first. The tool reads the files without loading the modules.

```bash
python3 tools/check_modules.py /path/to/out/Module.symvers /path/to/vendor/lib/modules
```

Both tested kernels matched 3,018 references to kernel symbols and 89 references between vendor modules. Matching CRCs alone cannot establish that the camera, networking, audio or other hardware works.

## Package the kernel with your stock boot image

Extract the complete stock boot partition image from **XQ-AT72 Customized CN 58.1.A.5.530-R29B**. This packaging command requires the extracted image. It cannot read the raw SIN container directly. The tool checks the stock image against this SHA-256 digest.

```text
1d3800f1f2e11566b325fef316dfc91f2d6f83c2995e996471ae358056dc95d3
```

Replace the example paths with your complete stock boot image and the `Image` file from the build.

```bash
python3 tools/repack.py /path/to/boot-stock.img /path/to/Image ./boot-local.img
```

The tool preserves the stock Android boot v2 header layout, ramdisk and DTB. It replaces the kernel and recalculates the boot ID. The output contains only the repacked boot payload, without the stock AVB footer or signature. The tool refuses to overwrite an existing file and never flashes a device.

**Keep the complete stock boot image and a separate way to restore it.** A modified image can prevent the phone from booting. The Android 11 release contains only the tested SukiSU Nova boot image. It excludes the stock recovery image, baseline build and manager APK.
