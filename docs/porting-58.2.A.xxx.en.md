# Port SukiSU Nova to other Android 12 firmware for Xperia 1 II

[简体中文](porting-58.2.A.xxx.md) | **English**

This guide uses **Sony Xperia 1 II (pdx203), Android 12, 58.2.A.10.xxx** as its example. For other `58.2.A` firmware, start with the compatibility checks in step 1. To reproduce the tested mainland China XQ-AT72 build for `58.2.A.10.44A-R12C`, follow the [mainland China .44A build guide](../android12/README.en.md). For Android 11, see the [Android 11 porting guide](porting-58.1.A.5.xxx.en.md).

**On Android 12, only the SukiSU Nova build for mainland China .44A has passed a device boot test.** The repacked stock control and the baseline without SukiSU Nova are diagnostic builds. Neither has been tested on an Android 12 device. Similar firmware numbers, a shared platform or a matching kernel release cannot establish compatibility. Do not use Xperia 5 II firmware, drivers or images on Xperia 1 II.

## 1. Check whether you can reuse this source tree

| Check | Mainland China .44A reference | Requirement for another firmware |
| --- | --- | --- |
| Board and kernel | PDX203, ARM64, `4.19.157-perf+` | The tool checks the embedded configuration and release string. A different kernel needs a fresh source review. |
| Stock boot | 100,663,296 bytes, boot v2, 4096-byte pages, AVB footer | Use the complete target boot image. Repacking its original kernel must reproduce the stock boot payload. |
| Drivers | 47 uncompressed `.ko` files | Record the actual count on the target vendor partition and check each interface |
| Symbol references | 3,028 kernel references, 89 between modules, zero errors | Counts may vary. Investigate every missing symbol and CRC mismatch. |
| Linker layout | `selinux_state` sits `0x9000` bytes from the kernel end | The script checks the new kernel. Review the stock layout using the target sources or stock symbols. |

