# 基于干净 ACK `android18-7.3` 移植 MT6983 (`daumier`)：双参考库深度比对与工程手册

> **工程定位（已更正）**
> - **正式移植底包**：**干净的上游 AOSP ACK `android18-7.3` 分支**（零其他机型包袱、从第一条提交起保持 Pure Vendor Overlay 与上游可追踪性）。
> - **参考库 A（7.3 移植蓝本与通用层补丁参考）**：`SetsuNeko/android_kernel_xiaomi_mt6895-android18-7.3`
>   - `android18-7.3` 分支（`HEAD = e952658b`，2026-12-13，基于 ACK `dfc3d82` + 152 commits）
>   - `Hyperos-7.3` 分支（`HEAD = 0ba164fb`，2026-12-18，再 +3 commits）
> - **参考库 B（`daumier` 硬件与 5.10 BSP 权威来源）**：`SetsuNeko/Xiaomi_Kernel_OpenSource`
>   - `daumier-s-oss` 分支（`HEAD = 1029f17b`，2023-05-06，小米 12 Pro 天玑版 / `daumier` / L2M，Linux 5.10.81）
> - **参考库 C（`daumier` 树外 MTK 模块权威来源，新增）**：`SetsuNeko/MTK_kernel_modules`
>   - `daumier-s-oss` 分支（提供原厂 Mali-G710 `r32p1` `platform/mt6983` 对照校验、完整 MT6983 连接性平台层 `conninfra/platform/mt6983/` + `wlan/core/gen4m/os/linux/plat/mt6983/` + `bt/mt66xx/include/btif/platform_mt6983.h` + `connfem` + `gps` + `fmradio`）
>
> **用途**：在**从干净的 ACK `android18-7.3` 起步**的前提下，为你提供“哪些上游 ACK 文件需要打最小胶水补丁、哪些 MTK 共享驱动可直接借鉴 `xaga-7.3` 的 7.3 适配成果、哪些 `daumier`/MT6983 专属代码与 DTS 以 `daumier-s-oss`（及 `MTK_kernel_modules`）为准、以及如何一步到位绕过 `xaga-7.3` 早期走过的弯路”的完整工程对照。

---

## 核心战略与参考库分工（先读这里）

> [!IMPORTANT]
> **采用干净 ACK `android18-7.3` 起步的核心优势**：
> 1. **零脏代码包袱**：避免像 `xaga-7.3` 那样在初始提交 `d0addeb9` 一口气导入 7,047 个 5.10 联合树文件（夹杂大量 MT6853/MT6873/MT6895/L16/L11/PLATO `supply_new` 等无关代码）。
> 2. **直接跳过弯路，一步到位 Pure GKI**：`xaga-7.3` 早期曾引入 ~900 项 `5.10-parity` 核心配置并直接修改 `kernel/compat.c`、`flush.c`、`v4l2-core`，后期才在 `31cc89f8` / `73dab9d0` / `b03fc0de` 辛苦重构回退。从干净 ACK 起步可以直接从 Day 1 按最终形态落地 **Pure Vendor Overlay + `mtk-gki-compat.ko` + `camsys` 无侵入 V4L2 适配**。
> 3. **三参考库精确分工**：
>    - **看“硬件是什么” -> 查 `daumier-s-oss`**：DTS 节点/引脚/供电/OPP、`mikrn_daumier_defconfig`、`panel-l2m`、`daumier*` 传感器、`mt6983` & `mt6373` & `mt6338` 原始平台定义。
>    - **看“树外 GPU / MT6983 连接性平台源码” -> 查 `MTK_kernel_modules (daumier-s-oss)`**：已核验其 `gpu/gpu_mali/mali_valhall/mali-r32p1/.../platform/mt6983/` 与本仓库 Phase-1 内置 Mali `r32p1` **0 差异**；同时补齐了此前缺失的 MT6983 `conninfra` / `wlan/gen4m`（含小米 ARP/扫描定制） / `bt` / `gps` / `connfem` 完整平台层源码。
>    - **看“怎么在 ACK 7.3 上跑起来” -> 查 `xaga-7.3`**：Kbuild/DTBO 胶水、上游 ACK 最小侵入补丁集、已适配 7.3 的 MTK 公共驱动与小米外设驱动、Mali `r54p1` / ISP7.1 / `Hyperos-7.3` 模块化方案，以及全部 155 个实机排坑提交。

为了量化两个核心内核参考库的“可直接借鉴度”，我们对两仓中 **327 个与 `mt6983` / `daumier` / `l2m` 强相关的核心文件**做了逐文件哈希审计：

| 文件状态类别（参考库 A vs 参考库 B） | 文件数 | 占比 | 对“干净 ACK 起步”的实际价值 |
| :--- | ---: | ---: | :--- |
| **参考库 A 已完成 7.3 API 改写或更新** | **104** | 31.8% | 迁入干净 ACK 时**优先参考/对照 `xaga-7.3` 的版本**（省去重复做 5.10->7.3 机械适配），如 `clk-mt6983*`、`L2m_fts_spi/fts.c`、`cs35l41`、`mt6983-afe-pcm.c`、`gpufreq_mt6983.c`、`mi_disp`、`elliptic`、`bq28z610`/`sc8561`/`pd_cp_manager` 等 |
| **两仓字节完全一致（尚未在 7.3 上编过）** | **161** | 49.2% | 无论从哪边取都还是 5.10 原始代码（如 `mtk-scpsys-mt6983.c`、`pinctrl-mt6983.c`、`mt6373-regulator.c`、`lpm/mt6983`、`daumier*` 传感器、`mt6983` 音频其余文件），迁入干净 ACK 后需按第 6 章规则自行完成 7.3 编译与 API 适配 |
| **仅在 `daumier-s-oss` 存在、参考库 A 缺失** | **62** | 19.0% | 必须从 `daumier-s-oss` 提取或新建，核心仅 5 类：① `daumier` 专属 DTS/DTSI；② `panel-l2m-38-0a-0a-dsc-cmd.c`；③ Mali `platform/mt6983` 胶水；④ `daumier` 配置参考；⑤ `drivers/misc/plaid/`（可选） |

> [!TIP]
> **原外部阻塞项已解除（新增参考库 C：`SetsuNeko/MTK_kernel_modules` `daumier-s-oss`）**：
> 此前 `daumier-s-oss` 主仓库缺少的 MT6983 树外连接性源码，现已由 `SetsuNeko/MTK_kernel_modules (daumier-s-oss)` 完整补齐，涵盖 `connectivity/conninfra/platform/mt6983/*`、`connectivity/wlan/core/gen4m/os/linux/plat/mt6983/*`（含小米 `config.h`/`gl_init.c` ARP 与扫描定制）、`connectivity/bt/mt66xx/include/btif/platform_mt6983.h`、`connectivity/gps/` 与 `connectivity/connfem/`。Phase 2 接入时只需以 `xaga-7.3` 已适配 7.3 的连接性通用层为骨架，合入参考库 C 的 `mt6983` 平台层即可（详见第 5.9 节）。注：参考库 C 中的 `fpsgo_cus` / `msync2_frd_cus` 含 5.10 预编译闭源 `.o`，不可链接进 7.3，性能调度请改用 `Hyperos-7.3` 开源 FPSGO v3 + XGF。

---

## 第 1 章：双参考库全景对照与干净 ACK 引入架构

### 1.1 基线与仓库元数据总表

| 维度 | 参考库 A：`android_kernel_xiaomi_mt6895-android18-7.3` | 参考库 B：`Xiaomi_Kernel_OpenSource` (`daumier-s-oss`) |
| :--- | :--- | :--- |
| **Linux 内核版本** | `7.3.0` (`Baby Opossum Posse`) | `5.10.81` (`Dare mighty things`) |
| **Android / ACK 基线** | AOSP ACK `android18-7.3`（基线提交 `dfc3d82`，2026-11 下旬） | MTK `bsp-t-alps-release-s0.mp1.tc8sp2-mt6983-V1.0.1_W53`（Android 12 S） |
| **目标机型 / SoC** | Redmi Note 11T Pro / POCO X4 GT（`xaga`，内部代号 L16），**MT6895（天玑 8100）** | 小米 12 Pro 天玑版（`daumier`，内部代号 L2M），**MT6983（天玑 9000+）** |
| **分支与最新提交** | `android18-7.3`：`e952658b`（2026-12-13，基线上 +152 commits）<br>`Hyperos-7.3`：`0ba164fb`（2026-12-18，再 +3 commits） | `daumier-s-oss`：`1029f17b`（2023-05-06，单次大 squash 提交覆盖在 `7da81a2` 上） |
| **变更体量** | `android18-7.3`：7,047 文件（其中**仅 237 个是修改/删除已有 ACK 文件**，其余皆为新增 vendor 文件）<br>`Hyperos-7.3` 增量：145 文件，+50,088 / -1 行 | 顶层提交 `1029f17b`：3,269 文件，+690,954 / -75,684 行（注：混含 5.10.x 上游稳定版升级与小米改动的 squash） |
| **主要作者** | `android18-7.3`：Hecheng Yu（146）、zhaoqing412（3）、BkaNeko 等<br>`Hyperos-7.3`：BkaNeko（3） | `xiaomiaosen@xiaomi.com`（小米官方开源发布） |
| **构建系统** | Kleaf (`BUILD.bazel`) + `build.config.xiaomi.*` + `merge_config.sh` + `scripts/Makefile.dtbo` | 传统 `Android.mk` + `kenv.mk` + `build.config.mtk.aarch64` + `scripts/gen_build_config.py` + `build/build.sh` |
| **GKI 架构形态** | **Pure Vendor Overlay**：不改 `gki_defconfig` 决策，所有 vendor 驱动 `=m`，核心导出通过 `mtk-gki-compat.ko` 垫片提供，**vmlinux 符号 CRC 与原版 `android18-7.3` GKI 对齐** | 传统 GKI 1.0/2.0 混合 BSP：含大量内联核心补丁、MTK 私有 trace hooks、`CONFIG_EXT_MODULES` 树外模块 |
| **UBSAN 策略** | 保持 `gki_defconfig` 的 `CONFIG_UBSAN_TRAP=y`，已修复 vendor 树全部越界/柔性数组陷阱 | 5.10 默认关闭或宽松 |
| **GPU 驱动栈** | 移植自 6.12 的 **Mali Valhall `r54p1-11eac0`**（支持真实 Vulkan 1.3），通过 `gpufreq_compat.c` 兼容 5.10 GPUEB 固件，kbase 侧自带 MTK DVFS | 树内自带 **Mali Valhall `r32p0` / `r32p1`**（同时 `CONFIG_EXT_MODULES` 指向 `../vendor/mediatek/kernel_modules/gpu`） |
| **连接性代码位置** | **已全部内联至内核树**（`drivers/misc/mediatek/connectivity/{bt,connadp,connfem,conninfra,fmradio,gps,wlan}`） | **树外缺失**（树内仅有 `common/` 与 `power_throttling/`，其余在 `CONFIG_EXT_MODULES`） |
| **DTS 目录位置** | `arch/arm64/boot/dts/vendor/mediatek/`（通过 `DTC_INCLUDE` + `DTC_FLAGS += -@` 构建 `.dtb` 和 `.dtbo`） | `arch/arm64/boot/dts/mediatek/`（依赖外部 MTK DrvGen 生成 `<daumier/cust.dtsi>`） |
| **HyperOS 专属模块** | `Hyperos-7.3` 分支完整模块化集成：**FPSGO v3 + open XGF + `cpufreq_sugov_ext` + `scheduler` + `mtk_core_ctl` + Millet + `xaga_xswapd` + `mi_mempool`** | 树内仅有 5.10 MTK `performance` / `sched` / `task_turbo`（无 Millet、无 `xswapd`，`slm` 为小米闭源树外模块） |

### 1.2 基于干净 ACK `android18-7.3` 的五层洁净室移植架构图

```mermaid
flowchart TD
    ACK["干净上游 AOSP ACK android18-7.3<br/>(唯一底座, vmlinux 保持 GKI ABI 纯净)"]

    L1["Layer 1: 最小构建与 Kbuild/DTBO 胶水 (~5 文件)<br/>scripts/Makefile.{build,dtbs,dtbo} + Kconfig.xiaomi + compat.h"]
    L2["Layer 2: 上游 MTK 公共驱动最小补丁 (~45 文件)<br/>参考 xaga-7.3 对 dfc3d82 的精确 diff<br/>(clk/i2c/spi/ufs/mtu3/iommu/smi/soc/system_heap/afe)"]
    L3["Layer 3: 新增 MTK & 小米 7.3 通用驱动模块 (=m)<br/>参考 xaga-7.3 已适配版: gki-compat / mediatek_v2+mi_disp<br/>ISP7.1 / vcodec / power/mediatek / teei / nxp-i2c / aw8697 / Mali"]
    L4["Layer 4: 新增 daumier / MT6983 专属代码与 DTS<br/>以 daumier-s-oss 为权威来源:<br/>mt6983.dts+daumier.dts / mt6373+mt6338 / L2M 面板 / 四摄 / CS35L41"]
    L5["Layer 5: 外部缺口与可选 HyperOS 模块 (=m)<br/>外部补齐: conninfra/platform/mt6983 + bt platform_mt6983.h<br/>可选借鉴 Hyperos-7.3: FPSGO v3 / sugov_ext / Millet / xswapd"]

    RefA["参考库 A: xaga-7.3 & Hyperos-7.3<br/>(7.3 API 适配范本 + 155 个排坑补丁)"]
    RefB["参考库 B: daumier-s-oss (5.10.81)<br/>(MT6983 / L2M 硬件真相与专属源码)"]
    Ext["外部依赖<br/>(MT6983 conninfra/BT + 原厂 dtbo.img)"]

    ACK --> L1 --> L2 --> L3 --> L4 --> L5
    RefA -. "提供最小 diff 与已适配 7.3 通用层" .-> L1
    RefA -. "提供最小 diff 与已适配 7.3 通用层" .-> L2
    RefA -. "提供已适配 7.3 共享模块" .-> L3
    RefA -. "提供 HyperOS 模块化参考" .-> L5
    RefB -. "提供 MT6983/L2M 硬件定义与专属驱动" .-> L4
    Ext -. "补齐 cust/daumier.dtsi 与 MT6983 conninfra" .-> L4
    Ext -. "补齐 conninfra/platform/mt6983" .-> L5
```

### 1.3 干净 ACK `android18-7.3` 上游文件精确侵入点审计

为了让你在干净 ACK 上做到**最小侵入、零冗余改动**，我们提取了 `xaga-7.3` 相对其上游 ACK 基线 `dfc3d82` 的全部 `M/D`（修改/删除已有上游文件）记录：**全树仅 237 个已有 ACK 文件被改动**（其中约 100 个仅为 `Kconfig`/`Makefile` 挂载，约 30 个为附带的 MT81xx/Maple 噪音）。**真正需要在干净 ACK `android18-7.3` 上打补丁的上游核心/公共文件**可精确归纳为以下清单：

#### ① Kbuild / DTBO / 架构核心胶水（必须改，极小）

| 上游 ACK 文件 | 精确改动内容 | 是否影响 GKI ABI |
| :--- | :--- | :---: |
| `scripts/Makefile.build` | 仅增加 4 行：`ifneq ($(dtbo-y),)` 时 `include scripts/Makefile.dtbo` | 否 |
| `scripts/Makefile.dtbs` | 仅增加 3 行：新增 `$(obj)/%.dtbo: $(src)/%.dts` 规则（兼容 MTK `.dts` 后缀 overlay） | 否 |
| `scripts/Makefile.dtbo`（新增） | 从 `xaga-7.3` 直接复制（36 行，处理 `dtbo-y` 与 `dtbo.img` 打包） | 否 |
| `arch/arm64/boot/dts/Makefile` | 增加 1 行：`subdir-y += vendor` | 否 |
| `arch/arm64/Kconfig` | 增加 `source "arch/arm64/Kconfig.xiaomi"`（在新建的 `Kconfig.xiaomi` 中只放 `CONFIG_TARGET_PRODUCT_DAUMIER` 和 `CONFIG_BUILD_PRODUCT_NAME` 即可，不用带入 `xaga`/`plato` 等） | 否 |
| `include/linux/compat.h` | 增加 1 行 `extern void __user *compat_alloc_user_space(unsigned long len);` 声明（实际实现与导出在 `mtk-gki-compat.ko` 模块内，不改 `kernel/compat.c`） | 否 |
| `arch/arm64/include/uapi/asm/sigcontext.h` | 按需参考 `7848265f`：为混合用户态提供 `__u128` 兜底 | 否 |
| `kernel/printk/printk.c`、`init/main.c`、`arch/arm64/kernel/setup.c` | **仅 Bring-up 排障期按需临时添加** `XAGR` 早期日志标记钩子（各 ~5 行）；**正式稳定版可完全撤销，实现 `kernel/`、`mm/`、`fs/`、`init/` 绝对零改动！** | 否（建议发布前移除） |

#### ② 上游 MTK 公共驱动的 5.10 Vendor 兼容改造（直接对照 `git diff dfc3d82..e952658b -- <file>` 审阅后合入）

