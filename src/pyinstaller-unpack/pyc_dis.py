"""
pyc_dis.py: disassemble a .pyc file, every function included.

    python pyc_dis.py benchsync_extracted/PYZ.pyz_extracted/benchsync/maint.pyc
    python pyc_dis.py some.pyc --consts        # just the constants and names, no bytecode

Python bytecode changes with every minor version, so a .pyc can only be
loaded by the same Python version that made it. This script reads the
version from the file's first two bytes and tells you which Python to use
if it isn't the one running.
"""

import argparse
import dis
import importlib.util
import marshal
import sys

# First two bytes of a .pyc (little-endian) -> the Python version that writes them.
VERSIONS = {3413: "3.8", 3425: "3.9", 3439: "3.10", 3495: "3.11", 3531: "3.12", 3571: "3.13"}


def walk(code, depth=0):
    yield code, depth
    for c in code.co_consts:
        if hasattr(c, "co_code"):
            yield from walk(c, depth + 1)


def main():
    ap = argparse.ArgumentParser(description="Disassemble a .pyc file.")
    ap.add_argument("pyc")
    ap.add_argument("--consts", action="store_true", help="Only list each code object's constants and names.")
    a = ap.parse_args()
    data = open(a.pyc, "rb").read()
    number = int.from_bytes(data[:2], "little")
    needs = VERSIONS.get(number, f"an unknown version (magic {number})")
    if data[:4] != importlib.util.MAGIC_NUMBER:
        mine = f"{sys.version_info.major}.{sys.version_info.minor}"
        sys.exit(f"This .pyc was made by Python {needs}; you're running Python {mine}. "
                 f"Run this script with Python {needs}.")
    code = marshal.loads(data[16:])
    if not a.consts:
        dis.dis(code)
        return
    for c, depth in walk(code):
        pad = "  " * depth
        print(f"{pad}{c.co_name}  (line {c.co_firstlineno})")
        print(f"{pad}  constants: {[k for k in c.co_consts if not hasattr(k, 'co_code')]}")
        print(f"{pad}  names:     {list(c.co_names)}")


if __name__ == "__main__":
    main()
