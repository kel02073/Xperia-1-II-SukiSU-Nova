# 给 Xperia 1 II 的其他 Android 12 固件编译 SukiSU Nova

**简体中文** | [English](porting-58.2.A.xxx.en.md)

本教程以 **Sony Xperia 1 II（pdx203）、Android 12、58.2.A.10.xxx** 为例。其他 `58.2.A` 固件也可从第 1 步开始核对适用条件。如果只想复现国行 XQ-AT72 的 `58.2.A.10.44A-R12C` 成品，请直接使用[国行 .44A 构建说明](../android12/README.md)。Android 11 请看[另一份教程](porting-58.1.A.5.xxx.md)。

**目前仅在国行 .44A 上实机验证了 SukiSU Nova。** 下面的原厂内核对照和无 SukiSU Nova 基线版用于定位问题，未在 Android 12 上实机测试。相近的版本号、同一平台或同一内核版本都不足以证明兼容。请勿把 Xperia 5 II 的固件、驱动或镜像用于 Xperia 1 II。

## 1. 先判断能否沿用这套源码

| 检查项 | 国行 .44A 参考值 | 换固件时的要求 |
| --- | --- | --- |
| 板型与内核 | PDX203，ARM64，`4.19.157-perf+` | 工具会检查内嵌配置与版本串，其他内核需要重新选源码 |
| 原厂 boot | 100,663,296 字节，boot v2，4096 字节页，AVB 尾部 | 使用目标完整 boot，需能用内含的原厂内核还原启动载荷 |
| 驱动 | 47 个未压缩的 `.ko` | 记录目标 vendor 的真实数量，逐个比对接口 |
| 符号引用 | 内核 3,028 处、模块间 89 处、错误 0 | 其他版本数量可能变化，缺失符号和 CRC 差异都须排查 |
| 链接布局 | `selinux_state` 距内核末尾 `0x9000` | 脚本检查新内核，原厂布局仍需结合目标源码或原厂符号核对 |

