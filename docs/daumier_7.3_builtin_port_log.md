# Xiaomi 12 Pro 天玑版 (`daumier` / MT6983) ACK `android18-7.3` Built-in (`=y`) 移植与构建记录

> [!IMPORTANT]
> **当前构建状态：全量 Built-in (`=y`) 内核 + 外部 KernelSU v3 LKM 本地与 CI 编译校验 100% 通过（Exit 0）**
> - **目标仓库**：`SetsuNeko/android_kernel_xiaomi_mt6983-android18-7.3`（GitHub 默认分支 `Antigravity`；本地工作分支 `daumier-android18-7.3`）
> - **上游基线**：纯净 AOSP ACK `android18-7.3`（Linux `7.3.2`，base `af63e347589d`）
> - **核心内核侵入度**：**0 处改动**（`git diff af63e3475..HEAD -- kernel/ mm/ fs/ init/` 输出为空）
> - **默认内核版本**：`7.3.2-BeaverKernel-[Future+TEST]-4k`（`CONFIG_LOCALVERSION="-BeaverKernel-[Future+TEST]-4k"`）
> - **参考源核验**：已结合 `SetsuNeko/Xiaomi_Kernel_OpenSource (daumier-s-oss)`、`SetsuNeko/android_kernel_xiaomi_mt6895-android18-7.3` 以及 `SetsuNeko/MTK_kernel_modules (daumier-s-oss)` 完成全量 `mt6983.dtb` ↔ `vmlinux` 驱动匹配与 UBSAN 越界审计。

---

## 1. 产出产物与校验信息

所有 Phase-1 目标驱动均以 **`=y` Built-in** 方式直接链接进 `vmlinux` / `Image` / `Image.gz`，不依赖任何外部 `.ko` 加载顺序；KernelSU v3 保持外部 LKM 模块（`ksu-7.3/`）：

| 产物文件 | 大小 | 类型 / 说明 |
| :--- | ---: | :--- |
| `out/arch/arm64/boot/Image.gz` | 19 MB | ARM64 4K 页 Gzip 压缩启动镜像（**与原厂 HyperOS 2.0.6.0 `boot.img` 一致**） |
| `out/arch/arm64/boot/Image` | 46 MB | ARM64 4K 页未压缩启动镜像（备用） |
| `out/vmlinux` | 256 MB | ELF 64-bit ARM64 PIE 静态链接镜像（含 `debug_info`，**252,779** 个已定义符号） |
| `out/arch/arm64/boot/dts/vendor/mediatek/mt6983_vendor_boot.dtb` | 328 KB (335,265 B) | **封装 64 字节 MTK LK `dt_table` (`0xd7b7ab1e`) 容器头，直接刷入 `vendor_boot.img`** |
| `out/arch/arm64/boot/dts/vendor/mediatek/mt6983.dtb` | 328 KB (335,201 B) | 原始 MT6983 基础 FDT（含 `-@` 与 744/744 `/__symbols__`，实测与原厂 OS2.0.6.0 `dtbo.img` `fdtoverlay` `rc=0`） |
| `ksu-7.3/out/android18-7.3_kernelsu.ko` | 403 KB | KernelSU v3.3.2+ (`KSU_VERSION=32787`) 外部 LKM，官方 `check_symbol` 校验 100% 通过、0 字节 `__versions` |

---

## 2. 原子提交与演进历史（纯净 ACK `android18-7.3` 之上）

所有移植工作严格按子系统拆分，不夹带任何 `MT6895`/`MT6853`/`MT6873`/`L16`/`PLATO` 无关垃圾代码：