| 子系统 | 涉及的干净 ACK 上游文件 | 改动原因与必要性 |
| :--- | :--- | :--- |
| **时钟核心** | `drivers/clk/mediatek/{clk-mtk,clk-pll,clk-gate,clk-mux,clk-fhctl,clk-pllfh}.[ch]`、`reset.h` | 兼容 5.10 vendor 时钟表结构、接受 `"hw-voter-regmap"` phandle（`31d11172`）、把框架整体编为 `clk-common.ko`（`b15f2924`）、从构建中移除 ACK 自带 fhctl core 改用 vendor fhctl（`583d4ccb`、`f17d9a19`） |
| **I2C / SPI / SPMI** | `drivers/i2c/busses/i2c-mt65xx.c`<br>`drivers/spi/spi-mt65xx.c` + `include/linux/platform_data/spi-mt65xx.h`<br>`drivers/spmi/spmi-mtk-pmif.c` | ① `i2c-mt65xx.c` 匹配 vendor `"mediatek,mt6983-i2c"`（`86396eed`，`mt6983.dts` 直接用到！）；② `spi-mt65xx.c` 应用 `chip_config` CS timing（`a7d68bf7`）并导出 SPI clk helper 给指纹模块（`9c6aa2b3`）；③ `spmi-mtk-pmif.c` 适配 MT6363/MT6373 SPMI 访问 |
| **UFS / USB / PHY** | `drivers/ufs/host/ufs-mediatek.c` + `ufs-mediatek-sip.h`<br>`drivers/usb/mtu3/mtu3_{core,dr,gadget,plat}.c` + `mtu3*.h`<br>`drivers/phy/mediatek/phy-mtk-{xsphy,tphy,mipi-dsi}.*` | ① `ufs-mediatek.c` 禁止 UFS 供电轨进 LPM（`76933c6e`）；② `mtu3` 与 `xsphy` 恢复 5.10 clock-name/SPM/force-vbus 与 gadget 上拉解 CDP 阻塞（`02124c4b`、`29748d2f`、`5854d3c7`） |
| **IOMMU / SMI / PinCtrl / PM-Domain** | `drivers/iommu/mtk_iommu.c`<br>`drivers/memory/mtk-smi.c` + `include/soc/mediatek/smi.h`<br>`drivers/pinctrl/mediatek/pinctrl-mtk-common-v2.c`<br>`drivers/pmdomain/mediatek/mtk-pm-domains.c` | ① `mtk_iommu.c` 已内含 MT6983 数据表，需合入 `m4u` defer、`pd_sta` 发布时序与 APU bank 重编（`1ea3d857`、`427c1bca`、`6759082e`）；② `mtk-smi.c` 恢复 vendor SMI/larb 兼容；③ `mtk-pm-domains.c` 允许 `scpsys` 模块化 |
| **SoC / Mailbox / Rpmsg / CPUFreq / SysIRQ / PWM** | `drivers/soc/mediatek/mtk-{dvfsrc,infracfg,mmsys,mutex,socinfo}.c`<br>`include/linux/soc/mediatek/mtk_sip_svc.h`<br>`drivers/mailbox/mtk-cmdq-mailbox.c`<br>`drivers/rpmsg/mtk_rpmsg.c`<br>`drivers/cpufreq/mediatek-cpufreq-hw.c`<br>`drivers/irqchip/irq-mtk-sysirq.c`<br>`drivers/pwm/pwm-mtk-disp.c` | 恢复完整 5.10 `mtk_sip_svc.h` SIP ID 超集（`cd035647`）、`mtk-dvfsrc` 栈（`15c0be93`）、`mtk-infracfg` 改为 tristate 模块（`31cc89f8`）、`mtk-socinfo` 从 DT model 报 SoC 名（`cc76fb72`） |
| **DMA-BUF / 媒体 / 音频公共层 / 键控** | `drivers/dma-buf/heaps/system_heap.c`<br>`sound/soc/mediatek/common/mtk-{afe-fe-dai,afe-platform-driver,base-afe,btcvsd,soundcard-driver}.*`<br>`drivers/media/platform/mediatek/jpeg/*` + `include/uapi/linux/v4l2-controls.h`<br>`drivers/input/keyboard/mtk-pmic-keys.c`<br>`drivers/gpu/drm/mediatek/mtk_plane.c` | ① `system_heap.c` 加入 MediaTek `mtk_mm` heap（`10a183c6`）；② AFE 公共层恢复 5.10 LSW pointer 与 vendor 行为（`b882c7b8`）；③ 5.10 vendor JPEG（`1eeeccee`）与 PMIC keys（`7d31d06b`）；④ 注意不要搬入 `xaga-7.3` 对无关 `mt81xx`/`maple` 的附带改动 |

#### ③ 必须在上游 ACK 中显式关闭/剔除的冲突驱动（防止符号与 Kconfig 撞车！）

在干净 ACK `android18-7.3` 中，以下上游驱动会与 MTK 5.10 vendor 驱动发生 **Kconfig 同名冲突、compatible 抢占或符号重定义**，必须在移植初期处理：
1. **`drivers/media/platform/mediatek/vcodec/`**：与 vendor `drivers/media/platform/mtk-vcodec/` 抢占同一个 `CONFIG_VIDEO_MEDIATEK_VCODEC`，必须在 `drivers/media/platform/mediatek/Makefile` 中禁用上游 `vcodec/`。
2. **`drivers/interconnect/mediatek/{icc-emi,mt8183,mt8195,mt8196}.*` 与 `include/linux/soc/mediatek/dvfsrc.h`**：与 vendor `mmqos` / `dvfsrc` 冲突（`xaga-7.3` 直接删掉了这 6 个文件）。
3. **`sound/soc/codecs/cs35l41.c` & `wm_adsp.o`（`daumier` 专属关键冲突！）**：Linux 7.3 主线自带 `sound/soc/codecs/cs35l41.c`（以及 `include/sound/cs35l41.h`），而 `daumier` 使用小米定制的 `sound/soc/codecs/cs35l41/` 目录（含 `cs35l41-cal.c`、`wm_adsp.c`、`xiaomi_l12a_conf.h`）。必须在 `sound/soc/codecs/Makefile` & `Kconfig` 中关闭主线 `cs35l41`/`wm_adsp` 指向，改由 vendor `cs35l41/` 接管。
4. **上游 `clk-fhctl` 核心与 `mt6363-regulator`（若 ACK 新增了同名驱动）**：统一只编译 vendor 版本，避免双驱动争抢同一个 DT compatible。
5. **非 MT6983 的上游 MTK 驱动**（`ARCH_MEDIATEK=y` 默认拉起）：在 `daumier-7.3.config` 中显式关掉 `MTK_CPUX_TIMER`、`MTK_REGULATOR_COUPLER`、`MTK_MFG_PM_DOMAIN`、`MTK_GPUEB_MBOX` 及其他所有 MT67xx/79xx/81xx 时钟/pinctrl。

---

## 第 2 章：硬件拓扑与平台差异全表（MT6983 `daumier` vs MT6895 `xaga`）

移植前必须先厘清两台设备在 **SoC 级** 与 **板级外设** 上的每一处异同，因为这直接决定了哪些驱动可以原样复用 `xaga-7.3`，哪些需要切换平台/替换外设驱动。

| 子系统 | `daumier`（小米 12 Pro 天玑版 / L2M / MT6983） | `xaga`（Redmi Note 11T Pro / L16 / MT6895） | 移植影响评估 |
| :--- | :--- | :--- | :--- |
| **SoC / 架构** | **MT6983**（天玑 9000+），4nm，ARMv9 | **MT6895**（天玑 8100），5nm，ARMv8.2 | 同代 MTK 平台架构，核心子系统框架高度共享 |
| **CPU 拓扑** | 1× Cortex-X2 + 3× Cortex-A710 + 4× Cortex-A510<br>DTS `cpu-map` 为 3 集群：`cluster0`(0-3) / `cluster1`(4-6) / `cluster2`(7) | 4× Cortex-A78 + 4× Cortex-A55<br>DTS `cpu-map` 同样划分为 3 集群（0-3 / 4-6 / 7） | 3 集群结构一致，`Hyperos-7.3` 的 `mtk_core_ctl`（`cpu0/4/7`）与 `sugov_ext` 天然兼容 |
| **GPU 硬件与 OPP** | **Mali-G710 MC10**（Valhall），`daumier-mt6983.dtsi` 定义 **43 档 OPP**（`955 MHz @ 0.75V` ~ `214 MHz @ 0.50V`，高于公版 `mt6983.dts` 的 848 MHz） | **Mali-G610 MC6**（Valhall） | 需为 r54p1 新增 `platform/mt6983/`，启用 `mtk_gpufreq_mt6983.ko`，核对 MT6983 GPUEB 固件与共享内存 |
| **PMIC 拓扑（重大差异）** | **MT6363**（主 SPMI）+ **MT6373**（副 SPMI，含 `mt6373_adc` / `mt6373_vtp` / `mt6373_vfp` / `mt6373_vibr` / `mt6373_vaud18` / `mt6373_vrfio18_aif` / `mt6373_vcn33_3`）+ **MT6375**（Charger/Gauge/TCPC）+ **MT6338**（音频/辅助 PMIC）+ **MT6685**（RTC/AUDCLK） | **MT6363** + **MT6368** + **MT6375** + **MT6315** + **MT6685** | **关键差异！**`xaga` 用 MT6368，**`daumier` 用 MT6373 + MT6338**；`mt6373-regulator.c`、`pinctrl-mt6373.c`、`mt6338-auxadc.c`、`mt6338-efuse.c` 在 `xaga-7.3` 中尚未编过，需重点编译与适配 |
| **显示面板** | **三星 E5 2K LTPO OLED**（`l2m_38_0a_0a_dsc_cmd,lcm`），`1440×3200`（支持 FHD+/WQHD+ 双分辨率），DSC Single Port，**CMD 模式**，16 档刷新率 `{60,120,90,40,30,24,10,1}`，支持 **LHBM / FOD Sync / Silky Brightness CRC / ESD / 硬件圆角** | LCD 面板（`l16_42_02_0a_dsc_vdo` / `l16_36_02_0b_dsc_vdo`），**VDO 模式**，KTZ8863A 背光芯片 | **核心移植项！**`panel-l2m-38-0a-0a-dsc-cmd.c` 需从 `daumier-s-oss` 迁入并适配 7.3；`mi_disp` 与 4 张 L2M 圆角表已在 `xaga-7.3` 树内 |
| **触控 IC** | **ST FTS v521**（`drivers/input/touchscreen/L2m_fts_spi`，SPI6 @ 12 MHz，GPIO8 INT / GPIO3 RST，`mt6373_vtp` + `mt6373_vaud18`，支持 10× 超分 `14400×32000` 与 FOD）+ `xiaomi-touch` | Novatek `NT36672C`（SPI，9.6 MHz）+ `xiaomi-touch` | **利好**：`L2m_fts_spi` 已在 `xaga-7.3` 树内，且 `fts.c` 已做过部分 7.3 API 适配（`class_create`、`void remove`、FOD 回调） |
| **指纹识别** | **Goodix G6 屏下光学指纹**（`spi7`，GPIO9 IRQ / GPIO69 RST，`mt6373_vfp`，`CONFIG_GOODIX_FINGERPRINT=m` + `CONFIG_GOODIX_G6_SENSOR=y` + `-DCONFIG_PRODUCT_DAUMIER_FP`） | 侧边电容指纹（`FPC` / `Goodix GF5216` `goodix_cap`） | **利好**：`drivers/input/fingerprint/goodix/` 已在 `xaga-7.3` 且 `Makefile` 已含 `CONFIG_PRODUCT_DAUMIER_FP` 分支 |
| **相机四摄 + 外设** | - 主摄：**Sony IMX707**（`daumierimx707_mipi_raw`）+ `ak7314` AF + `bu24618` OIS<br>- 前摄：**OV32B40**（`daumierov32b40_mipi_raw`）<br>- 超广：**OV13B10**（`daumierov13b10_mipi_raw`）<br>- 长焦微距：**Samsung S5K5E9**（`daumiers5k5e9_mipi_raw`）+ `dw9800v` AF<br>- 闪光灯：**`ktd2687`**（V4L2）<br>- 相机供电：**`fan53870`**（I2C @ 0x35，7 路 LDO）+ **`wl2868c`** | Xaga 传感器组合（`xaga*`）+ `rt5133` 等 | **利好**：ISP7.1 `camsys` (`mtk_cam-plat-mt6983.c`)、`imgsys/isp71`、4 颗 `daumier` 传感器源码、4 个 `cam_cal` EEPROM 布局、`ak7314`/`dw9800v`/`bu24618`/`ktd2687`/`fan53870`/`wl2868c` **全都在 `xaga-7.3` 树内**！但需补 `-DDAUMIER_CAM` 宏并检查传感器 7.3 编译 |
| **音频架构** | **MT6983 AFE** + **MT6338 Codec/ACCDET** + **双 Cirrus Logic CS35L41** 智能功放（`i2c6`：`0x41` 底部 SPK / `0x40` 顶部 RCV，GPIO30 RST，GPIO20/25 IRQ，GPIO207 SPK_SW）+ ADSP + VOW + **Elliptic 超声波距离** | MT6895 AFE + MT6368 Codec + TFA9874 / SmartPA + ADSP | `sound/soc/mediatek/mt6983/`、`mt6338`、`cs35l41`、`elliptic` 均在 `xaga-7.3` 树内（且 `cs35l41.c` 已有 `CONFIG_TARGET_PRODUCT_DAUMIER` 寄存器配置），但 `mt6983` AFE 需镜像 `xaga-7.3` 对 `mt6895` 的 5.10 行为回滚与 AFE 时钟修复 |
| **充电与电量计** | **67W 单电芯**：TI **`bq28z610`**（`i2c9@0x55`）+ 南芯 **`sc8561`** 电荷泵（`i2c12@0x64`，GPIO13 IRQ）+ **`xmusb350`** + **`mt6375`** 主充/TCPC（GPIO26 控制）+ `pd_cp_manager` / `pd_single_cp_manager` / `qc_cp_manager`（`DISABLE_MTKBATTERY=1`） | 67W（Xaga）同系小米充放电栈（移至 `drivers/power/supply/mediatek/`） | **极大利好！**`xaga-7.3` 已将全部上述驱动迁移至 `drivers/power/supply/mediatek/` 并完成 7.3 API 适配（含 `GPIOF_IN`、`i2c_probe`、新 3rd-party PPS 修复） |
| **连接性** | `CONSYS_6983`（Wi-Fi `gen4m` / BT / GPS / FM）+ 5G 基带（CCCI/`ccmni`）+ `connfem` | `CONSYS_6895`（`soc7_0` Wi-Fi `gen4m` / BT `mt66xx` / GPS / FM）+ CCCI/`ccmni` | **最大阻塞点！**`xaga-7.3` 缺少 `conninfra/platform/mt6983/` 和 `bt/mt66xx/include/btif/platform_mt6983.h`，`connectivity/Makefile` 仅勾了 `CONSYS_6895` |
| **NFC** | **NXP SN100/PN557**（`i2c3@0x28`，`qcom,nq-nci`，`nxp-i2c` + `p73`，GPIO189 IRQ / GPIO34 VEN / GPIO35 FIRM / GPIO18 CLKREQ，`xo-bbck4`） | NXP `nxp-i2c` / ST21/ST54 | **直接复用**：`xaga-7.3` 已完成 `nxp-i2c` 7.3 适配（commit `5f54e7ab`） |
| **线性马达** | **Awinic AW86927**（经由 `drivers/input/misc/aw8697_haptic`，`i2c1`，升压 `0x49`） | Awinic AW8697 / AW86927 | **直接复用**：`xaga-7.3` 已适配 7.3 并补全 Android Vibrator HAL effect/compose 协议（`beca4b3e`、`15b331dd`） |
| **红外 / SIM 卡托 / 杂项** | `mtk_irtx_pwm`（PWM_3 / GPIO37）、`simtray`（GPIO87）、`testing-mode`（GPIO38/39）、`mi_thermal_interface`、`xiaomi-gpu-plaid` | `simtray`、`mi_thermal_interface`、`hwid` | `irtx`、`simtray`、`mi_thermal_interface` 均已在 `xaga-7.3` 树内；仅 `drivers/misc/plaid/` 缺失（按需迁入） |
| **TEE 安全环境** | **Microtrust TEEI v400**（`&utos { microtrust,real-drv = <1>; }`）+ 编译 `TRUSTONIC_TEE_SUPPORT` & `TRUSTONIC_TRUSTED_UI` + `mtee_svp` | **Microtrust TEEI v400** + `TRUSTONIC_TEE_SUPPORT` | **直接复用**：`xaga-7.3` 已修复 TEEI 7.3 关键 Bug（CPU 亲和性、`kthread_bind_mask`、`GFP_DMA32`） |

---

## 第 3 章：Kconfig、Defconfig 与构建系统深度比对

### 3.1 `daumier-s-oss` 内部的配置文件陷阱

`daumier-s-oss` 的提交说明写着 `"The kernel config file used is daumier_user_deconfig"`，但仓库中实际包含以下文件，**彼此差异极大，切勿只看 `daumier_defconfig`**：

1. **`arch/arm64/configs/daumier_defconfig`**（591 行）：
   - 基于 `mgk_64_k510_defconfig` 修改：关闭了 `UFSFEATURE`/`UFSSHPB`/`UFSTW`；替换了触控（`L2M` ST FTS）、面板（`L2M_38_0A_0A_DSC_CMD`）、相机（4 颗 `daumier*`）、音频（`CS35L41` 替代 `TFA9874`）、充电（`CHARGE_PROJECT="DAUMIER"` + `XMUSB350`/`BQ28Z610`/`SC8561`/`XM_PD_MANAGER`/`XM_QC_MANAGER`）、LDO（`WL2868C`/`FAN53870`）、NFC（`NFC_NXP_I2C`/`NXP_P73_DEVICES`）、`XIAOMI_GPU_PLAID`、`SIMTRAY_STATUS`、`TARGET_PRODUCT_DAUMIER=y`、`MI_DISP_*`。
   - **致命缺失**：它**没有开启** `GOODIX_FINGERPRINT`、`GOODIX_G6_SENSOR`、`INPUT_AW8697_HAPTIC`、`MI_THERMAL_INTERFACE`、`MI_THERMAL_MULTI_CHARGE`、`BUILD_PRODUCT_NAME="daumier"` 和 `TRUSTONIC_TRUSTED_UI`！
2. **`arch/arm64/configs/mikrn_daumier_defconfig`**（真正完整的机型配置参考！）：
   - 在 `daumier_defconfig` 基础上补齐了上述所有缺失项：
     ```ini
     CONFIG_MTK_FINGERPRINT_SUPPORT=m
     CONFIG_GOODIX_FINGERPRINT=m
     CONFIG_GOODIX_G6_SENSOR=y
     CONFIG_BUILD_PRODUCT_NAME="daumier"
     CONFIG_INPUT_AW8697_HAPTIC=m
     CONFIG_MI_THERMAL_INTERFACE=m
     CONFIG_MI_THERMAL_MULTI_CHARGE=y
     CONFIG_TRUSTONIC_TRUSTED_UI=m
     CONFIG_LOG_BUF_SHIFT=21
     ```
