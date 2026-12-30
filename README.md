# Sony Xperia 1 II 国行 XQ-AT72 · Android 11 / 12 内核与 SukiSU Nova

适用于 **Sony Xperia 1 II 国行 XQ-AT72（pdx203）** 的实验性内核适配。两款实测 boot 均在已解锁设备的 A 槽启动成功。请按完整固件号选择，**两个版本不能混刷**。V1、V2 分别是各自固件的构建编号。

| 系统 | 国行固件 | 内核 | 构建说明 | 实测 boot 与 SHA-256 |
| --- | --- | --- | --- | --- |
| Android 12 | `58.2.A.10.44A-R12C` | `4.19.157-perf+` | [Android 12 构建与打包](android12/README.md) | [SukiSU Nova V1](https://github.com/kel02073/Xperia-1-II-SukiSU-Nova/releases/tag/v1-sukisu-nova-58.2.A.10.44A) |
| Android 11 | `58.1.A.5.530-R29B` | `4.19.125-perf+` | [Android 11 构建](#构建) | [SukiSU Nova V2](https://github.com/kel02073/Xperia-1-II-SukiSU-Nova/releases/tag/v2-sukisu-nova-58.1.A.5.530) |

仓库提供适配补丁、内核配置和脚本，构建时从上游获取固定提交。每个 Release 仅附对应的 SukiSU Nova 实测 boot。请自行备份同版本原厂 boot，并准备独立的恢复途径。项目与 Sony、SukiSU Nova 官方无隶属关系。

### 给其他固件编译

- [Android 12 · 58.2.A 系列移植教程](docs/porting-58.2.A.xxx.md) 适用于核对使用 `4.19.157-perf+` 的 PDX203 固件。
- [Android 11 · 58.1.A.5.xxx 移植教程](docs/porting-58.1.A.5.xxx.md) 适用于核对使用 `4.19.125-perf+` 的 PDX203 固件。

两份教程均从目标固件提取配置，分别构建基线版和 SukiSU Nova 版。同系列其他固件尚未实机验证。

## Android 11 · 58.1.A.5.530-R29B

以下构建、驱动检查和打包命令仅适用于 Android 11。Android 12 请使用[单独的说明和命令](android12/README.md)。

### 实机验证范围

| 版本 | 在同一台 XQ-AT72 上的结果 |
| --- | --- |
| 基线版（无 SukiSU Nova） | Android 启动完成，运行内核的版本信息与测试镜像一致。 |
| SukiSU Nova V2 | Android 启动完成，运行内核的配置含 `CONFIG_KSU=y`，SELinux 为 Enforcing。SukiSU Nova 管理器 v3.0.0 可打开。 |

Android 11 两版均在已解锁设备的 A 槽测试。**尚未验证应用获得 Root 授权、模块运行或长期稳定性**。

### 源码和改动

| 上游 | 固定提交 | 用途 |
| --- | --- | --- |
| [Sony kernel-copyleft](https://github.com/sonyxperiadev/kernel-copyleft/tree/fe1c3e7a4fa9c6f7c3dea872d1f9b16a74a4fa35) | `fe1c3e7`，58.1.A.5.xxx | 两版共用的 Sony 内核基础 |
| [SukiSU Nova](https://github.com/SukiSU-Nova/SukiSU-Nova/tree/4bec532dd447e2852aa8932afa768255350c103a) | `4bec532`，builtin | SukiSU Nova 内核组件 |

没有确认与国行 .530 完全一致的 Sony 源码提交。两版都使用 PDX203 配置，调整 GSI 导出符号声明，并将独立的 RTIC 页放入启动时清零的 BSS 范围内，位于启动页表之前。实测镜像中 `selinux_state` 到内核末端的距离与原厂相同，均为 `0x9000`。此前失败的构建也使用了不同的链接器，因此无法把启动失败归因于单一改动。

- [基线补丁](patches/baseline.patch) 配合 [基线配置](configs/baseline.config) 使用。
- [SukiSU Nova 内核补丁](patches/sukisu-nova-kernel.patch) 已含基线改动，并加入手动挂钩。它配合 [SukiSU Nova 兼容补丁](patches/sukisu-nova-compat.patch) 和 [SukiSU Nova 配置](configs/sukisu-nova.config) 使用。请勿叠加基线补丁。
- SukiSU Nova 版沿用实测构建的内核版本码 `30201`，关闭 KPM、SUSFS 和 ADB Root。[SukiSU Nova 管理器 v3.0.0](https://github.com/SukiSU-Nova/SukiSU-Nova/releases/tag/v3.0.0) 的 APK 版本码为 `35000`，与内核版本码分别记录。

### 构建

使用 Ubuntu 22.04 x86_64、Clang 14 和 GNU AArch64 binutils 2.38。WSL 2 用户建议将源码及输出放在 Linux 文件系统中。构建路径应避免空格。建议从干净的目录运行，并预留足够的磁盘空间。

```bash
sudo apt update
sudo apt install -y git ca-certificates build-essential bc bison flex clang-14 \
  binutils-aarch64-linux-gnu gcc-aarch64-linux-gnu libssl-dev libelf-dev \
  python3 openssl rsync cpio xz-utils libncurses-dev
export PATH="/usr/lib/llvm-14/bin:$PATH"
git clone https://github.com/kel02073/Xperia-1-II-SukiSU-Nova.git
cd Xperia-1-II-SukiSU-Nova
JOBS=8 bash build.sh sukisu-nova
```

要构建不含 SukiSU Nova 的基线版，运行 `JOBS=8 bash build.sh baseline`。每次运行都新建独立的源码与输出目录。脚本会检查内核版本、机型、SukiSU Nova 符号、ARM64 镜像大小和 RTIC 布局，最后输出 `Image` 路径。静态检查无法保证手机能开机。

可用 `BUILD_ROOT` 指定输出根目录。已有上游 Git 仓库时，可将 `SONY_REMOTE` 和 `SUKISU_NOVA_REMOTE` 分别设为 Sony 内核和 SukiSU Nova 仓库的绝对路径。脚本只提取指定提交，不带入本地未提交改动。编译时间、生成的模块签名密钥和构建信息可能造成二进制差异。

### 可选检查原厂驱动

如果已从对应固件的 vendor 分区提取 47 个未压缩的 `.ko` 文件，可以用下面的命令检查模块的 `vermagic` 和符号版本。工具依赖 Ubuntu 的 `kmod`，只读取文件，不加载模块。

```bash
python3 tools/check_modules.py /path/to/out/Module.symvers /path/to/vendor/lib/modules
```

实测两版内核均匹配 3,018 处内核符号引用和 89 处模块间引用。CRC 匹配不能证明相机、网络、音频等硬件功能正常。

### 用自己的原厂 boot 打包

准备从 **XQ-AT72 Customized CN 58.1.A.5.530-R29B** 固件提取的完整原厂 boot 分区镜像。原始 SIN 容器不能直接作为输入。工具校验原厂镜像的 SHA-256，要求其值为

```text
1d3800f1f2e11566b325fef316dfc91f2d6f83c2995e996471ae358056dc95d3
```

将下列示例中的路径换成自己的原厂镜像和上一步输出的 `Image`。

```bash
python3 tools/repack.py /path/to/boot-stock.img /path/to/Image ./boot-local.img
```

打包工具沿用原厂 Android boot v2 头部布局、ramdisk 和 DTB，替换内核并重新计算 boot ID。输出仅含重打包后的启动载荷，不带原厂 AVB 尾部或原厂签名。工具拒绝覆盖已有文件，不执行刷写。

**请保留完整原厂 boot 和独立的恢复途径。** 修改启动镜像可能导致设备无法开机。Android 11 的 Release 仅提供 SukiSU Nova V2 实测版 boot，不含原厂恢复镜像、基线版或管理器 APK。

## 许可

本项目的适配补丁、配置和脚本按 [GPL-2.0-only](LICENSE) 提供。上游源码的版权声明、许可证和例外条款以各自仓库中的文件为准。感谢 Sony、LineageOS 和 SukiSU Nova 项目。
