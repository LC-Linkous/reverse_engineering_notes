"""
Reference solution: rebuild the flash contents from the SPI capture.

Decodes SPI mode 0 straight from the .sr file (plain Python), splits it into
transactions on CS#, interprets the flash commands, writes every byte that
was read into a 512 KiB image (unread bytes stay 0xFF, like erased flash),
then checks the BCFW header's CRC32s against what was rebuilt.

    python rebuild_flash.py                    # ../boot-spi.sr -> rebuilt.bin
    python rebuild_flash.py --compare ../../firmware-carving/benchcam-bc200-v1.4.2.bin
"""

import argparse
import configparser
import os
import struct
import zipfile
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
COMMANDS = {0x03: ("READ", 3, 0), 0x0B: ("FAST READ", 3, 1), 0x9F: ("JEDEC ID", 0, 0),
            0xAB: ("RELEASE / DEVICE ID", 0, 3), 0x05: ("READ STATUS 1", 0, 0)}


def load_sr(path):
    with zipfile.ZipFile(path) as z:
        meta = configparser.ConfigParser()
        meta.read_string(z.read("metadata").decode())
        dev = meta["device 1"]
        names = {dev[f"probe{i}"]: i - 1 for i in range(1, int(dev["total probes"]) + 1)}
        chunks = sorted((n for n in z.namelist() if n.startswith(dev["capturefile"] + "-")),
                        key=lambda n: int(n.rsplit("-", 1)[1]))
        return names, b"".join(z.read(n) for n in chunks)


def transactions(raw, cs, clk, mosi, miso):
    """Yield (mosi_bytes, miso_bytes) for each CS# low period (mode 0, MSB first)."""
    cs_m, clk_m, mo_m, mi_m = 1 << cs, 1 << clk, 1 << mosi, 1 << miso
    active, prev = False, 0
    out_bits = in_bits = 0
    nbits = 0
    tx_o, tx_i = bytearray(), bytearray()
    for s in raw:
        if not s & cs_m:
            if not active:
                active, out_bits, in_bits, nbits = True, 0, 0, 0
                tx_o, tx_i = bytearray(), bytearray()
            if s & clk_m and not prev & clk_m:                # rising edge: sample
                out_bits = (out_bits << 1) | (1 if s & mo_m else 0)
                in_bits = (in_bits << 1) | (1 if s & mi_m else 0)
                nbits += 1
                if nbits == 8:
                    tx_o.append(out_bits)
                    tx_i.append(in_bits)
                    out_bits = in_bits = nbits = 0
        elif active:
            active = False
            yield bytes(tx_o), bytes(tx_i)
        prev = s


def main():
    ap = argparse.ArgumentParser(description="Rebuild flash contents from an SPI capture.")
    ap.add_argument("file", nargs="?", default=os.path.join(HERE, "..", "boot-spi.sr"))
    ap.add_argument("-o", "--output", default="rebuilt.bin")
    ap.add_argument("--size", type=lambda s: int(s, 0), default=0x80000)
    ap.add_argument("--compare", help="An image to compare the rebuilt regions against.")
    a = ap.parse_args()

    names, raw = load_sr(a.file)
    ch = lambda n: names[n]
    image = bytearray(b"\xff" * a.size)
    read_map = []
    for mo, mi in transactions(raw, ch("D0"), ch("D1"), ch("D2"), ch("D3")):
        cmd = mo[0]
        name, addr_len, dummy = COMMANDS.get(cmd, (f"0x{cmd:02X}", 0, 0))
        if cmd in (0x03, 0x0B):
            addr = int.from_bytes(mo[1:4], "big")
            data = mi[1 + addr_len + dummy:]
            image[addr:addr + len(data)] = data
            read_map.append((addr, len(data)))
            print(f"{name:<20} addr 0x{addr:06X}, {len(data)} bytes")
        else:
            print(f"{name:<20} -> {mi[1 + addr_len + dummy:].hex(' ')}")
    open(a.output, "wb").write(image)
    print(f"\nWrote {a.output}")

    # Check the header's partition table against what was rebuilt.
    if image[:4] == b"BCFW":
        count = struct.unpack_from("<H", image, 6)[0]
        end = 60 + 20 * count
        hdr_ok = zlib.crc32(image[:end]) == struct.unpack_from("<I", image, end)[0]
        print(f"\nBCFW header, {count} partitions, header CRC {'OK' if hdr_ok else 'BAD'}")
        for i in range(count):
            pname, off, size, crc = struct.unpack_from("<8sIII", image, 60 + 20 * i)
            covered = any(s <= off and off + size <= s + n for s, n in read_map)
            status = ("CRC OK" if zlib.crc32(image[off:off + size]) == crc else "CRC BAD") if covered else "not read"
            print(f"  {pname.rstrip(b'\0').decode():<8} 0x{off:05X} {size:6d} bytes  {status}")

    if a.compare:
        ref = open(a.compare, "rb").read()
        for s, n in read_map:
            same = image[s:s + n] == ref[s:s + n]
            print(f"compare 0x{s:06X}+{n}: {'identical' if same else 'DIFFERENT'}")


if __name__ == "__main__":
    main()
