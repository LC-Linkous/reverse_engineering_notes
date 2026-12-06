"""
List the blocks in a pcapng file: where each starts, its type, and its length.

A pcapng file is a sequence of blocks. Every block starts with the same two
4-byte fields, the block type and the total block length, and ends with the
length again. That's all this script reads; decoding what's inside each
block (the body and its options) is the exercise.

    python pcapng_blocks.py                          # bench3-ticket4471.pcapng
    python pcapng_blocks.py some-capture.pcapng --hex  # also hex-dump each block

The format is specified in the IETF draft "PCAP Now Generic (pcapng) Capture
File Format": https://www.ietf.org/archive/id/draft-ietf-opsawg-pcapng-03.html
"""

import argparse
import os
import struct

HERE = os.path.dirname(os.path.abspath(__file__))

BLOCK_TYPES = {
    0x0A0D0D0A: "Section Header Block",
    0x00000001: "Interface Description Block",
    0x00000003: "Simple Packet Block",
    0x00000004: "Name Resolution Block",
    0x00000005: "Interface Statistics Block",
    0x00000006: "Enhanced Packet Block",
    0x0000000A: "Decryption Secrets Block",
    0x0000000B: "Custom Block (copiable)",
    0x40000BAD: "Custom Block (do not copy)",
}


def hexdump(data, base):
    for off in range(0, len(data), 16):
        chunk = data[off:off + 16]
        hx = " ".join(f"{b:02x}" for b in chunk)
        asc = "".join(chr(b) if 32 <= b < 127 else "." for b in chunk)
        print(f"      {base + off:08x}  {hx:<47}  {asc}")


def main():
    ap = argparse.ArgumentParser(description="List the blocks in a pcapng file.")
    ap.add_argument("file", nargs="?", default=os.path.join(HERE, "bench3-ticket4471.pcapng"))
    ap.add_argument("--hex", action="store_true", help="Hex-dump each block too.")
    a = ap.parse_args()

    data = open(a.file, "rb").read()
    if data[:4] != b"\x0a\x0d\x0d\x0a":
        raise SystemExit("Not a pcapng file (it doesn't start with a Section Header Block).")
    endian = "<" if data[8:12] == b"\x4d\x3c\x2b\x1a" else ">"
    print(f"{len(data)} bytes, {'little' if endian == '<' else 'big'}-endian (from the byte-order magic)\n")
    print(f"{'offset':>8}  {'length':>6}  type      (offsets in hex, lengths in bytes)")

    off = n = 0
    while off + 12 <= len(data):
        btype, blen = struct.unpack_from(endian + "II", data, off)
        name = BLOCK_TYPES.get(btype, f"unknown (0x{btype:08x})")
        print(f"{off:8x}  {blen:6d}  {name}")
        if a.hex:
            hexdump(data[off:off + blen], off)
        if blen < 12:
            raise SystemExit(f"Bad block length {blen} at offset 0x{off:x}")
        off += blen
        n += 1
    print(f"\n{n} blocks")


if __name__ == "__main__":
    try:
        main()
    except BrokenPipeError:
        raise SystemExit(0)