| 阶段 | 提交说明 | 核心覆盖内容 |
| :---: | :--- | :--- |
| Base | `af63e3475` | 纯净上游 ACK `android18-7.3` (Linux 7.3.2) |
| 1–2 | Kbuild/DTBO + MT6983/`daumier` DTS | DTBO 规则、`Kconfig.xiaomi`（`TARGET_PRODUCT_DAUMIER`）、`mt6983.dts`、`daumier-mt6983.dtsi` 与 7.3 DT 适配（保持原厂 `dtbo.img` 0 改动） |
| 3–4 | 核心 SoC / PMIC / IOMMU / SMI / 真 GCE | SCPSYS、MT6983 时钟、PinCtrl（245 引脚 `mt6983-eint-pin.inc` + 虚拟 EINT 243 修复）、PMIC（MT6363/MT6373/MT6375/MT6685/MT6338）、DMA-BUF `mtk_mm`、IOMMU/SMI/MMQOS、**真 GCE/CMDQ (`cmdq-platform-mt6983`)** 与 `mtk_iova_map` 空指针修复 |
| 5–6 | USB/ADB/快充 + TEE 安全栈 | USB3 `mtu3` + `xsphy`、MT6375 TCPC/Charger/Gauge、`bq28z610`、`sc8561`、`xmusb350`、PD/QC；Microtrust TEEI v400（`-DDAUMIER_SET_PRIORITY` + `kthread_bind_mask`/`GFP_DMA32` 修复）、Trustonic GUD v510、GenieZone、Trusted Mem、MASP、Widevine |
| 7–8 | DRM 显示 + L2M 面板 + Touch + Mali `r32p1` + 温控 | DRM `mediatek_v2`、`mi_disp`、L2M 2K LTPO OLED（配平 `vibr`/`vaud18` 投票）、ST FTS v521 SPI 触摸 (`L2m_fts_spi`) + `xiaomi-touch`、**Mali-G710 MC10 `r32p1` (CSF, MT6983)**（与 `MTK_kernel_modules` 原厂 `platform/mt6983` 0 差异）、LVTS + `mi_thermal` |
| 9–11 | Built-in 配置、7.3 API 全面修复与链接收口 | [daumier_builtin.config](../arch/arm64/configs/vendor/daumier_builtin.config)、[build_daumier.sh](../build_daumier.sh)、全量 Built-in 符号冲突/PIE/KASLR 修复、Mali 12 个 debugfs 对象 |
| 12–15 | 独立扩展包、CI 与自定义版本 | 新增未接入主构建的 [`gpu-up/`](../gpu-up/README.md)（Mali `r54p1-11eac0` Vulkan 1.3 实验包，193/193 `.o` 隔离验证通过）、独立 LKM [`ksu-7.3/`](../ksu-7.3/README.md)、SHA-256 兼容的 GitHub Actions CI（[build.yml](../.github/workflows/build.yml)）、默认 `LOCALVERSION="-BeaverKernel-[Future+TEST]-4k"` |
| 16 | P0/P1 上机前全量 DTB 审计修复 + 首刷安全护栏 | 补齐 `mtk-emi.c` + `mtk-dvfsrc-devfreq.c`、MTK vendor 版 `mt6315-regulator.c`、`ZRAM`/`ZSMALLOC`/`INCREMENTAL_FS`/`BBR`、`SYSCON_REBOOT_MODE`、`MTK_DBGTOP`、`MTK_GZ_LOG`；补齐 `mt6363.dtsi` 调压器 compatible、禁用 `disable_unused`、SCPSYS 暂保显示/GPU 域、`clk_ignore_unused pd_ignore_unused`、`CFI_PERMISSIVE=y`、关闭 `UBSAN_TRAP`/`PANIC_ON_OOPS`、`devapc` `BUG_ON` 降级 |
| **17（原厂 OS2.0.6.0 实测排雷）** | **原厂 HyperOS 2.0.6.0 OTA 真机镜像对齐与致命排雷** | **显式开启 C 版 `ANDROID_BINDER_IPC` + `ANDROID_BINDERFS`**（根治关闭 `CONFIG_RUST` 时 Rust Binder 静默丢失的致命坑）；补齐原厂 `dtbo` / `vendor_ramdisk` 启用的 **`PS5170` / `USB_DP_SELECTOR` / `RT5133` / `RT6160` / `UFS RPMB` / `EROFS DEFLATE+ZSTD`**；同步 5 项原厂 OS2.0.6.0 DTB 变更；新增 [scripts/repack_os2_images.py](../scripts/repack_os2_images.py) 自动封装 64 字节 MTK LK `dt_table` (`0xd7b7ab1e`) 并在重打包 `vendor_boot.img` 时清理旧 5.10 `.ko` 与 `modules.load*`，端到端校验 `fdtoverlay` `rc=0` |

---

## 3. `vmlinux` 全量 Built-in 符号与设备树验证矩阵

