# Xiaomi 12 Pro 天玑版 (`daumier` / MT6983) ACK `android18-7.3` Built-in (`=y`) 移植与构建记录

> [!IMPORTANT]
> **当前构建状态：全量 Built-in (`=y`) 编译链接 100% 通过（Exit 0）**
> - **目标仓库**：`/home/antigravity/android_kernel_xiaomi_mt6983-android18-7.3`
> - **目标分支**：`daumier-android18-7.3`（HEAD = `635aa5a1bb08`，11 个原子提交，工作区 100% 干净）
> - **上游基线**：纯净 AOSP ACK `android18-7.3`（Linux `7.3.2`，base `af63e347589d`）
> - **核心内核侵入度**：**0 处改动**（`git diff af63e3475..HEAD -- kernel/ mm/ fs/ init/` 输出为空）
> - **内核 Banner**：`Linux version 7.3.2-4k-g635aa5a1bb08 (antigravity@devbox) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) # SMP PREEMPT`

---

## 1. 产出产物与校验信息

所有 Phase-1 目标驱动均以 **`=y` Built-in** 方式直接链接进 `vmlinux` / `Image.gz`，不依赖任何外部 `.ko` 加载顺序即可在真机上做第一阶段点亮验证：

| 产物文件 | 大小 | 类型 / 说明 | SHA256 |
| :--- | ---: | :--- | :--- |
| `out/arch/arm64/boot/Image.gz` | 18 MB | ARM64 4K 页压缩内核镜像（含全部 Phase-1 驱动） | `d43f208b848a4ab9a6c9e5dcf15170b2362701a7705297ee3f38c730515ecb28` |
| `out/arch/arm64/boot/Image` | 45 MB | 未压缩 ARM64 启动镜像（46,383,616 字节） | — |
| `out/vmlinux` | 253 MB | ELF 64-bit ARM64 PIE 静态链接镜像（含 `debug_info`，250,764 个已定义符号） | BuildID `d1a174a439d41f035a3928ec9bf0c95e7a90e49d` |
| `out/arch/arm64/boot/dts/vendor/mediatek/mt6983.dtb` | 328 KB | MT6983 SoC 基础设备树 | `232545faa7bd2177f94ebce888624e1c6870bf37cc1c19f6357ec334a05955fc` |
| `out/arch/arm64/boot/dts/vendor/mediatek/daumier.dtbo` | 66 KB | `daumier` 板级 Overlay（与 `mt6983.dtb` 经 `fdtoverlay` 零错误合并为 370 KB / 14,341 行 DTS） | `9ec63f769c661e666bbc3fb180f88871b962b6e5c20f3d4947b65b9625e6e1ba` |

---

## 2. 11 个原子提交历史（纯净 ACK `android18-7.3` 之上）

所有移植工作严格按子系统拆分，不夹带任何 `MT6895`/`MT6853`/`MT6873`/`L16`/`PLATO` 无关垃圾代码：

