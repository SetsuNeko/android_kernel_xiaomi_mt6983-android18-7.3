#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0
"""
Zero-dependency tool for Xiaomi 12 Pro Dimensity Edition (daumier / MT6983):
  1. wrap-dtb : Wrap raw mt6983.dtb (0xd00dfeed) in the 64-byte Android dt_table
                container (0xd7b7ab1e) required by MTK LK inside vendor_boot.img.
  2. repack   : Repack stock HyperOS 2 (boot.img v4 + vendor_boot.img v4) with our
                built-in ACK 7.3 Image.gz and mt6983.dtb without touching dtbo.img.
                Preserves exact stock header v4 addresses/cmdline/ramdisk metadata,
                strips incompatible stock 5.10 *.ko modules from vendor_ramdisk and
                empties modules.load* (preserving every uid/gid/mode/symlink in cpio
                byte-for-byte) so Android first_stage_init never fails on 5.10 .ko files.
"""
import argparse
import hashlib
import os
import shutil
import struct
import subprocess
import sys
import tempfile

FDT_MAGIC = 0xD00DFEED
DT_TABLE_MAGIC = 0xD7B7AB1E
BOOT_MAGIC = b"ANDROID!"
VNDRBOOT_MAGIC = b"VNDRBOOT"
LZ4_LEGACY_MAGIC = b"\x02\x21\x4c\x18"
CPIO_NEWC_MAGIC = b"070701"
PAGE_SIZE_BOOT_V4 = 4096


def align_up(val: int, boundary: int) -> int:
    return (val + boundary - 1) // boundary * boundary


def pad_to(data: bytes, boundary: int) -> bytes:
    rem = len(data) % boundary
    return data if rem == 0 else data + b"\x00" * (boundary - rem)


def wrap_dt_table(raw_dtb: bytes) -> bytes:
    """Wrap raw FDT (0xd00dfeed) in the exact 64-byte MTK LK dt_table header."""
    if len(raw_dtb) < 40:
        raise ValueError("DTB file too small")
    magic = struct.unpack_from(">I", raw_dtb, 0)[0]
    if magic == DT_TABLE_MAGIC:
        return raw_dtb
    if magic != FDT_MAGIC:
        raise ValueError(f"Expected FDT magic 0xd00dfeed, got 0x{magic:08x}")

    hdr_size = 32
    entry_size = 32
    entry_count = 1
    data_offset = hdr_size + entry_size * entry_count  # 64
    total_size = data_offset + len(raw_dtb)
    page_size = 2048
    version = 0

    dt_table_hdr = struct.pack(
        ">IIIIIIII",
        DT_TABLE_MAGIC,
        total_size,
        hdr_size,
        entry_size,
        entry_count,
        hdr_size,  # dt_entries_offset
        page_size,
        version,
    )
    dt_table_entry = struct.pack(
        ">IIIIIIII",
        len(raw_dtb),
        data_offset,
        0,  # id
        0,  # rev
        0, 0, 0, 0,  # custom[4]
    )
    return dt_table_hdr + dt_table_entry + raw_dtb


def unwrap_dt_table(blob: bytes) -> bytes:
    """Return raw inner FDT from either raw FDT or single-entry dt_table."""
    magic = struct.unpack_from(">I", blob, 0)[0]
    if magic == FDT_MAGIC:
        return blob
    if magic != DT_TABLE_MAGIC:
        raise ValueError(f"Unknown DTB magic 0x{magic:08x}")
    _, _, _, entry_sz, entry_cnt, entry_off, _, _ = struct.unpack_from(">8I", blob, 0)
    if entry_cnt < 1:
        raise ValueError("dt_table has 0 entries")
    dt_size, dt_offset = struct.unpack_from(">II", blob, entry_off)
    return blob[dt_offset : dt_offset + dt_size]