3. **`arch/arm64/configs/mikrn_daumier_stability_defconfig`**：
   - 在 `mikrn_daumier_defconfig` 上叠加了大量稳定性调试开关（`DEBUG_KMEMLEAK`、`PROVE_LOCKING`、`DEBUG_LOCKDEP`、`DEBUG_PAGEALLOC`、`PAGE_OWNER`、`KGDB`、`MTK_SCHED_MONITOR` 等），**仅用于压测调试，移植和日常发布切勿启用**（会严重破坏 GKI ABI 并大幅拖慢性能）。
4. **地区片段（`cn.config` / `global.config` / `in_eea.config`）**：主要用于地区级小开关叠加，需结合对应 ROM 区域确认。

> [!WARNING]
> **注意 `daumier-s-oss` 中 `CONFIG_EXT_MODULES` 的树外列表**：
> ```text
> ../vendor/mediatek/kernel_modules/connectivity/common
> ../vendor/mediatek/kernel_modules/connectivity/conninfra
> ../vendor/mediatek/kernel_modules/connectivity/connfem
> ../vendor/mediatek/kernel_modules/connectivity/gps/{gps_stp,data_link/plat/v010,v030,v050,gps_pwr,gps_scp}
> ../vendor/mediatek/kernel_modules/connectivity/fmradio
> ../vendor/mediatek/kernel_modules/gpu
> ../vendor/xiaomi/proprietary/slm/kmod
> ```
> 其中 `../vendor/xiaomi/proprietary/slm/kmod` 为小米闭源网络加速模块（通常与用户态框架弱耦合，缺失不影响主功能）；`gpu` 已有树内 r54p1 可替代；但 **`connectivity` 的 MT6983 平台层必须妥善解决**。

### 3.2 `xaga-7.3` 的 Pure GKI Vendor Overlay 架构

`xaga-7.3` 在提交 `31cc89f8` 与 `b03fc0de` 确立了极其严谨的 **GKI 兼容红线**，强烈建议移植 `daumier` 时严格沿用：

1. **四层配置叠加顺序**（`merge_config.sh -m -r`）：
   1. `arch/arm64/configs/gki_defconfig`（**唯一核心裁决者**）
   2. `arch/arm64/configs/vendor/xiaomi_mt6895.config` -> 移植改为 **`xiaomi_mt6983.config`**
   3. `arch/arm64/configs/vendor/xaga.config` -> 移植改为 **`daumier.config`**
   4. `arch/arm64/configs/vendor/xaga-vendor.config` -> 移植改为 **`daumier-vendor.config`**
   5. `arch/arm64/configs/vendor/xaga-7.3.config` -> 移植改为 **`daumier-7.3.config`**（最后合并的 GKI 规则守护片段）

2. **三条不可违背的 GKI 铁律**：
   - **禁止修改 `gki_defconfig` 的任何核心符号决策**（如 BT/CAN/6LOWPAN/DEVTMPFS/LSM/LOCALVERSION/LTO）。仅允许 3 个不改变 `vmlinux` 与模块 ABI 的构建期开关：`CONFIG_WERROR=n`、`CONFIG_SECTION_MISMATCH_WARN_ONLY=y`、`CONFIG_ARCH_MEDIATEK=y`（其仅 `select ARM_GIC` 和 `PINCTRL`，二者在 GKI 中本就是 `=y`）。
   - **关闭所有无关 SoC 的默认驱动**：因为 `ARCH_MEDIATEK=y` 会触发 `MTK_CPUX_TIMER`、`MTK_REGULATOR_COUPLER`、`MTK_MFG_PM_DOMAIN`、`MTK_GPUEB_MBOX` 以及 MT6795/7981/8186/8195/8196 等无关时钟/pinctrl，必须在 `daumier-7.3.config` 中显式 `# CONFIG_... is not set`（直接复制 `xaga-7.3.config` 的屏蔽列表）。
   - **所有 vendor 代码及 GKI 未内置的内核依赖（如 `TEE`、`MMC_CQHCI`、`IIO` buffer、DRM helper）一律编译为 `=m`**，严禁 `=y`；且 **LTO 保持关闭**（`KERNEL_LTO := none`），否则 ThinLTO 会从 `gendwarfksyms` 回退到 `genksyms` 导致全部模块 `MODVERSIONS` CRC 变化！

3. **GKI 符号垫片模块（`mtk-gki-compat.ko` 与 `mtk_heap_helpers.ko`）**：
   - `drivers/misc/mediatek/gki-compat/mtk-gki-compat.c` 在模块内实现了 4 个 5.10 核心导出但 7.3 GKI 不再导出的符号，且**必须在 `modules.load` 中排在第一位加载**：
     - `compat_alloc_user_space()`（camera / jpeg / ccu / vcu / vow compat ioctl）
     - `dcache_clean_poc()`（`mediatek-drm` panic scanout flush）
     - `get_task_exe_file()`（MobiCore 路径哈希）
     - `kernfs_get_parent()`（`mi_thermal_interface` 查找）
   - `mtk_heap_helpers.ko` 将 deferred-free 和 page-pool 链接为独立模块，避免污染核心配置。

### 3.3 `daumier` 移植版 `daumier-7.3.config` 必选关键配置清单

在复制 `xaga-vendor.config` + `xaga-7.3.config` 的骨架后，针对 `daumier`（MT6983）需要做的核心配置替换如下：

```ini
# === 1. 产品标识与平台切换 ===
CONFIG_TARGET_PRODUCT_DAUMIER=y
# CONFIG_TARGET_PRODUCT_XAGA is not set
CONFIG_BUILD_PRODUCT_NAME="daumier"
CONFIG_BUILD_XIAOMI_CAMERA_IMAGE_NAMES="daumier"
CONFIG_CHARGE_PROJECT="DAUMIER"

# === 2. SoC 级 MT6983 模块 (=m)，关闭 MT6895 专属项 ===
CONFIG_COMMON_CLK_MT6983=m
CONFIG_COMMON_CLK_MT6983_ADSP=m
CONFIG_COMMON_CLK_MT6983_CAM=m
CONFIG_COMMON_CLK_MT6983_CCU=m
CONFIG_COMMON_CLK_MT6983_IMG=m
CONFIG_COMMON_CLK_MT6983_IMP_IIC_WRAP=m
CONFIG_COMMON_CLK_MT6983_MDPSYS=m
CONFIG_COMMON_CLK_MT6983_MFG=m
CONFIG_COMMON_CLK_MT6983_MMSYS=m
CONFIG_COMMON_CLK_MT6983_VCODEC=m
CONFIG_MTK_CLK_DISABLE_UNUSED=m
CONFIG_MTK_SCPSYS=m
# CONFIG_MTK_SCPSYS_PM_DOMAINS is not set
CONFIG_PINCTRL_MT6983=m
CONFIG_PINCTRL_MT6373=m
CONFIG_DEVAPC_MT6983=m
CONFIG_INTERCONNECT_MTK_MMQOS_MT6983=m
CONFIG_MTK_DCM_MT6983=m
CONFIG_MTK_LPM_MT6983=m
CONFIG_MTK_SWPM_MT6983=m
CONFIG_MTK_SLBC_MT6983=m
CONFIG_MTK_CM_MGR_MT6983=m
CONFIG_MTK_MDP_MT6983=m

# === 3. PMIC 拓扑（MT6363 + MT6373 + MT6375 + MT6338 + MT6685）===
CONFIG_MFD_MTK_SPMI_PMIC=m
CONFIG_REGULATOR_MT6363=m
CONFIG_REGULATOR_MT6373=m
CONFIG_MFD_MT6375=m
CONFIG_MFD_MT6338=m
CONFIG_MEDIATEK_MT6338_AUXADC=m
CONFIG_MT6338_EFUSE=m
CONFIG_MFD_MT6685=m
CONFIG_RTC_DRV_MT6685=m
CONFIG_MT6685_AUDCLK=m

# === 4. GPU（MT6983 + r54p1）===
CONFIG_MTK_GPU_SUPPORT=m
CONFIG_MTK_GPU_MT6983_SUPPORT=m
CONFIG_MTK_GPUFREQ_V2=y
CONFIG_MTK_GPU_COMMON_DVFS_SUPPORT=y
CONFIG_XIAOMI_GPU_PLAID=m

# === 5. 显示与面板（L2M 2K LTPO OLED）===
CONFIG_DRM_PANEL_L2M_38_0A_0A_DSC_CMD=m
CONFIG_MI_DISP_FOD_SYNC=y
CONFIG_MI_DISP_LHBM=y
CONFIG_MI_DISP_ESD_CHECK=y
CONFIG_MI_DISP_SILKY_BRIGHTNESS_CRC=y
CONFIG_MI_DISP_CABC_REG_OFF=y
CONFIG_MI_DISP_INPUT_HANDLER=y
CONFIG_MTK_ROUND_CORNER_SUPPORT=y

# === 6. 触控、指纹、马达、NFC、红外、杂项 ===
CONFIG_TOUCHSCREEN_XIAOMI_TOUCHFEATURE=m
CONFIG_TOUCHSCREEN_ST_FTS_V521=m
CONFIG_TOUCHSCREEN_ST_FTS_V521_SPI_L2M=m
CONFIG_MTK_FINGERPRINT_SUPPORT=m
CONFIG_GOODIX_FINGERPRINT=m
CONFIG_GOODIX_G6_SENSOR=y
# CONFIG_GOODIX_CAP_FINGERPRINT is not set
# CONFIG_FPC_FINGERPRINT is not set
CONFIG_INPUT_AW8697_HAPTIC=m
CONFIG_NFC_NXP_I2C=m
CONFIG_NXP_P73_DEVICES=m
CONFIG_MTK_CLKBUF_NFC=y
CONFIG_MTK_IRTX_PWM_SUPPORT=m
CONFIG_SIMTRAY_STATUS=m
CONFIG_MI_THERMAL_INTERFACE=m
CONFIG_MI_THERMAL_MULTI_CHARGE=y

# === 7. 音频（MT6983 + MT6338 + 双 CS35L41 + Elliptic）===
CONFIG_SND_SOC_MT6983=m
CONFIG_SND_SOC_MT6983_MT6338=m
CONFIG_SND_SOC_MT6338_ACCDET=m
CONFIG_SND_SOC_CS35L41=m
# CONFIG_SND_SOC_TFA9874 is not set
CONFIG_MTK_ULTRASND_PROXIMITY=m
CONFIG_MTK_VOW_BARGE_IN_SUPPORT=y

# === 8. 相机（ISP7.1 + 四摄 + 闪光灯 + 相机 LDO）===
CONFIG_CUSTOM_KERNEL_IMGSENSOR="daumierimx707_mipi_raw daumierov32b40_mipi_raw daumierov13b10_mipi_raw daumiers5k5e9_mipi_raw"
CONFIG_MTK_VIDEO_KTD2687=m
CONFIG_REGULATOR_WL2868C=m
CONFIG_REGULATOR_FAN53870=m
CONFIG_VIDEO_MEDIATEK_VCODEC_V2=y

# === 9. 充电（TI BQ28Z610 + SC8561 + XMUSB350 + MT6375）===
CONFIG_CHARGER_MT6375=m
CONFIG_GAUGE_MT6375=m
CONFIG_TCPC_MT6375=m
CONFIG_XMUSB350_CHARGER_DET=m
CONFIG_XMEXT_TI_GAUGE=m
CONFIG_XMEXT_CHG_PUMP=m
CONFIG_XM_PD_MANAGER=m
CONFIG_XM_QC_MANAGER=m

# === 10. 连接性 ===
CONFIG_MTK_COMBO_CHIP_CONSYS_6983=y
# CONFIG_MTK_COMBO_CHIP_CONSYS_6895 is not set

# === 11. 可选：Hyperos-7.3 性能与内存模块 ===
CONFIG_MTK_FPSGO_V3=m
CONFIG_MTK_PERFORMANCE_MODULE=m
CONFIG_MTK_FRS=m
CONFIG_MTK_LOAD_TRACKER=m
CONFIG_MTK_PERF_IOCTL_MAGT=m
CONFIG_MTK_GAME=m
CONFIG_MTK_PELT_HINT=m
CONFIG_XAGA_SUGOV_EXT=m
CONFIG_XAGA_SCHEDULER=m
CONFIG_XAGA_CORE_CTL=m
```

---

## 第 4 章：设备树（DTS / DTBO）从头到尾比对与必改清单

### 4.1 目录迁移与 DTBO 构建机制差异

- **`daumier-s-oss`（5.10）**：位于 `arch/arm64/boot/dts/mediatek/`，且该目录 `Makefile` 仅列出了上游 EVB 板子，`mt6983.dtb` 与 `daumier.dtbo` 原本由 MTK 外部 `Android.mk` 规则驱动编译。
- **`xaga-7.3`（7.3）**：
  - 所有 MTK 厂商设备树已统一迁入 **`arch/arm64/boot/dts/vendor/mediatek/`**；
  - 新增 `scripts/Makefile.dtbo` 并在 `scripts/Makefile.dtbs` 增加了纯 `.dts` -> `.dtbo` 的编译规则（因为 Linux 7.3 主线要求 overlay 后缀为 `.dtso`，而 MTK 厂商 overlay 仍使用 `.dts`）；
  - `arch/arm64/boot/dts/vendor/mediatek/Makefile` 中设置了 `DTC_INCLUDE += $(srctree)/arch/arm64/boot/dts/vendor` 与 `DTC_FLAGS += -@`（保留 `__symbols__` 供 Bootloader 运行时合并 DTBO）。

### 4.2 `xaga-7.3` 中已有的 MT6983 DTS 资产与缺失清单

经逐文件核查，`xaga-7.3` 的 `arch/arm64/boot/dts/vendor/mediatek/` **已经包含**以下全部 MT6983 基础 DTS/DTSI（但尚未加入 `Makefile` 编译）：
- `mt6983.dts`（注意：相对 `daumier-s-oss` 已有 80 行微调，含相对 `#include` 路径修正、`cma=64M`、`&wifi { flavor_bin = "_t"; }` 等）、`mt6983-clkitg.dtsi`、`mt6983-disable-unused.dtsi`
- `xiaomi-mt6983-common.dtsi`、`mt6363.dtsi`、`mt6373.dtsi`、`mt6685.dtsi`、`rt5133.dtsi`、`rt6160.dtsi`、`trusty.dtsi`、`fan53870-regulator.dtsi`
- `cust_mt6983_connfem.dtsi`、`cust_mt6983_fingerprint.dtsi`、`cust_mt6983_msdc.dtsi`、`cust_mt6983_nfc_nxp.dtsi`、`bat_setting/mt6983_*.dtsi`

**需要从 `daumier-s-oss` 迁入 `arch/arm64/boot/dts/vendor/mediatek/` 的文件仅 4 个 + 1 个外部提取文件**：
1. `daumier.dts`（并将 `#include <daumier/cust.dtsi>` 改为 `#include "cust/daumier.dtsi"`，与 `xaga.dts` 的 `#include "cust/xaga.dtsi"` 一致）
2. `daumier-mt6983.dtsi`
3. `daumier_mt6983_camera_v4l2.dtsi`
4. `xiaomi_daumier_mt6983_touch.dtsi`
5. **`cust/daumier.dtsi`（仓库中不存在！）**：原厂构建由 MTK SP DrvGen（DCT 工具）从 `.dws` 文件生成（主要包含 `&gpio_usage_mapping`、`GPIO_SIM1_HOT_PLUG`、I2C/ADC/CLK_BUF 引脚映射）。**获取方法**：直接从 `daumier` 原厂官方线刷包的 `dtbo.img` 用 `dtc -I dtb -O dts` 反编译，对照 `xaga-7.3` 的 `arch/arm64/boot/dts/vendor/mediatek/cust/xaga.dtsi` 补出 `cust/daumier.dtsi`！

> [!NOTE]
> **关于 `arch/arm64/boot/dts/vendor/mediatek/Makefile` 中的 `XAGA-TODO` 注释**：
> 该注释提到 `mt6853/mt6873/mt6983 need the 5.10 vendor dt-bindings headers (clk/power) that 7.3 replaced with mainline ones`。经实测比对哈希，**`include/dt-bindings/{clock,power,memory,pinctrl,gce,mml}/mt6983-*.h` 和 `pinctrl/mt6373-pinfunc.h` 在 `xaga-7.3` 中与 `daumier-s-oss` 字节完全一致**（并未被 7.3 主线覆盖，被覆盖的是 `mt6853`/`mt6873` 等老平台），因此启用 `dtb-$(CONFIG_ARCH_MEDIATEK) += mt6983.dtb` 与 `dtb-$(CONFIG_TARGET_PRODUCT_DAUMIER) += daumier.dtbo` 的障碍比预期小得多！只需注意修正 `daumier-mt6983.dtsi` 中 `#include "mediatek/..."` 路径与 `DTC_INCLUDE` 匹配即可。

### 4.3 必须镜像到 `mt6983.dts` / `mt6373.dtsi` / `daumier.dts` 的 7 个 7.3 致命 DTS 补丁

`xaga-7.3` 实机 Bring-up 踩过的每一个 DTS 致命坑，**我们已核验 `mt6983.dts` 同样全部存在**，必须逐条移植：

