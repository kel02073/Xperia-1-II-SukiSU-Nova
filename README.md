# Sony Xperia 1 II 国行 XQ-AT72 · SukiSU Nova

**简体中文** | [English](README.en.md)

适用于 **Sony Xperia 1 II（pdx203）国行 XQ-AT72** 的实验性内核适配，提供源码补丁、配置、构建脚本和实测 boot。

## 选哪个 boot

在手机的「设置 → 关于手机」查看 **Android 版本和版本号**，再核对国行固件包的定制版本（R29B 或 R12C）。点击对应行的下载链接，在 Release 的 Assets 中选择唯一的 `.img` 文件。页面中的 Source code 压缩包供编译使用。

| 系统 | 国行完整固件号 | 内核 | 下载与校验 |
| --- | --- | --- | --- |
| Android 12 | `58.2.A.10.44A-R12C` | `4.19.157-perf+` | [Android 12 实测 boot](https://github.com/kel02073/Xperia-1-II-SukiSU-Nova/releases/tag/android-12-58.2.A.10.44A-R12C-sukisu-nova) |
| Android 11 | `58.1.A.5.530-R29B` | `4.19.125-perf+` | [Android 11 实测 boot](https://github.com/kel02073/Xperia-1-II-SukiSU-Nova/releases/tag/android-11-58.1.A.5.530-R29B-sukisu-nova) |

**仅在已解锁的国行 XQ-AT72 的 A 槽实测启动。请勿跨型号、地区、固件或系统版本混刷。** 两版均保留各自原厂的 ramdisk 和 DTB，不带原厂签名和 AVB 尾部。修改启动镜像可能导致设备无法开机。测试前请另行备份数据、完整原厂 boot 并确认恢复途径。

两版都采用 SukiSU Nova v3.0.0 的内核组件，内核版本码为 `30201`。Android 11 实测管理器可打开，Android 12 另验证了已授权的 ADB shell 可取得 Root。两版 SELinux 均为 Enforcing。完整硬件功能、应用兼容性、模块和长期稳定性仍需验证。

## 构建

| 系统 | 复现实测版本 | 为其他版本编译 |
| --- | --- | --- |
| Android 12 | [58.2.A.10.44A-R12C 构建与打包](android12/README.md) | [58.2.A.10.xxx 等版本移植教程](docs/porting-58.2.A.xxx.md) |
| Android 11 | [58.1.A.5.530-R29B 构建与打包](android11/README.md) | [58.1.A.5.xxx 移植教程](docs/porting-58.1.A.5.xxx.md) |

表中版本号指手机固件。以 Android 12 为例，实测固件是 `58.2.A.10.44A-R12C`，构建内核用的是 `58.2.A.7.93` 导入源码，并从另一提交补齐相机、显示和视频目录。两款固件都尚未确认与其完全匹配的 Sony 源码提交。

移植教程从目标固件提取原厂配置，分别编译基线版和 SukiSU Nova 版。其他固件尚未实机验证。

[官方 SukiSU Nova 管理器 v3.0.0](https://github.com/SukiSU-Nova/SukiSU-Nova/releases/tag/v3.0.0) · [反馈问题](https://github.com/kel02073/Xperia-1-II-SukiSU-Nova/issues)

## 许可

本项目的适配补丁、配置和脚本按 [GPL-2.0-only](LICENSE) 提供。上游源码的版权声明、许可证和例外条款以各自仓库中的文件为准。本项目由社区独立维护，与 Sony、LineageOS 和 SukiSU Nova 均无隶属关系。

## 致谢

- **Sony（索尼）** 公开了 Xperia 的 Linux 内核源码。Android 11 版直接以 [Sony 官方内核仓库的 `fe1c3e7` 提交](https://github.com/sonyxperiadev/kernel-copyleft/tree/fe1c3e7a4fa9c6f7c3dea872d1f9b16a74a4fa35) 为基础。两个版本都沿用了各自 Sony 原厂固件中的 ramdisk 和设备树（DTB）。
- **LineageOS** 在其 Sony SM8250 内核仓库中保存了 [Sony `58.2.A.7.93` 的导入源码](https://github.com/LineageOS/android_kernel_sony_sm8250/tree/9c94df1459a777c7b6887daa87ee82fe5ea678eb)。Android 12 版以这份源码为基础，并从[同仓库的另一提交](https://github.com/LineageOS/android_kernel_sony_sm8250/tree/690c0e7e004276985b1659b3f02d175057685c22) 补齐 `techpack/camera`、`techpack/display` 和 `techpack/video` 三个目录。手机仍运行 Sony 原厂系统。
- **SukiSU Nova** 提供了两个版本共同内建的[内核组件](https://github.com/SukiSU-Nova/SukiSU-Nova/tree/4bec532dd447e2852aa8932afa768255350c103a)，以及用于管理应用 Root 授权的[官方管理器 v3.0.0](https://github.com/SukiSU-Nova/SukiSU-Nova/releases/tag/v3.0.0)。
