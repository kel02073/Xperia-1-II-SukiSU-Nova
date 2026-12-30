# Sony Xperia 1 II 国行 XQ-AT72 · Android 12 · 58.2.A.10.44A-R12C · SukiSU Nova

**简体中文** | [English](README.en.md)

仅验证了 **XQ-AT72（pdx203）国行 58.2.A.10.44A-R12C**。请先核对完整版本号。其他固件请从[其他 Android 12 版本移植教程](../docs/porting-58.2.A.xxx.md)开始，使用目标固件自己的原厂 boot 和驱动。

[下载 Android 12 实测 boot](https://github.com/kel02073/Xperia-1-II-SukiSU-Nova/releases/tag/android-12-58.2.A.10.44A-R12C-sukisu-nova) · [返回版本选择](../README.md) · [SukiSU Nova 管理器 v3.0.0](https://github.com/SukiSU-Nova/SukiSU-Nova/releases/tag/v3.0.0)

## 实机结果

| 项目 | 结果 |
| --- | --- |
| 设备 | 已解锁，A 槽 `boot_a`，Android 12 启动完成 |
| 内核 | `4.19.157-perf+`，运行配置与镜像内嵌配置一致 |
| SukiSU Nova | `CONFIG_KSU=y`，内核版本码 `30201`，管理器 v3.0.0 |
| 权限 | 已授权的 ADB shell 执行 `su -c id` 返回 `uid=0`，SELinux 为 Enforcing |
| 可选功能 | KPM、SUSFS、调试、ADB Root 均关闭。构建时 preinit 未启用 |

测试只覆盖上述项目。B 槽、其他固件、全部硬件功能、应用授权、模块兼容性及长期稳定性未经充分验证。未做电池或屏幕刷新率改动。

下载文件为 `Sony-Xperia-1-II-XQ-AT72-CN-Android-12-58.2.A.10.44A-R12C-SukiSU-Nova-boot.img`，共 46,460,928 字节。实测原件 SHA-256 如下。

```text
9536d0576e9b99b1f5572c8740f78d84f2352d7163ebf859f574b8ca2972da64
```

## 源码和补丁

尚未确认与国行 `.44A` 完全匹配的 Sony 源码提交，无法据此保证包含该固件的全部厂商修复。下表列出实测时采用的组合。构建脚本按完整提交号提取源码。

| 来源 | 用途 |
| --- | --- |
| [LineageOS 保存的 Sony 58.2.A.7.93 源码 · 9c94df1](https://github.com/LineageOS/android_kernel_sony_sm8250/tree/9c94df1459a777c7b6887daa87ee82fe5ea678eb) | 内核主源码，使用 PDX203 配置 |
| [同仓库 · 690c0e7](https://github.com/LineageOS/android_kernel_sony_sm8250/tree/690c0e7e004276985b1659b3f02d175057685c22) | 仅补入 `techpack/camera`、`techpack/display`、`techpack/video`，保留前一提交的其余文件 |
| [SukiSU Nova · 4bec532](https://github.com/SukiSU-Nova/SukiSU-Nova/tree/4bec532dd447e2852aa8932afa768255350c103a) | 内建 SukiSU Nova，使用 `builtin` 分支名 |
| [国行 .44A 输入配置](sukisu-nova.config) | 从原厂内核提取 IKCONFIG，追加 SukiSU Nova 选项。编译后已赋值的配置项仅有编译器版本与 `CONFIG_KSU` 发生变化 |

与 Android 11 共用[内核补丁](../patches/sukisu-nova-kernel.patch)和 [SukiSU Nova 兼容补丁](../patches/sukisu-nova-compat.patch)。内核补丁包含 GSI 导出声明调整、RTIC 页布局和手动挂钩。请勿再叠加基线补丁。Android 12 有独立的源码、配置、驱动检查参数和打包入口，保留 `.44A` 自身的 ramdisk 和 DTB。

## 构建环境

使用 Ubuntu 22.04 x86_64、Clang 14、GNU AArch64 binutils 2.38 和 Python 3.10。WSL 2 下建议在 Linux 文件系统中操作，构建路径不要含空格。下面命令使用 Bash。

```bash
sudo apt update
sudo apt install -y git ca-certificates build-essential bc bison flex clang-14 \
  binutils-aarch64-linux-gnu gcc-aarch64-linux-gnu libssl-dev libelf-dev \
  python3 openssl rsync cpio xz-utils libncurses-dev kmod
git clone https://github.com/kel02073/Xperia-1-II-SukiSU-Nova.git
cd Xperia-1-II-SukiSU-Nova
export PATH="/usr/lib/llvm-14/bin:$PATH"
```

## 编译国行 .44A

```bash
unset PORT_DIR
export BUILD_ROOT="$PWD/build"
JOBS=8 bash build.sh android12
```

脚本逐次创建独立目录，最后打印 `Image` 路径。已有本地 Git 镜像时，可将 `EDO_REMOTE` 指向包含两个内核提交的仓库，将 `SUKISU_NOVA_REMOTE` 指向包含指定 SukiSU Nova 提交的仓库，均使用绝对路径。若出现找不到 `arch/arm64/boot/dts/` 的提示，请核实脚本退出成功且布局检查通过。本项目只编译 `Image`，打包时使用原厂 DTB。

## 核对驱动和打包

准备同版原厂 `boot_X-FLASH-ALL-2389.sin` 或完整分区镜像，以及同一固件的 `vendor/lib/modules`。驱动获取方法见[移植教程](../docs/porting-58.2.A.xxx.md)。以下摘要对应 100,663,296 字节的完整原厂 boot 分区，SIN 输入会先读取其中的 `boot.000`。

```text
828ce32b3e2fe44c046d075e10e5fba4831fc6cdbf6e81431c988d2e119d1f59
```

将 `XXXXXXXX` 换成上一步实际目录后缀，替换原厂文件和驱动目录路径。打包命令会自动执行驱动检查。

```bash
OUT="$BUILD_ROOT/android12.XXXXXXXX/out"
BOOT=/path/to/boot_X-FLASH-ALL-2389.sin
MODULES=/path/to/vendor/lib/modules
python3 tools/pack_44a.py "$BOOT" "$OUT" "$MODULES" "$BUILD_ROOT/boot-44A-local.img"
```

工具会核对原厂摘要、原厂内核重打包结果、编译布局、内嵌配置和模块接口。实测结果为 `modules=47 core=3028 vendor=89 errors=0`。原厂 boot v2 头的 OS 主版本字段仍为 11，工具原样保留。除内核大小和 boot ID 外，头部保持不变。

使用实测内核重新打包可以逐字节还原 Release 附件。重新编译时，构建时间、路径、内嵌头文件和自动生成的模块签名密钥等可能改变镜像摘要。请只用上面的实测 SHA-256 核验下载的原件。

工具拒绝覆盖已有输出文件，不会操作手机。**修改后的 boot 不带原厂 AVB 尾部或原厂签名，可能无法启动。** 测试前请另行保存完整原厂 boot、备份个人数据并确认恢复途径。Release 不含原厂恢复镜像、驱动或 APK。
