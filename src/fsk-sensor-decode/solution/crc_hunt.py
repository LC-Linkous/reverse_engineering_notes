"""
Find an 8-bit CRC's settings from example packets, by trying all of them.

    python solution/crc_hunt.py b57e0000d52d30 b57e0000d92ccb b53c010059485c ...

Each argument is one packet in hex, with the check byte last. The script
tries every polynomial and initial value, with and without bit reflection
and a final XOR of 0xFF, and prints the settings that fit every packet.
That's 2 x 2 x 256 x 256 = 262,144 combinations: a few seconds in Python.

Two packets that differ in only one or two bytes narrow things down fastest.
CRC RevEng (reveng -w 8 -s ...) does the same job, faster and for any width.
"""

import sys


def reflect8(x):
    return int(f"{x:08b}"[::-1], 2)


def crc8(data, poly, init, refin, xorout):
    c = init
    for b in data:
        c ^= reflect8(b) if refin else b
        for _ in range(8):
            c = ((c << 1) ^ poly) & 0xFF if c & 0x80 else (c << 1) & 0xFF
    if refin:
        c = reflect8(c)
    return c ^ xorout


def main():
    packets = [bytes.fromhex(a) for a in sys.argv[1:]]
    if len(packets) < 2:
        sys.exit("Give at least two packets, in hex, check byte last.")
    found = 0
    for refin in (False, True):
        for xorout in (0x00, 0xFF):
            for poly in range(1, 256):
                for init in range(256):
                    if all(crc8(p[:-1], poly, init, refin, xorout) == p[-1] for p in packets):
                        print(f"poly 0x{poly:02X}  init 0x{init:02X}  reflected {refin}  xorout 0x{xorout:02X}")
                        found += 1
    print(f"{found} match(es)")


if __name__ == "__main__":
    main()
