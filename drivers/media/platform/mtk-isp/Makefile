# SPDX-License-Identifier: GPL-2.0
# kconfig >= 6.9 writes string values to auto.conf without quotes,
# so normalise before comparing against the vendor product names.
PRODUCT_NAME := $(subst ",,$(CONFIG_BUILD_PRODUCT_NAME))

obj-$(CONFIG_VIDEO_MTK_ISP_HCP) += mtk-hcp/
obj-$(CONFIG_VIDEO_MTK_ISP_IMGSYS) += imgsys/
obj-$(CONFIG_VIDEO_MTK_ISP_CAMSYS) += camsys/
obj-$(CONFIG_VIDEO_MTK_ISP_IPESYS) += mtk-ipesys-me/

subdir-ccflags-y += -D__XIAOMI_CAMERA__
ifeq ($(PRODUCT_NAME),yuechu)
subdir-ccflags-y += -DYUECHU_CAM
endif
ifeq ($(PRODUCT_NAME),aristotle)
subdir-ccflags-y += -DARISTOTLE_CAM
endif
ifeq ($(PRODUCT_NAME),daumier)
subdir-ccflags-y += -DDAUMIER_CAM
endif