def verify_dtbo_overlay(raw_dtb: bytes, dtbo_path: str) -> None:
    """Run fdtoverlay against every entry inside stock dtbo.img."""
    if not shutil.which("fdtoverlay"):
        print("WARN: fdtoverlay not found in PATH; skipping DTBO overlay check")
        return
    dtbo = open(dtbo_path, "rb").read()
    magic = struct.unpack_from(">I", dtbo, 0)[0]
    if magic != DT_TABLE_MAGIC:
        raise ValueError(f"{dtbo_path}: expected dt_table magic 0xd7b7ab1e, got 0x{magic:08x}")
    _, _, _, entry_sz, entry_cnt, entry_off, _, _ = struct.unpack_from(">8I", dtbo, 0)
    with tempfile.TemporaryDirectory() as td:
        base_p = os.path.join(td, "base.dtb")
        open(base_p, "wb").write(raw_dtb)
        for i in range(entry_cnt):
            e_size, e_off, e_id, e_rev = struct.unpack_from(">4I", dtbo, entry_off + i * entry_sz)
            ov_p = os.path.join(td, f"ov_{i}.dtbo")
            out_p = os.path.join(td, f"merged_{i}.dtb")
            open(ov_p, "wb").write(dtbo[e_off : e_off + e_size])
            res = subprocess.run(
                ["fdtoverlay", "-i", base_p, "-o", out_p, ov_p],
                capture_output=True,
                text=True,
            )
            if res.returncode != 0:
                raise RuntimeError(
                    f"fdtoverlay FAILED on dtbo entry {i} (id=0x{e_id:x}, rev=0x{e_rev:x}):\n{res.stderr}"
                )
            print(f"  [OK] fdtoverlay entry {i} (id=0x{e_id:x}, {e_size} B) -> {os.path.getsize(out_p)} B")


def filter_vendor_ramdisk_cpio(cpio_bytes: bytes) -> tuple[bytes, int, list[str]]:
    """
    Filter a newc (070701) cpio archive in-memory, preserving every untouched
    entry's exact uid/gid/mode/mtime/symlink/inode header byte-for-byte:
      - Drop lib/modules/*.ko (incompatible stock 5.10 GKI modules)
      - Truncate lib/modules/modules.{load,load.recovery,dep,alias,softdep} to 0 B
        so Android first_stage_init LoadKernelModules() exits cleanly.
    """
    out = bytearray()
    pos = 0
    n = len(cpio_bytes)
    dropped_ko = 0
    emptied_meta = []
    empty_targets = {
        "lib/modules/modules.load",
        "lib/modules/modules.load.recovery",
        "lib/modules/modules.dep",
        "lib/modules/modules.alias",
        "lib/modules/modules.softdep",
    }

    while pos + 110 <= n:
        magic = cpio_bytes[pos : pos + 6]
        if magic != CPIO_NEWC_MAGIC:
            # Handle trailing NUL padding after TRAILER!!!
            if all(b == 0 for b in cpio_bytes[pos:]):
                break
            raise ValueError(f"Unexpected cpio magic {magic!r} at offset 0x{pos:x}")

        hdr = cpio_bytes[pos : pos + 110]
        filesize = int(hdr[54:62], 16)
        namesize = int(hdr[94:102], 16)

        name_start = pos + 110
        name_end = name_start + namesize
        name = cpio_bytes[name_start:name_end].rstrip(b"\x00").decode("utf-8", "surrogateescape")

        data_start = align_up(name_end, 4)
        data_end = data_start + filesize
        next_pos = align_up(data_end, 4)

        norm_name = name.lstrip("./")

        if norm_name.startswith("lib/modules/") and norm_name.endswith(".ko"):
            dropped_ko += 1
        elif norm_name in empty_targets:
            # Rewrite filesize field (bytes 54..62) to 00000000, keep exact header + name
            new_hdr = bytearray(hdr)
            new_hdr[54:62] = b"00000000"
            out.extend(new_hdr)
            out.extend(cpio_bytes[name_start:data_start])
            emptied_meta.append(norm_name)
        else:
            out.extend(cpio_bytes[pos:next_pos])

        pos = next_pos
        if name == "TRAILER!!!":
            break

    return bytes(out), dropped_ko, emptied_meta


def strip_vendor_ramdisk_modules(vr_compressed: bytes) -> bytes:
    if not vr_compressed.startswith(LZ4_LEGACY_MAGIC):
        raise ValueError(f"Expected LZ4 legacy ramdisk (02214c18), got {vr_compressed[:4].hex()}")
    if not shutil.which("lz4"):
        raise RuntimeError("'lz4' tool is required to repack vendor_ramdisk (install liblz4-tool / lz4)")

    dec = subprocess.run(["lz4", "-d", "-c"], input=vr_compressed, capture_output=True)
    if dec.returncode != 0:
        raise RuntimeError(f"lz4 decompress failed: {dec.stderr.decode(errors='replace')}")

    filtered_cpio, dropped_ko, emptied = filter_vendor_ramdisk_cpio(dec.stdout)
    print(f"  [OK] vendor_ramdisk cpio: dropped {dropped_ko} stock 5.10 .ko files, emptied {emptied}")

    enc = subprocess.run(["lz4", "-l", "-12", "-c"], input=filtered_cpio, capture_output=True)
    if enc.returncode != 0:
        raise RuntimeError(f"lz4 -l compress failed: {enc.stderr.decode(errors='replace')}")
    return enc.stdout