| # | `xaga-7.3` 参考提交 | 问题机理（Linux 7.3 变化） | `mt6983` / `daumier` 必须做的精确修改 |
| :-: | :--- | :--- | :--- |
| 1 | `ac91176d` | 7.3 `shmem_setup_iomap()` 只认 `"arm,scmi-shmem"`，遇到 5.10 的 `"arm,scmi-tx-shmem"` / `"arm,scmi-rx-shmem"` 直接返回 `-ENXIO`，导致整个 SCMI 失效、`sspm_v3` 崩溃 | 在 `mt6983.dts` 中将 `scmi_tx_shmem` 和 `scmi_rx_shmem` 的 `compatible` 均改为 `"arm,scmi-shmem"`；确认 `scmi_tinysys` 协议已带 `vendor_id`（`mtk:mtk`） |
| 2 | `7ff6b332` | 7.3 UFS 核心强制要求 MCQ 或 LSDBS，MT6895/MT6983 需回退 legacy doorbell 模式 | 在 `mt6983.dts` 的 `ufshci: ufshci@112b0000` 节点下添加 `mediatek,ufs-disable-mcq;` |
| 3 | `7ff6b332` & `874408ce` | `mt6363.dtsi` 与驱动 compatible 匹配关系 | `xaga-7.3` 最终回退到 vendor `mt6363-regulator.ko`（`compatible = "mediatek,mt6363-regulator"`）；检查 `mt6363.dtsi` 与 `mt6373.dtsi` 的 regulators 节点与 MFD cell 名称完全一致，避免 UFS/显示电源轨解析失败 |
| 4 | `f5597daf` | 显示栈为 `=m` 模块，probe 晚于 genpd/regulator 清理，若供电被关会导致 DSI 链路断电、花屏或卡死 LK Logo | 核对 `daumier` 面板供电轨（`daumier-mt6983.dtsi`：`&mt6373_vibr`、`&mt6373_vrfio18_aif`、`&mt6373_vaud18` 及 `mt6363` 相关 buck/ldo），Bring-up 期在 `mt6373.dtsi`/`mt6363.dtsi` 标 `regulator-always-on`，并在 `initramfs` 中尽早加载显示栈 |
| 5 | `fba4e191` & `b882c7b8` | ① `clk-disable-unused` 必须编成模块并在显示栈之后加载，否则切断 `dsi_occ_sel`/mmsys 门控造成数万次 DSI underrun；② `mt6983-disable-unused.dtsi` 中若包含 AFE 音频时钟门控，会导致扬声器彻底无声 | 保持 `CONFIG_MTK_CLK_DISABLE_UNUSED=m` 且在 `modules.load` 排在 `mediatek-drm` 之后；**检查并从 `mt6983-disable-unused.dtsi` 剔除 AFE 音频门控时钟** |
| 6 | `c38e247f` | 移植自 6.12 的 ISP7.1 `imgsys` 需要 `mediatek,imgsys-cmdq` phandle | 检查 `mt6983.dts` 的 `imgsys` 节点是否已有 `imgsys-cmdq` 节点及 `mediatek,imgsys-cmdq = <&imgsys_cmdq>;` 引用 |
| 7 | `22a8df90` | 若升级 Mali `r54p1`，6.12 的 `gpueb`/`PMA` 驱动需要 `gpueb_gpr_base`、GPUEB 共享内存 carveout 及短横线命名的 PMA 属性 | 参照 `22a8df90` 对 `mt6895.dts` 的改法，核对 `mt6983.dts` 中 `gpueb@13c00000` 寄存器/共享内存（确认 MT6983 实际 mblock 地址，**切勿照抄 MT6895 的 `0x7c600000`！**）与 `mali@13000000` 属性 |

### 4.4 `daumier` 板级 DTS 外设完整台账（可直接用于核对引脚/总线）

从 `daumier.dts` -> `daumier-mt6983.dtsi` -> `xiaomi-mt6983-common.dtsi` / `daumier_mt6983_camera_v4l2.dtsi` / `xiaomi_daumier_mt6983_touch.dtsi` / `cust_mt6983_{fingerprint,nfc_nxp}.dtsi` 提取的完整硬件连接表：

| 外设 | 总线与地址 | 关键 GPIO / 中断 | 电源轨 | 对应驱动 / Compatible |
| :--- | :--- | :--- | :--- | :--- |
| **L2M 2K OLED 屏** | `dsi0@0` | RST: `GPIO86`；DVDD: `GPIO193`；TE: `GPIO85` (`DSI_TE`)；BIAS: `GPIO84` | `mt6373_vibr` (3.0V)、`mt6373_vrfio18_aif` | `l2m_38_0a_0a_dsc_cmd,lcm` |
| **ST FTS 触控** | `spi6@0` (12 MHz) | INT: `GPIO8` (`0x2008`)；RST: `GPIO3` | `mt6373_vtp` (avdd)、`mt6373_vaud18` (vdd) | `st,spi` (`L2m_fts_spi`)，固件 `st_fts_L2m.ftb` |
| **Goodix G6 指纹** | `spi7@0` (8 MHz) | IRQ: `GPIO9` (Rising)；RST: `GPIO69` | `mt6373_vfp` | `goodix,goodix-fp` (`netlink-event = <30>`) |
| **双 CS35L41 功放** | `i2c6@0x41` (SPK)<br>`i2c6@0x40` (RCV) | 共用 RST: `GPIO30`；IRQ: `GPIO20` (SPK) / `GPIO25` (RCV)；SPK_SW: `GPIO207` | 内部 Boost (4500mA/1000nH/15uF) | `cirrus,cs35l41`（覆盖 `common` 中的 `tfa9874`） |
| **AW86927 马达** | `i2c1` (`&aw8697_haptic`) | 见 `xiaomi-mt6983-common.dtsi` | Boost: `0x49`（default/ram/rtp） | `awinic,awinic_haptic` |
| **TI BQ28Z610 电量计** | `i2c9@0x55` (400kHz) | 无 | 电池直接采样（1S，关机 3400mV，满充 RSOC 9700） | `bq28z610` |
| **SC8561 电荷泵** | `i2c12@0x64` (400kHz) | IRQ: `GPIO13` | `max_fcc = 12400`, `max_vbus = 21000`, `max_ibus = 6200` | `sc8561_master` + `pd_cp_manager` (MT6375 ctrl `GPIO26`) |
| **MT6375 充电/ADC** | SPMI / `mt6373_adc` | — | `vbus_control` = `mt6373_vcn33_3`；ADC = `AUXADC_VIN3` | `mt6375-charger`（`daumier_product;`、`&mtk_gauge { DISABLE_MTKBATTERY = <(1)>; }`） |
| **NXP NFC** | `i2c3@0x28` (3.4MHz) | IRQ: `GPIO189`；VEN: `GPIO34`；FIRM: `GPIO35`；CLKREQ: `GPIO18` | `xo-bbck4 = <1>` | `qcom,nq-nci` (`nxp-i2c` + `p73`) |
| **相机主摄 IMX707** | `imgsensor` + `ak7314@0c` + `bu24618@3e` | — | `fan53870_l6` (OIS) + 其余 LDO | `daumierimx707_mipi_raw` |
| **相机前摄 OV32B40** | `imgsensor1` + `eeprom1@51` | — | `vcam_ldo` + `fan53870_l5` | `daumierov32b40_mipi_raw` |
| **相机微距 S5K5E9** | `imgsensor2` + `eeprom2@54` + `dw9800v@0d` | — | `vcam_ldo` + `fan53870_l1/l4/l5` | `daumiers5k5e9_mipi_raw` |
| **相机超广 OV13B10** | `imgsensor3` + `eeprom3@50` | — | `vcam_ldo` + `fan53870_l2/l5` | `daumierov13b10_mipi_raw` |
| **相机电源 & 闪光灯** | `fan53870@35` + `wl2868c` + `ktd2687` | — | 7 路 LDO (`L1/L2` 0.528-1.504V, `L3-L7` 1.504-3.4V) | `onsemi,fan53870`、`mediatek,ktd2687` |
| **红外发射器** | `&irtx_pwm` (`pwm_ch = 3`) | `GPIO37` (`PWM_3`) | `mt6373_vio28` | `mtk_irtx_pwm` |
| **SIM 卡托 / 测试模式** | `&odm` | SIM: `GPIO87`；Modem 测试: `GPIO38`/`GPIO39` | — | `xiaomi,simtray-status`、`modem,testing-mode` |
| **SVP 安全内存** | `&memory_ssmr_features` | — | `svp-page-based-size = <0 0x1C000000>`（注意比 `xaga` 的 `0x19000000` 大 48MB） | `mtee_svp` |

---

## 第 5 章：全树 14 大子系统逐一代码审计

本节基于对两仓全部目录、哈希与差异代码的实际审计，逐个子系统标注 **就绪度等级**：
- **🟢 可直接复用**：`xaga-7.3` 已完成 7.3 适配，仅需配置/DTS 开启。
- **🟡 需增量适配/补编译验证**：文件已在 `xaga-7.3`，但 `daumier`/MT6983 分支未编译或有局部 7.3 API 差异。
- **🔴 缺失/重点攻关**：`xaga-7.3` 缺失文件或存在跨 SoC 架构障碍，必须重点开发。

---

### 5.1 核心内核、GKI 兼容层与 `drivers/misc/mediatek` 目录增删 🟢

* **核心内核极简侵入**：对比上游 ACK `dfc3d82..android18-7.3`，`kernel/`、`mm/`、`fs/` 全目录仅修改了 **1 个文件**——`kernel/printk/printk.c`（仅插入 5 行 `xaga_marker_early_printk()` 早期日志钩子）和 `init/main.c`（5 行初始化调用）。
* **反观 `daumier-s-oss`**：提交 `1029f17` 中 `fs/`、`mm/`、`arch/arm64/kernel/` 改了数百个文件，其中绝大多数其实是上游 5.10.x 稳定版补丁，真正小米私有且在 `kernel/` 的改动极少（例如 `arch/arm64/kernel/hwconf_manager.c` 经实测**竟然只是一个打印 `"Hello World"` 的空壳文件**，无需移植！）。
* **`drivers/misc/mediatek/` 子目录差异（81 个共享目录）**：
  * **仅在 `daumier-s-oss` 存在（20 个，多为 MTK 5.10 调试/性能旧模块，7.3 GKI 版已剥离或替代）**：`aee`、`atf`、`blocktag`、`c2k_usb`、`locking`、`log_store`、`mkp`、`mmstat`、`monitor_hang`、`mtprintk`、`mtprof`、`perf_common`、`performance`（`Hyperos-7.3` 已用 6.12 版重写加回）、`pidmap`、`sched`（`Hyperos-7.3` 已重写加回）、`selinux_warning`、`task_turbo`、`usb_boost`、`usb_meta`、`usb_mtp`。
  * **仅在 `xaga-7.3` 新增（3 个）**：`gki-compat`（核心 GKI 符号垫片）、`cam_log`、`pda-stub.c`。

---

### 5.2 时钟、电源域（SCPSYS）、PinCtrl、PMIC 与基础 SoC 🟡

这是把 MT6983 点亮（Phase 1 进壳）的第一道关口：

| 组件 | `xaga-7.3` 中的现存状态 | 移植 `daumier` 必做项 |
| :--- | :--- | :--- |
| **MT6983 时钟驱动**<br>（`drivers/clk/mediatek/clk-mt6983*.c`） | 10 个核心时钟文件均已在树内，其中 8 个已被 7.3 机械适配改动（`clk-mt6983.c`、`adsp_grp`、`cam`、`img`、`imp_iic_wrap`、`mdp_grp`、`mm`、`vcodec`），`ccu_main`/`mfg_top_config`/`clk-fmeter-mt6983`/`clkchk-mt6983`/`mtk-pd-chk-mt6983` 仍为 5.10 原版 | ① 参照 `b15f2924` 确保 `clk-common` 模块化、检查 `clk-mt6983-adsp_grp.c` 的 AFE 时钟名与 `sound/soc/mediatek/mt6983` 消费者名匹配（参照 `b882c7b8`）；② 确认 `clk-mt6983-ccu_main.c` 与 `mfg_top_config.c` 通过 7.3 编译；③ 确认 `hw-voter-regmap` phandle 兼容（`31d11172` 已修通用层） |
| **电源域 SCPSYS**<br>（`drivers/soc/mediatek/mtk-scpsys-mt6983.c`） | 已在树内，但为 **`IDENTICAL_5.10`**（未编译） | ① 按 `8d2d82b9` 保持 `CONFIG_MTK_SCPSYS=m` 并核对 `Makefile` 加入 `mtk-scpsys-mt6983.o`；② 移植 `057082b3`（`__init` 修复）、`847d406a`（确认 MFG1 `BYPASS_INIT_ON` 避免 GPU/MFG 过早断电）和 `a10eb947`（视频解码电源域修复）到 MT6983 版本 |
| **PinCtrl**<br>（`pinctrl-mt6983.c`, `pinctrl-mt6373.c`） | 均在树内，均为 **`IDENTICAL_5.10`** | ① 编译并参照 `9616e036` 修复 `pinctrl-mt6983.c` 与 `pinctrl-mt6373.c` 的 7.3 pinctrl/platform_driver API（如 `void remove`、`gpio_chip` 结构变更） |
| **PMIC / Regulator / ADC**<br>（`mt6363`, `mt6373`, `mt6375`, `mt6338`, `mt6685`） | `mt6363`、`mt6375`、`mt6685` 已在 `xaga` 实机跑通；`mt6338-core.c` 已改过；**但 `mt6373-regulator.c`、`mt6338-auxadc.c`、`mt6338-efuse.c` 为 `IDENTICAL_5.10`** | 重点测试 `mt6373`（SPMI MFD + regulator + pinctrl + auxadc + thermal）与 `mt6338`（MFD + auxadc + efuse + codec）在 7.3 下的编译与 probe，特别检查 `nvmem` 固定 OF cell 兼容（`2d0180ae` 已修核心）和 `mt6373-regulator.c` 的 `regulator_desc`/MFD cell 绑定 |
| **DevAPC / LPM / SWPM / SLBC / DCM / CM_MGR / DVFSRC** | 全部 MT6983 对应目录都在 `xaga-7.3` 树内（`devapc-mt6983`、`slbc_mt6983`、`cm_mgr`、`swpm/v6983`、`lpm/mt6983` 部分已改，部分为 `IDENTICAL_5.10`） | ① 参照 `065afd07` 检查 `devapc-mt6983.c` 是否存在对 IO 内存用 `memcpy` 触发对齐/UBSAN 异常，改为 `readl()/writel()`；② 检查 `lpm/mt6983`（参考 `1f06e060` + `b03fc0de` 去掉 `cpuidle_driver_state_disabled` 调用）；③ 检查 `dvfsrc-met-v6983.c` 与 `swpm/v6983` 编译 |

---

### 5.3 IOMMU、SMI 与 MMQOS 互联 🟢/🟡

* **重大利好**：`xaga-7.3` 的 `drivers/iommu/mtk_iommu.c` **已经完整保留了 `mt6983_data_disp`、`mt6983_data_mdp`、`mt6983_data_apu0`、`mt6983_data_apu1` 以及 `mt6983_multi_dom_mm/apu` 全部平台表**，且 `drivers/interconnect/mediatek/mmqos-mt6983.c` 也已适配修改！
* **需要核对的 3 处细节**：
  1. `drivers/interconnect/mediatek/Makefile`：参照 `df4d35ec` 检查 `mmqos-mt6983.o` 在 `O=` 树外构建时的路径守护；
  2. `drivers/iommu/mtk_iommu.c`：核对 `6759082e`（APU 电源域上电后重编 IOMMU bank）和 `427c1bca`（`pd_sta` 在 `iommu_device_register()` 之前发布）是否同样覆盖了 `mt6983_data_apu0/1` 而非仅硬编码 `M4U_MT6895`；同时核对 `mtk_iommu_mt6895_fault_hook` 符号是否需要同时给 MT6983 挂钩；
  3. `drivers/misc/mediatek/smi/smi-dbg`：`03d208be` 的修复在通用层，可直接受益。

---

### 5.4 GPU 子系统（Mali Valhall `r32p1` vs `r54p1` + GPUEB + PLAID） 🔴/🟡

这是整个移植中**技术含金量最高、收益也最大**的子系统。你有两条路线可选：

#### 路线 A（强烈推荐，对齐 `xaga-7.3`）：为 MT6983 适配 Mali `r54p1-11eac0`（Vulkan 1.3）
* **现状核查**：
  * `xaga-7.3` 已将 `drivers/gpu/mediatek/mali-valhall/` 整体替换为移植自 6.12 的 **`r54p1-11eac0`**，且已完成所有 7.3 API 适配（`mm_get_unmapped_area`、`dma_fence_ops`、`hrtimer_setup`、`timer_delete_sync`、`strscpy`、`DMA_BUF` 字符串命名空间、devfreq dummy governor + MTK power model、kbase 侧 GPU DVFS 防与 GPUEB/SurfaceFlinger `DVFS_DEBUG_KEEP` 冲突）。
  * `drivers/gpu/mediatek/gpufreq/v2/` **已经自带 `gpufreq_mt6983.c` 和 `gpudfd_mt6983.c`**，并且已在 `xaga-7.3` 中改完了 7.3 的 `void __gpufreq_pdrv_remove` 及移除了旧 `mtk_notify_gpu_freq_change`！
  * **缺失部分**：`drivers/gpu/mediatek/mali-valhall/gpu/arm/midgard/platform/` 中仅有 `mt6858`、`mt6895`、`mt6991`、`mt6993`，**缺少 `mt6983/`**。
* **移植动作**：
  1. 参考 `xaga-7.3` 的 `platform/mt6895/` 与 `daumier-s-oss` 的 `mali-r32p1/.../platform/mt6983/`，创建 `drivers/gpu/mediatek/mali-valhall/gpu/arm/midgard/platform/mt6983/`（`Kbuild`、`mali_kbase_config_mt6983.c`、`mali_kbase_config_platform.h`）并在 `mali-valhall/Makefile` 与 `Kbuild-mtk-custom-env` 中加入 `mt6983` 分支；
  2. 核对 `drivers/gpu/mediatek/gpufreq/v2/gpufreq_compat.c` 与 `gpufreq_mt6983.c` 的符号/IPI 衔接：确认 MT6983 原厂 GPUEB 固件是否与 MT6895 同样使用 5.10 IPI 协议（`CMD_COMMIT=7`），以及 `mt6983.dts` 中 GPUEB 共享内存 mblock 偏移（切勿硬搬 MT6895 的 `0x7c600000`）；
  3. 同步移植 `306af515` + `be726c17` 的 kbase 侧 DVFS 逻辑到 MT6983（检查 `TARGET_GPU` vs `TARGET_STACK` OPP 映射，MT6983 同样为 GPUEB 托管双域）；
  4. **配套用户态注意**：升级到 `r54p1` 需要搭配支持 `r54p1` 的用户态 Mali Valhall EGL/Vulkan blobs（如从 6.12/MT6896 固件提取或开源社区适配包）；若你打算直接用 `daumier` 原厂 5.10 的 `r32p1` 用户态 `libGLES_mali.so`，则 **必须走路线 B**（或者连用户态 GPU 库一起升到 `r54p1`）。

