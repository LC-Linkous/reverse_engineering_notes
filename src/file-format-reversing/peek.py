"""
peek.py: look at a binary file, and compare two of them.

Plain Python, no packages. A hex viewer and a byte-level diff, so you don't
need xxd or a hex editor installed to start reversing a format.

    python peek.py samples/capture_01.bcap                 # hex + ASCII dump
    python peek.py samples/capture_01.bcap --length 64      # just the header area
    python peek.py samples/capture_01.bcap --offset 48 --length 24
    python peek.py samples/capture_01.bcap samples/capture_02.bcap --diff   # compare two files

Reading a format is mostly this: dump a file, find the parts that look like
text, and compare files whose contents you know but whose layout you don't.
Where two files differ tells you where a field is; what changed tells you
what it means.
"""

import argparse


def dump(data, base=0, length=None):
    end = len(data) if length is None else min(len(data), base + length)
    for off in range(base, end, 16):
        row = data[off:off + 16]
        hexpart = " ".join(f"{b:02x}" for b in row).ljust(47)
        text = "".join(chr(b) if 32 <= b < 127 else "." for b in row)
        print(f"{off:08x}  {hexpart}  {text}")


def diff(a, b):
    print(f"A: {len(a)} bytes   B: {len(b)} bytes   (difference: {len(b) - len(a):+d})")
    n = min(len(a), len(b))
    runs = []
    i = 0
    while i < n:
        if a[i] != b[i]:
            start = i
            while i < n and a[i] != b[i]:
                i += 1
            runs.append((start, i))
        else:
            i += 1
    if not runs and len(a) == len(b):
        print("Identical.")
        return
    print(f"{len(runs)} differing run(s) in the shared {n} bytes:")
    for start, stop in runs:
        ha = " ".join(f"{x:02x}" for x in a[start:stop])
        hb = " ".join(f"{x:02x}" for x in b[start:stop])
        print(f"  @ 0x{start:04x} ({stop - start} byte(s))")
        print(f"      A: {ha}")
        print(f"      B: {hb}")
    if len(a) != len(b):
        print(f"  ...then one file continues past 0x{n:04x}.")


def main():
    ap = argparse.ArgumentParser(description="Hex-dump a file, or diff two files.")
    ap.add_argument("files", nargs="+")
    ap.add_argument("--offset", type=lambda s: int(s, 0), default=0, help="Start offset (dump mode).")
    ap.add_argument("--length", type=lambda s: int(s, 0), default=None, help="Bytes to show (dump mode).")
    ap.add_argument("--diff", action="store_true", help="Compare the first two files byte by byte.")
    a = ap.parse_args()

    blobs = [open(f, "rb").read() for f in a.files]
    if a.diff:
        if len(blobs) < 2:
            ap.error("--diff needs two files")
        diff(blobs[0], blobs[1])
    else:
        dump(blobs[0], a.offset, a.length)


if __name__ == "__main__":
    try:
        main()
    except BrokenPipeError:
        raise SystemExit(0)