The [build script](../build.sh) starts from the [Sony 58.2.A.7.93 source import](https://github.com/LineageOS/android_kernel_sony_sm8250/tree/9c94df1459a777c7b6887daa87ee82fe5ea678eb). It takes only the camera, display and video `techpack` directories from [a second commit](https://github.com/LineageOS/android_kernel_sony_sm8250/tree/690c0e7e004276985b1659b3f02d175057685c22). We have yet to confirm an exact source match for .44A. The porting workflow reuses these sources and patches with the target firmware's own configuration, ramdisk and DTB.

If the stock kernel release differs or IKCONFIG or module version information is missing, look for the corresponding Sony sources and toolchain first. Check the `Makefile`, `arch/arm64/configs`, PDX203 board support, drivers and device tree sources. Review the commits and patches on your own branch and recheck the target layout and module interfaces. Changing the version string or skipping checks cannot resolve interface differences.

## 2. Set up the environment and target firmware

Follow [Build environment](../android12/README.en.md#build-environment) through the step that sets `PATH`. Run these examples in Bash on Ubuntu 22.04 or WSL 2 from the repository root. Use the Linux filesystem, avoid spaces in paths and choose a fresh directory for each target firmware.

```bash
export PATH="/usr/lib/llvm-14/bin:$PATH"
export PORT_DIR="$PWD/build/my-pdx203-android12"
export BUILD_ROOT="$PORT_DIR/builds"
BOOT=/path/to/boot_X-FLASH-ALL-2389.sin
```

Set `BOOT` to your target's single-part boot SIN or complete stock boot partition image. Keep the originals outside the working directory. Release assets, patched boot images and images from other firmware are unsuitable inputs.

Collect the complete `vendor/lib/modules` directory from the same firmware. First record the number of `.ko` files on the original vendor partition. If you have already extracted the modules offline, skip the ADB collection commands. To read them from the stock system, install [Android Platform Tools](https://developer.android.com/tools/releases/platform-tools) and confirm the device serial, model, region, firmware, active slot and kernel. Replace the serial placeholder below. These commands only read device status.

```bash
adb devices
SERIAL='YOUR_XPERIA_SERIAL'
adb -s "$SERIAL" shell 'getprop ro.product.model; getprop ro.build.display.id; getprop ro.build.version.release; getprop ro.boot.slot_suffix; uname -r'
adb -s "$SERIAL" shell 'ls -l /vendor/lib/modules'
adb -s "$SERIAL" shell 'find /vendor/lib/modules -type f -name "*.ko" | wc -l'
```

If access fails, links point outside the directory, modules are compressed or the count is zero, extract and verify the full set from the firmware. A local copy may be incomplete, so take the expected count from the original source.

## 3. Extract the configuration and verify the stock repack

```bash
python3 tools/port.py prepare --android12 "$BOOT" "$PORT_DIR"
(cd "$PORT_DIR" && sha256sum -c stock.sha256)
cat "$PORT_DIR/config.diff"
```

| File | Purpose |
| --- | --- |
| `stock.img`, `stock.sha256` | Complete stock image and input digest. The digest helps detect mixed files but cannot verify provenance. |
| `control.img` | Repacked stock kernel. The tool verifies a byte-for-byte match with the payload preceding the AVB metadata. Use the complete stock image for recovery. |
| `stock.config`, `config.diff` | Target IKCONFIG and its differences from the .44A reference. Minus lines show .44A and plus lines show the target. |
| `baseline.config`, `sukisu-nova.config` | Target configuration for the baseline and the configuration with SukiSU Nova enabled |
| `android12` | Marks this as an Android 12 working directory so the build can detect accidental use of Android 11 commands |

The tool accepts a single-part tar-format SIN containing `boot.000` or a complete partition image. It expects an uncompressed ARM64 kernel with no second-stage or recovery DTBO payload. The mainland China .44A boot header still lists 11 as the OS major version. The tool preserves that value. Review any other layout independently.

Read `config.diff` first. Check board selection, page size, module versioning, SMP, preemption and security settings. This file should be empty when reproducing the stock .44A configuration. For other targets, confirm that the source tree and drivers support any differing options. Keep the configuration from the target firmware.

## 4. Build a baseline without SukiSU Nova

For offline extraction, set `MODULES` to the absolute path of the module directory. For collection from the original device, run the following commands after step 3 creates the working directory.

```bash
MODULES="$PORT_DIR/modules"
adb -s "$SERIAL" pull /vendor/lib/modules "$MODULES"
```

In either case, enter the count recorded on the original vendor partition when prompted. Check that the local count matches before running the build command.

```bash
read -rp 'Enter the .ko count from the original vendor partition ' COUNT
find "$MODULES" -type f -name '*.ko' | wc -l
JOBS=8 bash build.sh android12-baseline
```

A successful run prints `layout and build checks passed` and the path to `Image`. Replace `XXXXXXXX` below with the random directory suffix from that path. Every build uses a new directory. Review the configuration and layout. A return code of 1 from `diff` means it found differences.

```bash
BASE_OUT="$BUILD_ROOT/android12-baseline.XXXXXXXX/out"
diff -u "$BASE_OUT/input.config" "$BASE_OUT/.config"
cat "$BASE_OUT/include/config/kernel.release"
grep -E ' (selinux_state|__bss_stop|idmap_pg_dir|_end)$' "$BASE_OUT/System.map"
python3 tools/port.py pack "$PORT_DIR" baseline "$BASE_OUT" "$MODULES" \
  "$PORT_DIR/boot-baseline.img" --count "$COUNT"
```

On .44A, updating the stock Clang 10 configuration with Clang 14 changes the compiler version and some comments about disabled options. The packaging tool verifies the build inputs, file digests, kernel release, RTIC page, driver `vermagic`, symbol CRCs and embedded configuration. Among assigned options, only the compiler version may change in the baseline. The SukiSU Nova build may also add `CONFIG_KSU=y`. Investigate any other changes in the source and configuration.

## 5. Build SukiSU Nova

Test the control and baseline using step 6 first. If the baseline fails to boot, investigate the stock layout, drivers and kernel before introducing further changes. Keep the same `PORT_DIR`, `BUILD_ROOT`, `MODULES` and `COUNT`.

```bash
JOBS=8 bash build.sh android12-port
```

Replace `XXXXXXXX` with the suffix from the new SukiSU Nova build. Compare the final configurations before packaging.

```bash
SUKISU_OUT="$BUILD_ROOT/android12-port.XXXXXXXX/out"
diff -u "$BASE_OUT/.config" "$SUKISU_OUT/.config"
python3 tools/port.py pack "$PORT_DIR" sukisu-nova "$SUKISU_OUT" "$MODULES" \
  "$PORT_DIR/boot-sukisu-nova.img" --count "$COUNT"
sha256sum "$PORT_DIR"/boot-*.img
```

Both images keep the target stock ramdisk and DTB and have a recalculated boot ID. They omit the original signature and AVB footer. The tool refuses to overwrite existing files and never writes to the phone. To return to the fixed firmware workflow, run `unset PORT_DIR BUILD_ROOT`. The dedicated `tools/pack_44a.py` tool accepts only the known mainland China .44A stock image digest.

## 6. Test on the device and troubleshoot

A modified boot image can prevent the phone from starting. Back up your data and confirm that the bootloader is unlocked, blue LED Fastboot mode is accessible and you can restore the complete stock boot image. Check the target serial number and active slot. Keep the other slot untouched. Test the stock kernel control, baseline and SukiSU Nova build in that order. If a stage fails to boot, restore the complete stock image to the test slot first.

After each boot, verify the slot and running kernel to detect any automatic fallback.

```bash
adb -s "$SERIAL" shell 'getprop sys.boot_completed; getprop ro.boot.slot_suffix; cat /proc/version; getenforce'
adb -s "$SERIAL" shell 'zcat /proc/config.gz | grep "^CONFIG_KSU="'
```

Confirm that `sys.boot_completed` is 1 and that the version information matches `out/include/generated/compile.h` for the tested build. Only the SukiSU Nova build should report `CONFIG_KSU=y`. Then test touch input, network connectivity, calls, camera, audio, charging, reboots, root grants in the manager and any modules you need.

| Symptom | Check first |
| --- | --- |
| `Different kernel release` or a stock repack mismatch | Check firmware identity, image completeness, kernel release, header and segment layout |
| `Unexpected vermagic` | Run `modinfo -F vermagic /path/to/driver.ko` and review driver provenance and build settings |
| `missing or mismatched` | Look up the symbol in `Module.symvers`. Check the module set, configuration and export declarations. Preserve the actual CRCs. |
| `differs from build input` | Verify the working directory, build mode and output directory. Rebuild after changing the configuration. |
| `Failed checks: RTIC offset` | Recheck the linker script, `System.map` and stock symbol locations |
| The control boots but the baseline stalls at the Sony logo | Compare the source, toolchain, kernel layout, module interfaces and device tree |
| Only the SukiSU Nova build fails | Compare the final configurations, patches, boot logs and manager version |

When reporting results in [Issues](https://github.com/kel02073/Xperia-1-II-SukiSU-Nova/issues), include the model, region, full firmware build, stock boot digest, kernel release, project commit, module check results, test slot and outcome of each step. Remove serial numbers, IMEIs, usernames and local paths. Include only the relevant error excerpts.