def repack_boot_v4(stock_boot_path: str, kernel_path: str, out_boot_path: str) -> None:
    sb = open(stock_boot_path, "rb").read()
    if sb[:8] != BOOT_MAGIC:
        raise ValueError(f"{stock_boot_path}: invalid ANDROID! magic")
    _, old_ksz, rsz, os_ver, hdr_sz = struct.unpack_from("<8sIIII", sb, 0)
    hdr_ver = struct.unpack_from("<I", sb, 40)[0]
    if hdr_ver != 4:
        raise ValueError(f"{stock_boot_path}: expected boot header v4, got v{hdr_ver}")
    cmdline = sb[44 : 44 + 1536]

    k_off = align_up(hdr_sz, PAGE_SIZE_BOOT_V4)
    r_off = k_off + align_up(old_ksz, PAGE_SIZE_BOOT_V4)
    ramdisk = sb[r_off : r_off + rsz]

    new_kernel = open(kernel_path, "rb").read()
    # Zero out signature_size (stock AVB boot signature is invalid for custom kernel)
    new_hdr = bytearray(hdr_sz)
    struct.pack_into("<8sIIII", new_hdr, 0, BOOT_MAGIC, len(new_kernel), len(ramdisk), os_ver, hdr_sz)
    struct.pack_into("<I", new_hdr, 40, hdr_ver)
    new_hdr[44 : 44 + 1536] = cmdline
    struct.pack_into("<I", new_hdr, 1580, 0)  # signature_size = 0

    out_img = (
        pad_to(bytes(new_hdr), PAGE_SIZE_BOOT_V4)
        + pad_to(new_kernel, PAGE_SIZE_BOOT_V4)
        + pad_to(ramdisk, PAGE_SIZE_BOOT_V4)
    )
    if len(out_img) > len(sb):
        raise RuntimeError(f"Repacked boot image ({len(out_img)} B) exceeds stock partition size ({len(sb)} B)!")

    open(out_boot_path, "wb").write(out_img)
    sha = hashlib.sha256(out_img).hexdigest()[:16]
    print(
        f"[OK] {out_boot_path}: {len(out_img):,} B (partition cap {len(sb):,} B), "
        f"kernel={len(new_kernel):,} B, ramdisk={len(ramdisk):,} B, sha256={sha}..."
    )


