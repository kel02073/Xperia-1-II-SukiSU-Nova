# Sony Xperia 1 II XQ-AT72 (Mainland China) · SukiSU Nova

[简体中文](README.md) | **English**

This experimental kernel port brings SukiSU Nova to the **Sony Xperia 1 II (pdx203), model XQ-AT72 for mainland China**. The repository includes patches, kernel configurations, build scripts and links to boot images tested on the device.

## Choose a boot image

Open **Settings → About phone** and check the **Android version** and **Build number**. Then check the customization revision on your mainland China firmware package (R29B or R12C). Follow the matching release link and download the single `.img` file under **Assets**. The **Source code** archives are for building the kernel.

| System | Full firmware version (CN) | Kernel | Download and SHA-256 |
| --- | --- | --- | --- |
| Android 12 | `58.2.A.10.44A-R12C` | `4.19.157-perf+` | [Android 12 boot image](https://github.com/kel02073/Xperia-1-II-SukiSU-Nova/releases/tag/android-12-58.2.A.10.44A-R12C-sukisu-nova#user-content-english-android-12) |
| Android 11 | `58.1.A.5.530-R29B` | `4.19.125-perf+` | [Android 11 boot image](https://github.com/kel02073/Xperia-1-II-SukiSU-Nova/releases/tag/android-11-58.1.A.5.530-R29B-sukisu-nova#user-content-english-android-11) |

**Both images booted on slot A of a mainland China XQ-AT72 with an unlocked bootloader. Use an image only if the model, region, firmware and Android version all match.** Each image retains the stock ramdisk and device tree blob (DTB) from its firmware. Both omit the original signature and Android Verified Boot (AVB) footer. A modified boot image can prevent the phone from starting. Before testing, back up your data, keep a separate copy of the complete stock boot image and confirm you can restore it.

Both kernels include the SukiSU Nova v3.0.0 kernel component with version code `30201`. On Android 11, we verified that the manager opened. On Android 12, we also verified root access from an authorized ADB shell. SELinux was enforcing on both builds. Hardware coverage, app and module compatibility, and long-term stability still need further testing.

## Build

| System | Rebuild a tested version | Port to other firmware |
| --- | --- | --- |
| Android 12 | [Build and package 58.2.A.10.44A-R12C](android12/README.en.md) | [Porting guide for 58.2.A.10.xxx and related builds](docs/porting-58.2.A.xxx.en.md) |
| Android 11 | [Build and package 58.1.A.5.530-R29B](android11/README.en.md) | [Porting guide for 58.1.A.5.xxx](docs/porting-58.1.A.5.xxx.en.md) |

The version numbers in the table identify the phone firmware. For example, we tested Android 12 on `58.2.A.10.44A-R12C` and built the kernel from the `58.2.A.7.93` source import with camera, display and video code from a second commit. We have yet to confirm an exact Sony source match for either firmware version.

The porting guides show how to extract the stock kernel configuration from the target firmware, then build a baseline kernel and a kernel with SukiSU Nova. Other firmware versions remain untested on hardware.

[Official SukiSU Nova Manager v3.0.0](https://github.com/SukiSU-Nova/SukiSU-Nova/releases/tag/v3.0.0) · [Report an issue](https://github.com/kel02073/Xperia-1-II-SukiSU-Nova/issues)

## License

The patches, configurations and scripts in this project are available under [GPL-2.0-only](LICENSE). Upstream code retains the copyright notices, licenses and exceptions in its respective repositories. This independent community project has no affiliation with Sony, LineageOS or SukiSU Nova.

## Acknowledgments

- **Sony** published the Xperia Linux kernel source. The Android 11 build uses [commit `fe1c3e7` from Sony’s official kernel repository](https://github.com/sonyxperiadev/kernel-copyleft/tree/fe1c3e7a4fa9c6f7c3dea872d1f9b16a74a4fa35) as its base. Both builds retain the ramdisk and DTB from their respective stock Sony firmware packages.
- **LineageOS** hosts the [Sony `58.2.A.7.93` source import](https://github.com/LineageOS/android_kernel_sony_sm8250/tree/9c94df1459a777c7b6887daa87ee82fe5ea678eb) in its Sony SM8250 kernel repository. The Android 12 build uses that import as its base and takes `techpack/camera`, `techpack/display` and `techpack/video` from [a second commit in the same repository](https://github.com/LineageOS/android_kernel_sony_sm8250/tree/690c0e7e004276985b1659b3f02d175057685c22). The phone still runs Sony’s stock operating system.
- **SukiSU Nova** provides the [kernel component](https://github.com/SukiSU-Nova/SukiSU-Nova/tree/4bec532dd447e2852aa8932afa768255350c103a) built into both kernels and the [official v3.0.0 manager](https://github.com/SukiSU-Nova/SukiSU-Nova/releases/tag/v3.0.0) for managing root access for apps.