| 顺序 | Commit SHA | 提交说明 | 核心覆盖内容 |
| :---: | :--- | :--- | :--- |
| 0 (Base) | `af63e3475` | `ANDROID: vendor_hooks: add vendor hook for nanosleep syscall` | 纯净上游 ACK `android18-7.3` (Linux 7.3.2) |
| 1 | `8f49748ca` | `daumier: add minimal Kbuild/DTBO, Kconfig.xiaomi and compat declaration glue` | DTBO 构建支持、`Kconfig.xiaomi`（`TARGET_PRODUCT_DAUMIER`）、精简 compat 声明胶水 |
| 2 | `bf88e507a` | `arm64: dts: mt6983: import daumier/MT6983 device trees with ACK 7.3 fixes` | `mt6983.dts`、`daumier.dts`、`daumier-mt6983.dtsi`、PMIC/电池/触摸/Trusty DTSI 与 `dt-bindings` |
| 3 | `a76c0d927` | `soc/clk/pinctrl/pmic: port MT6983 core platform, PMICs, DMA-BUF mtk_mm and gki-compat` | SCPSYS、MT6983 时钟树、PinCtrl、MT6363/MT6373/MT6375/MT6685/MT6338 PMIC、DMA-BUF `mtk_mm`、`gki-compat` |
| 4 | `86212c9a8` | `iommu/cmdq/mt6983: port IOMMU, SMI, MMQOS, tinysys, real GCE and fix mtk_iova_map NULL deref` | DISP/MDP/APU IOMMU、SMI、MMQOS、SCP/VCP/SSPM/MCUPM、**真 GCE/CMDQ (`cmdq-platform-mt6983`)** 与 `mtk_iova_map` 空指针修复 |
| 5 | `919746f44` | `usb/power: port MTU3, XSPHY, MT6375 TCPC/charger, BQ28Z610, SC8561 and PD/QC stack` | USB3 `mtu3` + `xsphy`（ADB/Dual-Role）、MT6375 TCPC/Charger/Gauge、BQ28Z610、SC8561、XMUSB350、PD/QC 电荷泵管理 |
| 6 | `7cd918486` | `tee: port Microtrust TEEI v400 (with 7.3 affinity/DMA32 fixes), Trustonic and MASP` | Microtrust TEEI v400（含 `-DDAUMIER_SET_PRIORITY` 与 4 项 7.3 修复）、Trustonic GUD v510、GenieZone、Trusted Mem、MASP、Widevine |
| 7 | `1b07850c9` | `drm/mediatek: port mediatek_v2, mi_disp, L2M 2K LTPO OLED panel and disp LEDs to ACK 7.3` | DRM `mediatek_v2`、`mi_disp`、**L2M 2K LTPO OLED 面板（配平 `vibr`/`vaud18` 投票）**、`leds-mtk-disp`、`pwm-mtk-disp` |
| 8 | `5f3f6e4d8` | `daumier: port Touch (L2m_fts_spi), Mali r32p1 MT6983 GPU, Thermal, MML, EMI, SPMI/MBOX and built-in Kbuild wiring` | ST FTS v521 SPI 触摸 (`L2m_fts_spi`) + `xiaomi-touch`、**Mali-G710 MC10 `r32p1` (CSF, MT6983)** + `gpufreq_mt6983` / `gpudfd` / `gpueb` / `ged`、LVTS + `mi_thermal`、MML、EMI、厂商 SPMI PMIF |
| 9 | `f4137a92c` | `daumier: add built-in (=y) defconfig overlay, build_daumier.sh and rpmsg/PMIC Kconfig fixes` | [daumier_builtin.config](../arch/arm64/configs/vendor/daumier_builtin.config)、[build_daumier.sh](../build_daumier.sh) 与 Kconfig 依赖收口 |
| 10 | `d42e2d690` | `daumier: fix ACK 7.3 APIs across pinctrl-mt6983/mt6373, L2m_fts_spi, panel-l2m, Mali r32p1, MFD/IIO and MTK drivers` | 全面修复 ACK 7.3 API 变更：自动生成 245 引脚 `mt6983-eint-pin.inc`、移植 `mt63xx_pinctrl_probe`、适配 SPI/GPIO/IIO/MFD/DRM/Mali `r32p1` |
| 11 | `635aa5a1b` | `daumier: resolve built-in vmlinux link symbols, Mali debugfs, MIPI PHY 7.3 and virtual EINT` | 解决全部 Built-in 链接符号冲突与缺失、补齐 Mali `r32p1` 12 个 debugfs 对象、`phy-mtk-mipi-dsi-mt6895` 7.3 `.determine_rate`、修复 `mtk_is_virt_gpio` 虚拟 EINT (`EINT_NO_GPIO=9999`)、关闭 Built-in 阶段 `DEBUG_INFO_BTF` |

---

## 3. `vmlinux` 全量 Built-in 符号与合并 DTB 验证矩阵