#### 路线 B（保守方案，兼容原厂 5.10 用户态 Mali 库）：在 `xaga-7.3` 历史 `22a8df90^`（`r32p1`）基础上保留 `r32p1`
* 如果你的目标 ROM 必须保留 `daumier` 原厂闭源 `r32p1` 用户态驱动，可以直接从 `xaga-7.3` 在 `22a8df90` **之前一个提交（`80a8d38f`）** 取出已经适配好 Linux 7.3 的 `r32p1` 驱动栈，加上 `platform/mt6983/`，即可无缝兼容原厂 userspace！

#### 附加模块：`drivers/misc/plaid/`（`CONFIG_XIAOMI_GPU_PLAID=m`）
* `daumier-s-oss` 新增了 `drivers/misc/plaid/gpu_plaid.c`（小米游戏独显/极速模式通信 misc 设备 `/dev/xiaomi-gpu-plaid`），`xaga-7.3` 无此目录。源码很短，若 HyperOS 游戏工具箱需要可轻松迁入并适配 7.3。

---

### 5.5 显示与面板子系统（L2M 2K LTPO OLED + `mi_disp`） 🔴

* **好消息**：
  * `drivers/gpu/drm/mediatek/mediatek_v2/` 与 `mi_disp/` 已在 `xaga-7.3` 完成全部 7.3 适配（含 33 个 `mi_disp`/DRM 文件更新、`23a21c84` fb modifier vendor flag、`8db0551e` OVL layer layout、`60d0b877` C8 dim layer、`e0479005` 5.10 行为对齐、`ffbeebf0` LK handoff 时钟保护、`a375d1b2` 无 debugfs 保持附着）。
  * **4 张 L2M 硬件圆角表已经躺在 `xaga-7.3` 树内**：
    - `drivers/gpu/drm/mediatek/mediatek_v2/mtk_corner_pattern/mtk_data_hw_roundedpattern_{wqhd,fhd}_l2m_{l,r}.h`
* **核心缺失**：`drivers/gpu/drm/panel/panel-l2m-38-0a-0a-dsc-cmd.c` 不在 `xaga-7.3` 中。
* **精确移植清单**（对照 `panel-l16-42-02-0a-dsc-vdo.c` 在 5.10 -> 7.3 的实际 diff）：
  1. 从 `daumier-s-oss` 复制 `drivers/gpu/drm/panel/panel-l2m-38-0a-0a-dsc-cmd.c`，在 `drivers/gpu/drm/panel/Kconfig` 与 `Makefile` 中补上 `CONFIG_DRM_PANEL_L2M_38_0A_0A_DSC_CMD`；
  2. 适配 Linux 7.3 DRM Panel / MIPI DSI API：
     - `drm_panel_init(&ctx->panel, dev, &lcm_drm_funcs, DRM_MODE_CONNECTOR_DSI)` / 7.3 新版 `devm_drm_panel_alloc` 或兼容封装（对照 `xaga-7.3` 中 `panel-l16-*.c` 的写法）；
     - `mipi_dsi_driver.remove` 改为 `void` 返回值；
     - `drm_panel_funcs.get_modes(struct drm_panel *panel, struct drm_connector *connector)` 签名；
     - `drm_mode_set_name()` / `drm_mode_probed_add()` 检查；
     - 参照 `6183ff9c` 检查 **`mt6373_vibr`、`mt6373_vrfio18_aif` 的 `regulator_enable`/`regulator_disable` 计数在 suspend/resume 之间严格配平**（5.10 常见用静态 flag 只开不关或重复开，在 7.3 会引发 regulator imbalance warning 甚至亮屏黑屏）；
     - 检查 `CONFIG_MI_DISP_LHBM`、`CONFIG_MI_DISP_FOD_SYNC`、`CONFIG_MI_DISP_SILKY_BRIGHTNESS_CRC`、`CONFIG_MI_DISP_CABC_REG_OFF` 与 `xaga-7.3` 中 `mi_disp` 的函数原型是否完全一致；
     - 检查 `L2M` 为 **CMD 模式 + TE (`DSI_TE` GPIO85) + 16 档 LTPO 刷新率 + 双分辨率（FHD+/WQHD+）**，确认 `mtk_drm_crtc` 在 7.3 下 CMD mode TE/ESD/LHBM 路径无回归。

---

### 5.6 相机（ISP 7.1 + 四摄 + VCM/OIS + 闪光灯）与多媒体 🟡

* **极大利好**：`xaga-7.3` 已经彻底攻克了 **MTK ISP7.1 在 Linux 7.3 上的全部核心难点**（`camsys`、`imgsys/platforms/isp71`、`mtk-hcp`、`mtk-ipesys-me`、`mtk-vcodec` v2、`mtk-jpeg`、`mtk-aie`、`ccu`/`vcu`、`v4l2` 兼容），包括：
  - `73dab9d0`：无需修改核心 `v4l2-core`，直接在 `camsys` 内保持 vendor `reserved[]` ABI；
  - `84e74ef8` & `c38e247f`：保留 `"MTK-ISP-DIP-V4L2 IMGSTATO Outpu"` 31 字符截断设备名、把 `dev_fmt` 初始化前移到 `buf_init()` 避免 `vb2_request_validate()` 空指针、先启动 CCU rproc 再发 `DVFS_CCU_INIT`；
  - `e8470a09`、`1a58649c`、`e952658b`：修复 7.3 下 `imgsensor` 帧间隔 get/set 与 `fi->which`；
  - `9bbb793f` & `138361b3`：修复 `mtk-vcodec` 7.3 v4l2/vb2 ioctl ABI 与 IRQ 获取。
* **MT6983 / `daumier` 专属文件核查结果**：
  - `drivers/media/platform/mtk-isp/camsys/isp7_1/cam/mtk_cam-plat-mt6983.c` & `mtk_cam-meta-mt6983.h`：**已在 `xaga-7.3`**（`IDENTICAL_5.10`，需编译并对照 `mtk_cam-plat-mt6895.c` 的 7.3 补丁同步）；
  - 4 颗传感器 `drivers/misc/mediatek/imgsensor/src-v4l2/common/daumier{imx707,ov32b40,ov13b10,s5k5e9}_mipi_raw/`：**全在 `xaga-7.3`**（`IDENTICAL_5.10`，启用后需验证 7.3 编译与 `strscpy`/frame-interval）；
  - 4 个 EEPROM 布局 `drivers/misc/mediatek/cam_cal/src/custom/layout/daumier*_mtk_eeprom.c`：**全在 `xaga-7.3`**；
  - VCM/OIS (`ak7314`、`dw9800v`、`bu24618`)、闪光灯 (`ktd2687`)、相机 LDO (`fan53870`、`wl2868c`)：**全在 `xaga-7.3` 且大部分已做 7.3 适配**！
* **必踩坑提醒（务必修复！）**：
  1. **`drivers/misc/mediatek/Makefile` 漏掉了 `-DDAUMIER_CAM`！**
     `xaga-7.3` 目前只写了 `matisse`/`rubens`/`xaga`/`pearl`/`plato`，**必须补上**：
     ```makefile
     ifeq ($(CONFIG_BUILD_XIAOMI_CAMERA_IMAGE_NAMES),"daumier")
     subdir-ccflags-y += -DDAUMIER_CAM
     endif
     ```
     （或在 `PRODUCT_NAME=daumier` 分支添加，与 `drivers/misc/mediatek/imgsensor/src-v4l2/Makefile` 保持一致！）
  2. 检查 `drivers/media/platform/mtk-isp/imgsys/platforms/isp71/` 是否在 `c38e247f`（移植自 6.12 的 MT6895 imgsys）中保留了对 MT6983 寄存器/模块组的兼容；如 6.12 删掉了 MT6983 分支，则需对照 `daumier-s-oss` 的 `imgsys/platforms/isp71/` 核对差异表。

---

### 5.7 音频与超声波距离子系统 🟡

* **硬件与树内文件现状**：
  * `sound/soc/mediatek/mt6983/`（19 个文件）：**全在 `xaga-7.3`**，其中 `mt6983-afe-pcm.c` 等 4 个文件已改过 `void remove`，其余 15 个仍为 `IDENTICAL_5.10`。
  * `sound/soc/codecs/mt6338.c`、`mt6338-accdet.c`：**已在 `xaga-7.3` 且已修改适配**。
  * `sound/soc/codecs/cs35l41/`：**已在 `xaga-7.3` 且已修改适配**，更惊喜的是 `cs35l41.c` **已经包含 `#elif defined(CONFIG_TARGET_PRODUCT_DAUMIER) // L2M` 的专用寄存器初始化**（`CS35L41_PWR_CTRL3 = 0x01001010`、`CS35L41_VPBR_CFG = 0x02AA190D`）！
  * `drivers/misc/mediatek/elliptic/`（超声波距离）：**全部 13 个文件已在 `xaga-7.3` 且全部已修改适配**！
* **移植必查项（对照 `xaga-7.3` 音频 5 个修复提交 `fbabeed1`、`9aab2704`、`b882c7b8`、`081ca56c`、`a7bd7698`）**：
  1. **声卡注册与 DAI-link 顺序**：对比 `mt6983-mt6338.c` 与 `xaga-7.3` 的 `mt6895-mt6368.c`，确认 `sound/soc/codecs/cs35l41/` 不要与 Linux 7.3 主线自带的 `sound/soc/codecs/cs35l41.c`（以及 `sound/hda/codecs/side-codecs/cs35l41*`）发生符号冲突或 Kconfig 抢占！注意 `daumier-s-oss` 注释掉了主线的 `snd-soc-wm-adsp-objs := wm_adsp.o` 而使用 `cs35l41/wm_adsp.c`。
  2. **AFE 时钟门控与命名**：检查 `clk-mt6983-adsp_grp.c` 导出的时钟名是否与 `mt6983-afe-clk.c` 和 DAPM `SND_SOC_DAPM_CLOCK_SUPPLY` 严格匹配，且从 `mt6983-disable-unused.dtsi` 豁免 AFE 门控（`b882c7b8` 教训）。
  3. **MT6338 音频 LDO 供电**：参照 `081ca56c` + `a7bd7698`（`mt6368` 上行/下行都要开音频 LDO），验证 `mt6338` 下行外放/耳机与上行录音的供电路径。
  4. **GPIO 属性名**：确认 `cs35l41` 解析的是 `daumier-mt6983.dtsi` 中的单数属性名 `reset-gpio` / `irq-gpio` / `spk-sw-gpio`，不要被 7.3 gpiod 误改成复数 `-gpios` 导致功放无声！

---

### 5.8 充电、电量计、USB 与 Type-C 🟢

* **先避一个大坑**：`daumier-s-oss` 根目录里虽然出现了 `drivers/power/supply_new/` 和 `drivers/power/xm_charge/`，但查看 `drivers/power/Makefile` 可知它们**仅在 `CONFIG_CHARGE_PROJECT == "PLATO"` 时编译**！`daumier`（`CONFIG_CHARGE_PROJECT="DAUMIER"`）走的是 `drivers/power/supply/`。
* **极大利好**：`xaga-7.3` 已将这套小米充电代码全部整齐迁移到了 **`drivers/power/supply/mediatek/`**，并完成了 7.3 API 适配（`1d9c80ed`、`ddd49d8a`、`aded662d`）：
  * `bq28z610.c`（TI 电量计）、`sc8561.c`（南芯电荷泵）、`xmusb350.c`（快充协议识别）、`pd_cp_manager.c`、`pd_single_cp_manager.c`、`qc_cp_manager.c`、`step_jeita_charge.c`、`pmic_voter.c`、`mt6375-charger.c`、`mt6375-gauge.c` **全部就绪！**
  * 甚至修复了 7.3 特有 Bug：`devm_gpio_request_one(..., GPIOF_IN, ...)`（`aded662d`，否则 IRQ 引脚无法拉输入导致中断失效）、`mt6375` 必须列出 `POWER_SUPPLY_PROP_TYPE`（`ddd49d8a`）、`mtu3` gadget 上拉时解除 charger CDP 阻塞（`5854d3c7`）、恢复 5.10 `xsphy` 与 `mtu3` 胶水（`29748d2f`、`02124c4b`）。
* **移植核对项**：
  * 检查 `drivers/power/supply/mediatek/Makefile` 是否保留了 `ifeq ($(CONFIG_CHARGE_PROJECT),"DAUMIER")` 对 `pd_single_cp_manager.o` / `pd_cp_manager.o` / `qc_cp_manager.o` 的编译分支；
  * 检查 `bq28z610.c` 与 `pd_cp_manager.c` 中的 `#ifdef CONFIG_TARGET_PRODUCT_XAGA` / `DAUMIER` 条件编译，核对 `daumier-s-oss` 与 `xaga-7.3` 的差异（约 484~633 行 diff，主要为其他机型宏扩展与第三方 PPS 16V/22V 兼容修复，确认无破坏 `daumier` 67W 策略的改动）。

---

### 5.9 连接性子系统（Wi-Fi / BT / GPS / FM / 基带） 🟢【已由参考库 C 补齐源码】

