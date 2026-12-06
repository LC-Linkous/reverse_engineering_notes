"""
carve.py: a small, cross-platform firmware triage tool for this demo.

It does a few of the things binwalk does, in plain Python, so the exercise
works on Windows, macOS, and Linux alike. It's deliberately simple: it knows
a handful of formats and checks each match, so you can read the code and see
how signature scanning works.

    python carve.py scan    IMAGE                  find known formats by their signatures
    python carve.py entropy IMAGE [--block 4096]   entropy per block, as a text chart
    python carve.py strings IMAGE [--min 6]        printable strings with their offsets
    python carve.py hex     IMAGE --offset 0x0 [--length 256]
    python carve.py extract IMAGE [-o DIR]         carve out and unpack everything scan finds
    python carve.py dtb     FILE.dtb               print a device tree blob as text

Offsets accept decimal or hex (0x...).
"""

import argparse
import math
import os
import re
import struct
import sys
import zlib

# --- signatures -------------------------------------------------------------
# Each checker gets (data, offset) and returns (description, length) for a
# real match, or None. Checking the bytes after the magic number is what
# keeps random data from producing false matches.


def check_fdt(d, o):
    if o + 40 > len(d):
        return None
    total, _, _, _, version = struct.unpack_from(">IIIII", d, o + 4)
    if not (40 < total <= len(d) - o and version in (16, 17)):
        return None
    return f"Flattened device tree (DTB), version {version}", total


def check_uimage(d, o):
    if o + 64 > len(d):
        return None
    hdr = bytearray(d[o:o + 64])
    stored = struct.unpack_from(">I", hdr, 4)[0]
    hdr[4:8] = b"\x00\x00\x00\x00"
    if zlib.crc32(hdr) != stored:
        return None
    size = struct.unpack_from(">I", d, o + 12)[0]
    comp = {0: "none", 1: "gzip", 2: "bzip2", 3: "lzma"}.get(d[o + 31], f"type {d[o + 31]}")
    name = d[o + 32:o + 64].split(b"\x00")[0].decode("ascii", "replace")
    return f'U-Boot uImage "{name}", payload {size} bytes, compression {comp}', 64 + size


def check_gzip(d, o):
    if d[o + 3] & 0xE0:  # reserved flag bits must be zero
        return None
    z = zlib.decompressobj(31)
    try:
        out = z.decompress(d[o:o + 4 * 1024 * 1024])
    except zlib.error:
        return None
    if not z.eof:
        return None
    used = len(d[o:o + 4 * 1024 * 1024]) - len(z.unused_data)
    return f"gzip compressed data, {used} bytes, expands to {len(out)}", used


def check_squashfs(d, o):
    if o + 96 > len(d):
        return None
    major = struct.unpack_from("<H", d, o + 28)[0]
    used = struct.unpack_from("<Q", d, o + 40)[0]
    comp = {1: "gzip", 2: "lzma", 3: "lzo", 4: "xz", 5: "lz4", 6: "zstd"}.get(
        struct.unpack_from("<H", d, o + 20)[0], "unknown")
    if major != 4 or not 96 < used <= len(d) - o:
        return None
    inodes = struct.unpack_from("<I", d, o + 4)[0]
    return f"SquashFS v4 filesystem, {comp}, {used} bytes, {inodes} inodes", used


def check_png(d, o):
    if d[o + 12:o + 16] != b"IHDR":
        return None
    w, h = struct.unpack_from(">II", d, o + 16)
    end = d.find(b"IEND", o)
    if end < 0:
        return None
    return f"PNG image, {w} x {h}", end + 8 - o


def check_elf(d, o):
    if d[o + 4] not in (1, 2) or d[o + 5] not in (1, 2):
        return None
    bits = 32 if d[o + 4] == 1 else 64
    endian = "<" if d[o + 5] == 1 else ">"
    machine = struct.unpack_from(endian + "H", d, o + 18)[0]
    arch = {3: "x86", 8: "MIPS", 40: "ARM", 62: "x86-64", 183: "AArch64", 243: "RISC-V"}.get(machine, f"machine {machine}")
    return f"ELF {bits}-bit executable, {arch}", None


