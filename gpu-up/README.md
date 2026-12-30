# Mali-G710 MC10 (`daumier` / MT6983) `r54p1-11eac0` + Vulkan 1.3 独立扩展实验包 (`gpu-up/`)

> [!WARNING]
> **本目录未接入主内核构建系统（Kbuild / Makefile 不会自动编译这里的代码）！**
> - 主干 `drivers/gpu/mediatek/` 仍保持与原厂 `/vendor` 分区 100% 匹配的 **Mali `r32p1`**，优先保障 Phase 1 进系统与板层驱动修复。
> - 本目录完整保存已经通过 **Clang 18 + `ld.lld -r` 独立编译与符号交叉校验**的 MT6983 适配版 **`r54p1-11eac0` (UK ABI 1.38)** 内核 GPU 栈与 `mt6983.dts` 参考补丁，待后续进系统稳定后可一键切入。

---

## 1. 目录结构

- `drivers/gpu/mediatek/`：已裁剪无关平台并完成 MT6983 Built-in (`=y`) / 模块 (`=m`) 双兼容适配的完整 GPU 驱动栈：
  - `mali-valhall/gpu/arm/midgard/`：**Mali `r54p1-11eac0`**（原生支持 `GPU_ID_PRODUCT_TODX` = `Mali-G710`，含 `platform/mt6983/mali_kbase_config_mt6983.c` 及 `COHERENCY_ACE_LITE` PM-QoS 保护）
  - `gpufreq/v2/`：`gpufreq_mt6983.c` + `gpudfd_mt6983.c` + `gpufreq_compat.c`（保留 5.10 GPUEB 固件 IPI 协议，兼容 `r54p1`/6.12 `gpufreq_dual_commit` 等接口）
  - `ged/`：6.12 GED + ACK 7.3 适配（含 `ged_dcs.c` Built-in 消重）
  - `gpueb/`、`gpu_bm/`、`hal/`：6.12 配套组件（`gpueb` 已改为 `obj-$(CONFIG_MTK_GPU_SUPPORT)` 支持 Built-in）
- `mt6983-r54p1-dts.patch`：面向 `arch/arm64/boot/dts/vendor/mediatek/mt6983.dts`（进 `vendor_boot.img`，**不动原厂 `dtbo.img`**）的 PMA 与 GPUEB 属性补丁模板。

---

## 2. 隔离编译与符号链接实测记录

在隔离临时目录下，针对本仓库当前 `daumier_builtin.config`（ACK `7.3.2`）直接替换 `drivers/gpu/mediatek/` 进行全量 Built-in 编译与 `ld.lld -r` 合并校验，结果如下：

| 验证项 | 实测结果 |
| :--- | :--- |
| **Built-in 编译对象数** | **193 / 193 个 `.o` 零错误编过**，`ld.lld -r` 合并产出 53 MB `mtk_gpu_r54p1_mt6983.o` |
| **内核驱动版本与 GPU 字符串** | `K:r54p1-11eac0(GPL)`、`mali_kbase_mt6983.version=r54p1-11eac0 (UK version 1.38)`、`Mali-G710` |
| **相对当前 `daumier` `vmlinux` 缺失符号** | **`0 / 476`**（新 GPU 栈依赖的全部外部内核符号已 100% 满足） |
| **相对非 GPU `vmlinux` 真实重定义符号** | **`0`** |

### 本升级包已提前修好的 4 处 MT6983 + Built-in 适配点
1. **`platform/mt6983/mali_kbase_config_mt6983.c`**：补齐 MT6983 专属 `COHERENCY_ACE_LITE` 下的 `cpu_latency_qos(..., 149)` 保护，并将 `r32p1` 已废弃的 `kbdev->gpu_props.props.raw_props.coherency_mode` 适配为 `r54p1` 的 `kbdev->system_coherency`。
2. **`mali_linux_trace.h`**：将与 `ged/include/ged_tracepoint.h` 撞名的 `tracing_mark_write` tracepoint 改名为 `mali_tracing_mark_write`，消除 Built-in 链接重定义。
3. **`ged/src/ged_dcs.c`**：将与 `gpufreq_mt6983.h` 撞名的 `g_core_mask_table` 改为 `static`。
4. **`gpueb/Makefile` & `mali-valhall/.../Makefile`**：统一支持 `CONFIG_MTK_GPU_SUPPORT=y` Built-in 编译与 `MTK_PLATFORM=mt6983` 选择。