此前仅靠参考库 A + B 缺失的 MT6983 连接性平台源码，现已由新增参考库 C（[`SetsuNeko/MTK_kernel_modules`](https://github.com/SetsuNeko/MTK_kernel_modules/tree/daumier-s-oss) `daumier-s-oss` 分支）完整补齐。Phase 2 接入时以 `xaga-7.3` 的 7.3 通用层为骨架、直接叠加参考库 C 的 MT6983 平台层即可：

| 模块 | `xaga-7.3` 现状 | `daumier`（MT6983）源码拼装与适配方案 |
| :--- | :--- | :--- |
| **`conninfra`** | `drivers/misc/mediatek/connectivity/conninfra/platform/` 仅有 `mt6879` / `mt6885` / `mt6893` / `mt6895`，**无 `mt6983`** | **🟢 源码已就绪**：直接从参考库 C 取 `connectivity/conninfra/platform/mt6983/`（含 `mt6983.c`、`mt6983_pos.c`、`mt6983_pmic.c`、`mt6983_emi.c`、`mt6983_consys_reg.c`、`mt6983_coredump.c` 及头文件），在 `conninfra/Makefile`、`consys_hw_plat_data.c` 注册 `MT6983`（Chip ID `0x6983`），套用 `xaga-7.3` 提交 `c3e7d540` 的 7.3 API 适配。 |
| **Wi-Fi `gen4m`** | 已支持 `soc7_0`（`CONNAC2X 2x2`），已修复 7.3 NAN wiphy 锁死（`8b401b66`）、SSID 长度拷贝（`ef5953ee`）、UBSAN 柔性数组陷阱（`2fcfe58e`、`dbd93ded`） | **🟢 平台层与小米定制已就绪**：从参考库 C 迁入 `connectivity/wlan/core/gen4m/os/linux/plat/mt6983/`，并按需合并 `config.h`/`gl_init.c` 中的小米 ARP/扫描扩展（`CFG_SUPPORT_SCAN_EXT_FLAG` 等）；在 `connectivity/Makefile` 增加 `CONSYS_6983` 分支。 |
| **Bluetooth `mt66xx/btif`** | `drivers/misc/mediatek/connectivity/bt/mt66xx/include/btif/` 仅有 `platform_mt6895.h`；已于 `32d4639c` 恢复纯 5.10 vendor BT 驱动 | **🟢 源码已就绪**：从参考库 C 迁入 `connectivity/bt/mt66xx/include/btif/platform_mt6983.h`，并打开 `bt/mt66xx/btif/Makefile` 的 `BT_PLATFORM=6983` 分支。 |
| **GPS (`data_link`)** | 已按 `0e36a70e` 模块化并修复 `25bc9f6a` IRQ 获取；包含 `v010` / `v030` / `v050` 平台代码 | **🟡 核对 MT6983 使用 `v050`（或对照参考库 C `connectivity/gps/data_link` 配置）与 EMI/IRQ 映射**，验证 `gps_drv_dl_v050` probe。 |
| **Modem (`ccci` / `ccmni`)** | 已完整适配 7.3（`07e43880`），并修复 `57c99b7c`（7.3 `sysctl` 改动静默禁用移动数据通路的隐蔽大坑！） | **🟢 高度通用**，确认 `mt6983.dts` 基带共享内存与 `ccci` 平台配置匹配即可直接复用。 |

---

### 5.10 触控、指纹、马达、NFC、红外、温控与杂项 🟢/🟡

| 模块 | `xaga-7.3` 状态 | 移植要点 |
| :--- | :--- | :--- |
| **触控 `L2m_fts_spi`** | 🟡 目录在树内，`fts.c` 已有 7.3 改动（`class_create`、`void remove`、FOD 回调），但同目录其余 26 个 `.c`/`.h` 文件为 `IDENTICAL_5.10` | 开启 `CONFIG_TOUCHSCREEN_ST_FTS_V521_SPI_L2M=m` 全量编译，补齐其余 `.c` 文件的 7.3 编译错误（`strscpy`、timer、proc_ops 等）；并注意 `spi: mt65xx` CS timing 机制（`a7d68bf7`）与 `spi6` 12MHz 时钟验证 |
| **指纹 `goodix` G6** | 🟢 目录在树内且 `Makefile` 已含 `CONFIG_PRODUCT_DAUMIER_FP` | 务必设置 `CONFIG_BUILD_PRODUCT_NAME="daumier"`、`CONFIG_GOODIX_FINGERPRINT=m`、`CONFIG_GOODIX_G6_SENSOR=y`，关闭 `GOODIX_CAP` / `FPC`；验证 7.3 下 `gf_spi_tee.c` 编译（参考 `9c6aa2b3`） |
| **马达 `aw8697_haptic`** | 🟢 已适配 7.3 + Android Vibrator HAL effect/compose 协议（`beca4b3e`、`15b331dd`） | 直接复用，保留 `daumier-mt6983.dtsi` 中的 `aw86927_vib_bst_vol_* = <0x49>` |
| **NFC `nxp-i2c` / `p73`** | 🟢 已适配 7.3（`5f54e7ab`） | 启用 `CONFIG_NFC_NXP_I2C=m`、`CONFIG_NXP_P73_DEVICES=m`、`CONFIG_MTK_CLKBUF_NFC=y` |
| **红外 `irtx`** | 🟡 在树内（1 个文件已改，4 个 `IDENTICAL_5.10`） | 开启 `CONFIG_MTK_IRTX_PWM_SUPPORT=m` 验证编译与 PWM3（GPIO37）输出 |
| **温控 `mi_thermal_interface`** | 🟢 已适配 7.3（并由 `mtk-gki-compat.ko` 提供 `kernfs_get_parent()`） | 启用 `CONFIG_MI_THERMAL_INTERFACE=m`、`CONFIG_MI_THERMAL_MULTI_CHARGE=y`；注意 `80a8d38f` 回退了 cooling device id patch |
| **SIM 卡托 `simtray.c`** | 🟢 已在 `xaga-7.3` 并已适配 | 启用 `CONFIG_SIMTRAY_STATUS=m` |
| **游戏独显 `gpu_plaid`** | 🔴 `xaga-7.3` 缺失 | 按需从 `daumier-s-oss` 复制 `drivers/misc/plaid/`（仅 4 个小文件），适配 7.3 API |
| **`hwconf_manager.c`** | 🟢 无需移植 | 经审计，`daumier-s-oss` 的 `arch/arm64/kernel/hwconf_manager.c` 仅为 `"Hello World"` 占位代码 |

---

### 5.11 安全与 TEE 🟢

* 两台机型均以 **Microtrust TEEI v400**（`&utos { microtrust,real-drv = <1>; };`）作为主 TEE，并附带编译 Trustonic（`drivers/tee/gud`）。
* `xaga-7.3` 已彻底修复 Microtrust TEEI 在 Linux 7.3 上的 4 个硬骨头问题：
  1. `01ae85aa`：7.3 基础 API 移植；
  2. `2c9c080b`：将 TEE context 迁移到运行 fastcall 的目标 CPU；
  3. `4836a39e`：用 `kthread_bind_mask()` 绑定 switch 线程；
  4. `41bf51c7`：TEE log 与 boot VFS buffer 使用 `GFP_DMA32` 分配（避免高端物理地址导致安全世界无法访问）。
* 若 `daumier` 仍需 `CONFIG_TRUSTONIC_TRUSTED_UI=m`，需额外验证 `drivers/tee/gud` 中 TUI 模块在 7.3 的编译。

---

### 5.12 存储、内存与调试排障工具 🟢

* **UFS**：`7ff6b332`（DTS 加 `mediatek,ufs-disable-mcq;`）+ `29ed5b63`（保持 UFS/MMC core built-in）+ `76933c6e`（保持 UFS 供电轨不进低功耗模式）直接复用。
* **DMA-BUF `mtk_mm` Heap**：`10a183c6` 已在 `system_heap` 中加入 MediaTek `mtk_mm` heaps，且 `31cc89f8` 将 helper 抽成 `mtk_heap_helpers.ko`。
* **NOMAP 保留内存**：`4a283cfd` 修复了不要把 NOMAP reserved holes 交给页分配器的问题，`4c92e8d9` 适配了 7.3 `RESERVEDMEM_OF_DECLARE` 的 `reserved_mem_ops` 签名。
* **Bring-up 排障神器（强烈推荐沿用！）**：`xaga-7.3` 独创的 `drivers/misc/xaga-marker-writer.c`（`XAGR` 环形日志写入 `log_store`，下次重启由 LK 导出至 `expdb`）与 `xaga-panic.c`（早期无 ADB 时定时触发 panic 抓 `expdb` 日志，通 ADB 后关闭）。在 `daumier` 首次点亮阶段极度实用！

---

### 5.13 APUSYS / VCP / SCP / 传感器中枢 🟡

* `drivers/misc/mediatek/apusys/` 中已有 `apusys_rv/2.0/mt6983_plat.c`、`power/3.0/platform/mt6983_aputop.c`、`mt6983_pwr_func.c`（部分为 `IDENTICAL_5.10`）。
* 移植时对照 `xaga-7.3` 提交 `42a394d2`、`82ff61b9`（mvpu init hook 原型）、`c6abb42e`（uP 启动时序与 deep-idle）、`6759082e`（APU IOMMU bank 重编），检查 MT6983 平台文件是否同步跟进。
* **SCP & 传感器**：`265bc375`（`scp_mem_tbl` 按 `<index size>` 对解析）与 `a7d9bb15`（SCP 重启时不解引用空 `hf_manager`）在通用层已修复，直接复用。

---

### 5.14 `Hyperos-7.3` 分支专题比对（HyperOS 移植必读） 🟢/🟡

如果你移植 `daumier` 是为了运行 **HyperOS**（而不只是 AOSP），务必重点关注 `Hyperos-7.3` 在 `android18-7.3` 之上新增的 3 个模块化提交（全部 `=m`，**零 `kernel/sched/` 入侵**）：

1. **`7c16611b` — FPSGO v3 + open XGF + 帧感知调度**
   - 从 `MiCode/MTK_kernel_device_modules`（`bsp-chagall-w-oss`）移植至 Linux 7.3，包含 `drivers/misc/mediatek/performance/{fpsgo_v3,frs,game,load_track,pelt_hint,perf_ioctl,powerhal_cpu_ctrl,touch_boost,uload_ind}` 以及 `drivers/misc/mediatek/sched/{cpufreq_sugov_ext.c,scheduler.c,mtk_core_ctl.c}`。
   - **拓扑核验结论**：经查源码，`mtk_core_ctl.c` 动态按 cpufreq policy 遍历 `cpu0`、`cpu4`、`cpu7` 三组集群，**完全匹配 MT6983 的 `4+3+1`（A510+A710+X2）结构**！且 `cpufreq_sugov_ext.ko` 是独立的 fast-switch governor（不修改主线 `cpufreq_schedutil.c`，可随时切回 `schedutil` 恢复原生 EAS）。
   - **加载顺序要求**（来自 `drivers/misc/mediatek/sched/README.md`）：
     `mtk_perf_ioctl` 及 FPSGO 依赖 -> `mtk_fpsgo` -> `cpufreq_sugov_ext` -> `scheduler` -> `mtk_core_ctl`；并附带主机检查脚本 `tests/check.sh` 与实机诊断脚本 `tests/status.sh`。
2. **`c8fd68a1` — 小米 Millet 墓碑冻结 + `xaga_xswapd`**（`drivers/misc/xaga_memory/`）
   - 包含完整的 `millet_core` / `millet_binder` / `millet_pkg` / `millet_sig` / `millet_hs` / `millet_oem_cgroup`、`binder_gki.c`（398 行 GKI vendor hook 适配，无需修改核心 binder！）、`xaga_xswapd.c`（1,212 行），以及配套 SELinux 规则 `selinux/millet_netlink.te`（需合入设备树 sepolicy）。
3. **`0ba164fb` — `mi_mempool` `/proc` 兼容节点**
   - 在 `xaga_xswapd.c` 中补齐 `/proc` 兼容节点供 HyperOS 内存管理服务读写。
* **移植到 `daumier` 的注意事项**：确认 PowerHAL 对 `sugov_ext` / `fpsgo` / `core_ctl` 的 sysfs 路径及频率表参数适配 MT6983（尤其是 X2 超大核 `cpu7` 的容量权重与频点阈值）。

---

## 第 6 章：Linux 5.10 -> 7.3 ACK 高频 API 迁移与排坑手册

以下规律全部提炼自 `xaga-7.3` 实际踩坑并验证通过的 **152 + 3 个提交**，当你在移植 `daumier` 剩余的 161 个未编译 5.10 文件时，90% 以上的编译错误与运行时崩溃都会命中下表：

### 6.1 编译期 API 变化速查表

| 5.10 旧写法 | 7.3 新写法 / 解决方案 | 参考提交 |
| :--- | :--- | :--- |
| `strncpy(dst, src, n)` | **`strscpy(dst, src, n)`**（7.3 已移除 `strncpy`） | `4957bb5e` |
| `class_create(THIS_MODULE, "name")` | **`class_create("name")`**（去掉 `THIS_MODULE` 首参） | `1647dada`, `062c71b0` |
| `static int xxx_remove(struct platform_device / spi_device / i2c_client / mipi_dsi_device *)` | **`static void xxx_remove(...)`**（无返回值） | `1647dada`, `90d1d526` |
| `static int xxx_probe(struct i2c_client *c, const struct i2c_device_id *id)` | **`static int xxx_probe(struct i2c_client *c)`**，内部用 `i2c_client_get_device_id(c)` | `1d9c80ed`, `5f54e7ab` |
| `del_timer_sync(&t)` / `hrtimer_init(&h, ...)` | **`timer_delete_sync(&t)`** / **`hrtimer_setup(&h, fn, ...)`** | `45df554a`, `22a8df90` |
| `MODULE_IMPORT_NS(DMA_BUF);` | **`MODULE_IMPORT_NS("DMA_BUF");`**（7.3 强制改为字符串字面量） | `c38e247f`, `22a8df90` |
| `RESERVEDMEM_OF_DECLARE` 旧签名 | 使用 7.3 的 `reserved_mem_ops` 形式 | `4c92e8d9` |
| `vb2_ops` 中的 `.wait_prepare` / `.wait_finish` | **直接删除**（7.3 已移除） | `c38e247f`, `9bbb793f` |
| `media_entity_pads_init()` 未先填 pad flags | 先设置 `MEDIA_PAD_FL_SINK` / `SOURCE` 再调 `media_entity_pads_init()` | `c38e247f` |
| `power_supply_config.of_node = dev->of_node` | **`.fwnode = of_fwnode_handle(dev->of_node)`** | `1d9c80ed` |
| `mm_get_unmapped_area(mm, ...)` / `dma_fence_ops.*_value_str` | 去掉 `mm` 参数 / 删除 `*_value_str` 回调 | `22a8df90` |
| `VFS` export namespace（如 `vow`） | 删除已移除的 VFS 命名空间导入 | `44806839` |
| 零长数组 `arr[0]` / `[1]` 越界写（在 `UBSAN_TRAP=y` 下直接 Kernel Panic！） | 改为标准 **C99 柔性数组 `arr[]`** 并修正 `__counted_by()` 赋值顺序 | `7566ee87`, `2fcfe58e`, `dbd93ded` |

### 6.2 运行时隐蔽大坑 Top 10（最容易浪费数天排查！）

1. **SCMI 静默挂死导致 `sspm_v3` 崩溃**（`ac91176d`）：DTS 必须是 `"arm,scmi-shmem"`，不能是 `"arm,scmi-tx-shmem"` / `"arm,scmi-rx-shmem"`。
2. **UFS 无法探测**（`7ff6b332`, `76933c6e`）：DTS 加 `mediatek,ufs-disable-mcq;`；保持 UFS/MMC core built-in 且禁止 UFS 供电轨进 LPM。
3. **显示花屏 / 26,000+ 次 DSI Underrun**（`fba4e191`, `f5597daf`, `ffbeebf0`）：`clk-disable-unused.ko` 必须编为模块且在 `mediatek-drm` 加载**之后**再加载；Bring-up 期保持面板 PMIC 供电 rail 常开；切勿在 LK handoff 时钟开启前碰 DSI 寄存器。
4. **外放/录音彻底无声**（`b882c7b8`, `fbabeed1`, `081ca56c`, `a7bd7698`）：检查 `mt6983-disable-unused.dtsi` 不可关闭 AFE 门控；核对 AFE 时钟名与 `clk-mt6983-adsp_grp` 匹配；核对功放 GPIO 属性名单复数（`reset-gpio` 非 `reset-gpios`）。
5. **移动数据完全不通却无报错**（`57c99b7c`）：`ccmni` 的 7.3 `sysctl` 适配若写错会静默关掉数据路径（`xaga-7.3` 已修，切勿用 5.10 覆盖回去！）。
6. **充电/Type-C 中断无响应**（`aded662d`, `ddd49d8a`）：必须用 `devm_gpio_request_one(..., GPIOF_IN, ...)` 显式设为输入；`mt6375` psy 必须列 `POWER_SUPPLY_PROP_TYPE`。
7. **相机预览崩溃或找不到节点**（`c38e247f`, `84e74ef8`, `b5d1c55d`, `73dab9d0`）：必须保留 `"MTK-ISP-DIP-V4L2 IMGSTATO Outpu"` 31 字符截断名；必须定义 `-DDAUMIER_CAM`；`dev_fmt` 必须在 `buf_init()` 初始化；先启 CCU rproc 再初始化 VMM DVFS。
8. **指纹识别 probe 失败没电**（`33cdcd86`）：`CONFIG_BUILD_PRODUCT_NAME="daumier"` 必须正确设置，否则 `goodix/Makefile` 不会传 `-DCONFIG_PRODUCT_DAUMIER_FP`。
9. **GPU 疯狂掉帧/与 SurfaceFlinger 模糊抢频**（`be726c17`）：GPUEB 读回频点存在数百毫秒延迟且模糊窗口有 `DVFS_DEBUG_KEEP` 锁频，kbase DVFS 必须追踪已提交的 STACK OPP 并跳过 `DVFS_DEBUG_KEEP`。
10. **Vendor 模块加载报 `Unknown symbol`**（`b03fc0de`）：`mtk-gki-compat.ko` 必须放在 `vendor_boot` initramfs 和 `vendor_dlkm` 两个 `modules.load` 的**最第一行**。

---

## 第 7 章：基于干净 ACK `android18-7.3` 移植 `daumier` 分阶段实操路线图

以**干净的上游 AOSP ACK `android18-7.3`** 为唯一底包，按“先搭最小骨架 -> 再按子系统增量迁入 -> 全程守住 GKI 纯净红线”的洁净室节奏，建议拆分为 **7 个可独立提交与验收的阶段**（彻底避开 `xaga-7.3` 早期 5.10-parity 混杂、后期再大规模回退的弯路）：

```mermaid
flowchart LR
    P0["Phase 0<br/>干净 ACK + Kbuild/DTBO + DTS"] --> P1["Phase 1<br/>上游最小补丁 + GKI 垫片 + 首次进 ADB"]
    P1 --> P2["Phase 2<br/>显示/触控/指纹/音频/充电/外设"]
    P2 --> P3["Phase 3<br/>连接性(MT6983 conninfra) + 基带"]
    P3 --> P4["Phase 4<br/>GPU(r54p1/r32p1) + 相机 ISP7.1 + VCODEC/APU"]
    P4 --> P5["Phase 5<br/>GKI ABI/CRC 校验 + UBSAN 压测"]
    P5 --> P6["Phase 6<br/>可选: HyperOS 模块栈(FPSGO/Millet/xswapd)"]
```

### Phase 0：干净 ACK 初始化、构建胶水与 `mt6983.dtb + daumier.dtbo` 编译打通
- [ ] 拉取**干净的上游 AOSP ACK `android18-7.3`**，新建工作分支（如 `daumier-android18-7.3`），并把参考库 A（`xaga-7.3`）和参考库 B（`daumier-s-oss`）作为只读参考仓放在本地旁边（便于随时 `git show` / `git diff` 查阅）。
- [ ] **只合入 Layer 1 最小构建胶水**（第 1.3 节 ①）：`scripts/Makefile.build`、`scripts/Makefile.dtbs`、`scripts/Makefile.dtbo`、`arch/arm64/boot/dts/Makefile`、`arch/arm64/Kconfig` + 只包含 `DAUMIER` 的精简版 `arch/arm64/Kconfig.xiaomi`、`include/linux/compat.h`（1 行声明）。
- [ ] **建立 Pure Vendor Overlay 配置层**（从第一天起不碰 `gki_defconfig`！）：创建 `build.config.xiaomi.daumier` 与 `arch/arm64/configs/vendor/{xiaomi_mt6983,daumier,daumier-vendor,daumier-7.3}.config`（见第 3.3 节，显式关闭无关 MT67xx/79xx/81xx 驱动）。
- [ ] **洁净迁入 MT6983 / `daumier` DTS 与 `dt-bindings`**：
  - 从 `daumier-s-oss` 仅复制 MT6983/MT6363/MT6373/MT6685/`daumier` 所需的 `.dts`/`.dtsi` 到 `arch/arm64/boot/dts/vendor/mediatek/`，以及对应的 `include/dt-bindings/*/*mt6983*`、`*mt6373*`、`*mt6375*`、`*mt635x*`（**不带入 MT6853/MT6873/MT6895/xaga/plato DTS**）。
  - 从 `daumier` 原厂 `dtbo.img` 反编译提取并整理 `arch/arm64/boot/dts/vendor/mediatek/cust/daumier.dtsi`。
  - 直接一次性对 `mt6983.dts` / `mt6373.dtsi` / `mt6983-disable-unused.dtsi` 应用第 4.3 节的全部 7 条 7.3 DTS 补丁（`arm,scmi-shmem`、`mediatek,ufs-disable-mcq`、显示供电常开、豁免 AFE 时钟、`imgsys-cmdq` 等）。
- [ ] **验收标准**：干净 ACK 上 `Image.gz`、`mt6983.dtb`、`daumier.dtbo` 编译通过，且此时 `vmlinux` 与原版 GKI 100% 一致。

### Phase 1：上游 MTK 最小补丁 + GKI 垫片 + 最小开机模块集（打通 ADB）
- [ ] **对照 `xaga-7.3` 对 `dfc3d82` 的 diff，逐子系统审计并合入 Layer 2 上游 MTK 最小补丁**（第 1.3 节 ②），并屏蔽冲突的上游驱动（第 1.3 节 ③：`mediatek/vcodec`、`icc-emi`、`clk-fhctl`、主线 `cs35l41`/`wm_adsp`）。
- [ ] **先建 GKI 兼容层**：参考 `xaga-7.3` 引入 `drivers/misc/mediatek/gki-compat/`（`mtk-gki-compat.ko`）和 `mtk_heap_helpers.ko`，保证后续所有 vendor 模块不向核心添加任何 `EXPORT_SYMBOL`。
- [ ] **仅迁入最小开机子系统（全部 `=m`）**：
  - `drivers/clk/mediatek/clk-mt6983*.c` + `clk-disable-unused`（参考 `xaga-7.3` 已改过的 8 个文件和 `b15f2924` 模块化结构）
  - `mtk-scpsys-mt6983.c`、`pinctrl-mt6983.c`、`pinctrl-mt6373.c`、`mt6363`/`mt6373`/`mt6375`/`mt6685` PMIC/MFD/ADC
  - SCMI/tinysys (`sspm`/`mcupm`)、`mtk_iommu`（含 MT6983 表）、`mtk-smi`、`mmqos-mt6983`、`devapc-mt6983`、`mtk-dvfsrc`、`ufs-mediatek`、`mtu3`/`xsphy`、`i2c-mt65xx`、`spi-mt65xx`、`drivers/tee/teei/`
- [ ] **Bring-up 排障辅助**：参考 `xaga-7.3` 临时加入 `XAGR` `log_store` marker writer（以及无 ADB 时的定时 panic helper）抓取 `expdb` 日志；**通 ADB 后移除 panic helper，正式版可连带 `printk.c`/`init/main.c` 钩子一并清除**。
- [ ] **检查 `vendor_boot` `modules.load` 加载顺序**：`mtk-gki-compat.ko` 居第一位，随后时钟/PMIC/pinctrl/scpsys/iommu/ufs/usb。
- [ ] **验收标准**：成功进 `adb shell`，`dmesg` 无 UBSAN trap、无 SCMI/UFS/IOMMU/PMIC 致命报错。

### Phase 2：核心外设 Bring-up（显示 / 触控 / 指纹 / 充电 / 音频 / 杂项）
逐个子系统以独立 commit 迁入干净 ACK，每个子系统编译并实机验证后再进下一个：
- [ ] **显示**：参考 `xaga-7.3` 迁入已适配 7.3 的 `drivers/gpu/drm/mediatek/mediatek_v2/` + `mi_disp/`（含 4 张 L2M 圆角表）；从 `daumier-s-oss` 迁入 `panel-l2m-38-0a-0a-dsc-cmd.c` 并完成 7.3 DRM panel/DSI API 与 regulator 引用配平适配；确保 `mediatek-drm` 排在 `clk-disable-unused.ko` 之前加载。验收 2K/FHD+ 切换、120Hz LTPO、休眠唤醒、LHBM/FOD。
- [ ] **触控与指纹**：参考 `xaga-7.3` 迁入 `xiaomi-touch`、`L2m_fts_spi`（补齐剩余 26 个 5.10 文件的 7.3 编译）与 `drivers/input/fingerprint/goodix/`（确认 `-DCONFIG_PRODUCT_DAUMIER_FP`），验证 FOD 联动。
- [ ] **充电与电源**：直接参考 `xaga-7.3` 的 `drivers/power/supply/mediatek/` 迁入已适配 7.3 的 `bq28z610`、`sc8561`、`xmusb350`、`pd_cp_manager`、`pd_single_cp_manager`、`qc_cp_manager`、`step_jeita_charge`、`pmic_voter`、`mt6375`（注意剔除 `plato`/`pearl`/`aristotle` 无关文件，核对 `DAUMIER` 67W 策略），验证电量计与 67W 快充。
- [ ] **音频与超声波距离**：迁入 `sound/soc/mediatek/mt6983/`、`mt6338`（MFD/auxadc/efuse/codec/accdet）、`sound/soc/codecs/cs35l41/`（已含 `CONFIG_TARGET_PRODUCT_DAUMIER` 寄存器配置，且确保屏蔽主线 `cs35l41`/`wm_adsp`）、ADSP/VOW、`elliptic`；按 `b882c7b8` 核对 AFE 时钟门控与 GPIO 属性名。
- [ ] **外设杂项**：参考 `xaga-7.3` 迁入 `aw8697_haptic`（含 HAL effect/compose 协议）、`nxp-i2c`/`p73`、`irtx`、`simtray`、`mi_thermal_interface`。

### Phase 3：连接性子系统（Wi-Fi / BT / GPS / FM / 5G 基带）
- [ ] 参考 `xaga-7.3` 迁入已适配 7.3 的连接性通用框架（`conninfra` 通用层、`wlan/core/gen4m`、`bt/mt66xx/btif`、`gps`、`connfem`、`fmradio`）及 `ccci`/`ccmni` 基带栈（务必保留 `57c99b7c` 的 `ccmni` sysctl 修复！）。
- [ ] **补齐外部缺口**：合入从外部 MT6983 开源模块仓获取的 **`conninfra/platform/mt6983/`** 与 **`bt/mt66xx/include/btif/platform_mt6983.h`**，并在 `connectivity/Makefile`、`wlan/core/gen4m/Makefile`、`bt/mt66xx/btif/Makefile` 接入 `CONSYS_6983`（剔除不用的 `mt6879`/`mt6885`/`mt6893`/`mt6895` 平台目录以保持树内整洁）。
- [ ] **验收标准**：Wi-Fi 2.4G/5G/6/热点/NAN、蓝牙音频/通话、GPS 定位、5G/4G 通话与移动数据全通。

### Phase 4：GPU、相机 ISP 7.1、视频编解码与 APU
- [ ] **GPU**：
  - *方案 A（推荐，配 r54p1 用户态）*：参考 `xaga-7.3` 迁入 `mali-valhall` (`r54p1-11eac0`) + `gpueb` + `ged` + `gpufreq/v2`（仅保留 `gpufreq_mt6983.c`/`gpudfd_mt6983.c` + `gpufreq_compat.c`），参照 `platform/mt6895` + `daumier-s-oss` 的 `platform/mt6983` 编写 `mali-valhall/.../platform/mt6983/`，核对 MT6983 GPUEB IPI 与共享内存 carveout，并移植 `306af515`/`be726c17` 的 kbase DVFS。
  - *方案 B（保守，配原厂 5.10 r32p1 用户态）*：参考 `xaga-7.3` 的 `80a8d38f`（升级 r54p1 前的最后一个提交）提取已适配 7.3 的 `r32p1` 栈，加上 `platform/mt6983`。
  - 按需从 `daumier-s-oss` 迁入 `drivers/misc/plaid/` 并适配 7.3。
- [ ] **相机 ISP 7.1**：参考 `xaga-7.3` 迁入已适配 7.3 的 `camsys/isp7_1`（保留无侵入 `reserved[]` 适配 `73dab9d0`）+ `imgsys/platforms/isp71`（核对 MT6983 寄存器组）+ `mtk-hcp` + `mtk-ipesys-me` + `ccu`/`vcu`；仅迁入 `daumier` 四摄（`imx707`/`ov32b40`/`ov13b10`/`s5k5e9`）、对应 4 个 `cam_cal` 布局、`ak7314`/`dw9800v`/`bu24618`/`ktd2687`/`fan53870`/`wl2868c`；**务必在 `drivers/misc/mediatek/Makefile` 定义 `-DDAUMIER_CAM`**。
- [ ] **编解码 & APU & SCP/Sensor**：参考 `xaga-7.3` 迁入 `mtk-vcodec` v2、`mtk-jpeg`、`mtk-aie`、`apusys`（仅保留 MT6983 平台文件）、`vcp`、`scp`、`sensor/2.0`。

### Phase 5：Pure GKI 纯净化审核与全场景 UBSAN 压测
- [ ] 移除 Bring-up 期临时调试钩子（`xaga_marker` / `xaga_panic`），运行 `git diff <clean-ack-base> -- kernel/ mm/ fs/ init/` 确认核心目录 **零非必要改动**。
- [ ] 将编译出的 `vmlinux` / `Module.symvers` 与**未修改的原版 ACK `android18-7.3` GKI 编译产物**逐行比对，验证 **零未解析符号、零核心符号 CRC 偏差**（真正做到可换装官方预编译 GKI `Image` 启动你的 `daumier` vendor 模块！）。
- [ ] 保持 `CONFIG_UBSAN_TRAP=y` 做全场景压力测试（前后四摄切换与录像、Wi-Fi/蓝牙频繁开关、2K/120Hz 亮灭屏、67W 快充、3D 游戏高负载），确保无 UBSAN trap 与内存泄漏。

### Phase 6（可选，面向 HyperOS）：洁净合入 `Hyperos-7.3` 生态模块栈
- [ ] 参考 `Hyperos-7.3` 的 `7c16611b`、`c8fd68a1`、`0ba164fb` 三个提交，以纯 `=m` 模块形式引入：
  - `drivers/misc/mediatek/performance/`（FPSGO v3 / open XGF / FRS / Game）
  - `drivers/misc/mediatek/sched/`（`cpufreq_sugov_ext` / `scheduler` / `mtk_core_ctl`，可重命名内部符号去掉 `xaga_` 前缀）
  - `drivers/misc/xaga_memory/`（Millet + `binder_gki.c` + `xswapd` + `mi_mempool`）及 SELinux 规则 `millet_netlink.te`
- [ ] 按 `mtk_perf_ioctl` -> `mtk_fpsgo` -> `cpufreq_sugov_ext` -> `scheduler` -> `mtk_core_ctl` 顺序加载，运行 `tests/status.sh` 实机验收，并针对 MT6983（X2 + A710 + A510）三集群频点微调 PowerHAL 参数。

---

## 第 8 章：实战急救与“从局部到全面”逐关修复指南（针对当前 v89/v94 进度）

> **当前现场快照**
> - ✅ 已打通：ADB/USB → `scpsys` → IOMMU/SMI → DRM probe / component 绑定 → `mm_freq_request` 守卫（v88）→ `mtk_drm_crtc_init_para` 完整通过（v89，当前在机、有 ADB）
> - 🔴 当前卡点：v90–v93 在 **`mtk_drm_crtc_first_enable` 后半段** 无定位 hang/panic（v94 准备开始第一段二分）；同时 **GCE/CMDQ 仍为 stub**（`cmdq_mbox_create` 返回 `-517`，因为真 GCE 启动时会触发 **`mtk_iova_map` 空指针崩溃**）。

### 8.1 第一条最关键的战术纠偏：先把顺序调过来！

> [!CAUTION]
> **先停下用 stub GCE 去盲二分 `mtk_drm_crtc_first_enable`！立刻把顺序倒过来：**
> **Step A：3 行修掉 `mtk_iova_map` 空指针 → 拉起真 GCE/CMDQ → Step B：再过 `mtk_drm_crtc_first_enable` → `/dev/dri/card0` 出现！**

为什么？直接看 `mtk_drm_crtc_first_enable()`（`mtk_drm_crtc.c:6582-6655`）在 `mtk_drm_crtc_init_para()` 之后的**真实执行流**：

```text
mtk_drm_crtc_first_enable()
 ├── [已过 v89] mtk_drm_crtc_init_para(crtc)
 ├── [步骤 0]   MI_GET_WP_INFO -> output_comp (DSI/panel MMIO，未开时钟直接无栈 SError)
 ├── [步骤 1]   mtk_drm_crtc_wk_lock() + mtk_crtc_prepare_dual_pipe()  ← MT6983 双管线空指针雷!
 ├── [步骤 2]   mtk_crtc_start_sodi_loop() / mtk_crtc_start_trig_loop() ← 强依赖真 GCE!
 ├── [步骤 3]   mtk_crtc_first_enable_ddp_config()
 │               ├── writel(0x3, config_regs/side_config_regs + ...)    ← 强依赖 dis0/dis1 上电且时钟未关!
 │               ├── cmdq_mbox_enable(client[CLIENT_CFG]->chan)         ← 强依赖真 GCE!
 │               ├── mtk_crtc_pkt_create() -> mtk_crtc_wait_frame_done()
 │               ├── mtk_crtc_load_round_corner_pattern() / enable_iommu_runtime()
 │               └── cmdq_pkt_flush(cmdq_handle)                        ← 强依赖真 GCE!
 ├── [步骤 4-6] mtk_drm_top_clk_prepare_enable() -> ddp_prepare() -> sodi_config() (CPU MMIO)
 ├── [步骤 6.5] mtk_gce_backup_slot_restore(mtk_crtc)                   ← 强依赖真 GCE!
 └── [步骤 7-9] drm_crtc_vblank_on() -> mtk_crtc_set_status(true) -> top_clk_disable_unprepare()
```

可以看到：`first_enable` 后半段有 **3 个主干环节强依赖真 GCE**（`CLIENT_TRIG_LOOP`、`CLIENT_CFG`、`backup_slot`）。在 GCE 还是 stub（`cmdq_mbox_create` 返回 `-517`）的状态下硬啃 `first_enable`，哪怕把所有 GCE 调用全注释掉勉强过去，下一步依然要回头重修一遍，还会因为 `client` 是 `ERR_PTR(-517)`/`NULL` 不断制造假性崩溃。**而挡住真 GCE 的 `mtk_iova_map` 空指针，其实是一个极简单的初始化顺序 Bug，3 行代码就能秒杀！**

---

### 8.2 急救 1（局部破局）：3 行秒杀 `mtk_iova_map` 空指针 → 拉起真 GCE/CMDQ

#### ① 精确根因（经 `iommu_debug.c` 逐行核验）
在 `drivers/misc/mediatek/iommu/iommu_debug.c` 中：
```c
/* 行 3342：仅初始化了 init_flag=0，lock 与 head[0..3] 全部是 BSS 全零 (NULL)！ */
static struct iova_map_list map_list = {.init_flag = ATOMIC_INIT(0)};

void mtk_iova_map(int tab_id, u64 iova, size_t size)
{
    ...
    spin_lock_irqsave(&map_list.lock, flags);
    list_add(&iova_buf->list_node, &map_list.head[id]); // <--- head[id].next == NULL，直接空指针崩溃！
    spin_unlock_irqrestore(&map_list.lock, flags);

    mtk_iommu_iova_trace(IOMMU_MAP, iova, size, tab_id, NULL); // <--- trace 若未初始化也可能空指针！
}
```
而 `map_list.head[0..3]` 和 `map_list.lock` 直到 **`m4u_debug_init()`（行 4122–4176）** 才执行 `INIT_LIST_HEAD` 与 `spin_lock_init`！
在 Linux 7.3 上，`iommu_device_register()` 会**同步遍历总线 attach 客户端**，真 GCE `cmdq_probe()` → `cmdq_config_init_buf()` → `dma_alloc_coherent()` 触发 `mtk_iommu_sync_map()` → `mtk_iova_map()` 时，`m4u_debug_init()` 还没跑完（`map_list.init_flag == 0`），于是 `list_add()` 解引用 `head->next->prev`（`0x00000008`）瞬间 Kernel Panic！

#### ② 精确修复（二选一，推荐方案 1 永久根治）
* **方案 1（推荐，永久修复初始化竞态，即使开 `CONFIG_MTK_IOMMU_MISC_DBG=m` 也绝不崩）**：
  在 `drivers/misc/mediatek/iommu/iommu_debug.c` 中：
  1. 在 `mtk_iova_map()`、`mtk_iova_unmap()`、`mtk_iova_map_dump()` 函数开头立刻加守卫：
     ```c
     if (!atomic_read(&map_list.init_flag))
         return;
     ```
  2. 同时检查 `mtk_iommu_trace_rec_write()`（被 `mtk_iommu_iova_trace()` / `mtk_iommu_tlb_sync_trace()` / `mtk_iommu_pm_trace()` 调用），在最顶部确认 ring buffer 指针非空（`if (!event_mgr[event].rec) return;` 或检查 trace 初始化标志），避免第二个空指针紧跟着爆出来！
* **方案 2（最快 Bring-up 开关）**：
  `drivers/iommu/mtk_iommu.c` 对 `mtk_iova_map()` / `mtk_iova_unmap()` 的调用被 `#if IS_ENABLED(CONFIG_MTK_IOMMU_MISC_DBG)` 包裹。Bring-up 期直接在配置中关闭 `# CONFIG_MTK_IOMMU_MISC_DBG is not set`，该调试钩子零开销彻底跳过。

#### ③ 拉起真 GCE 时必须顺手合入的 5 颗伴生雷（否则马上二次翻车）

| # | 文件 | 伴生雷与精确修法（来自 `xaga-7.3` 实证） |
| :-: | :--- | :--- |
| 1 | `drivers/iommu/mtk_iommu.c` | **合入 `1ea3d857`**：`of_xlate()` 在 supplier `drvdata` 为空时返回 `-EPROBE_DEFER`；`probe_device()` / `device_group()` 判空返回 `-ENODEV`；在 `iommu_device_register()` **之前**把 `data` 挂进 `hw_list`！ |
| 2 | `drivers/iommu/mtk_iommu.c` | **合入 `427c1bca`（极其关键！）**：把 `pd_sta[]` 初始化与 genpd notifier 注册移到 `iommu_device_register()` **之前**！否则 7.3 同步 bus walk 会在 `pd_sta==0` 时触发第一次 runtime suspend、把备份寄存器保存成全 0，**导致首次亮灭屏后 `CTRL_REG`/`INT_CONTROL0`/`IVRP_PADDR` 全部清零、SMI larb0 与 OVL 永久锁死且无任何 fault 日志！** |
| 3 | `drivers/iommu/mtk_iommu.c` & `mtk-scpsys` | **合入 `a10eb947`**：共享页表时 `dom->tab_id` 必须继承页表 owner 的 `tab_id`（避免 `HYP_PMM_HYPMMU_TYPE2_INV` 刷错表）；且 **`scpsys` 绝不可给 `dis0`/`dis1` 设 `GENPD_FLAG_NO_STAY_ON`**，否则提前断电会直接触发 `DEVAPC Violation Issue` 重启！ |
| 4 | `drivers/misc/mediatek/cmdq/mailbox/Makefile` | **检查 `d55cb6ca` Kbuild 坑**：Linux 7.3 中 `$(src)` 已经带完整路径前缀！确认 `$(wildcard $(src)/cmdq-platform-mt6983.c)` **不要写成 `$(srctree)/$(src)/...`**，否则 `cmdq-platform-mt6983.o` 会被静默跳过、GCE 匹配不到平台数据继续返回 `-517`！ |
| 5 | `mtk-cmdq-mailbox-ext.c` & `mtk-cmdq-helper-ext.c` | 确认已打完全部 4 处 7.3 API 小改：`#include <linux/of_platform.h>`、`from_timer` → `timer_container_of`、`static void cmdq_remove`、`del_timer` → `timer_delete`；且配置开启 `CONFIG_MTK_CMDQ_MBOX_EXT=m`、关闭上游 `# CONFIG_MTK_CMDQ_MBOX is not set` 与 `# CONFIG_MTK_CMDQ is not set`！ |

**真 GCE 验收标准（1 轮刷机即可验证）**：
```bash
adb shell dmesg | grep -iE 'cmdq|gce|mtk_iova|iommu'
# 期望：无 mtk_iova_map Oops、cmdq_probe 成功打印 init cmd buffer、不再出现 cmdq_mbox_create 返回 -517！
```

---

### 8.3 急救 2（局部破局）：`mtk_drm_crtc_first_enable` 后半段无定位 hang 逐行排雷表

真 GCE 跑起来后，如果 `mtk_drm_crtc_first_enable` 仍有卡死，请按下面 **6 个高危点** 逐一对照（基本无需再花 6~12 轮盲二分）：

#### ① 先装“黑匣子”：彻底终结无日志盲二分！
你现在 **v89 已经能稳定进 ADB**，花 5 分钟查出 `daumier` 的 `log_store` 物理地址：
```bash
adb shell "cat /proc/iomem | grep -iE 'log|ramoops|pstore|mrdump|reserved'"
adb shell "ls -la /sys/firmware/devicetree/base/reserved-memory/"
```
参照 `xaga-7.3` 的 `drivers/misc/xaga-marker-writer.c`（将每条 `printk` 镜像写入 `log_store` 的 64KB 环形 DRAM，**切勿写 `minirdump`，会触发 mrdump 立刻重启**），即使发生 **AXI 总线静默 hang / SError 死机无 ADB**，看门狗重启后 LK 也会把 `log_store` 落盘到 `expdb`，切回 v89 用 ADB 读 `expdb` 就能直接看到死前最后一行 `pr_err`！

#### ② `mtk_drm_crtc_first_enable()` 后半段 6 大精确雷区

| 顺序 | 代码位置（`mtk_drm_crtc.c`） | 为什么会无日志 hang / panic | 精确修复方案 |
| :-: | :--- | :--- | :--- |
| **雷区 1** | **Step 0**：`MI_GET_WP_INFO` (`output_comp`) | 若 `mtk_dsi_probe()` 在未开 `phy_power_on()` / `engine`+`digital` 时钟前读取 DSI 寄存器或发 MIPI 指令，直接触发异步 **SError 无栈死机** | ① 必须合入 `ffbeebf0`：把 `mtk_dsi_probe()` 中 `DSI_INTSTA`/`INTEN` 与 `devm_request_irq()` 移到 LK-handoff 上电/开时钟之后；② Bring-up 期可先跳过 `MI_GET_WP_INFO` 验证是否此处卡死 |
| **雷区 2** | **Step 1.5**：`mtk_crtc_prepare_dual_pipe()` | **MT6983 2K 屏必走双管线！** `daumier-s-oss` 5.10 原代码用 `devm_kmalloc_array`（未清零脏内存！）且未对 `comp = priv->ddp_comp[comp_id]` 判空，直接 `comp->mtk_crtc = mtk_crtc` 空指针崩溃！ | 照抄 `xaga-7.3` `mtk_drm_crtc.c:1320-1356` 修复：改为 **`devm_kcalloc`**，并对每个 `comp`（含 `MERGE1` 和普通 `comp_id`）加 `if (!comp) { ... continue; }` 判空！ |
| **雷区 3** | **Step 3 前半**：`writel(0x3, config_regs/side_config_regs + DISP_REG_CONFIG_MMSYS_GCE_EVENT_SEL)` | **无日志静默死机头号嫌疑犯！** 该 `writel` 发生在 Step 4 `mtk_drm_top_clk_prepare_enable()` **之前**！如果：① `clk-disable-unused` 编进了内置或早于 `mediatek-drm` 加载，把 `mmsys0`/`mmsys1` 时钟关了；或 ② `scpsys` 把 `dis0`/`dis1` 电源域关了，写 `config_regs` 或 **`side_config_regs`（MT6983 第二条显示管线 `mmsys1`）** 会立刻把总线挂死、无任何 panic 栈！ | ① 务必保持 `CONFIG_MTK_CLK_DISABLE_UNUSED=m` 且加载顺序**严格在 `mediatek-drm` 之后**（`fba4e191`）；② 检查 `scpsys` 保持 `dis0`/`dis1` 上电；③ 若仍怀疑 `side_config_regs` 未开时钟，可在 `writel` 前打印 `pr_err` 并确认 `mmsys1` power-domain/clock 状态 |
| **雷区 4** | **Step 3 中后**：`mtk_crtc_wait_frame_done()` → `cmdq_pkt_flush()` | `daumier` L2M 是 **CMD 模式 OLED**，若 `EVENT_CMD_EOF` 未产生或 `cmdq_pkt_flush` 死等 GCE 事件，表现为卡死几秒后 GCE 超时或看门狗重启 | 先确认真 GCE 正常、检查 `mt6983.dts` `dispsys_config` 的 `gce-events` 与 `mtk_crtc->gce_obj.event[EVENT_CMD_EOF]` 是否匹配；同时核对 `mtk_crtc_load_round_corner_pattern()` 使用的 4 张 L2M 圆角表不越界 |
| **雷区 5** | **Step 4–6**：`mtk_drm_top_clk_prepare_enable()` → `mtk_crtc_ddp_prepare()` → `sodi_config()` | `sodi_config()` 传 `NULL` handle 直接用 CPU MMIO 遍历写所有 DDP 组件寄存器；如果双管线/单管线某个 comp 时钟或 larb 未就绪即总线挂死 | 在 `for_each_comp_in_cur_crtc_path` 循环内打印 `comp->id` 再调 `sodi_config`，一轮即定位具体哪个 comp 没上电/没开时钟 |
| **雷区 6** | **Step 7–9**：`mtk_gce_backup_slot_restore()` → `drm_crtc_vblank_on()` → `mtk_drm_top_clk_disable_unprepare()` | 若 Step 9 减少 refcount 把 `top_clk` 直接降到 0 关掉了（而前面未做好 LK handoff refcount 对齐），紧接着后续访问就会黑屏/underrun | 核对 `mtk_drm_bind()` 开头是否如注释所说先做了配对的 `mtk_drm_top_clk_prepare_enable()`；以及 `mtk_drm_crtc.c:144` vblank event 必须加空指针守卫（参考 `xaga-7.3` diff） |

**本关验收标准**：
```bash
adb shell ls -l /dev/dri/
# 期望：出现 /dev/dri/card0 与 /dev/dri/renderD128（或 card0），dmesg 中 mtk_drm_bind 成功返回 0！
```

---

### 8.4 阶段 3（面板点亮）：L2M 2K LTPO OLED 面板 + DSI 必过 5 关

当 `/dev/dri/card0` 出来后，打通 L2M 面板（`drivers/gpu/drm/panel/panel-l2m-38-0a-0a-dsc-cmd.c`）与背光只需按以下 5 点一次配齐：

1. **7.3 `drm_panel_init()` 已被改为 `static`（`5a276639` 实证）**：
   在 `panel-l2m-38-0a-0a-dsc-cmd.c` 的 `lcm_probe()` 中，必须手动初始化 `drm_panel` 并调用 `kref_init()`（否则 `drm_panel_add()` 增减引用会直接 UAF/警告）：
   ```c
   INIT_LIST_HEAD(&ctx->panel.list);
   INIT_LIST_HEAD(&ctx->panel.followers);
   mutex_init(&ctx->panel.follower_lock);
   kref_init(&ctx->panel.refcount); /* 7.3 必加：drm_panel_add() 会持有引用 */
   ctx->panel.connector_type = DRM_MODE_CONNECTOR_DSI;
   ctx->panel.dev = dev;
   ctx->panel.funcs = &lcm_drm_funcs;
   drm_panel_add(&ctx->panel);
   ```
   同时 `lcm_remove` 改为 `static void`、`MIPI_DSI_MODE_EOT_PACKET` 改为 `MIPI_DSI_MODE_NO_EOT_PACKET`。
2. **PMIC 供电轨防 31 秒断电 + 引用计数配平（`f5597daf` & `6183ff9c`）**：
   - Bring-up 期在 `mt6373.dtsi` 中将 L2M 面板供电轨 **`mt6373_vibr`（3.0V）**、**`mt6373_vrfio18_aif`**、**`mt6373_vaud18`** 临时标 `regulator-always-on`，避免 31 秒 `regulator_late_cleanup` 断电黑屏。
   - 在 `panel-l2m-38-0a-0a-dsc-cmd.c` 中确保 `regulator_enable`/`regulator_disable` 在 `prepare`/`unprepare` 及息屏唤醒间严格 1:1 配平，且未初始化成功前不要被背光写回调误置 `prepared = true`。
3. **`clk-disable-unused.ko` 严格后置（`fba4e191`）**：确认 `modules.load` 中 `clk-disable-unused.ko` 在 `mediatek-drm.ko` 与面板模块**之后**加载，杜绝 26,000+ 次 `DSI buffer underrun` 花屏。
4. **`mi_disp` 在无 debugfs 下的防误拆（`a375d1b2`）**：7.3 `debugfs_create_bool()` 返回 `void`，切勿把未赋值的 dentry 当作失败去拆除主显示 sysfs 属性。
5. **背光驱动验证**：确认 `CONFIG_LEDS_MTK_DISP=m` 与 `CONFIG_LEDS_TRIGGER_BACKLIGHT_DRM=m` 加载，在 ADB 中手动测试背光与显示连通性：
   ```bash
   adb shell cat /sys/class/leds/lcd-backlight/max_brightness   # 应为 16383
   adb shell "echo 4095 > /sys/class/leds/lcd-backlight/brightness"
   adb shell cat /sys/class/drm/card0-DSI-1/status            # 应为 connected
   ```

---

### 8.5 阶段 4–5（从 `/dev/dri/card0` 到看到安卓画面）：SurfaceFlinger / HWC 必踩 5 颗原子提交雷

> [!IMPORTANT]
> **以下 5 颗雷全部在 `xaga-7.3` 实机上复现过**：如果不提前打上，会出现“`/dev/dri/card0` 存在、背光亮、但永远卡在开机 Logo 或黑屏、SurfaceFlinger/HWC 反复重启”。**建议在进入阶段 4 之前一口气全部打好，争取一次直接见桌面！**

#### 雷 1：7.3 Modifier 校验拒绝 MTK HWC 私有 flag word（`23a21c84`）
* **现象**：日志刷屏 `invalid pixel format AB24 little-endian (0x34324241), modifier 0xa00000000000001` → `atomic core check failed`，HWC 每秒重试一次、画面死停在 LK Logo。
* **修复**（`drivers/gpu/drm/mediatek/mediatek_v2/mtk_drm_plane.c`）：
  1. `drm_universal_plane_init()` 倒数第三个参数传 `NULL`（不广播 modifier 列表，避免 gralloc 切错布局）；
  2. 提供永远返回 `true` 的 `format_mod_supported` 回调，还原 5.10 行为：
     ```c
     static bool mtk_plane_format_mod_supported(struct drm_plane *plane,
                                                uint32_t format, uint64_t modifier)
     {
         return true;
     }
     ```
     并在 `mtk_plane_funcs` 中挂上 `.format_mod_supported = mtk_plane_format_mod_supported`。

#### 雷 2：7.3 默认 `prepare_fb` 拒绝 MTK HWC 的无 GEM C8 Dim Layer（`60d0b877`）
* **现象**：一旦 SurfaceFlinger 合成包含 Dim Layer（`DRM_FORMAT_C8`，无 GEM 对象），每次 `drmModeAtomicCommit()` 返回 `-22 (-EINVAL)`，HWC 停止送帧黑屏，SurfaceFlinger 最终挂掉。
* **修复**（`drivers/gpu/drm/mediatek/mediatek_v2/mtk_drm_plane.c`）：在 `mtk_plane_helper_funcs` 挂载自定义 `.prepare_fb`：
  ```c
  static int mtk_plane_prepare_fb(struct drm_plane *plane,
                                  struct drm_plane_state *state)
  {
      if (!state->fb || !mtk_fb_get_gem_obj(state->fb))
          return 0;

      return drm_gem_plane_helper_prepare_fb(plane, state);
  }
  ```

#### 雷 3：OVL 图层映射错位 & 必须完整暴露 `OVL_LAYER_NR`（`8db0551e`、`e0479005`）
* **现象**：① `scrcpy`/`screencap` 正常但屏幕花屏；或 ② HWC 崩溃报 `LOG_ALWAYS_FATAL("try to fill HWLayer with invalid index")`。
* **修复**（`mtk_drm_crtc.c`）：
  - 保留全部 `OVL_LAYER_NR` plane 数量（不能削减）；
  - `mtk_drm_crtc_plane_update()` 必须把 `plane_index` 传给 `mtk_ovl_layer_config()` 并通过 HWC 下发的 `comp_state.lye_id` 映射到物理 OVL 层（不能把 4..11 直接写进只有 4 层的 OVL0）；
  - 保留 vendor 的 `mtk_drm_primary_frame_bw()` QoS/DRAM 带宽计算、5.10 AFBC/FBDC header 对齐、无超时 `drm_framebuffer` fence wait 与无 zpos 属性（按 plane 顺序叠放）。

#### 雷 4：DMA-BUF `mtk_mm` Heap 缺失导致 gralloc 分配失败（`10a183c6`）
* **现象**：SurfaceFlinger/HWC 申请图形缓冲失败（无法打开 `/dev/dma_heap/mtk_mm` 或 `mtk_mm-uncached`）。
* **修复**：确认已按 `xaga-7.3` 在 `drivers/dma-buf/heaps/system_heap.c` 补齐 `mtk_mm` heaps，并加载 `mtk_heap_helpers.ko`。

#### 雷 5：SurfaceFlinger 验收与排障命令
```bash
adb shell dumpsys SurfaceFlinger --display-id
adb shell dumpsys SurfaceFlinger | grep -iE 'HWC|activeMode|Refresh|Layer' | head -n 30
adb shell logcat -b main -b system | grep -iE 'hwcomposer|SurfaceFlinger|drm|atomic|gralloc' | tail -n 50
adb shell dmesg | grep -iE 'drm|dsi|ovl|cmdq|iommu|smi' | tail -n 50
```

---

### 8.6 从“看到桌面”扩展到“全面功能可用”的收敛清单

看到安卓桌面后，主战场从“无日志死机”转入“**全功能、低风险、逐模块收口**”。按收益/难度排序，建议按以下 **7 批** 推进，每批均带独立验证命令：

| 批次 | 目标模块 | 关键参考 & 必避坑 | ADB 快速验收命令 |
| :-: | :--- | :--- | :--- |
| **第 1 批**<br>（基础交互） | 触控 `L2m_fts_spi` + 充电(`bq28z610`/`sc8561`/`mt6375`) + 马达(`aw8697`) + 按键(`mtk-pmic-keys`) | `L2m_fts_spi` 补齐剩余 26 个 5.10 文件 7.3 编译；充电直接抄 `xaga-7.3` `drivers/power/supply/mediatek/`（含 `GPIOF_IN`）；马达抄 `15b331dd` | `getevent -lp`（看 FTS 触控）、`cat /sys/class/power_supply/battery/{capacity,status,current_now}` |
| **第 2 批**<br>（GPU 3D 加速） | Mali `r54p1`（或 `80a8d38f` 的 `r32p1`）+ `gpufreq_mt6983` + `gpueb` + `ged` | 决定 `r54p1` 还是 `r32p1`（须与用户态 `libGLES_mali.so` 匹配！）；核对 MT6983 GPUEB 共享内存 mblock 与 kbase DVFS `DVFS_DEBUG_KEEP`（`be726c17`） | `dumpsys SurfaceFlinger \| grep GLES`、`ls /sys/class/devfreq/*mali*` |
| **第 3 批**<br>（音频与距离） | `sound/soc/mediatek/mt6983/` + `mt6338` + 双 `cs35l41` + ADSP + `elliptic` | 屏蔽主线 `cs35l41.c`/`wm_adsp.o`；`mt6983-disable-unused.dtsi` 剔除 AFE 门控；核对 `reset-gpio` 单数名与 `mt6338` 上下行 LDO | `cat /proc/asound/cards`、`tinymix`、播音乐 + 录音 + 打电话测听筒/超声波息屏 |
| **第 4 批**<br>（连接性与基带） | 外部补齐 `conninfra/platform/mt6983` + `bt/platform_mt6983.h` + `gen4m` + `gps` + `ccci`/`ccmni` | 保留 `57c99b7c`（`ccmni` sysctl）、`25bc9f6a`（GPS IRQ）、`ef5953ee`/`dbd93ded`（gen4m UBSAN）、`8b401b66`（NAN 锁） | `ip addr`、`dumpsys wifi`、`cmd bluetooth_manager`、测 5G 通话与移动流量 |
| **第 5 批**<br>（相机与多媒体） | ISP7.1 `camsys`/`imgsys` + 4 颗 `daumier*` 传感器 + `ak7314`/`dw9800v`/`bu24618`/`ktd2687`/`fan53870`/`wl2868c` + `mtk-vcodec` v2 + `apusys` | **务必补 `-DDAUMIER_CAM`！** 保留 `IMGSTATO` 31 字符截断、`buf_init()`、`73dab9d0` 无侵入 V4L2 `reserved[]`、VDE `GENPD_FLAG_NO_STAY_ON`（`a10eb947`）、APU IOMMU 重编（`6759082e`） | `ls /dev/video* /dev/media*`、测试四摄预览/拍照/4K 录像/硬件解码 |
| **第 6 批**<br>（外设与安全） | `goodix` G6 指纹（`-DCONFIG_PRODUCT_DAUMIER_FP`）+ `nxp-i2c`/`p73` NFC + `irtx` 红外 + `simtray` + `mi_thermal_interface` + `sensor/2.0` | `CONFIG_BUILD_PRODUCT_NAME="daumier"`；TEEI 保留 `2c9c080b`/`4836a39e`/`41bf51c7`；SCP 保留 `265bc375` | 测屏下指纹录入/解锁（含 LHBM）、NFC 读卡、传感器列表 `dumpsys sensorservice` |
| **第 7 批**<br>（收官与可选 HyperOS） | 撤除 `xaga_marker` 调试钩子 + GKI `Module.symvers` CRC 校验 + `UBSAN_TRAP=y` 全场景压测 + 可选 `Hyperos-7.3`（FPSGO v3 / `sugov_ext` / Millet / `xswapd`） | 核对 `vmlinux` 与原版 GKI 零符号 CRC 差异；HyperOS 需同步合入 `millet_netlink.te` 并按顺序加载模块 | `dmesg \| grep -iE 'ubsan|bug:|oops|call trace'` 为空；`tests/status.sh` |