def check_pem(d, o):
    m = re.match(rb"-----BEGIN ([A-Z0-9 ]+)-----", d[o:o + 80])
    if not m:
        return None
    end = d.find(b"-----END " + m.group(1) + b"-----", o)
    return f"PEM block: {m.group(1).decode()}", (end + len(m.group(1)) + 14 - o) if end > 0 else None


SIGNATURES = [
    (b"\xd0\x0d\xfe\xed", "dtb", check_fdt),
    (b"\x27\x05\x19\x56", "uimage", check_uimage),
    (b"\x1f\x8b\x08", "gzip", check_gzip),
    (b"hsqs", "squashfs", check_squashfs),
    (b"\x89PNG\r\n\x1a\n", "png", check_png),
    (b"\x7fELF", "elf", check_elf),
    (b"-----BEGIN ", "pem", check_pem),
]


def scan(data):
    hits = []
    for magic, kind, check in SIGNATURES:
        for m in re.finditer(re.escape(magic), data):
            r = check(data, m.start())
            if r:
                hits.append((m.start(), kind, r[0], r[1]))
    hits.sort()
    # Drop matches nested inside an earlier match (gzip inside a uImage, say),
    # but keep the outer one.
    out, end = [], -1
    for off, kind, desc, length in hits:
        if off < end and kind != "gzip":
            continue
        out.append((off, kind, desc, length))
        if length:
            end = max(end, off + length)
    return out


# --- entropy, strings, hex ----------------------------------------------------

def entropy(block):
    if not block:
        return 0.0
    counts = [0] * 256
    for b in block:
        counts[b] += 1
    n = len(block)
    return max(0.0, -sum(c / n * math.log2(c / n) for c in counts if c) / 8)  # 0..1


def cmd_entropy(data, block):
    print(f"{'offset':>8}  entropy  (0 = constant bytes, 1 = random-looking)")
    for off in range(0, len(data), block):
        chunk = data[off:off + block]
        e = entropy(chunk)
        note = ""
        if chunk.count(0xFF) == len(chunk):
            note = "  all 0xFF (erased flash)"
        elif chunk.count(0) == len(chunk):
            note = "  all 0x00"
        print(f"0x{off:06X}  {e:5.3f}  {'#' * round(e * 50):<50}{note}")


def cmd_strings(data, minlen):
    for m in re.finditer(rb"[\x20-\x7e\t]{%d,}" % minlen, data):
        print(f"0x{m.start():06X}  {m.group().decode('ascii')}")


def cmd_hex(data, offset, length):
    for off in range(offset, min(offset + length, len(data)), 16):
        chunk = data[off:off + 16]
        hx = " ".join(f"{b:02x}" for b in chunk)
        asc = "".join(chr(b) if 32 <= b < 127 else "." for b in chunk)
        print(f"0x{off:06X}  {hx:<47}  {asc}")


# --- extraction ---------------------------------------------------------------

def unpack_squashfs(blob, dest):
    try:
        from PySquashfsImage import SquashFsImage
    except ImportError:
        print("    (install PySquashfsImage to unpack: pip install -r requirements.txt)")
        return
    img = SquashFsImage.from_bytes(blob)
    count = 0
    for f in img:
        path = os.path.join(dest, *f.path.strip("/").split("/")) if f.path != "/" else dest
        if f.is_dir:
            os.makedirs(path, exist_ok=True)
        elif f.is_file:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "wb") as out:
                out.write(f.read_bytes())
            count += 1
        elif f.is_symlink:
            with open(path + ".symlink.txt", "w") as out:
                out.write(f.readlink() + "\n")
    img.close()
    print(f"    unpacked {count} files to {dest}")