通过 `llvm-nm --defined-only out/vmlinux`（**252,779** 个符号）与 `mt6983.dtb` + 原厂 OS2.0.6.0 `dtbo.img` 实测 `fdtoverlay` 交叉审计，Phase-1 全部 14 组目标子系统均已完整内置：

| 子系统分组 | 关键已验证 `vmlinux` 符号 / compatible | DTB (`mt6983.dtb` + 原厂 `dtbo`) 节点校验 |
| :--- | :--- | :--- |
| **1. DRM 显示管线 (`mediatek_v2`)** | `mtk_drm_init`, `mtk_drm_crtc_first_enable`, `mtk_plane_prepare_fb`, `mtk_dsi_driver` | 完整 DISP/OVL/RDMA/DSI0 管线 |
| **2. 小米显示栈 & L2M 2K LTPO 面板** | `mi_disp_core_init`, `mi_disp_feature_init`, `mi_disp_esd_chk_init`, `panel_l2m_38_0a_0a_dsc_cmd`, `leds_mtk_disp` | `compatible = "l2m_38_0a_0a_dsc_cmd,lcm"` |
| **3. MIPI-DSI PHY (MT6983)** | `mt6983_mipitx_data`, `mtk_mipi_tx_driver` (`mediatek_v2/mtk_mipi_tx.c`) | `compatible = "mediatek,mipi_tx_config0", "mediatek,mt6983-mipi-tx"` |
| **4. MML (MT6983)** | `mtk_mml_driver`, `mtk_mml_mt6983` | MT6983 MML 拓扑 |
| **5. 真 GCE / CMDQ (MT6983)** | `cmdq_probe`, `cmdq_mbox_create`, `cmdq_platform_mt6983`, `cmdq_sec_helper_fp` | `compatible = "mediatek,mt6983-gce"`, `"mediatek,mailbox-gce-sec"` |
| **6. IOMMU / SMI / MMQOS / DVFSRC EMI** | `mtk_iommu_probe`, `mtk_iova_map`, `mtk_smi_larb_probe`, `mmqos_mt6983`, **`mediatek-emi-icc` (`mtk-emi`)**, **`mtk-dvfsrc-devfreq`** | `mt6983-disp-iommu`, `mt6983-dvfsrc` (`#interconnect-cells`), `mmqos` |
| **7. SoC 核心 (SCPSYS / CLK / PinCtrl / SPMI / Reboot)** | `mt6983_scpsys_init`（含 `vdec0`/`vdec1`）, `clk_mt6983_init`, `mt6983_pinctrl_driver`, `mt6373_pinctrl_driver`, `mtk_is_virt_gpio`, `mtk_spmi_driver_init`, **`syscon-reboot-mode`**, **`mediatek,dbgtop-drm`** | `mt6983-scpsys`, `mt6983-topckgen`, `mt6983-spmi`, `watchdog/reboot-mode`, `dbgtop-drm` |
| **8. PMIC 与电源管理** | `mt6363_regulator_driver`, **`mt6315_6-regulator` / `mt6315_7-regulator` / `spmi-pmic-debug` (MT6319)**, **`rt5133_probe`**, **`rt6160_probe`**, `mt6373_regulator_driver`, `mt6375_adc_channels`, `mt6685_adc2volt`, `mt6338_InitSetting` | `mt6363`, `mt6319_6`/`mt6319_7`, `rt5133@18`, `rt6160@75`, `mt6373`, `mt6375` |
| **9. Mali-G710 MC10 `r32p1` (CSF) & GPU 栈** | `mali_kbase_mt6983`, `kbase_csf_scheduler_init`, 12 个 debugfs 对象, `mali_mgm`, `mali_prot_alloc`, `gpufreq_bringup`, `gpudfd`, `gpueb`, `ged_init` | `compatible = "mediatek,mali", "arm,mali-valhall"` |
| **10. 触摸 (`L2m_fts_spi` + `xiaomi-touch`)** | `fts_probe`, `xiaomi_touch_dev` | `compatible = "st,spi"`, `"xiaomi-touch"` |
| **11. TEE 安全栈** | `teei_client_init` (`isee`), `mc_user_init`, `KREE_TeeServiceCall`, **`android,trusty-gz-log-v1` (`gz-log`)**, `trusted_mem_api_alloc`, `masp_boot_init` | `compatible = "microtrust,utos"`, `"android,trusty-gz-log-v1"`, `ssmr-reserved-cma_memory` (`alloc-ranges`) |
| **12. USB / ADB / Type-C / 快充栈** | `mtu3_driver`, `mtk_xsphy_probe`, **`ps5170_probe`**, **`usb_dp_selector`**, `mt6375_tcpc_driver`, `mtk_charger_probe`, `bq28z610`, `sc8561`, `xmusb350`, `pd_cp_manager`, `qc_cp_manager` | `usb0@11201000`, `ps5170@30` (frag 13), `usb_dp_selector` (frag 14), `mt6375-tcpc`, `bq28z610`, `sc8561_master` |
| **13. UFS / RPMB / 按键 / DMA-BUF / 温控** | `ufs_mtk_pltform`, **`ufs_rpmb` + `rpmb_dev_register`**, `kpd_pdrv`, `mtk_mm_heap_create`, `lvts_probe`, `mi_thermal_dev` | `ufshci@112b0000` (`ufs-disable-mcq`), `/dev/rpmb0`, `mtk_dmabufheap`, `mt6363-keys` |
| **14. Android Built-in 核心组件** | **`binder_init` + `init_binderfs` (C Binder)**, **`CONFIG_ZRAM=y` + `CONFIG_ZSMALLOC=y`**, **`CONFIG_INCREMENTAL_FS=y`**, **`CONFIG_TCP_CONG_BBR=y`**, **`CONFIG_EROFS_FS_ZIP_{LZMA,DEFLATE,ZSTD}=y`**, `CONFIG_PSTORE_RAM=y` | `/dev/binderfs`、`/dev/block/zram0`、`erofs`、`f2fs inlinecrypt`、`incfs`、BBR 全部开箱内置 |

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
| **6. Built-in Tracepoint 与 `gz-log` 7.3 适配** | [mtk-emi.c](../drivers/interconnect/mediatek/mtk-emi.c#L17-L22)、[gz-log.c](../drivers/misc/mediatek/geniezone/gz-trusty/gz-log.c#L132-L195) | ① `mtk-emi.c` 与 `mtk-dvfsrc-regulator.c` 定义了同名的 `mtk_pm_qos_update_request` tracepoint，内置 `=y` 时通过 `!IS_BUILTIN(CONFIG_REGULATOR_MTK_DVFSRC) \|\| defined(MODULE)` 去重共享同一事件；② `gz-log.c` 内置分支原使用 Linux 5.10 已移除的 `rmem->fdt_node` / 旧版 `RESERVEDMEM_OF_DECLARE`，改为统一调用 Linux 7.3 标准 `of_reserved_mem_lookup()` 路径 `gz_log_find_mblock()`。 |

### 4.3 上机前全量 DTB 审计补全（P0/P1 修复）

在首次实机刷入前，通过反编译 `mt6983.dtb` 与 `out/vmlinux` 逐节点交叉比对并结合 `SetsuNeko/MTK_kernel_modules (daumier-s-oss)` 核验，补齐了以下关键缺口：

1. **DVFSRC EMI Interconnect + DRAM Devfreq（防 DRM / MMQOS 永久 defer）**：补入 [mtk-emi.c](../drivers/interconnect/mediatek/mtk-emi.c)（原生支持 `"mediatek,mt6983-dvfsrc"` 且含 UBSAN `num_nodes` 修复）与 [mtk-dvfsrc-devfreq.c](../drivers/devfreq/mtk-dvfsrc-devfreq.c)，使 `mt6983.dts` 中 `mmqos` 依赖的 `&dvfsrc` interconnect provider 正常就绪。
2. **MT6319 副 PMIC 供电轨（`CONFIG_REGULATOR_MT6315=y`）**：将上游原版 `mt6315-regulator.c` 替换为 MTK vendor 版 [mt6315-regulator.c](../drivers/regulator/mt6315-regulator.c) + [mtk-extbuck-debug.c](../drivers/regulator/mtk-extbuck-debug.c) + [mt6315-regulator.h](../include/linux/regulator/mt6315-regulator.h)，补齐 `mt6319_6`/`mt6319_7`（供 VMM 调压与大核集群供电）。
3. **Android Built-in 必需组件提升为 `=y`**：将 `gki_defconfig` 默认为 `=m` 的 `CONFIG_ZRAM`、`CONFIG_ZSMALLOC`、`CONFIG_INCREMENTAL_FS`、`CONFIG_TCP_CONG_BBR` 提升为 `=y`，保障首轮启动 `/dev/block/zram0` 与 `incfs` 开箱可用。
4. **TOPRGU `reboot-mode` 与调试日志**：开启 `CONFIG_SYSCON_REBOOT_MODE=y`（保障 `adb reboot bootloader/recovery` 正确写 TOPRGU 标志）、`CONFIG_MTK_DBGTOP=y`、`CONFIG_MTK_GZ_LOG=y`。
5. **MT6983 SCPSYS 域命名对齐与 LK 显示域防提前断电**：在 [mtk-scpsys.c](../drivers/soc/mediatek/mtk-scpsys.c#L109-L147) 中将 MT6983 的 `"vdec0"` / `"vdec1"` 加入 `scpsys_release_on[]`，并将 `"mfg0_dormant"`、`"mfg1"`、`"mm_infra"`、`"disp0"`、`"disp1"`、`"mdp0"`、`"mdp1"` 加入 Phase-1 内置启动 `scpsys_keep_on[]`，防止 Built-in 模式 `late_initcall_sync` 抢在 DRM 绑定前切断 LK 正在扫屏的电源域。
6. **MT6363 MFD 调压器绑定与 `disable_unused` 禁用（重大首刷救命修复）**：在 [mt6363.dtsi](../arch/arm64/boot/dts/vendor/mediatek/mt6363.dtsi#L122-L125) 的 `regulators` 节点补齐 `compatible = "mediatek,mt6363-regulator-mt6895";`（否则 `mtk-spmi-pmic` 无法绑定 MT6363 调压器、UFS `vcc/vccq` 永久 `-EPROBE_DEFER`），核实 `mt6983.dts` 已含 `mediatek,ufs-disable-mcq;`，并将 [mt6983-disable-unused.dtsi](../arch/arm64/boot/dts/vendor/mediatek/mt6983-disable-unused.dtsi#L7-L9) 置为 `status = "disabled"`（全部落在 `mt6983.dtb`，不碰 `dtbo.img`）。
7. **Built-in 首刷免静默崩溃安全护栏**：
   - 在 [daumier_builtin.config](../arch/arm64/configs/vendor/daumier_builtin.config#L370-L382) 覆盖 `gki_defconfig` 的 `CONFIG_CMDLINE`：移除会拦截 32 位用户态/HAL 的 `arm64.no32bit_el0` 与不适用的 `kvm-arm.mode=protected`，追加 **`clk_ignore_unused pd_ignore_unused`** 防止内核 `late_initcall_sync` 提前关停 LK 时钟/电源域。
   - 关闭 `CONFIG_UBSAN_TRAP`（保留 `CONFIG_UBSAN_BOUNDS=y` 打印完整调用栈但不直接 trap 死机）、开启 `CONFIG_CFI_PERMISSIVE=y`（kCFI 仅记日志不直接 panic）、关闭 `CONFIG_PANIC_ON_OOPS`，并将 [devapc-mtk-multi-ao.c](../drivers/soc/mediatek/devapc/devapc-mtk-multi-ao.c#L904-L1127) 两处硬 `BUG_ON` 降级为 `WARN_ON`，最大化首刷保底出 ADB 与完整 `dmesg` 的成功率（Phase-1 稳定后可一键恢复严格 trap）。

### 4.4 原厂 HyperOS 2.0.6.0 (`OS2.0.6.0.ULGCNXM`) 镜像实测审计与重大排雷

从用户提供的原厂全量 OTA 包 (`daumier-ota_full-OS2.0.6.0.ULGCNXM-user-14.0-507b0b4906.zip`) 提取并通过 SHA-256 校验了原厂 `boot.img`、`vendor_boot.img`、`dtbo.img`，完成逐字节头结构、`vendor_ramdisk`（174 个模块 + `fstab.emmc` + `init*.rc`）与设备树全量语义比对，排查并彻底修复了 **4 项原本会 100% 导致首刷无法进系统的隐蔽致命坑**：

1. **🚨 致命排雷 #1：显式启用 C 版 Android Binder + BinderFS（`CONFIG_ANDROID_BINDER_IPC=y` + `CONFIG_ANDROID_BINDERFS=y`）**
   - 上游 ACK `android18-7.3` `gki_defconfig` 启用的是 `CONFIG_ANDROID_BINDER_IPC_RUST=y`；在关闭 `CONFIG_RUST` 的纯 C 构建下，`ASHMEM_RUST` 会自动回退为 `ASHMEM_C=y`，但 `ANDROID_BINDER_IPC_RUST` 会**静默消失且不会自动打开 `CONFIG_ANDROID_BINDER_IPC`**！
   - 若未发现此问题，内核中将完全没有 `/dev/binderfs`，`init` 与 `servicemanager` 会在 `early-init` 阶段 100% 崩溃重启。现已在 [daumier_builtin.config](../arch/arm64/configs/vendor/daumier_builtin.config) 显式开启 `CONFIG_ANDROID_BINDER_IPC=y`、`CONFIG_ANDROID_BINDERFS=y`、`CONFIG_ANDROID_BINDER_DEVICES="binder,hwbinder,vndbinder"`，并在 GitHub Actions CI 中加入 `binder_init`/`init_binderfs` 强符号校验。
2. **🚨 致命排雷 #2：`vendor_boot.img` DTB 必须封装 64 字节 MTK LK `dt_table` (`0xd7b7ab1e`) 容器头**
   - 原厂 `vendor_boot.img`（header v4，`page_size=4096`，`dtb_addr=0x47c80000`，`cmdline="bootopt=64S3,32N2,64N2"`）内的 DTB 并非裸 FDT（`0xd00dfeed`），而是带 **64 字节 Android `dt_table` (`0xd7b7ab1e`, `hdr_sz=32`, `entry_sz=32`, `entries=1`, `page_sz=2048`, `offset=64`)** 容器头。若直接塞入裸 `mt6983.dtb`，MTK LK 将无法解析 DTB。
   - 现已新增 [scripts/repack_os2_images.py](../scripts/repack_os2_images.py)，并在 [build_daumier.sh](../build_daumier.sh) 与 CI 中自动产出封装好的 `mt6983_vendor_boot.dtb`。
3. **🚨 致命排雷 #3：Built-in 内核重打包 `vendor_boot.img` 时必须清理 `vendor_ramdisk` 内旧 5.10 `.ko` 并清空 `modules.load*`**
   - 原厂 `vendor_ramdisk`（LZ4 legacy `02 21 4c 18`）包含 174 个 5.10 `.ko`（44.3 MB）及 `lib/modules/modules.load` / `modules.load.recovery`。Android `first_stage_init` 在 `modules.load` 非空且全部模块因 vermagic 不匹配加载失败时可能触发 `LOG(FATAL)` 导致内核 panic 重启。
   - `scripts/repack_os2_images.py repack` 直接在内存中过滤 `newc` cpio（100% 保留所有 `fstab.emmc` / `init*.rc` / `sepolicy` / `uid=0` / 软链字节不变），剔除 5.10 `.ko` 并清空 `modules.load*`。
4. **✅ 原厂 `dtbo.img` 真机 `fdtoverlay` 实测零错误 + 缺失硬件驱动 & OS2.0.6.0 DTB 同步**
   - 使用真实 `fdtoverlay` 将我们的 `mt6983.dtb`（1402 节点 / 744 `/__symbols__`，与原厂 100% 一致）与原厂 OS2.0.6.0 `dtbo.img` 实测叠加：**`rc=0`，零报错**！
   - 按原厂 `dtbo.img`（`fragment@13`/`14`/`85`）与 `vendor_ramdisk` + `fstab.emmc` + `miui.factoryreset.rc` 补齐：`CONFIG_TYPEC_MUX_PS5170=y`、`CONFIG_TYPEC_MUX_DP_SELECTOR=y`、`CONFIG_REGULATOR_RT5133=y`、`CONFIG_REGULATOR_RT6160=y`、`CONFIG_RPMB=y`（`ufs-rpmb.c` 提供 `/dev/rpmb0`）、`CONFIG_EROFS_FS_ZIP_DEFLATE=y` + `CONFIG_EROFS_FS_ZIP_ZSTD=y`。
   - 同步 5 项原厂 OS2.0.6.0 DTB 变更：`ssmr-reserved-cma_memory` 追加 `alloc-ranges = <0 0x40000000 0 0x80000000>;`（保障 TEE/SVP CMA 落在 32 位可达区间）、`bt`/`wifi` 追加 `flavor_bin = "_t";`、`mt6363` AUXADC `vin3_open`/`vin6_open` 同步 `ADC_PURES_100K`、`lk_charger` 电流同步 `1500000` 并注释 `mt6375` `te_en`。
5. **✅ Phase-1 SELinux 强制宽容排障开关（`CONFIG_SECURITY_SELINUX_FORCE_PERMISSIVE=y`）**
   - 针对小米高版本 `user` 版 `init` 强制向 `/sys/fs/selinux/enforce` 写 `"1"` 的行为，在 [security/selinux/Kconfig](../security/selinux/Kconfig)、[security/selinux/include/security.h](../security/selinux/include/security.h) 与 [security/selinux/selinuxfs.c](../security/selinux/selinuxfs.c) 新增默认关闭的 `CONFIG_SECURITY_SELINUX_FORCE_PERMISSIVE`（不改动 `kernel/`、`mm/`、`fs/`、`init/`）。
   - 开启后保持 `/sepolicy` 加载、标签生效与 `avc: denied` 完整日志记录，对 `init` 写入 `"1"` 返回成功（不触发重启）但内核恒定 Permissive；Phase-1 稳定后在 `daumier_builtin.config` 中关闭该选项即可一键恢复严格 Enforcing。

---

## 5. 一键复现构建方式

仓库根目录已提供可复现脚本 [build_daumier.sh](../build_daumier.sh)、独立 LKM 脚本 [ksu-7.3/build_ksu.sh](../ksu-7.3/build_ksu.sh) 与原厂镜像重打包工具 [scripts/repack_os2_images.py](../scripts/repack_os2_images.py)：

```bash
./build_daumier.sh
./ksu-7.3/build_ksu.sh
```

> [!TIP]
> 增量重编译时务必与首次编译保持一致的 `CC` 参数（`build_daumier.sh` 默认开启 `USE_CCACHE=1`，即 `CC="ccache clang"`），否则 Kbuild 会检测到 `.o.cmd` 命令行变化而触发全量重编。如果只想快速增量编译，直接执行：
> ```bash
> make O=out ARCH=arm64 LLVM=1 LLVM_IAS=1 CC="ccache clang" -j$(nproc) \
>      Image.gz vendor/mediatek/mt6983.dtb
> python3 scripts/repack_os2_images.py wrap-dtb \
>      out/arch/arm64/boot/dts/vendor/mediatek/mt6983.dtb \
>      out/arch/arm64/boot/dts/vendor/mediatek/mt6983_vendor_boot.dtb
> ```

---

## 6. 真机刷机与分级点亮验证手册

### 6.1 刷机前必看：只动 `boot.img` 与 `vendor_boot.img`，不动 `dtbo.img`

> [!WARNING]
> 受 MTK AVB/校验分区约束，**当前阶段不修改 `dtbo.img`**（经原厂 OS2.0.6.0 `dtbo.img` 实测 `fdtoverlay` `rc=0` 零报错）：
> - **`boot.img`（v4）**：将 kernel 替换为 `out/arch/arm64/boot/Image.gz`（与原厂 OS2.0.6.0 GZIP `1f 8b` 格式一致），保留原厂 `boot` ramdisk。
> - **`vendor_boot.img`（v4）**：将 DTB 替换为带 64 字节 `0xd7b7ab1e` `dt_table` 容器头的 `out/arch/arm64/boot/dts/vendor/mediatek/mt6983_vendor_boot.dtb`，并清空 `vendor_ramdisk` 内旧 5.10 `.ko` 及 `lib/modules/modules.load*`（防止 `first_stage_init` 加载失败 panic）。
> - **一键安全打包命令**：
>   ```bash
>   python3 scripts/repack_os2_images.py repack \
>       --stock-boot stock_boot.img \
>       --stock-vendor-boot stock_vendor_boot.img \
>       --dtbo stock_dtbo.img \
>       --kernel out/arch/arm64/boot/Image.gz \
>       --dtb out/arch/arm64/boot/dts/vendor/mediatek/mt6983.dtb \
>       --out-dir out/flashable
>   ```
> - **KernelSU（可选）**：按需将 `ksu-7.3/out/android18-7.3_kernelsu.ko` 注入 `boot.img`。
> - 刷机前务必保留原厂可启动的保底 `boot.img` / `vendor_boot.img`。

### 6.2 真机 7 级里程碑检查命令（接通 ADB 后逐级核验）

```bash
# Level 1: 确认内核版本、BinderFS、USB/ADB、UFS、ZRAM 与 0 fatal panic
adb shell uname -a
adb shell ls -l /dev/binderfs /dev/block/zram0
adb shell "dmesg | grep -E 'Linux version|binder|mtu3|ufs-mtk|BUG:|Oops|Unable to handle'"

# Level 2: 确认核心 SoC、SPMI PMIF (含虚拟 EINT 243)、MT6363/MT6319/MT6373/MT6375 PMIC 与 reboot-mode
adb shell "dmesg | grep -iE 'scpsys|pinctrl-mt6983|mt6373-pinctrl|spmi|mt6363|mt6315|mt6373|mt6375|reboot-mode'"

# Level 3: 确认 DVFSRC EMI Interconnect / IOMMU / SMI / MMQOS 与【真 GCE/CMDQ】无 -517 / 无 mtk_iova_map 崩溃
adb shell "dmesg | grep -iE 'dvfsrc|emi-icc|mtk-iommu|mtk-smi|mmqos|cmdq|gce|mtk_iova_map'"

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

# Level 7: 确认 Microtrust TEEI v400 / GenieZone / gz_log / Trusted Mem 启动
adb shell ls -l /dev/teei_* /dev/t-base-tui /dev/gz_* 2>/dev/null
adb shell "dmesg | grep -iE 'teei|isee|mobicore|geniezone|gz_log|kree|trusted_mem'"
```

### 6.3 若遇到真机卡点的快速定位建议

1. **卡在无 ADB**：检查 `pstore`（`/sys/fs/pstore/console-ramoops-0`）或回退保底镜像看上一轮 ramoops；优先排查 `vendor_boot` 内 DTB 与内核是否匹配、以及原厂 `dtbo` 是否与 `mt6983.dtb` 冲突。
2. **有 ADB 但 `/dev/dri/card0` 未出现**：直接执行 `cat /sys/kernel/debug/devices_deferred`，查看具体是哪个 component（如 `dvfsrc`/`mmqos`、`mipi-tx`、`cmdq`、`iommu`、`panel-l2m`、`mmsys`）停在 `-EPROBE_DEFER`。
3. **DRM 已绑定但黑屏/背光不亮**：查看 `dmesg | grep -iE 'vibr|vaud18|l2m|first_enable|cmdq'` 确认 VCI/VDDI 投票、TE 信号及 CMDQ trigger loop 是否正常跑通。
4. **进桌面但画面花屏/SurfaceFlinger 重启**：检查 `logcat -b main -d | grep -iE 'mali|gralloc|hwcomposer|SurfaceFlinger|dmabuf'`，确认 `r32p1` 与 `mtk_mm` DMA-BUF heap 节点权限及 SELinux 规则。

---

## 7. 后续阶段路线图（真机点亮进系统之后）

- **Phase 2（外设全功能补齐）**：在当前稳定进系统基线上，逐步合入无线连接（已可由 `xaga-7.3` 的 7.3 通用层 + `SetsuNeko/MTK_kernel_modules (daumier-s-oss)` 的 MT6983 平台层拼装 `conninfra` / Wi-Fi `gen4m` / BT `mt66xx` / GPS / `connfem`）、音频（ASoC / AudioDSP / `cs35l41`，自动替换 `is_adsp_feature_in_active` 弱桩）、相机（ISP/CCU/Sensor，自动替换 `mtk_ccu_*` 弱桩）、基带 Modem（CCCI，自动替换 `exec_ccci_kern_func_by_md_id` 弱桩）、指纹、NFC 与振动马达。
- **Phase 3（GKI 模块化拆分与 Vulkan 1.3 扩展）**：将厂商驱动逐步从 `=y` 迁回 `=m` 并整理 `vendor_ramdisk` / `vendor_dlkm` `modules.load` 依赖序；拆分后可直接恢复 `CONFIG_DEBUG_INFO_BTF=y`，并按需启用 [`gpu-up/`](../gpu-up/README.md) 中的 Mali-G710 `r54p1-11eac0`（Vulkan 1.3）实验包 + 配套用户态 `libGLES_mali.so`。

