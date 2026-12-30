# 给 Xperia 1 II 的其他 Android 11 固件编译 SukiSU Nova

**简体中文** | [English](porting-58.1.A.5.xxx.en.md)

本教程适合有 **Xperia 1 II（pdx203）、Android 11、58.1.A.5.xxx** 原厂固件的开发者。目标是先用该固件自己的配置、ramdisk 和设备树做出能启动的基线版，再加入 SukiSU Nova。**不同尾号不能据此认定可以通刷。**

在 Android 11 的 `58.1.A.5.xxx` 系列中，目前仅实机验证了国行 XQ-AT72 的 `58.1.A.5.530-R29B`。第一次练习建议用这版复现下表，再换成你自己的固件。表中数值仅作对照。Android 12 请参阅[国行 .44A 说明](../android12/README.md)。

| 步骤 | 国行 .530 的结果 | 换版本时关注什么 |
| --- | --- | --- |
| 读取原厂 boot | 100,663,296 字节，Android boot v2 | 来自目标机型、地区和完整构建号 |
| 提取内核 | ARM64，`4.19.125-perf+`，PDX203 | 内核版本、板型、模块版本选项 |
| 原厂内核重打包 | 启动载荷逐字节相同，实机能启动 | 确认目标固件的打包布局 |
| 无 SukiSU Nova 基线版 | 能启动，47 个模块、3,107 处符号引用通过检查 | 先排除内核、驱动及设备树问题 |
| SukiSU Nova | 能启动，管理器可打开，SELinux 为 Enforcing | 单独验证授权、硬件功能与重启稳定性 |

### 为什么从这套补丁开始