def repack_vendor_boot_v4(
    stock_vb_path: str,
    dtb_path: str,
    out_vb_path: str,
    keep_stock_modules: bool = False,
) -> None:
    vb = open(stock_vb_path, "rb").read()
    if vb[:8] != VNDRBOOT_MAGIC:
        raise ValueError(f"{stock_vb_path}: invalid VNDRBOOT magic")
    _, hdr_ver, page_sz, k_addr, r_addr, old_vr_sz = struct.unpack_from("<8sIIIII", vb, 0)
    if hdr_ver != 4:
        raise ValueError(f"{stock_vb_path}: expected vendor_boot header v4, got v{hdr_ver}")
    cmd_bytes = vb[28 : 28 + 2048]
    tags_addr = struct.unpack_from("<I", vb, 2076)[0]
    name_bytes = vb[2080 : 2080 + 16]
    hdr_sz, old_dtb_sz, dtb_addr = struct.unpack_from("<IIQ", vb, 2096)
    vrt_sz, vrt_cnt, vrt_ent_sz, bc_sz = struct.unpack_from("<IIII", vb, 2112)
    if vrt_cnt != 1:
        raise ValueError(f"Expected 1 vendor_ramdisk_table entry, got {vrt_cnt}")

    vr_off = align_up(hdr_sz, page_sz)
    dtb_off = vr_off + align_up(old_vr_sz, page_sz)
    vrt_off = dtb_off + align_up(old_dtb_sz, page_sz)
    bc_off = vrt_off + align_up(vrt_sz, page_sz)

    vr_data = vb[vr_off : vr_off + old_vr_sz]
    vrt_data = bytearray(vb[vrt_off : vrt_off + vrt_sz])
    bc_data = vb[bc_off : bc_off + bc_sz] if bc_sz else b""

    if not keep_stock_modules:
        vr_data = strip_vendor_ramdisk_modules(vr_data)

    # Update vendor_ramdisk_table entry[0].ramdisk_size (offset 0) & ramdisk_offset (offset 4)
    struct.pack_into("<II", vrt_data, 0, len(vr_data), 0)

    # Wrap raw FDT in 64-byte MTK LK dt_table (0xd7b7ab1e) container
    new_dtb = wrap_dt_table(open(dtb_path, "rb").read())

    new_hdr = bytearray(hdr_sz)
    struct.pack_into("<8sIIIII", new_hdr, 0, VNDRBOOT_MAGIC, hdr_ver, page_sz, k_addr, r_addr, len(vr_data))
    new_hdr[28 : 28 + 2048] = cmd_bytes
    struct.pack_into("<I", new_hdr, 2076, tags_addr)
    new_hdr[2080 : 2080 + 16] = name_bytes
    struct.pack_into("<IIQ", new_hdr, 2096, hdr_sz, len(new_dtb), dtb_addr)
    struct.pack_into("<IIII", new_hdr, 2112, len(vrt_data), vrt_cnt, vrt_ent_sz, len(bc_data))

    out_img = (
        pad_to(bytes(new_hdr), page_sz)
        + pad_to(vr_data, page_sz)
        + pad_to(new_dtb, page_sz)
        + pad_to(bytes(vrt_data), page_sz)
        + (pad_to(bc_data, page_sz) if bc_data else b"")
    )
    if len(out_img) > len(vb):
        raise RuntimeError(f"Repacked vendor_boot ({len(out_img)} B) exceeds stock partition size ({len(vb)} B)!")

    open(out_vb_path, "wb").write(out_img)
    sha = hashlib.sha256(out_img).hexdigest()[:16]
    print(
        f"[OK] {out_vb_path}: {len(out_img):,} B (partition cap {len(vb):,} B), "
        f"vramdisk={len(vr_data):,} B, dtb_table={len(new_dtb):,} B, sha256={sha}..."
    )


def main() -> int:
    ap = argparse.ArgumentParser(description="daumier (MT6983) HyperOS 2 boot/vendor_boot repacker & dt_table wrapper")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_wrap = sub.add_parser("wrap-dtb", help="Wrap raw FDT (0xd00dfeed) in MTK LK 64-byte dt_table (0xd7b7ab1e)")
    p_wrap.add_argument("input_dtb")
    p_wrap.add_argument("output_dtb")

    p_rep = sub.add_parser("repack", help="Repack stock boot.img & vendor_boot.img with ACK 7.3 built-in kernel + DTB")
    p_rep.add_argument("--stock-boot", required=True)
    p_rep.add_argument("--stock-vendor-boot", required=True)
    p_rep.add_argument("--kernel", required=True, help="Path to Image.gz (recommended, matches stock) or Image")
    p_rep.add_argument("--dtb", required=True, help="Path to mt6983.dtb or mt6983_vendor_boot.dtb")
    p_rep.add_argument("--dtbo", help="Optional stock dtbo.img to verify fdtoverlay compatibility before repacking")
    p_rep.add_argument("--out-dir", required=True)
    p_rep.add_argument("--keep-stock-modules", action="store_true", help="Do NOT strip stock 5.10 .ko from vendor_ramdisk")

    args = ap.parse_args()
    if args.cmd == "wrap-dtb":
        wrapped = wrap_dt_table(open(args.input_dtb, "rb").read())
        os.makedirs(os.path.dirname(os.path.abspath(args.output_dtb)), exist_ok=True)
        open(args.output_dtb, "wb").write(wrapped)
        print(f"[OK] Wrapped {args.input_dtb} -> {args.output_dtb} ({len(wrapped):,} B, dt_table magic 0xd7b7ab1e)")
        return 0

    if args.cmd == "repack":
        os.makedirs(args.out_dir, exist_ok=True)
        if args.dtbo:
            raw_dtb = unwrap_dt_table(open(args.dtb, "rb").read())
            verify_dtbo_overlay(raw_dtb, args.dtbo)
        repack_boot_v4(args.stock_boot, args.kernel, os.path.join(args.out_dir, "boot_new.img"))
        repack_vendor_boot_v4(
            args.stock_vendor_boot,
            args.dtb,
            os.path.join(args.out_dir, "vendor_boot_new.img"),
            keep_stock_modules=args.keep_stock_modules,
        )
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
