#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0
# Standalone out-of-tree KernelSU v3 LKM (kernelsu.ko) builder for daumier ACK android18-7.3.
# Does NOT modify the kernel tree or enable CONFIG_KSU=y (keeps KSU strictly as loadable LKM).
set -euo pipefail

KSU_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
KERNEL_DIR="$(cd "$KSU_DIR/.." && pwd)"
OUT_DIR="${OUT_DIR:-$KERNEL_DIR/out}"
KSU_OUT="${KSU_OUT:-$KSU_DIR/out}"
JOBS="${JOBS:-$(nproc)}"
USE_CCACHE="${USE_CCACHE:-1}"
KSU_VERSION="${KSU_VERSION:-32787}"

if [[ ! -f "$OUT_DIR/vmlinux" ]]; then
    echo "ERROR: $OUT_DIR/vmlinux not found. Build the kernel first (./build_daumier.sh)." >&2
    exit 1
fi

MAKE_ARGS=(
    ARCH=arm64
    LLVM=1
    LLVM_IAS=1
)
if [[ "$USE_CCACHE" == "1" ]] && command -v ccache >/dev/null 2>&1; then
    MAKE_ARGS+=("CC=ccache clang")
fi

# 1. Ensure out/scripts/module.lds and UAPI headers (for preinit/runner.elf) exist and are up to date
if [[ ! -f "$OUT_DIR/scripts/module.lds" || "$OUT_DIR/include/config/auto.conf" -nt "$OUT_DIR/scripts/module.lds" ]]; then
    echo "==> Running modules_prepare to generate scripts/module.lds"
    make -C "$KERNEL_DIR" O="$OUT_DIR" "${MAKE_ARGS[@]}" modules_prepare
fi
if [[ ! -f "$OUT_DIR/usr/include/linux/unistd.h" ]]; then
    echo "==> Installing UAPI headers into $OUT_DIR/usr/include"
    make -C "$KERNEL_DIR" O="$OUT_DIR" "${MAKE_ARGS[@]}" headers
fi

# 2. KernelSU v3 LKM requires a 0-byte __versions section (matching official ddk-min builds)
#    so ksuinit can relocate symbols at boot. Temporarily hide Module.symvers if present.
RESTORE_SYMVERS=0
if [[ -f "$OUT_DIR/Module.symvers" ]]; then
    mv "$OUT_DIR/Module.symvers" "$OUT_DIR/.Module.symvers.ksu_bak"
    RESTORE_SYMVERS=1
fi
cleanup() {
    if [[ "$RESTORE_SYMVERS" == "1" && -f "$OUT_DIR/.Module.symvers.ksu_bak" ]]; then
        mv "$OUT_DIR/.Module.symvers.ksu_bak" "$OUT_DIR/Module.symvers"
    fi
}
trap cleanup EXIT

echo "==> Building KernelSU LKM (kernelsu.ko, KSU_VERSION=$KSU_VERSION)"
rm -rf "$KSU_OUT"
mkdir -p "$KSU_OUT"

make -C "$OUT_DIR" \
    M="$KSU_DIR/kernel" \
    MO="$KSU_OUT" \
    "${MAKE_ARGS[@]}" \
    CONFIG_KSU=m \
    KSU_VERSION="$KSU_VERSION" \
    KBUILD_MODPOST_WARN=1 \
    -j"$JOBS" modules

echo "==> Running official KernelSU check_symbol against $OUT_DIR/vmlinux"
clang "$KSU_DIR/kernel/tools/check_symbol.c" -o "$KSU_OUT/check_symbol"
"$KSU_OUT/check_symbol" "$KSU_OUT/kernelsu.ko" "$OUT_DIR/vmlinux"

echo "==> Stripping debug info -> $KSU_OUT/android18-7.3_kernelsu.ko"
llvm-strip -d "$KSU_OUT/kernelsu.ko" -o "$KSU_OUT/android18-7.3_kernelsu.ko"

echo "==> KernelSU LKM build & symbol verification PASSED:"
ls -lh "$KSU_OUT/kernelsu.ko" "$KSU_OUT/android18-7.3_kernelsu.ko"
modinfo "$KSU_OUT/android18-7.3_kernelsu.ko"
