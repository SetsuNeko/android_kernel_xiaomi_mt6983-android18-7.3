# Android Common Kernel (`android18-7.3`) for Xiaomi 12 Pro Dimensity Edition (`daumier` / MT6983)

基于纯净上游 **AOSP Android Common Kernel `android18-7.3`（Linux `7.3.2`）** 从零移植的小米 12 Pro 天玑版（代号 `daumier` / L2M，SoC `MediaTek MT6983` / 天玑 9000+）内核源码树。

> [!NOTE]
> **当前阶段：Phase 1 — 全量 Built-in (`=y`) 启动与核心点亮基线**
> - 所有第一阶段厂商驱动直接编译链接进 `Image.gz` / `vmlinux`，不依赖外部 `.ko` 加载顺序，便于首轮真机快速点亮与排障。
> - **核心内核零侵入**：`kernel/`、`mm/`、`fs/`、`init/` 相对上游 ACK `af63e3475` 保持 **0 处改动**，为后续按需拆分为标准 GKI `.ko` 模块保留干净基础。
> - 仅合入 MT6983 / `daumier` 所需代码，不包含无关平台（MT6895 / MT6853 / MT6873 / L16 / PLATO）的冗余代码。

---

## 1. 基线与验证状态

| 项目 | 详情 |
| :--- | :--- |
| **目标机型 / SoC** | Xiaomi 12 Pro 天玑版（`daumier` / L2M）— MediaTek MT6983（Dimensity 9000+） |
| **上游内核基线** | AOSP ACK `android18-7.3`（Linux `7.3.2`，base commit `af63e3475`） |
| **默认内核版本号** | `7.3.2-BeaverKernel-[Future+TEST]-4k`（`CONFIG_LOCALVERSION="-BeaverKernel-[Future+TEST]-4k"`） |
| **编译模式** | 全量 Built-in (`=y`)，配置片段：`arch/arm64/configs/vendor/daumier_builtin.config` |
| **编译工具链** | Clang / LLD 18+（`ARCH=arm64 LLVM=1 LLVM_IAS=1`） |
| **当前验证状态** | `Image` / `Image.gz` / `vmlinux` / `mt6983.dtb` 及 `android18-7.3_kernelsu.ko` 全量本地与 GitHub Actions CI 编译校验通过；**待真机刷入实测** |

---

## 2. Phase 1 已内置 (`=y`) 核心子系统

