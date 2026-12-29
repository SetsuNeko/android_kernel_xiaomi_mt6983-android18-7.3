# common KOs
obj-$(CONFIG_MTK_LOW_POWER_MODULE) += v1/

# platform dependent  KOs
ifneq ($(filter y m,$(CONFIG_MTK_LPM_MT6873)),)
ifneq ($(wildcard $(src)/mt6873),)
obj-$(CONFIG_MTK_LPM_MT6873) += mt6873/
endif
endif
ifneq ($(filter y m,$(CONFIG_MTK_LPM_MT6853)),)
ifneq ($(wildcard $(src)/mt6853),)
obj-$(CONFIG_MTK_LPM_MT6853) += mt6853/
endif
endif

ifneq ($(filter y m,$(CONFIG_MTK_LPM_MT6855)),)
ifneq ($(wildcard $(src)/mt6855),)
obj-$(CONFIG_MTK_LPM_MT6855) += mt6855/
endif
endif

ifneq ($(filter y m,$(CONFIG_MTK_LPM_MT6879)),)
ifneq ($(wildcard $(src)/mt6879),)
obj-$(CONFIG_MTK_LPM_MT6879) += mt6879/
endif
endif

ifneq ($(filter y m,$(CONFIG_MTK_LPM_MT6893)),)
ifneq ($(wildcard $(src)/mt6893),)
obj-$(CONFIG_MTK_LPM_MT6893) += mt6893/
endif
endif

ifneq ($(filter y m,$(CONFIG_MTK_LPM_MT6895)),)
ifneq ($(wildcard $(src)/mt6895),)
obj-$(CONFIG_MTK_LPM_MT6895) += mt6895/
endif
endif

ifneq ($(filter y m,$(CONFIG_MTK_LPM_MT6983)),)
ifneq ($(wildcard $(src)/mt6983),)
obj-$(CONFIG_MTK_LPM_MT6983) += mt6983/
endif
endif

