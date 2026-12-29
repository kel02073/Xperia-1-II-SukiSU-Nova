#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")" && pwd -P)
mode=${1:-sukisu-nova}
case "$mode" in
  nova) mode=sukisu-nova ;;  # Backward-compatible argument
  sukisu-nova|baseline) ;;
  *) echo 'Usage: bash build.sh [sukisu-nova|baseline]' >&2; exit 2 ;;
esac

config_dir=$root/configs
if [[ -n ${PORT_DIR:-} ]]; then
    config_dir=$(cd "$PORT_DIR" && pwd -P)
    test -s "$config_dir/$mode.config" || { echo "Missing $mode.config" >&2; exit 1; }
    (cd "$config_dir" && sha256sum -c stock.sha256)
fi

sony_sha=fe1c3e7a4fa9c6f7c3dea872d1f9b16a74a4fa35
sukisu_nova_sha=4bec532dd447e2852aa8932afa768255350c103a
sony_remote=${SONY_REMOTE:-https://github.com/sonyxperiadev/kernel-copyleft.git}
sukisu_nova_remote=${SUKISU_NOVA_REMOTE:-${NOVA_REMOTE:-https://github.com/SukiSU-Nova/SukiSU-Nova.git}}
jobs=${JOBS:-$(nproc)}
[[ "$jobs" =~ ^[1-9][0-9]*$ ]] || { echo 'Invalid JOBS' >&2; exit 2; }
for tool in git clang aarch64-linux-gnu-ld aarch64-linux-gnu-as aarch64-linux-gnu-elfedit make python3; do
    command -v "$tool" >/dev/null || { echo "Missing $tool" >&2; exit 1; }
done
work=${BUILD_ROOT:-"$root/build"}
mkdir -p "$work"
work=$(cd "$work" && pwd -P)
[[ "$work" != *[[:space:]]* ]] || { echo 'Use a BUILD_ROOT without spaces' >&2; exit 1; }
run=$(mktemp -d "$work/$mode.XXXXXXXX")
echo "Build directory: $run"
kernel=$run/kernel
out=$run/out
mkdir "$out"

fetch_tree() {
    local dir=$1 url=$2 sha=$3 branch=$4
    git init -q "$dir"
    git -C "$dir" fetch -q --no-tags --depth=1 "$url" "$sha"
    git -C "$dir" checkout -q -b "$branch" FETCH_HEAD
    [[ $(git -C "$dir" rev-parse HEAD) == "$sha" ]]
}
fetch_tree "$kernel" "$sony_remote" "$sony_sha" xperia
extra=()
if [[ "$mode" == sukisu-nova ]]; then
    fetch_tree "$run/sukisu-nova" "$sukisu_nova_remote" "$sukisu_nova_sha" builtin
    git -C "$kernel" apply "$root/patches/sukisu-nova-kernel.patch"
    git -C "$run/sukisu-nova" apply "$root/patches/sukisu-nova-compat.patch"
    ln -s ../../sukisu-nova/kernel "$kernel/drivers/kernelsu"
    test -f "$kernel/drivers/kernelsu/Kconfig"
    extra=(CURL_BIN=false KSU_VERSION=30201 KSU_GITHUB_VER=3.0.0)
else
    git -C "$kernel" apply "$root/patches/baseline.patch"
    extra=('KCFLAGS=-Wno-initializer-overrides -Wno-unused-value -Wno-format -Wno-sign-compare -Wno-format-zero-length -Wno-uninitialized -Wno-pointer-to-enum-cast')
fi
cp "$config_dir/$mode.config" "$out/.config"
if [[ -n ${PORT_DIR:-} ]]; then
    cp "$config_dir/stock.sha256" "$out/stock.sha256"
    cp "$out/.config" "$out/input.config"
fi
export KBUILD_BUILD_USER=xperia KBUILD_BUILD_HOST=local
make -C "$kernel" -j"$jobs" O="$out" ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- \
    CLANG_FLAGS='--target=aarch64-linux-gnu --prefix=/usr/bin/aarch64-linux-gnu- -no-integrated-as' \
    CC=clang LD=aarch64-linux-gnu-ld LOCALVERSION=+ "${extra[@]}" \
    CFLAGS_session.o=-Wno-error=unused-but-set-variable \
    CFLAGS_lsm.o=-fno-builtin-stpcpy CFLAGS_tty_io.o=-fno-builtin-stpcpy olddefconfig Image
python3 "$root/tools/check.py" "$out" "$mode"
if [[ -n ${PORT_DIR:-} ]]; then
    (cd "$out" && sha256sum arch/arm64/boot/Image .config System.map Module.symvers input.config stock.sha256 > build.sha256)
fi
echo "Image: $out/arch/arm64/boot/Image"