通过 `llvm-nm --defined-only out/vmlinux`（250,764 个符号）与 `fdtoverlay` 实测，Phase-1 全部 13 组目标子系统均已确认完整编译链接进内核：

| 子系统分组 | 关键已验证 `vmlinux` 符号 | 合并 DTB (`mt6983.dtb` + `daumier.dtbo`) 节点校验 |
| :--- | :--- | :--- |
| **1. DRM 显示管线 (`mediatek_v2`)** | `__initcall__kmod_mediatek_drm__..._mtk_drm_init6`, `mtk_drm_crtc_first_enable`, `mtk_plane_prepare_fb`, `mtk_plane_format_mod_supported`, `mtk_dsi_driver` | 完整 DISP/OVL/RDMA/DSI0 管线 |
| **2. 小米显示栈 & L2M 2K LTPO 面板** | `mi_disp_core_init`, `mi_disp_feature_init`, `mi_disp_esd_chk_init`, `mi_disp_boost_init`, `__initcall__kmod_panel_l2m_38_0a_0a_dsc_cmd__..._lcm_driver_init6`, `__initcall__kmod_leds_mtk_disp__..._led_disp_driver_init6`, `mtk_drm_gateic_drivers` | `compatible = "l2m_38_0a_0a_dsc_cmd,lcm"` |
| **3. MIPI-DSI PHY (MT6983)** | `mt6983_mipitx_data`, `mtk_mipi_tx_driver` (`mediatek_v2/mtk_mipi_tx.c`), `mt6895_mipitx_data` | `compatible = "mediatek,mipi_tx_config0", "mediatek,mt6983-mipi-tx"` |
| **4. MML (MT6983)** | `mtk_mml_driver`, `__initcall__kmod_mtk_mml_mt6983__..._mml_topology_ip_init6` | MT6983 MML 拓扑 |
| **5. 真 GCE / CMDQ (MT6983)** | `cmdq_probe`, `cmdq_mbox_create`, `__initcall__kmod_cmdq_platform_mt6983__..._cmdq_platform_init6`, `cmdq_sec_helper_fp` | `compatible = "mediatek,mt6983-gce"`, `"mediatek,mailbox-gce-sec"` |
| **6. IOMMU / SMI / MMQOS** | `mtk_iommu_probe`, `mtk_iova_map`, `mtk_smi_larb_probe`, `__initcall__kmod_mmqos_mt6983__..._mtk_mmqos_mt6983_driver_init6` | `mt6983-disp-iommu`, `mt6983-mdp-iommu`, `mt6983-apu-iommu0/1`, `mt6983-iommu-debug` |
| **7. SoC 核心 (SCPSYS / CLK / PinCtrl / SPMI)** | `mt6983_scpsys_init3`, `clk_mt6983_init3`, `mt6983_pinctrl_driver`, `mt6373_pinctrl_driver`, `mtk_is_virt_gpio`, `mtk_spmi_driver_init6`, `pmif_spmi_read_cmd` | `mt6983-scpsys`, `mt6983-topckgen`, `mt6983-spmi`, `mt6983-spmi_pmif_mpu` |
| **8. PMIC 与电源管理** | `mt6363_regulator_driver`, `mt6373_regulator_driver`, `mt6375_adc_channels`, `mt6685_adc2volt`, `mt6338_InitSetting` | `mt6363`, `mt6373`, `mt6375` (`-adc`/`-chg`/`-tcpc`/`-gauge`) |
| **9. Mali-G710 MC10 `r32p1` (CSF) & GPU 栈** | `__initcall__kmod_mali_kbase_mt6983__..._kbase_platform_driver_init6`, `kbase_csf_scheduler_init`, `kbasep_csf_queue_group_debugfs_show`, `mali_mgm`, `mali_prot_alloc`, `gpufreq_bringup`, `gpudfd`, `gpueb`, `ged_init` | `compatible = "mediatek,mali", "arm,mali-valhall"` |
| **10. 触摸 (`L2m_fts_spi` + `xiaomi-touch`)** | `fts_probe`, `xiaomi_touch_dev` | `compatible = "st,spi"`, `"xiaomi-touch"` |
| **11. TEE 安全栈** | `__initcall__kmod_isee__..._teei_client_init6`, `mc_user_init`, `KREE_TeeServiceCall`, `trusted_mem_api_alloc`, `masp_boot_init` | `compatible = "microtrust,utos"`, `"microtrust,tester-v1"` |
| **12. USB / ADB / 快充栈** | `mtu3_driver`, `mtk_xsphy_probe`, `mt6375_tcpc_driver`, `mtk_charger_probe`, `fg_driver_init6` (`bq28z610`), `sc8561_check_charge_enabled`, `xmusb350_attr_group`, `pdm_attr_group`, `qcm_driver_init6` | `mt6983-mtu3`, `mt6375-tcpc`, `bq28z610`, `sc8561_master`, `pd_cp_manager` |
| **13. UFS / 按键 / DMA-BUF / 温控** | `ufs_mtk_pltform`, `kpd_pdrv`, `mtk_mm_heap_create6`, `lvts_probe`, `mi_thermal_dev` | `mtk_dmabufheap`, `mt6363-keys`, `mt6375-charger-cooler` |

