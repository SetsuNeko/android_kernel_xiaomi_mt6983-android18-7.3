# KernelSU v3 LKM (`kernelsu.ko`) for `daumier` ACK `android18-7.3` (`ksu-7.3/`)

本目录为**纯外部可加载模块（LKM）**源码与构建脚本，**不会修改主内核源码、不会将 KernelSU 编译为 Built-in (`CONFIG_KSU=y`)**。

- **上游来源**：[`tiann/KernelSU`](https://github.com/tiann/KernelSU) `main` @ `747fc27a7`（基于 `v3.3.2`+，内含最新 Linux 6.18 / 7.x 兼容、独立 `preinit/runner.elf`、`KSU_VERSION = 32787`）
- **实测校验结果**（针对本仓库 `out/vmlinux` ACK `7.3.2`）：
  - 38 个内核目标文件 + 静态 `preinit/runner.elf` 零错误编过
  - 官方 [`check_symbol`](kernel/tools/check_symbol.c) 对照 `out/vmlinux` **Exit 0 全量通过**（246 / 246 个未定义符号均存在于 `vmlinux` 全局符号表，0 缺失、0 局部符号，`__versions` 段严格为 0 字节，与官方 `ddk-min` 产物规范一致）
  - 去除调试符号后的最终模块 `android18-7.3_kernelsu.ko` 仅 **398 KB**

---

## 1. 一键编译 `android18-7.3_kernelsu.ko`

前提：根目录已先执行 `./build_daumier.sh` 生成 `out/vmlinux`（如果已跑过，直接执行下面命令约 **8 秒** 即可产出）：

```bash
chmod +x ksu-7.3/build_ksu.sh
./ksu-7.3/build_ksu.sh
```

构建完成后产出位于 `ksu-7.3/out/`：
- `ksu-7.3/out/android18-7.3_kernelsu.ko`（约 398 KB，已 `llvm-strip -d`，可直接给 KernelSU Manager / `ksud` 使用）
- `ksu-7.3/out/kernelsu.ko`（含 DWARF 调试符号，约 6.1 MB）

---

## 2. 使用方式（LKM 模式，不修改内核 Built-in）

1. 先按主线文档刷入不含 KSU 的 `boot.img`（`Image` / `Image.gz`）+ `vendor_boot.img`（`mt6983.dtb`），确认顺利进系统。
2. 需要启用 Root 时，使用 **KernelSU Manager (v3.x)** 或 **`ksud boot-patch`** 的 **自定义 LKM 模式**，指定本模块 `android18-7.3_kernelsu.ko` 修补 `boot.img`（将 `ksuinit` + `kernelsu.ko` 注入 `boot.img` 的 ramdisk）后刷入即可。
3. **关键提示**：请确保使用的 `android18-7.3_kernelsu.ko` 与当前刷入的 `Image` / `Image.gz` 来自**同一套编译产物**（确保 `vermagic` 和内核结构布局完全一致）。

> [!NOTE]
> `ksu-7.3/kernel/Kbuild` 仅做了两处面向 Linux 7.3 外部目录 (`M=... MO=...`) 构建的最小修复：
> 1. 用 `$(abspath $(lastword $(MAKEFILE_LIST)))` 解析 `KSU_KERNEL_DIR`，修复 7.3 `MO=` 分离输出时 `-I` 相对路径找不到 `uapi/*.h` 的问题；
> 2. 允许在内核子目录（非独立 git 仓库）中通过 `KSU_VERSION ?= 32787` 传入正确的 v3 版本号，避免回退为无效的 `KSU_VERSION=16`。