[构建脚本](../build.sh)采用 [Sony 58.2.A.7.93 导入提交](https://github.com/LineageOS/android_kernel_sony_sm8250/tree/9c94df1459a777c7b6887daa87ee82fe5ea678eb)，仅从[另一提交](https://github.com/LineageOS/android_kernel_sony_sm8250/tree/690c0e7e004276985b1659b3f02d175057685c22)补齐相机、显示、视频三个 `techpack` 目录。主源码未确认与 .44A 完全对应。脚本为其他固件复用这套源码和补丁，配置、ramdisk 和 DTB 均取自目标固件。

如果原厂内核版本不同，或缺少 IKCONFIG、模块版本信息，请先寻找该固件的 Sony 源码和相应工具链，检查 `Makefile`、`arch/arm64/configs`、PDX203 板型、驱动及设备树来源。在自己的分支审查源码提交和补丁，重新核对目标布局与模块接口。仅替换版本字符串或跳过校验无法解决接口差异。

## 2. 准备环境和目标固件

照[构建环境](../android12/README.md#构建环境)安装依赖并克隆仓库，执行到设置 `PATH` 即可。以下示例在 Ubuntu 22.04 或 WSL 2 的 Bash 中，从仓库根目录按顺序操作。建议在 Linux 文件系统中工作，路径不含空格，每个目标固件使用新的目录。

```bash
export PATH="/usr/lib/llvm-14/bin:$PATH"
export PORT_DIR="$PWD/build/my-pdx203-android12"
export BUILD_ROOT="$PORT_DIR/builds"
BOOT=/path/to/boot_X-FLASH-ALL-2389.sin
```

将 `BOOT` 改成目标固件自己的单段 boot SIN 或完整原厂 boot 分区镜像。请在工作目录外另存原厂文件。不要用 Release 附件、修补过的 boot 或从其他固件提取的镜像。

准备同一固件的完整 `vendor/lib/modules`，在原始 vendor 分区上先记录 `.ko` 数量。已从固件离线提取时，可以跳过所有 ADB 命令。若从原厂系统读取，请先装好 [Android Platform Tools](https://developer.android.com/tools/releases/platform-tools)，逐项核对序列号、机型、地区、版本、当前槽和内核。以下命令仅读取状态。

```bash
adb devices
SERIAL='换成目标 Xperia 的序列号'
adb -s "$SERIAL" shell 'getprop ro.product.model; getprop ro.build.display.id; getprop ro.build.version.release; getprop ro.boot.slot_suffix; uname -r'
adb -s "$SERIAL" shell 'ls -l /vendor/lib/modules'
adb -s "$SERIAL" shell 'find /vendor/lib/modules -type f -name "*.ko" | wc -l'
```

遇到权限不足、链接指向目录外、模块压缩或数量为零时，先从固件提取并核实完整模块集。请勿将已经拉取的目录数量直接当作原始数量。

## 3. 提取配置并验证原厂重打包

```bash
python3 tools/port.py prepare --android12 "$BOOT" "$PORT_DIR"
(cd "$PORT_DIR" && sha256sum -c stock.sha256)
cat "$PORT_DIR/config.diff"
```

| 文件 | 用途 |
| --- | --- |
| `stock.img`、`stock.sha256` | 完整 boot 和输入摘要。用于发现混包，无法验证固件来源 |
| `control.img` | 原厂内核重打包对照，已核对与原厂 AVB 元数据前的启动载荷逐字节一致。恢复请用完整原厂 boot |
| `stock.config`、`config.diff` | 目标 IKCONFIG 和配置差异。减号是 .44A 参考配置，加号是当前目标 |
| `baseline.config`、`sukisu-nova.config` | 目标基线配置和加入 SukiSU Nova 的配置 |
| `android12` | 标明这是 Android 12 的工作目录，构建时用于避免混用安卓 11 命令 |

工具支持单段 tar 格式的 SIN（`boot.000`）或完整分区镜像。要求未压缩的 ARM64 内核，无额外 second 或 recovery DTBO。国行 .44A 的 boot 头里 OS 主版本字段仍为 11，打包时保留该值。脚本按原厂布局检查，其他格式需要独立分析。

先看 `config.diff`。重点检查板型、页大小、模块版本、SMP、抢占和安全选项。原厂 .44A 复现时该文件应为空。遇到其他目标的差异，先确认主源码和驱动支持相关选项，保留目标自己的配置。

## 4. 编译无 SukiSU Nova 基线版

离线提取时把 `MODULES` 设为模块目录的绝对路径。若通过原机读取，在上一步生成工作目录后再执行下面两行。

```bash
MODULES="$PORT_DIR/modules"
adb -s "$SERIAL" pull /vendor/lib/modules "$MODULES"
```

两种方式都要核对数量。在下面的提示中输入原始 vendor 记录的数字，检查本地统计值是否相同。

```bash
read -rp '请输入原始 vendor 中的 .ko 数量 ' COUNT
find "$MODULES" -type f -name '*.ko' | wc -l
JOBS=8 bash build.sh android12-baseline
```

成功时脚本输出 `layout and build checks passed` 和本次 `Image` 路径。下面把 `XXXXXXXX` 换成该路径里的随机后缀。每次构建目录都不同。检查配置变化及布局，`diff` 找到差异时返回 1。

```bash
BASE_OUT="$BUILD_ROOT/android12-baseline.XXXXXXXX/out"
diff -u "$BASE_OUT/input.config" "$BASE_OUT/.config"
cat "$BASE_OUT/include/config/kernel.release"
grep -E ' (selinux_state|__bss_stop|idmap_pg_dir|_end)$' "$BASE_OUT/System.map"
python3 tools/port.py pack "$PORT_DIR" baseline "$BASE_OUT" "$MODULES" \
  "$PORT_DIR/boot-baseline.img" --count "$COUNT"
```

在 .44A 上，Clang 10 的配置经 Clang 14 更新后，编译器版本和部分未启用选项的注释会变化。打包会核对本次输入、构建文件摘要、内核版本、RTIC 页、驱动 `vermagic`、符号 CRC 和内嵌配置。已赋值配置只允许编译器版本变化，SukiSU Nova 版额外允许开启 `CONFIG_KSU=y`。如有其他变化，需查明对应源码与配置差异。

## 5. 编译 SukiSU Nova 版

建议先按第 6 步验证对照和基线。若基线不能启动，请先排查原厂布局、驱动和内核，避免同时引入多项未知因素。保持相同的 `PORT_DIR`、`BUILD_ROOT`、`MODULES` 和 `COUNT`，执行以下命令。

```bash
JOBS=8 bash build.sh android12-port
```

将 `XXXXXXXX` 换成本次 SukiSU Nova 输出的后缀，检查最终差异再打包。

```bash
SUKISU_OUT="$BUILD_ROOT/android12-port.XXXXXXXX/out"
diff -u "$BASE_OUT/.config" "$SUKISU_OUT/.config"
python3 tools/port.py pack "$PORT_DIR" sukisu-nova "$SUKISU_OUT" "$MODULES" \
  "$PORT_DIR/boot-sukisu-nova.img" --count "$COUNT"
sha256sum "$PORT_DIR"/boot-*.img
```

两个输出都保留目标原厂 ramdisk 和 DTB，重新计算启动镜像 ID，不含原厂签名或 AVB 尾部。工具拒绝覆盖已有文件，不会写入手机。完成后执行 `unset PORT_DIR BUILD_ROOT` 即可回到固定版本流程。国行专用 `tools/pack_44a.py` 只接受已知 .44A 原厂摘要。

## 6. 实机验证和排错

修改启动镜像可能导致设备无法开机。测试前请备份数据，确认已解锁、能进入蓝灯 Fastboot、有完整原厂 boot 和可用的恢复途径。核对目标序列号和实际活动槽位，只测试一个槽位。依次测试原厂内核对照、基线、SukiSU Nova。任何一步无法启动，先恢复该槽的完整原厂 boot。

每次启动后核对槽位和运行内核，防止把自动回退认作测试成功。

```bash
adb -s "$SERIAL" shell 'getprop sys.boot_completed; getprop ro.boot.slot_suffix; cat /proc/version; getenforce'
adb -s "$SERIAL" shell 'zcat /proc/config.gz | grep "^CONFIG_KSU="'
```

确认 `sys.boot_completed` 为 1，版本信息与本次 `out/include/generated/compile.h` 相符。只有 SukiSU Nova 版应显示 `CONFIG_KSU=y`。再逐项测试触摸、网络、通话、相机、音频、充电、重启、管理器授权和所需模块。

| 现象 | 优先排查 |
| --- | --- |
| `Different kernel release` 或原厂重打包不一致 | 重新核实固件、boot 完整性、内核版本、启动头和分段方式 |
| `Unexpected vermagic` | 用 `modinfo -F vermagic /path/to/driver.ko` 检查驱动来源与编译选项 |
| `missing or mismatched` | 在 `Module.symvers` 中查符号，核对驱动集、配置和导出声明，保留真实 CRC |
| `differs from build input` | 检查是否选错工作目录、构建类型或输出目录。修改配置后重新编译 |
| `Failed checks: RTIC offset` | 复查链接脚本、`System.map` 和原厂符号位置 |
| 对照能启动，基线卡 Sony | 核对源码、工具链、内核布局、模块接口及设备树 |
| 仅 SukiSU Nova 版异常 | 对比两次编译的最终配置、补丁、启动日志和管理器版本 |

反馈时可在 [Issues](https://github.com/kel02073/Xperia-1-II-SukiSU-Nova/issues) 写明型号、地区、完整固件号、原厂 boot 摘要、内核版本、项目提交、模块检查结果、测试槽位及每一步的结果。请移除序列号、IMEI、用户名和本机路径，保留必要的报错片段即可。