Sony 的 [`fe1c3e7` 提交](https://github.com/sonyxperiadev/kernel-copyleft/commit/fe1c3e7a4fa9c6f7c3dea872d1f9b16a74a4fa35) 标注的是 Xperia 5 II 的 `58.1.A.5.55B`。这棵源码树也有 Xperia 1 II 的 PDX203 配置。我们用后者编译，调整了 GSI 符号声明和 RTIC 内存布局，再用 .530 原厂 ramdisk 和 DTB 打包。这个组合在 XQ-AT72 上启动成功。相同的版本前缀无法证明另一台手机的硬件配置、驱动接口和启动镜像布局相同。

本教程针对 **Xperia 1 II**。请勿因上游提交标题中有 Xperia 5 II 就把这些配置或镜像用于 Xperia 5 II。

## 1. 准备目标设备和材料

按 [README 的构建环境说明](../android11/README.md#构建环境)安装依赖并克隆仓库。执行到设置 `PATH` 即可。以下示例在 Ubuntu 22.04 或 WSL 2 的 **Bash** 中，从仓库根目录执行。建议在同一终端操作。WSL 下请将工作目录放在 Linux 文件系统中。

```bash
sudo apt install -y kmod
export PATH="/usr/lib/llvm-14/bin:$PATH"
export PORT_DIR="$PWD/build/my-pdx203-test"
export BUILD_ROOT="$PORT_DIR/builds"
```

每个固件用一个新的 `PORT_DIR`，例如把 `my-pdx203-test` 换成机型、地区和完整版本号。仓库已忽略 `build/`。请勿将固件、设备日志、个人信息或密钥提交到 Git。

需要以下材料。

- 原厂刷机包里的 `boot_X-FLASH-ALL-….sin` 或完整原厂 `boot.img`。请从自己可信的固件副本获取，并在工作目录外单独保存原件。
- **同一固件**的完整 `vendor/lib/modules` 目录以及在原始目录记录的模块数量。不要混用其他版本的驱动，也不要只收集当前已经加载的模块。
- 如要真机测试，请先备份个人数据、确认设备已解锁，并验证能进入蓝灯 Fastboot 且有恢复原厂 boot 的途径。构建、检查和打包均可离线进行，首次获取源码需联网或提供本地 Git 仓库。

### 从正在运行的原厂系统核对版本和收集驱动

已从同版固件的 vendor 分区提取驱动时，可以跳到第 2 步。否则，在已安装 [Android Platform Tools](https://developer.android.com/tools/releases/platform-tools) 且能识别手机的终端操作。以下是 Bash 示例。WSL 无法识别 USB 时，可在 Windows 上用 adb 读取，再把模块目录复制到 Linux。

```bash
adb devices
SERIAL='替换为目标手机序列号'
adb -s "$SERIAL" shell 'getprop ro.product.model; getprop ro.build.display.id; getprop ro.build.version.release; getprop ro.boot.slot_suffix; uname -r'
adb -s "$SERIAL" shell 'ls -l /vendor/lib/modules'
adb -s "$SERIAL" shell 'find /vendor/lib/modules -type f -name "*.ko" | wc -l'
```

记下原机输出的数量。若提示无权限、目录为空、存在压缩模块或链接指向其他目录，请先从对应固件提取并核对完整模块集。不要根据一个可能不完整的下载目录反推预期数量。工具只接受未压缩的 `.ko` 文件。

## 2. 提取配置，先做原厂内核对照

把下面的输入路径换成自己的 boot SIN 或完整 boot 镜像。程序仅从单段 tar 格式的 SIN 中读取 `boot.000`，不会把归档内容解压到任意路径。

```bash
python3 tools/port.py prepare /path/to/boot_X-FLASH-ALL-2389.sin "$PORT_DIR"
(cd "$PORT_DIR" && sha256sum -c stock.sha256)
cat "$PORT_DIR/config.diff"
```

| 生成文件 | 用途 |
| --- | --- |
| `stock.img`、`stock.sha256` | 完整分区副本和本次输入的校验记录。摘要用于防止混包，无法证明来源可信。 |
| `control.img` | 保留原厂内核的重打包对照，已核对其内容与原厂 AVB 元数据前的启动载荷相同。恢复时用原厂完整镜像。 |
| `stock.config`、`config.diff` | 内核内嵌配置和它与项目 .530 基线配置的差异。减号代表项目基线，加号代表目标固件。 |
| `baseline.config`、`sukisu-nova.config` | 分别用于两次构建。后者在目标配置上加入 SukiSU Nova 选项，关闭 KPM、SUSFS、调试和 ADB Root。 |

工具支持带 AVB 尾部、4096 字节页、无额外 second / recovery DTBO 载荷的 Android 11 [boot v2](https://source.android.com/docs/core/architecture/bootloader/boot-image-header)，要求未压缩的 ARM64 内核、内嵌 IKCONFIG 和 `4.19.125-perf+`。它不能凭文件名确认销售地区或完整固件号，也不验证厂商签名。

**先读差异再编译。** 在 .530 上，原厂是 Clang 10.0.7，项目使用 Clang 14。还会看到 Sony 板型选项和 `CONFIG_UNIX_SCM` 的差异。目标使用不同板型、内核版本、页大小、分区布局或缺少内嵌配置时，请先检查对应源码和工具链。不要把 .530 的配置直接覆盖过去，也不要通过跳过校验让它继续。

## 3. 核对驱动，编译基线版

下面的 `MODULES` 应指向一个独立的模块目录。任选一种来源。如果使用原机，先确保目标目录尚不存在，再执行 `adb pull`。若已有提取好的驱动，直接把 `MODULES` 改成该目录的绝对路径，并跳过 `adb pull`。

```bash
MODULES="$PORT_DIR/modules"
adb -s "$SERIAL" pull /vendor/lib/modules "$MODULES"
read -rp '输入在原机或原始 vendor 分区记录的 .ko 数量：' COUNT
find "$MODULES" -type f -name '*.ko' | wc -l
```

确认两边数量相符后再继续。驱动的实际接口仍需检查。

```bash
JOBS=8 bash build.sh baseline
```

脚本会新建独立构建目录。假如构建末尾输出的是 `…/baseline.ABC123xy/out/arch/arm64/boot/Image`，下面的 `XXXXXXXX` 就换成 `ABC123xy`。先检查 `olddefconfig` 最终保留了哪些选项，`diff` 显示差异时返回 1 属于正常现象。

在 .530 复现时日志中出现过 `find: ‘arch/arm64/boot/dts/’: No such file or directory`。这里构建的目标是 `Image`，打包时另取目标固件的原厂 DTB。请确认脚本正常退出、打印 `layout and build checks passed` 和最终路径，且 `out/build.sha256` 已生成。若有编译或链接错误，先解决第一条错误。

```bash
BASE_OUT="$BUILD_ROOT/baseline.XXXXXXXX/out"
diff -u "$BASE_OUT/input.config" "$BASE_OUT/.config"
cat "$BASE_OUT/include/config/kernel.release"
grep -E ' (selinux_state|__bss_stop|idmap_pg_dir|_end)$' "$BASE_OUT/System.map"
```

确认板型和关键选项没有意外变化。项目使用 GNU ld 和专用 RTIC 页布局，检查 `selinux_state` 位于清零范围内，且距内核末端 `0x9000`。这个数值来自 .530，工具只对**新编译的内核**做这项检查。若目标内核布局有差异，需人工分析链接脚本，不能据此推定兼容。

```bash
python3 tools/port.py pack "$PORT_DIR" baseline "$BASE_OUT" "$MODULES" \
  "$PORT_DIR/boot-baseline.img" --count "$COUNT"
```

打包前会核对本次构建与输入的关联、内核布局、驱动 `vermagic` 和[模块符号版本](https://source.android.com/docs/core/architecture/kernel/loadable-kernel-modules)。对于已知的国行 .530 原厂镜像，仍严格要求 47 个模块、3,018 处内核引用和 89 处模块间引用。其他镜像按你记录的数量逐项核对实际引用。缺少符号或 CRC 不同都会停止。

## 4. 基线通过后再构建 SukiSU Nova

先按第 5 步测试对照和基线。基线卡在 Sony 标志时，先排查基线。通过后，在同一个终端用相同的 `PORT_DIR`、`MODULES` 和 `COUNT` 继续。

```bash
JOBS=8 bash build.sh sukisu-nova
```

将 `SUKISU_OUT` 换成本次实际目录，检查两版最终配置的差异，确认新增的功能符合预期。

```bash
SUKISU_OUT="$BUILD_ROOT/sukisu-nova.XXXXXXXX/out"
diff -u "$BASE_OUT/.config" "$SUKISU_OUT/.config"
python3 tools/port.py pack "$PORT_DIR" sukisu-nova "$SUKISU_OUT" "$MODULES" \
  "$PORT_DIR/boot-sukisu-nova.img" --count "$COUNT"
```

打包工具不会覆盖已有文件。两个版本都从目标 `stock.img` 读取 ramdisk 和 DTB，输出不含原厂签名和 AVB 尾部。修改输入配置后需要重新编译。要返回仓库默认的 .530 流程，执行 `unset PORT_DIR BUILD_ROOT`。原有 `tools/repack.py` 仍只接受已知的 .530 镜像。

## 5. 如何判断移植到了哪一步

工具不会操作手机。先核对[当前 A/B 槽位](https://source.android.com/docs/core/ota/ab)和设备序列号，保留恢复所需的原厂完整 boot。国行 .530 实测时使用 A 槽，其他设备请按实际槽位处理。不要同时写入两个槽位。

| 测试顺序 | 结果异常时优先检查 |
| --- | --- |
| ① 原厂内核对照 `control.img` | 核对原厂镜像来源、启动头布局、签名要求和槽位 |
| ② `boot-baseline.img` | 检查原厂配置、补丁、工具链、链接布局、模块版本和硬件功能 |
| ③ `boot-sukisu-nova.img` | 对比基线的最终配置和日志，核对管理器版本及 SukiSU Nova 初始化状态 |

每次测试后先确认没有自动回退到另一槽，再检查运行的版本。以下命令只读取状态。

```bash
adb -s "$SERIAL" shell 'getprop sys.boot_completed; getprop ro.boot.slot_suffix; cat /proc/version; getenforce'
adb -s "$SERIAL" shell 'zcat /proc/config.gz | grep "^CONFIG_KSU="'
```

对照版和基线版不应出现 `CONFIG_KSU=y`。若系统不提供 `/proc/config.gz`，可对照构建目录下的 `include/generated/compile.h` 和运行中的 `/proc/version`。只有启动完成、槽位正确且编译信息相符，才能记录为该镜像启动成功。再检查触控、蜂窝网络、Wi-Fi、蓝牙、相机、音频、充电和多次重启。应用授权和模块功能应各自验证。

任一步卡开机，先按已准备好的恢复方式将原厂完整 boot 恢复到测试槽位，再排查原因。不要连续换刷不同固件的成品碰运气。

### 常见停止原因

| 提示 | 处理方法 |
| --- | --- |
| `Expected a single boot.000` | 输入不是受支持的单段 boot SIN。先用适合该固件的工具提取完整 boot 分区，再按第 2 步操作。 |
| `Original kernel repack does not match` | 先检查镜像是否完整、是否已有修改，核对头部、分段及填充。原厂内核对照不通过就不要继续打包。 |
| `Unexpected vermagic` | 用 `modinfo -F vermagic /path/to/driver.ko` 核对驱动来源及版本，比较配置中的 SMP、抢占、模块卸载和符号版本选项。 |
| `missing or mismatched` | 按提示的模块和符号名查 `Module.symvers`。先核对模块集是否完整，再检查配置、导出声明和源码差异。不要改写 CRC 数字。 |
| `differs from build input` | 检查当前 `PORT_DIR`、两版的 `out` 路径和输入配置。改动配置后需重新构建。 |
| `Failed checks: RTIC offset` | 回查 `System.map` 和目标内核布局。原厂符号地址未核实前请保留此检查。 |

## 6. 分享复现结果

欢迎在 [Issues](https://github.com/kel02073/Xperia-1-II-SukiSU-Nova/issues) 按下面的格式反馈。请删去序列号、IMEI、用户名和本机路径，无需上传原厂镜像或整包日志。

```text
型号 / 地区 / 完整固件号 / Android 版本
原厂 boot SHA-256 / 原厂 uname -r
项目提交号 / 编译器和链接器版本
驱动数量 / core、vendor、errors 三个检查结果
对照版、基线版、SukiSU Nova 版各自的启动结果与实际槽位
硬件测试 / 管理器 / 应用授权 / 未测项目
第一条错误及其上下文，或为该版本额外修改的配置与补丁
```
