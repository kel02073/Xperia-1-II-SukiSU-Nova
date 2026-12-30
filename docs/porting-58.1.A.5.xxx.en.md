# Port SukiSU Nova to other Android 11 firmware for Xperia 1 II

[简体中文](porting-58.1.A.5.xxx.md) | **English**

This guide is for developers working with **Xperia 1 II (pdx203) stock Android 11 firmware in the 58.1.A.5.xxx series**. Start with the target firmware's configuration, ramdisk and device tree. Get a baseline kernel to boot before adding SukiSU Nova. **An image built for one firmware revision may fail to boot on another.**

Within this series, we have tested only the mainland China XQ-AT72 running `58.1.A.5.530-R29B`. For a first attempt, reproduce the reference results below on that firmware before moving to your own target. For Android 12, see the [mainland China .44A guide](../android12/README.en.md).

| Step | Mainland China .530 reference | Check on your target |
| --- | --- | --- |
| Read stock boot | 100,663,296 bytes, Android boot v2 | Match the model, region and full build number |
| Extract the kernel | ARM64, `4.19.125-perf+`, PDX203 | Check the release, board and module versioning options |
| Repack the stock kernel | Boot payload matched byte for byte and booted on the phone | Verify the target boot image layout |
| Baseline without SukiSU Nova | Booted successfully. All 47 modules and 3,107 symbol references passed checks. | Isolate kernel, driver and device tree issues |
| SukiSU Nova | Booted successfully. The manager opened and SELinux was enforcing. | Test root grants, hardware and repeated reboots separately |

### Why start with these patches?