---

## 4. 关键硬件适配、ACK 7.3 API 修复与 Built-in 排错清单

以下列出本分支针对 **MT6983 / `daumier` 硬件特性** 以及 **你此前 v89–v94 本地排障痛点** 所做的核心工程修复：

### 4.1 直接化解 v89–v94 已知卡点的前瞻性修复

1. **真 GCE / CMDQ + `mtk_iova_map` 空指针根治**
   - 完整移植真 GCE 驱动（`mtk-cmdq-mailbox-ext` + `cmdq-platform-mt6983` + `cmdq-sec-mailbox`），不再依赖 stub。
   - 在 [iommu_debug.c](../drivers/misc/mediatek/iommu/iommu_debug.c#L3344-L3359) 的 [`mtk_iova_map`](../drivers/misc/mediatek/iommu/iommu_debug.c#L3344-L3359) 中保留 `if (!atomic_read(&map_list.init_flag)) return;` 守卫，彻底避免 GCE 早期映射时因 `iommu_debug` 尚未初始化导致的空指针 panic。
2. **MT6983 PinCtrl + 245 引脚 EINT 矩阵 + 虚拟 EINT（SPMI PMIF RCS IRQ 保命修复）**
   - Linux 7.3 的 `mtk-eint` 不再从 DT 运行时解析 `mediatek,pins`，而是强制依赖 `soc->eint_hw` 与 `soc->eint_pin`。已直接从 `mt6983.dts` `&eint` 节点生成完整 245 引脚 / 5 bank 的 [mt6983-eint-pin.inc](../drivers/pinctrl/mediatek/mt6983-eint-pin.inc)，并移植 `pinctrl-mt6983.c` 及 `pinctrl-mt6373.c`（`mt63xx_pinctrl_probe`）。
   - **关键隐蔽 Bug 修复**：MT6983 的虚拟 EINT `234..244`（其中 **EINT 243 是 SPMI PMIF 的 `rcs_irq`，挂着全部 MT6363/MT6373/MT6375/MT6685 PMIC 中断**）在 `pinctrl-mtk-mt6983.h` 中由 `MTK_PIN_EINT(n, n)` 定义，其 `funcs == NULL` 且 `eint_m == EINT_NO_GPIO (9999)`。上游 7.3 的 [`mtk_is_virt_gpio`](../drivers/pinctrl/mediatek/pinctrl-mtk-common-v2.c#L262-L280) 漏掉了 `EINT_NO_GPIO` 判断，会导致把虚拟 EINT 当成物理 GPIO 写 mode 寄存器而失败；现已在 [pinctrl-mtk-common-v2.h](../drivers/pinctrl/mediatek/pinctrl-mtk-common-v2.h#L38-L40) 定义 `#define EINT_NO_GPIO 9999` 并在 [`mtk_is_virt_gpio`](../drivers/pinctrl/mediatek/pinctrl-mtk-common-v2.c#L273-L274) 直接 `return true`。
3. **SPMI PMIF 与 MT6363 Regulator MFD 精准配对**
   - 上游 7.3 `spmi-mtk-pmif.c` 不含 `"mediatek,mt6983-spmi"`，已切换为厂商 [spmi-mtk-pmif-core.c](../drivers/spmi/spmi-mtk-pmif-core.c#L1202) + `spmi-mtk-debug.c` + `spmi-mtk-mpu.c`。
   - `drivers/mfd/mtk-spmi-pmic.c` 注册的 `"mediatek,mt6363-regulator-mt6895"` 与厂商 `mt6363-mt6895.c` 及 [mt6363-mt6895.h](../include/linux/regulator/mt6363-mt6895.h) 完整配对。
4. **L2M 2K LTPO OLED 面板唤醒与电源投票配平**
   - 在 [panel/Makefile](../drivers/gpu/drm/panel/Makefile) 中取消 `# XAGA-STALE` 屏蔽并启用 `CONFIG_DRM_PANEL_L2M_38_0A_0A_DSC_CMD=y`。
   - 在 [panel-l2m-38-0a-0a-dsc-cmd.c](../drivers/gpu/drm/panel/panel-l2m-38-0a-0a-dsc-cmd.c#L175-L280) 中补全 `vibr_vote_held`（VCI 3.0V）与 `vaud18_vote_held`（VDDI 1.8V）的双向配平状态机，避免 LK 移交状态下首次 `unprepare`/`prepare` 出现 regulator 失衡 warning 或断电黑屏。
   - 在 [daumier_builtin.config](../arch/arm64/configs/vendor/daumier_builtin.config) 中保持 `# CONFIG_MTK_CLK_DISABLE_UNUSED is not set`，确保 LK 移交的显示时钟不会在 DRM 完成 bind 之前被提前门控。
5. **Mali-G710 MC10 `r32p1` (Valhall CSF) 对齐原厂用户态 ABI**
   - 直接采用 `r32p1` MT6983 CSF 版本（避免 `r54p1` 与原厂 `daumier` 分区内 `libGLES_mali.so` 的 ioctl ABI 不兼容导致 SurfaceFlinger 黑屏）。
   - 修复了 `O=out` 下 `KO_CODE_PATH := $(src)`、7.3 `get_file_active(&kctx->filp)`、`noop_llseek`、[`mali_kbase_csf_csg_debugfs.c`](../drivers/gpu/mediatek/mali-valhall/gpu/arm/midgard/csf/mali_kbase_csf_csg_debugfs.c#L365-L380) 的 `rt_mutex_lock/unlock(&kctx->csf.lock)`，并在 [midgard/Makefile](../drivers/gpu/mediatek/mali-valhall/gpu/arm/midgard/Makefile#L323-L401)、`csf/Kbuild`、`ipa/Kbuild` 中启用全部 12 个 `*_debugfs.o` 对象。
6. **ST FTS v521 SPI 触摸 (`L2m_fts_spi`) 与 Microtrust TEEI v400**
   - 触摸：移植 [L2m_fts_spi](../drivers/input/touchscreen/L2m_fts_spi/) 至 Linux 7.3（`<linux/stdarg.h>`、`of_get_named_gpio`、SPI `->controller->flags`、`spi_get_chipselect(..., 0)`、`delay.value`/`SPI_DELAY_UNIT_USECS`、I2C `void remove`）。
   - TEE：Microtrust TEEI v400 保持 `-DDAUMIER_SET_PRIORITY` 并完整带入 ACK 7.3 的 `kthread_bind_mask()`、`GFP_DMA32`（`tz_log` / `boot_vfs_addr`）修复，同时内置 Trustonic (`gud` v510)、GenieZone KREE (`gz_main` / `gz_tz_system` / `gz_irq` / `gz_virtio`)、`trusted_mem`、`masp` 与 `widevine_drm`。

### 4.2 全量 Built-in (`=y`) 链接排错总表

将 100+ 原本为 `.ko` 模块的 MTK 驱动统一打进单个 `vmlinux` 时，解决了以下 5 类底层链接障碍：

| 问题类别 | 涉及文件 | 根因与解决方案 |
| :--- | :--- | :--- |
| **1. Built-in 全局符号重定义 (37+2 处)** | [mtk-gki-compat.c](../drivers/misc/mediatek/gki-compat/mtk-gki-compat.c)、[mml/Makefile](../drivers/gpu/drm/mediatek/mml/Makefile)、[slbc_mt6983.c](../drivers/misc/mediatek/slbc/slbc_mt6983.c)、[mtk-vmm-trace.h](../drivers/regulator/mtk-vmm-trace.h)、[ged_dcs.c](../drivers/gpu/mediatek/ged/src/ged_dcs.c)、[mtk_cm_mgr_common.c](../drivers/misc/mediatek/cm_mgr/mtk_cm_mgr_common.c)、[mtk_pbm.c](../drivers/misc/mediatek/pbm/mtk_pbm.c)、[cmdq-sec-mailbox.c](../drivers/misc/mediatek/cmdq/mailbox/cmdq-sec-mailbox.c)、`vcp/rv/*` | 将 `gki-compat` 中与内核 core 同名的 3 个 shim 用 `#ifdef MODULE` 包裹；MML 仅在 `MTK_PLATFORM=mt6895` 时编译 `mt6895` 拓扑；`slbc_mt6983` 回调改为 `static mt6983_slbc_*`；重命名 VMM tracepoint、VCP 11 个与 SCP/GPUEB 撞名的内部符号及 `cmdq_sec_helper_fp`；静态化 `g_core_mask_table` 与 `tracepoint_cleanup`；禁用与 `SRCLKEN_RC_V1` 冲突的旧版 `CONFIG_MTK_SRCLKEN_RC`。 |
| **2. ARM64 PIE/KASLR 重定位报错** | [scp/rv/Makefile](../drivers/misc/mediatek/scp/rv/Makefile)、[vcp/rv/Makefile](../drivers/misc/mediatek/vcp/rv/Makefile) | 模块编译时使用的 `-fno-pic -mcmodel=large` 在 Built-in 链接 `vmlinux`（PIE/KASLR）时触发 `R_AARCH64_ABS64` 越界/不兼容，移除后恢复标准内核 PIE 代码模型。 |
| **3. ARM64 KASLR GOT/PLT 断言失败** | [leds-mtk-disp.c](../drivers/leds/leds-mtk-disp.c) | 未定义的 `__weak _gate_ic_backlight_set` 在 `vmlinux.lds.S` 中触发 `Unexpected GOT/PLT entries detected!`；提供默认空实现 `__weak int _gate_ic_backlight_set(unsigned int brightness) { return 0; }`，同时允许 gateic 驱动强符号覆盖。 |
| **4. Phase-2 可选外设弱符号桩 (7 处)** | [mtk-gki-compat.c](../drivers/misc/mediatek/gki-compat/mtk-gki-compat.c#L105-L162) | 为 Phase-1 暂未引入的 Modem CCCI（`exec_ccci_kern_func_by_md_id`）、AudioDSP（`is_adsp_feature_in_active`）、3-way semaphore（`register/unregister_3way_semaphore_notifier`）、Camera CCU（`mtk_ccu_rproc_ipc_send` / `mtk_ccu_ipc_register` / `mtk_ccu_rproc_get_inforeg`）提供 `__weak` 桩；Phase-2 合入对应驱动后自动被强符号覆盖，无需二次修改。 |
| **5. `pahole 1.25` BTF 上限** | [daumier_builtin.config](../arch/arm64/configs/vendor/daumier_builtin.config#L18-L20) | 全部厂商驱动 `=y` 后 `vmlinux` 的 per-CPU 变量数超过 Ubuntu 24.04 自带 `pahole 1.25` 硬编码的 4096 上限；现阶段在 `daumier_builtin.config` 中关闭 `CONFIG_DEBUG_INFO_BTF`（未来转 GKI 模块化或升级 `pahole >= 1.27` 即可重新打开）。 |

---

## 5. 一键复现构建方式

仓库根目录已提供可复现脚本 [build_daumier.sh](../build_daumier.sh)：

```bash
cd /home/antigravity/android_kernel_xiaomi_mt6983-android18-7.3
./build_daumier.sh
```

> [!TIP]
> 增量重编译时务必与首次编译保持一致的 `CC` 参数（`build_daumier.sh` 默认开启 `USE_CCACHE=1`，即 `CC="ccache clang"`），否则 Kbuild 会检测到 `.o.cmd` 命令行变化而触发全量重编。如果只想快速增量编译，直接执行：
> ```bash
> make -C /home/antigravity/android_kernel_xiaomi_mt6983-android18-7.3 \
>      O=/home/antigravity/android_kernel_xiaomi_mt6983-android18-7.3/out \
>      ARCH=arm64 LLVM=1 LLVM_IAS=1 CC="ccache clang" -j$(nproc) \
>      Image.gz vendor/mediatek/mt6983.dtb vendor/mediatek/daumier.dtbo
> ```

---

## 6. 后天真机刷机与分级点亮验证手册

### 6.1 刷机前必看：关于 `daumier.dtbo` 与 `cust/daumier.dtsi`

> [!WARNING]
> [cust/daumier.dtsi](../arch/arm64/boot/dts/vendor/mediatek/cust/daumier.dtsi) 目前为占位文件（MTK 原厂构建时由闭源 SP DrvGen 工具从 `.dws` 生成 `gpio_usage_mapping` / `CLK_BUF` / ADC / SIM 热插拔配置）。
> - **首轮上机强烈建议**：保留原厂 `dtbo.img` 分区不动，**先只替换 `boot.img`（或 `vendor_boot` 内 DTB + `boot.img` 内 `Image.gz`）**，确认内核基础启动、ADB、SPMI/PMIC、GCE、DRM、GPU、Touch、TEE 状态。
> - **若需刷入自编译 `daumier.dtbo`**：先用 `dtc -I dtb -O dts` 反编译原厂 `dtbo.img`，把其中的 DrvGen 段落提取并填入 [cust/daumier.dtsi](../arch/arm64/boot/dts/vendor/mediatek/cust/daumier.dtsi) 后重新执行 `./build_daumier.sh`。
> - **关于现有 `vendor_dlkm` / `vendor_ramdisk` 旧 `.ko`**：因为本镜像为全量 Built-in (`=y`)，上机测试时如 `vendor_ramdisk` 或 `vendor_dlkm` 里仍残留旧 5.10 `.ko` 模块，加载器会因 vermagic 不匹配跳过它们，不会覆盖内置驱动；但建议保留一份可回退的 `boot_v68.img` / 原厂 `boot.img` 做 A/B 保底。

### 6.2 真机 7 级里程碑检查命令（接通 ADB 后逐级核验）

```bash
# Level 1: 确认内核版本、USB/ADB、UFS 与 0 fatal panic
adb shell uname -a
adb shell "dmesg | grep -E 'Linux version|mtu3|ufs-mtk|BUG:|Oops|Unable to handle'"

# Level 2: 确认核心 SoC、SPMI PMIF (含虚拟 EINT 243)、MT6363/MT6373/MT6375 PMIC
adb shell "dmesg | grep -iE 'scpsys|pinctrl-mt6983|mt6373-pinctrl|spmi|mt6363|mt6373|mt6375'"

# Level 3: 确认 IOMMU / SMI / MMQOS 与【真 GCE/CMDQ】无 -517 / 无 mtk_iova_map 崩溃
adb shell "dmesg | grep -iE 'mtk-iommu|mtk-smi|mmqos|cmdq|gce|mtk_iova_map'"

# Level 4: 确认 DRM 完整绑定、/dev/dri/card0 出现、L2M 2K LTPO 面板与背光就绪
adb shell ls -l /dev/dri/
adb shell "dmesg | grep -iE 'mediatek-drm|mtk_drm_crtc|panel-l2m|mi_disp|mipi_tx|leds-mtk-disp'"

# Level 5: 确认 Mali-G710 MC10 r32p1 (CSF) GPU 与用户态 SurfaceFlinger/HWC 协同
adb shell ls -l /dev/mali0
adb shell "dmesg | grep -iE 'mali|gpufreq|gpueb|ged'"
adb shell "dumpsys SurfaceFlinger | head -n 40"

# Level 6: 确认 ST FTS v521 SPI 触摸与 xiaomi-touch 注册
adb shell "getevent -lp | grep -E 'add device|name:'"
adb shell "dmesg | grep -iE 'fts|xiaomi-touch|st,spi'"

# Level 7: 确认 Microtrust TEEI v400 / GenieZone / Trusted Mem 启动
adb shell ls -l /dev/teei_* /dev/t-base-tui /dev/gz_* 2>/dev/null
adb shell "dmesg | grep -iE 'teei|isee|mobicore|geniezone|kree|trusted_mem'"
```

### 6.3 若遇到真机卡点的快速定位建议

1. **卡在无 ADB**：检查 `pstore`（`/sys/fs/pstore/console-ramoops-0`）或回退保底镜像看上一轮 ramoops；优先排查 `vendor_boot` 内 DTB 与内核是否匹配、以及原厂 `dtbo` 是否与 `mt6983.dtb` 冲突。
2. **有 ADB 但 `/dev/dri/card0` 未出现**：直接执行 `cat /sys/kernel/debug/devices_deferred`，查看具体是哪个 component（如 `mipi-tx`、`cmdq`、`iommu`、`panel-l2m`、`mmsys`）停在 `-EPROBE_DEFER`。
3. **DRM 已绑定但黑屏/背光不亮**：查看 `dmesg | grep -iE 'vibr|vaud18|l2m|first_enable|cmdq'` 确认 VCI/VDDI 投票、TE 信号及 CMDQ trigger loop 是否正常跑通。
4. **进桌面但画面花屏/SurfaceFlinger 重启**：检查 `logcat -b main -d | grep -iE 'mali|gralloc|hwcomposer|SurfaceFlinger|dmabuf'`，确认 `r32p1` 与 `mtk_mm` DMA-BUF heap 节点权限及 SELinux 规则。

---

## 7. 后续阶段路线图（真机点亮进系统之后）

- **Phase 2（外设全功能补齐）**：在当前稳定进系统基线上，逐步合入音频（ASoC / AudioDSP，自动替换 `is_adsp_feature_in_active` 弱桩）、相机（ISP/CCU/Sensor，自动替换 `mtk_ccu_*` 弱桩）、基带 Modem（CCCI，自动替换 `exec_ccci_kern_func_by_md_id` 弱桩）、Wi-Fi/BT/GPS（ConnSys）、指纹、NFC 与振动马达。
- **Phase 3（GKI 模块化拆分，按你后续规划决定）**：将厂商驱动逐步从 `=y` 迁回 `=m` 并整理 `vendor_ramdisk` / `vendor_dlkm` `modules.load` 依赖序；拆分后 `vmlinux` per-CPU 变量数会大幅下降，届时可直接恢复 `CONFIG_DEBUG_INFO_BTF=y`，并按需评估是否同步升级用户态 `libGLES_mali.so` + 内核 Mali `r54p1`。
