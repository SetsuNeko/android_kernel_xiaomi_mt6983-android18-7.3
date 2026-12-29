# SPDX-License-Identifier: GPL-2.0
DTC_INCLUDE += $(srctree)/arch/arm64/boot/dts/vendor

# Base DTB needs __symbols__ and overlays need fixups for bootloader DTBO merge.
DTC_FLAGS += -@

dtb-$(CONFIG_ARCH_MEDIATEK) += mt6983.dtb
dtb-$(CONFIG_TARGET_PRODUCT_DAUMIER) += daumier.dtbo