Sony labels [commit `fe1c3e7`](https://github.com/sonyxperiadev/kernel-copyleft/commit/fe1c3e7a4fa9c6f7c3dea872d1f9b16a74a4fa35) as Xperia 5 II firmware `58.1.A.5.55B`. That tree also includes the Xperia 1 II PDX203 configuration. We used the PDX203 configuration, adjusted the GSI symbol declarations and RTIC memory layout, and packaged the result with the stock .530 ramdisk and DTB. This combination booted on the XQ-AT72. A shared firmware prefix tells you little about another device's hardware configuration, driver interfaces or boot image layout.

This guide targets **Xperia 1 II**. The upstream commit title does not establish compatibility with Xperia 5 II. Do not use these configurations or images on Xperia 5 II.

## 1. Prepare your device and files

Follow [Build environment](../android11/README.en.md#build-environment) through the step that sets `PATH`. Run the examples below from the repository root in the same Bash session on Ubuntu 22.04 or WSL 2. On WSL, use the Linux filesystem for your working directory.

```bash
sudo apt install -y kmod
export PATH="/usr/lib/llvm-14/bin:$PATH"
export PORT_DIR="$PWD/build/my-pdx203-test"
export BUILD_ROOT="$PORT_DIR/builds"
```

Choose a new `PORT_DIR` for each firmware. For example, replace `my-pdx203-test` with the model, region and full version. Git ignores `build/` in this repository. Keep firmware, device logs, personal information and keys out of commits.

Gather the following materials.

- The stock `boot_X-FLASH-ALL-….sin` or complete stock `boot.img` from a trusted firmware copy. Keep the originals outside the working directory.
- The complete `vendor/lib/modules` directory from **the same firmware**, plus the module count recorded at the source. Collect all modules, including those the running device has yet to load.
- For device tests, back up personal data, check that the bootloader is unlocked, confirm that you can enter blue LED Fastboot mode and prepare a way to restore stock boot. Building, checking and packaging can run offline once the sources are available. The initial fetch requires a network connection or local Git repositories.

### Check the running stock system and collect drivers

Skip to step 2 if you already extracted the drivers from the matching vendor partition. Otherwise, use a terminal with [Android Platform Tools](https://developer.android.com/tools/releases/platform-tools) and a working connection to the phone. Replace the serial placeholder with the target Xperia's serial number. If WSL cannot access USB, run ADB on Windows and copy the modules into Linux.

```bash
adb devices
SERIAL='YOUR_XPERIA_SERIAL'
adb -s "$SERIAL" shell 'getprop ro.product.model; getprop ro.build.display.id; getprop ro.build.version.release; getprop ro.boot.slot_suffix; uname -r'
adb -s "$SERIAL" shell 'ls -l /vendor/lib/modules'
adb -s "$SERIAL" shell 'find /vendor/lib/modules -type f -name "*.ko" | wc -l'
```

Record the count reported by the original device. If access fails, the directory is empty, modules are compressed or links point elsewhere, extract the full set from the matching firmware and verify it. A partial local copy can give a misleading count. The tool accepts only uncompressed `.ko` files.

## 2. Extract the configuration and repack the stock kernel

Replace the example path with your boot SIN or complete boot partition image. For a single-part tar-format SIN, the tool reads only `boot.000` and never extracts archive paths onto the host.

```bash
python3 tools/port.py prepare /path/to/boot_X-FLASH-ALL-2389.sin "$PORT_DIR"
(cd "$PORT_DIR" && sha256sum -c stock.sha256)
cat "$PORT_DIR/config.diff"
```

| Output | Purpose |
| --- | --- |
| `stock.img`, `stock.sha256` | Complete partition copy and input digest. The digest helps detect mixed files but cannot establish provenance. |
| `control.img` | Repacked stock kernel. The tool confirms a byte-for-byte match with the boot payload before the AVB metadata. Use the complete original partition image for recovery. |
| `stock.config`, `config.diff` | Embedded kernel configuration and its differences from the .530 baseline. Minus lines show the reference and plus lines show the target. |
| `baseline.config`, `sukisu-nova.config` | Inputs for the two builds. The second adds SukiSU Nova options and disables KPM, SUSFS, debugging and ADB Root. |

The tool supports Android 11 [boot v2](https://source.android.com/docs/core/architecture/bootloader/boot-image-header) images with an AVB footer, 4096-byte pages and no second-stage or recovery DTBO payload. It requires an uncompressed ARM64 kernel, embedded IKCONFIG and release `4.19.125-perf+`. It cannot determine region or full firmware version from a filename and does not verify vendor signatures.

**Review the differences before compiling.** Stock .530 used Clang 10.0.7 and this project uses Clang 14. You may also see differences in Sony board options and `CONFIG_UNIX_SCM`. If the board, release, page size or partition layout differs, or the embedded configuration is missing, review the matching source and toolchain first. Keep the target configuration and checks intact.

## 3. Verify the drivers and build the baseline

Point `MODULES` to a dedicated module directory. To collect modules from the device, make sure the destination does not already exist before running `adb pull`. If you extracted the drivers offline, set `MODULES` to their absolute directory and skip the first two lines below.

```bash
MODULES="$PORT_DIR/modules"
adb -s "$SERIAL" pull /vendor/lib/modules "$MODULES"
read -rp 'Enter the .ko count from the original vendor partition ' COUNT
find "$MODULES" -type f -name '*.ko' | wc -l
```

Confirm that the counts agree before continuing. The driver interfaces still need verification.

```bash
JOBS=8 bash build.sh baseline
```

The script creates a new directory for each build. If the printed path ends in `baseline.ABC123xy/out/arch/arm64/boot/Image`, replace `XXXXXXXX` below with `ABC123xy`. Review the settings retained by `olddefconfig`. A return code of 1 from `diff` means it found differences.

The .530 build may print `find: ‘arch/arm64/boot/dts/’: No such file or directory`. The build target is `Image`, and packaging uses the target firmware's stock DTB. Check for a successful exit, the message `layout and build checks passed`, the final path and the generated `out/build.sha256`. Resolve the first compiler or linker error before continuing.

```bash
BASE_OUT="$BUILD_ROOT/baseline.XXXXXXXX/out"
diff -u "$BASE_OUT/input.config" "$BASE_OUT/.config"
cat "$BASE_OUT/include/config/kernel.release"
grep -E ' (selinux_state|__bss_stop|idmap_pg_dir|_end)$' "$BASE_OUT/System.map"
```

Check that the board and critical options remain as expected. The project uses GNU ld and a dedicated RTIC page. It checks that `selinux_state` lies inside the region cleared at boot and sits `0x9000` bytes from the kernel end. This distance comes from .530. The tool checks only **the newly built kernel**. If the target layout differs, review the linker script and the stock layout before assuming compatibility.

```bash
python3 tools/port.py pack "$PORT_DIR" baseline "$BASE_OUT" "$MODULES" \
  "$PORT_DIR/boot-baseline.img" --count "$COUNT"
```

Before packaging, the tool checks the build against its inputs, the kernel layout, driver `vermagic` and [module symbol versions](https://source.android.com/docs/core/architecture/kernel/loadable-kernel-modules). The known mainland China .530 stock image requires 47 modules, 3,018 kernel references and 89 references between modules. For other targets, the tool uses your recorded module count and checks each actual reference. Missing symbols or CRC mismatches stop packaging.

## 4. Build SukiSU Nova after the baseline boots

Use step 5 to test the control and baseline first. If the baseline stalls at the Sony logo, diagnose it before adding SukiSU Nova. Once the baseline boots, continue in the same shell with the same `PORT_DIR`, `MODULES` and `COUNT`.

```bash
JOBS=8 bash build.sh sukisu-nova
```

Replace `SUKISU_OUT` with the actual output directory. Compare both final configurations and confirm that the added features match your expectations.

```bash
SUKISU_OUT="$BUILD_ROOT/sukisu-nova.XXXXXXXX/out"
diff -u "$BASE_OUT/.config" "$SUKISU_OUT/.config"
python3 tools/port.py pack "$PORT_DIR" sukisu-nova "$SUKISU_OUT" "$MODULES" \
  "$PORT_DIR/boot-sukisu-nova.img" --count "$COUNT"
```

The tool refuses to overwrite existing files. Both builds use the target `stock.img` ramdisk and DTB. The output omits the original signature and AVB footer. Rebuild after changing an input configuration. To return to the default .530 workflow, run `unset PORT_DIR BUILD_ROOT`. The standalone `tools/repack.py` command accepts only the known .530 stock image.

## 5. Verify each stage on the device

The build tools never write to the phone. Check the device serial number and [active A/B slot](https://source.android.com/docs/core/ota/ab), and keep the complete stock boot image ready for recovery. We tested slot A on the mainland China .530 device. Check your own active slot and keep the other slot untouched.

| Test order | If the test fails |
| --- | --- |
| 1. Stock kernel control `control.img` | Check the stock image source, boot header, signature requirements and slot |
| 2. `boot-baseline.img` | Review the stock configuration, patches, toolchain, linker layout, module versions and hardware behavior |
| 3. `boot-sukisu-nova.img` | Compare the final configuration and logs with the baseline. Check the manager version and SukiSU Nova initialization. |

After each boot, check for automatic fallback to the other slot and verify the running version. These commands only read device status.

```bash
adb -s "$SERIAL" shell 'getprop sys.boot_completed; getprop ro.boot.slot_suffix; cat /proc/version; getenforce'
adb -s "$SERIAL" shell 'zcat /proc/config.gz | grep "^CONFIG_KSU="'
```

The control and baseline should have no `CONFIG_KSU=y` entry. If `/proc/config.gz` is unavailable, compare the build's `include/generated/compile.h` with the running `/proc/version`. Record a successful boot only when Android finishes starting, the slot is correct and the build information matches. Then test touch input, cellular service, Wi-Fi, Bluetooth, camera, audio, charging and repeated reboots. Verify app root grants and module operation separately.

If any stage fails to boot, restore the complete stock boot image to the test slot using your prepared recovery method. Diagnose that stage before trying another build. Avoid flashing images from other firmware revisions.

### Common reasons the tools stop

| Message | What to check |
| --- | --- |
| `Expected a single boot.000` | Extract the complete boot partition with a tool appropriate for that firmware, then repeat step 2. |
| `Original kernel repack does not match` | Check image completeness, prior modifications, headers, segments and padding. Resolve the control failure before packaging. |
| `Unexpected vermagic` | Run `modinfo -F vermagic /path/to/driver.ko`. Check the driver source, SMP, preemption, module unloading and symbol versioning. |
| `missing or mismatched` | Find the named symbol in `Module.symvers`. Check the module set, configuration, export declarations and source differences. Preserve the actual CRCs. |
| `differs from build input` | Verify `PORT_DIR`, the two `out` paths and the input configuration. Rebuild after any change. |
| `Failed checks: RTIC offset` | Inspect `System.map` and the target layout. Keep the check in place until you have verified the stock symbol addresses. |

## 6. Share your results

You can use the following template in [Issues](https://github.com/kel02073/Xperia-1-II-SukiSU-Nova/issues). Remove serial numbers, IMEIs, usernames and local paths. Omit stock images and full log archives.

```text
Model / region / full firmware build / Android version
Stock boot SHA-256 / stock uname -r
Project commit / compiler and linker versions
Module count / core, vendor and errors from the checks
Control, baseline and SukiSU Nova boot results and actual slots
Hardware tests / manager / app grants / untested items
First error with context, or additional configuration changes and patches
```
