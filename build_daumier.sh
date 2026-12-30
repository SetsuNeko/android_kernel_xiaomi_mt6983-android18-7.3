#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0
# One-command reproducible built-in (=y) build script for daumier (MT6983) on ACK android18-7.3.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OUT_DIR="${OUT_DIR:-$ROOT_DIR/out}"
JOBS="${JOBS:-$(nproc)}"
USE_CCACHE="${USE_CCACHE:-1}"

MAKE_ARGS=(
    -C "$ROOT_DIR"
    "O=$OUT_DIR"
    ARCH=arm64
    LLVM=1
    LLVM_IAS=1
)

if [[ "$USE_CCACHE" == "1" ]] && command -v ccache >/dev/null 2>&1; then
    MAKE_ARGS+=("CC=ccache clang")
fi

echo "==> Merging gki_defconfig + vendor/daumier_builtin.config"
mkdir -p "$OUT_DIR"
ARCH=arm64 LLVM=1 LLVM_IAS=1 \
    "$ROOT_DIR/scripts/kconfig/merge_config.sh" -m -O "$OUT_DIR" \
    "$ROOT_DIR/arch/arm64/configs/gki_defconfig" \
    "$ROOT_DIR/arch/arm64/configs/vendor/daumier_builtin.config"

make "${MAKE_ARGS[@]}" olddefconfig

echo "==> Building Image.gz and mt6983.dtb (-j$JOBS)"
make "${MAKE_ARGS[@]}" -j"$JOBS" \
    Image.gz \
    vendor/mediatek/mt6983.dtb

echo "==> Wrapping mt6983.dtb into 64-byte MTK LK dt_table (0xd7b7ab1e) for vendor_boot.img"
python3 "$ROOT_DIR/scripts/repack_os2_images.py" wrap-dtb \
    "$OUT_DIR/arch/arm64/boot/dts/vendor/mediatek/mt6983.dtb" \
    "$OUT_DIR/arch/arm64/boot/dts/vendor/mediatek/mt6983_vendor_boot.dtb"

echo "==> Build complete:"
ls -lh \
    "$OUT_DIR/arch/arm64/boot/Image" \
    "$OUT_DIR/arch/arm64/boot/Image.gz" \
    "$OUT_DIR/arch/arm64/boot/dts/vendor/mediatek/mt6983.dtb" \
    "$OUT_DIR/arch/arm64/boot/dts/vendor/mediatek/mt6983_vendor_boot.dtb"