| 模块类别 | 已移植与内置驱动 | 说明 |
| :--- | :--- | :--- |
| **显示管线（Display）** | `mediatek_v2` DRM、`mi_disp`、`panel-l2m-38-0a-0a-dsc-cmd`、`mtk_mipi_tx` (`mt6983`)、`mtk-mml-mt6983`、`leds-mtk-disp`、`pwm-mtk-disp`、`mtk_mm` DMA-BUF heap | 支持 L2M 2K LTPO OLED 面板；已配平 `vibr` (VCI 3.0V) / `vaud18` (VDDI 1.8V) regulator 投票；关闭 `MTK_CLK_DISABLE_UNUSED` 防止 LK 移交时钟提前门控 |
| **GPU 渲染（Mali Valhall）** | **Mali-G710 MC10 `r32p1` (CSF, `platform/mt6983`)**、`mali_mgm`、`mali_prot_alloc`、`gpufreq_mt6983`、`gpudfd_mt6983`、`gpueb`、`ged`、`gpu_bm` | 选用 `r32p1` 直接匹配 `daumier` 原厂用户态 `libGLES_mali.so` ABI（已与 `MTK_kernel_modules` 原厂 `platform/mt6983` 校验 0 差异），并补齐全部 12 个 debugfs 对象 |
| **真 GCE / IOMMU / SMI / DVFSRC** | `mtk-cmdq-mailbox-ext`、`cmdq-platform-mt6983`、`cmdq-sec-mailbox`、`mtk_iommu`、`iommu_debug`、`mtk-smi`、`mmqos-mt6983`、**`mtk-emi`（DVFSRC EMI interconnect）**、**`mtk-dvfsrc-devfreq`** | 启用真 GCE/CMDQ 与完整 DVFSRC 带宽/频率栈（防止 `mmqos` 阻塞 DRM 绑定），保留 `mtk_iova_map()` 空指针守卫与 `mtk_iommu` `tab_id`/`pd_sta` 修复 |
| **核心 SoC / PMIC / PinCtrl / 重启** | `mtk-scpsys-mt6983`（补全 `vdec0`/`vdec1` 域释放）、`clk-mt6983-*`、`pinctrl-mt6983`（含 245 引脚 `mt6983-eint-pin.inc`）、`pinctrl-mt6373`、`spmi-mtk-pmif-core`、MT6363 (`mt6363-mt6895`) / **MT6319 (`mt6315-regulator` vendor 版)** / MT6373 / MT6375 / MT6685 / MT6338、`ufs-mediatek`、**`syscon-reboot-mode`**、**`mtk-dbgtop`** | 修复 `mtk_is_virt_gpio()` 对 `EINT_NO_GPIO (9999)` 的识别以保障 SPMI `rcs_irq`（EINT 243）；内置 MT6319 副 PMIC 供电轨（VMM / 大核集群）与 TOPRGU `reboot-mode`（保障 `adb reboot bootloader/recovery`） |
| **触摸（Touch）** | `L2m_fts_spi`（ST FTS v521 SPI）、`xiaomi-touch` | 完成 Linux 7.3 SPI / GPIO API 适配 |
| **安全环境（TEE）** | Microtrust TEEI v400 (`isee`, `-DDAUMIER_SET_PRIORITY`)、Trustonic (`gud` v510)、GenieZone KREE (`gz_main`/`gz_tz_system`/`gz_irq`/`gz_virtio`/**`gz_log`**)、`trusted_mem`、`masp`、`widevine_drm` | 合入 ACK 7.3 `kthread_bind_mask()` 与 `GFP_DMA32`（`tz_log` / `boot_vfs_addr`）修复，内置 `gz_log` 方便 TEE 排障 |
| **USB / ADB / 充电 / 温控 / Android 核心** | `mtu3` (Dual-Role)、`phy-mtk-xsphy`、`ps5170` + `usb_dp_selector`（原厂 `dtbo` frag 13/14 启用）、`mt6375` TCPC/Charger/Gauge、`rt5133` / `rt6160` 外部 PMIC、`bq28z610`、`sc8561`、`xmusb350`、`pd_cp_manager`、`qc_cp_manager`、`mtk-kpd`、`mtk-pmic-keys`、`lvts_thermal`、`mi_thermal_interface`、**`ANDROID_BINDER_IPC` + `ANDROID_BINDERFS`**、**`ZRAM` / `ZSMALLOC` / `INCREMENTAL_FS` / `TCP_CONG_BBR` / `EROFS` (LZ4/LZMA/DEFLATE/ZSTD) / `UFS RPMB`** | 显式启用 C 版 Binder 与 BinderFS（避开关闭 `CONFIG_RUST` 时 `gki_defconfig` 中 Rust Binder 静默丢失的致命坑）；覆盖原厂 OS2.0.6.0 `fstab.emmc`（`erofs` / `f2fs inlinecrypt` / `overlay`）与 Type-C / 快充 / 温控链路 |

> [!NOTE]
> - Phase 1 暂未引入的 Phase 2 外设（Modem CCCI、Camera CCU、AudioDSP）的 7 个跨模块调用点已在 `drivers/misc/mediatek/gki-compat/mtk-gki-compat.c` 中以 `__weak` 弱符号桩承接，后续合入真实驱动后会自动覆盖，无需额外改动。
> - **Phase 1 首刷安全护栏**：已补齐 `mt6363.dtsi` 的 `mediatek,mt6363-regulator-mt6895` 绑定与 `mt6983.dts` `mediatek,ufs-disable-mcq`，并同步原厂 **HyperOS 2.0.6.0 (`OS2.0.6.0.ULGCNXM`)** DTB 更新（`ssmr-reserved-cma_memory` `alloc-ranges`、`mt6363` AUXADC 上拉、`lk_charger` 电流与 `bt`/`wifi` `flavor_bin`）；内置 `CONFIG_CMDLINE` 移除 `arm64.no32bit_el0`/`kvm-arm.mode=protected` 并追加 `clk_ignore_unused pd_ignore_unused`；`mtk-scpsys` 暂保 `disp0`/`disp1`/`mm_infra`/`mdp0`/`mdp1`/`mfg0_dormant`/`mfg1`；启用 `CFI_PERMISSIVE=y`、关闭 `UBSAN_TRAP`/`PANIC_ON_OOPS`、将 `devapc` 硬 `BUG_ON` 降级为 `WARN_ON`，并新增可一键关闭的 `CONFIG_SECURITY_SELINUX_FORCE_PERMISSIVE=y`（对原厂 `user` 版 `init` 写 `/sys/fs/selinux/enforce` 返回成功但内核保持 Permissive 并完整打印 `avc: denied` 日志），确保任何早期非致命告警与 SELinux 跨版本规则都不阻断首刷排障（稳定后均可一键还原）。

---

## 3. 快速编译

### 依赖环境
- Ubuntu 22.04 / 24.04（或任意具备 Clang 18+、LLD、LLVM binutils、`bc`、`bison`、`flex`、`libssl-dev`、`libelf-dev`、`device-tree-compiler`、`python3`、`lz4` 的 Linux 环境）
- 建议安装 `ccache` 以加速增量构建

### 一键构建
仓库根目录提供开箱即用的构建脚本 [`build_daumier.sh`](build_daumier.sh)：

```bash
./build_daumier.sh
```

构建完成后产出位于 `out/` 目录（及 `ksu-7.3/out/`）：
- `out/arch/arm64/boot/Image.gz`（Gzip 压缩内核镜像，**与原厂 HyperOS 2.0.6.0 `boot.img` 一致**）
- `out/arch/arm64/boot/Image`（未压缩备用镜像）
- `out/arch/arm64/boot/dts/vendor/mediatek/mt6983_vendor_boot.dtb`（**已封装 64 字节 MTK LK `dt_table` (`0xd7b7ab1e`) 容器头，直接用于 `vendor_boot.img`**）
- `out/arch/arm64/boot/dts/vendor/mediatek/mt6983.dtb`（原始 FDT `0xd00dfeed`，用于 `fdtoverlay` 校验）
- `ksu-7.3/out/android18-7.3_kernelsu.ko`（按需运行 `./ksu-7.3/build_ksu.sh` 生成外部 LKM）

### 增量重编
```bash
make O=out ARCH=arm64 LLVM=1 LLVM_IAS=1 CC="ccache clang" -j$(nproc) \
    Image.gz vendor/mediatek/mt6983.dtb
python3 scripts/repack_os2_images.py wrap-dtb \
    out/arch/arm64/boot/dts/vendor/mediatek/mt6983.dtb \
    out/arch/arm64/boot/dts/vendor/mediatek/mt6983_vendor_boot.dtb
```

> [!TIP]
> 在 Ubuntu 24.04 默认的 `pahole 1.25` 下，全量 Built-in (`=y`) 会触及 `pahole` 4096 per-CPU 变量上限，因此 `daumier_builtin.config` 暂关闭了 `CONFIG_DEBUG_INFO_BTF`。未来拆分为 GKI `.ko` 或使用 `pahole >= 1.27` 时可重新开启。

---

## 4. 真机刷入与初步验证建议

> [!IMPORTANT]
> **当前推荐刷机方案：仅修改 `boot.img` 与 `vendor_boot.img`，保持 `dtbo.img` 等 MTK 校验分区原封不动**
>
> 经实测拆解原厂 **HyperOS 2.0.6.0 (`OS2.0.6.0.ULGCNXM`)** `boot.img`、`vendor_boot.img`、`dtbo.img` 后，确认必须遵守以下三点打包规范（均已内置于 [`scripts/repack_os2_images.py`](scripts/repack_os2_images.py)）：
> 1. **`boot.img`（header v4）**：替换内核为 **`Image.gz`**（原厂即 GZIP `1f 8b` 格式），保留原厂 `boot` ramdisk 不动。
> 2. **`vendor_boot.img`（header v4）**：
>    - DTB 必须使用 **`mt6983_vendor_boot.dtb`**（带 **64 字节 `0xd7b7ab1e` `dt_table` 头**；若直接塞入原始 `0xd00dfeed` DTB，MTK LK 将无法识别）；
>    - **清理 `vendor_ramdisk` 内 174 个旧 5.10 `.ko` 并清空 `lib/modules/modules.load*`**（脚本在内存中直接过滤 `newc` cpio，100% 保留所有 `fstab.emmc` / `init*.rc` / `sepolicy` / 权限与软链），防止 Android `first_stage_init` 加载 5.10 模块失败触发 panic 重启！
> 3. **`dtbo.img`**：受 MTK 校验限制，**保持原厂分区不动**。本仓库 `mt6983.dtb` 已与原厂 OS2.0.6.0 `dtbo.img` 实测 `fdtoverlay` 零错误通过（744/744 `/__symbols__` 完整匹配）。刷机前请务必保留原厂保底 `boot.img` / `vendor_boot.img`。

### 一键基于原厂镜像重打包（推荐）
```bash
python3 scripts/repack_os2_images.py repack \
    --stock-boot /path/to/stock_boot.img \
    --stock-vendor-boot /path/to/stock_vendor_boot.img \
    --dtbo /path/to/stock_dtbo.img \
    --kernel out/arch/arm64/boot/Image.gz \
    --dtb out/arch/arm64/boot/dts/vendor/mediatek/mt6983.dtb \
    --out-dir out/flashable
```
生成 `out/flashable/boot_new.img` 与 `out/flashable/vendor_boot_new.img` 后即可通过 fastboot 刷入（请同步处理 `vbmeta` 校验禁用，如 `--disable-verity --disable-verification`）。

接通 ADB 后可按依赖链逐级验证：

```bash
# 1. 内核版本、USB/ADB、UFS、ZRAM 与致命错误检查
adb shell uname -a
adb shell ls -l /dev/block/zram0
adb shell "dmesg | grep -E 'Linux version|mtu3|ufs-mtk|BUG:|Oops|Unable to handle'"

# 2. 核心 SoC、PinCtrl、SPMI PMIF (虚拟 EINT 243) 与 PMIC (含 MT6319/MT6315)
adb shell "dmesg | grep -iE 'scpsys|pinctrl-mt6983|mt6373-pinctrl|spmi|mt6363|mt6315|mt6373|mt6375|reboot-mode'"

# 3. DVFSRC EMI Interconnect / IOMMU / SMI / MMQOS / 真 GCE (CMDQ)
adb shell "dmesg | grep -iE 'dvfsrc|emi-icc|mtk-iommu|mtk-smi|mmqos|cmdq|gce|mtk_iova_map'"

# 4. DRM 绑定、/dev/dri/card0 与 L2M 2K LTPO 面板
adb shell ls -l /dev/dri/
adb shell "dmesg | grep -iE 'mediatek-drm|mtk_drm_crtc|panel-l2m|mi_disp|mipi_tx|leds-mtk-disp'"

# 5. Mali-G710 r32p1 GPU 与 SurfaceFlinger
adb shell ls -l /dev/mali0
adb shell "dmesg | grep -iE 'mali|gpufreq|gpueb|ged'"

# 6. ST FTS v521 SPI 触摸与 Microtrust TEEI v400 / GenieZone
adb shell "getevent -lp | grep -E 'add device|name:'"
adb shell "dmesg | grep -iE 'fts|xiaomi-touch|teei|isee|geniezone|gz_log|trusted_mem'"
```

若出现组件延迟未绑定，可通过 `adb shell cat /sys/kernel/debug/devices_deferred` 快速定位阻塞设备。

---

## 5. 后续规划

- **Phase 2（外设补全）**：在进系统点亮稳定后，逐步恢复无线连接（已可基于 `xaga-7.3` 通用层 + `MTK_kernel_modules (daumier-s-oss)` 的 MT6983 平台层拼装 Wi-Fi / BT / GPS / Conninfra）、音频（ASoC / AudioDSP / `cs35l41`）、相机（ISP / CCU / Sensor）、基带（Modem CCCI）、指纹、NFC 与马达驱动。
- **Phase 3（GKI 模块化，可选）**：待全链路真机稳定后，按需将厂商驱动从 `=y` 迁回 `=m` 并整理 `vendor_ramdisk` / `vendor_dlkm` 加载序，重新启用 `CONFIG_DEBUG_INFO_BTF=y`。

---

## 6. 工程文档与参考项目

### 详细工程文档与可选扩展包
- **三参考库深度比对与移植工程手册**：[`docs/daumier_vs_xaga_android18_7.3_porting_guide.md`](docs/daumier_vs_xaga_android18_7.3_porting_guide.md)（`daumier-s-oss` + `MTK_kernel_modules` vs `mt6895-android18-7.3` 逐子系统比对、MT6983/MT6895 差异、DRM/GCE/面板/触摸/TEE 分阶段排障指导）
- **Built-in (`=y`) 完整移植与构建验证记录**：[`docs/daumier_7.3_builtin_port_log.md`](docs/daumier_7.3_builtin_port_log.md)（原子提交历史、`vmlinux` 符号矩阵、ACK 7.3 与 Built-in 链接排错总表、真机 7 级点亮检查）
- **可选扩展实验包（未接入主内核构建）**：[`gpu-up/`](gpu-up/README.md) — 已通过隔离编译与 `ld.lld -r` 符号校验的 Mali-G710 `r54p1-11eac0`（Vulkan 1.3）升级包与 `mt6983.dts` 补丁模板，留待进系统修稳板层后按需启用
- **KernelSU v3 外部模块（LKM，不编译进 Built-in）**：[`ksu-7.3/`](ksu-7.3/README.md) — 基于上游 `tiann/KernelSU` v3.3.2+，执行 `./ksu-7.3/build_ksu.sh` 可针对当前 `out/vmlinux` 直接产出经官方 `check_symbol` 校验通过的 `android18-7.3_kernelsu.ko`（约 398 KB）

### 参考项目
- **上游基线**：[AOSP Android Common Kernel (`android18-7.3`)](https://android.googlesource.com/kernel/common)
- **机型原厂开源参考**：[SetsuNeko/Xiaomi_Kernel_OpenSource (`daumier-s-oss`)](https://github.com/SetsuNeko/Xiaomi_Kernel_OpenSource/tree/daumier-s-oss)
- **机型原厂树外 MTK 模块参考**：[SetsuNeko/MTK_kernel_modules (`daumier-s-oss`)](https://github.com/SetsuNeko/MTK_kernel_modules/tree/daumier-s-oss)
- **同代天玑 ACK 7.3 移植参考**：[SetsuNeko/android_kernel_xiaomi_mt6895-android18-7.3](https://github.com/SetsuNeko/android_kernel_xiaomi_mt6895-android18-7.3)