def cmd_extract(data, outdir):
    os.makedirs(outdir, exist_ok=True)
    covered = -1
    for off, kind, desc, length in scan(data):
        if off < covered:
            continue  # nested inside something already extracted (gzip in a uImage)
        if length:
            covered = off + length
        name = f"{off:06X}_{kind}"
        blob = data[off:off + length] if length else data[off:]
        print(f"0x{off:06X}  {desc}")
        if kind == "gzip":
            out = zlib.decompressobj(31).decompress(blob)
            path = os.path.join(outdir, name + ".decompressed")
            open(path, "wb").write(out)
            print(f"    -> {path}")
            continue
        ext = {"dtb": ".dtb", "squashfs": ".sqsh", "png": ".png", "uimage": ".uimage", "pem": ".pem"}.get(kind, ".bin")
        path = os.path.join(outdir, name + ext)
        open(path, "wb").write(blob)
        print(f"    -> {path}")
        if kind == "squashfs":
            unpack_squashfs(blob, os.path.join(outdir, name + "-root"))
        if kind == "uimage" and blob[31] == 1:
            payload = zlib.decompressobj(31).decompress(blob[64:])
            ppath = os.path.join(outdir, name + "-payload.decompressed")
            open(ppath, "wb").write(payload)
            print(f"    -> {ppath} (payload, decompressed)")


# --- device tree ----------------------------------------------------------------

def cmd_dtb(data):
    if data[:4] != b"\xd0\x0d\xfe\xed":
        sys.exit("not a device tree blob (missing d00dfeed magic)")
    off_struct, off_strings = struct.unpack_from(">II", data, 8)
    p, depth = off_struct, 0

    def name_at(o):
        return data[o:data.index(b"\x00", o)].decode()

    def show(val):
        if val and val[-1:] == b"\x00" and all(32 <= c < 127 or c == 0 for c in val[:-1]):
            return ", ".join(f'"{s}"' for s in val[:-1].decode().split("\x00"))
        if len(val) % 4 == 0 and val:
            return "<" + " ".join(f"0x{v:x}" for v in struct.unpack(f">{len(val) // 4}I", val)) + ">"
        return "[" + " ".join(f"{b:02x}" for b in val) + "]" if val else ""

    while True:
        tok = struct.unpack_from(">I", data, p)[0]; p += 4
        if tok == 1:  # BEGIN_NODE
            nm = name_at(p); p += (len(nm) + 4) & ~3
            print("    " * depth + (nm or "/") + " {"); depth += 1
        elif tok == 2:  # END_NODE
            depth -= 1; print("    " * depth + "};")
        elif tok == 3:  # PROP
            ln, nameoff = struct.unpack_from(">II", data, p); p += 8
            val = data[p:p + ln]; p += (ln + 3) & ~3
            v = show(val)
            print("    " * depth + name_at(off_strings + nameoff) + (f" = {v};" if v else ";"))
        elif tok == 4:  # NOP
            continue
        elif tok == 9:  # END
            break
        else:
            sys.exit(f"unexpected token {tok} at 0x{p - 4:x}")


def main():
    ap = argparse.ArgumentParser(description="Small cross-platform firmware triage tool.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    num = lambda s: int(s, 0)
    for name in ("scan", "entropy", "strings", "hex", "extract", "dtb"):
        p = sub.add_parser(name)
        p.add_argument("file")
        if name == "entropy":
            p.add_argument("--block", type=num, default=4096, help="Block size in bytes. Default: 4096.")
        if name == "strings":
            p.add_argument("--min", type=int, default=6, help="Minimum length. Default: 6.")
        if name == "hex":
            p.add_argument("--offset", type=num, required=True)
            p.add_argument("--length", type=num, default=256)
        if name == "extract":
            p.add_argument("-o", "--output", default="extracted", help="Output folder. Default: extracted")
    a = ap.parse_args()
    data = open(a.file, "rb").read()

    if a.cmd == "scan":
        print(f"{'OFFSET':<10} DESCRIPTION")
        for off, kind, desc, length in scan(data):
            print(f"0x{off:06X}  {desc}")
    elif a.cmd == "entropy":
        cmd_entropy(data, a.block)
    elif a.cmd == "strings":
        cmd_strings(data, a.min)
    elif a.cmd == "hex":
        cmd_hex(data, a.offset, a.length)
    elif a.cmd == "extract":
        cmd_extract(data, a.output)
    elif a.cmd == "dtb":
        cmd_dtb(data)


if __name__ == "__main__":
    try:
        main()
    except BrokenPipeError:  # output piped into head, more, etc.
        sys.stderr.close()
        sys.exit(0)