---

## 3. 硬件匹配度说明（为什么 MT6983 可以直接沿用原厂 GPUEB 固件）

- **GPU 核心**：`daumier` 的 Mali-G710 MC10（`TODX`, 10 核）与 `xaga` 的 Mali-G610 MC6 同属 Valhall Gen 3 (**Odin**) CSF 架构，`r54p1-11eac0` 原生完整支持 `TODX`。
- **寄存器布局**：`mali@13000000`、`protected-memory-allocator@13c40000`（`gpr_offset = 0x1FD1C`, `gpr_id = 6`）、`gpueb@13c00000`（8 通道邮箱地址与槽位）与 MT6895 对齐。
- **双电源域 DVFS 硬件约束**：`gpufreq_mt6983.c` 的 `__gpufreq_get_hw_constraint_fgpu` 与 MT6895 逐字一致（`Fstack <= 800 MHz` 时 `Fgpu >= 1.1 × Fstack`，`> 800 MHz` 时 `Fgpu = 880 MHz`），因此 `mtk_platform_dvfs.c` + `gpufreq_compat.c` 可在保留原厂 5.10 GPUEB 固件的前提下正常工作。

---

## 4. 后期启用步骤（建议新建独立分支操作）

等 Phase 1 主线真机进系统、基础外设全部稳定后，按以下 3 步切入：

### Step 1：切到新分支并替换内核 GPU 栈
```bash
git checkout -b daumier-r54p1-vk1.3
rm -rf drivers/gpu/mediatek
cp -a gpu-up/drivers/gpu/mediatek drivers/gpu/mediatek
```

### Step 2：确认 `daumier` 真实 `me_GPUEB_SHARED` 地址并应用 DTS 补丁
在 Phase 1 正常开机后先从真机读取 LK 分配的 GPUEB 共享内存物理地址与大小：
```bash
adb shell "dmesg | grep -iE 'me_GPUEB_SHARED|gpueb.*mem|mblock'"
```
核对并更新 `gpu-up/mt6983-r54p1-dts.patch` 中的 `gpueb_mem_addr` / `gpueb_mem_size` 后应用到 `mt6983.dts`（随 `vendor_boot.img` 刷入，**不动原厂 `dtbo.img`**）：
```bash
git apply gpu-up/mt6983-r54p1-dts.patch
./build_daumier.sh
```

### Step 3：配套升级 `/vendor` 用户态驱动与 CSF 固件（真正启用 Vulkan 1.3 的必需项）
内核 `r54p1` 仅提供 UK ABI `1.38` 服务端；用户态必须同步替换为同代 Odin Valhall `r54p1`（例如 `a16w` / MT6896 13T 同系列）的配套文件：
- `/vendor/lib64/egl/libGLES_mali.so` & `/vendor/lib/egl/libGLES_mali.so`
- `/vendor/lib64/hw/vulkan.mt6983.so` & `/vendor/lib/hw/vulkan.mt6983.so`（通常软链至 `libGLES_mali.so`）
- `/vendor/firmware/mali_csffw.bin`（必须与 `r54p1` kbase 匹配）
- `/vendor/etc/permissions/android.hardware.vulkan.version-1_3.xml`

开机后通过 `adb shell "dmesg | grep -iE 'r54p1|Mali-G710|devfreq'"` 与 `vulkaninfo` / `dumpsys SurfaceFlinger` 验证 Vulkan 1.3 就绪。
