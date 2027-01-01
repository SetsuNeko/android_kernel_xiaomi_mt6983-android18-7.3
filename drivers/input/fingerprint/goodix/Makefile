#
# Makefile for the Goodix fingerprint TEE driver (gf_spi_tee).
#
# Ported from refs/xaga-7.3 (7.3.0) for daumier.
#

ccflags-y += -I$(srctree)/drivers/misc/mediatek/include/mt-plat
ccflags-y += -I$(srctree)/drivers/misc/mediatek/base/power/include
ccflags-y += -I$(srctree)/drivers/misc/mediatek/include

ccflags-y += -I$(srctree)/drivers/tee/teei/400/tz_driver/include/
ccflags-y += -I$(srctree)/drivers/tee/teei/400/common/include/

# daumier 7.3 builds the upstream-style spi-mt65xx (CONFIG_SPI_MT65XX=y) and
# has no legacy drivers/spi/mediatek/mtk_spi.h.  The driver selects its REE
# SPI path via CONFIG_SPI_MT65XX_MODULE, so force the generic SPI branch.
ccflags-y += -DCONFIG_SPI_MT65XX_MODULE

# Kconfig >= 6.9 writes string values to auto.conf without quotes.
PRODUCT_NAME := $(subst ",,$(CONFIG_BUILD_PRODUCT_NAME))
ifneq ($(filter daumier, $(PRODUCT_NAME)),)
ccflags-y += -DCONFIG_PRODUCT_DAUMIER_FP
else ifneq ($(filter plato, $(PRODUCT_NAME)),)
ccflags-y += -DCONFIG_PRODUCT_PLATO_FP
endif

obj-$(CONFIG_GOODIX_FINGERPRINT) += gf_spi_tee.o
