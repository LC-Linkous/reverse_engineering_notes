"""
keygen.py: make a BenchScope Pro license key for any name, using the
algorithm recovered from Licensing.MakeKey.

    python solution/keygen.py "Ada Lovelace"
"""
import sys


def normalize(name):
    return "".join(c for c in name.strip().upper() if not c.isspace())


def fnv1a(data):
    h = 2166136261
    for b in data:
        h ^= b
        h = (h * 16777619) & 0xFFFFFFFF
    return h


def make_key(name):
    h = fnv1a(("BenchScope|" + normalize(name)).encode("utf-8"))
    a = f"{(h >> 16) & 0xFFFF:04X}"
    b = f"{(h & 0xFFFF) ^ 0x1F2E:04X}"
    s = 0
    for c in a + b:
        s = (s * 31 + ord(c)) & 0xFFFF
    return f"BSP-{a}-{b}-{s:04X}"


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit('Usage: python keygen.py "<name>"')
    print(make_key(sys.argv[1]))
