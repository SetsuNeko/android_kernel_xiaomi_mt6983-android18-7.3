# debug KOs for ssc
ifneq ($(filter y m,$(CONFIG_MTK_SSC_DBG_V1)),)
ifneq ($(wildcard $(src)/v1),)
obj-$(CONFIG_MTK_SSC_DBG_V1) += v1/
endif
endif

ifneq ($(filter y m,$(CONFIG_MTK_SSC_DBG_V2)),)
ifneq ($(wildcard $(src)/v2),)
obj-$(CONFIG_MTK_SSC_DBG_V2) += v2/
endif
endif
