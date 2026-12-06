"""
pyi_list.py: find the PyInstaller archive inside a program and list what's in it.

Plain Python, no packages. Works on a Linux, Windows, or macOS PyInstaller
build, from any operating system: it only reads the file, never runs it.

    python pyi_list.py bin/benchsync

A PyInstaller one-file program is a small loader with an archive (the
"CArchive" or "PKG") stuck on the end. The archive ends with a "cookie":
an 8-byte magic number, then where the table of contents is and which
Python version the program needs. This script finds the cookie and prints
the table of contents. Extracting and reading the files is the next step.

Type codes in the listing:
    s  a script run at startup (your program's entry point is one of these)
    m  a module needed before the import system is ready
    b  a binary (shared library or DLL)
    x  a data file
    z  a PYZ archive: the program's other Python modules, compressed
    o  a runtime option
"""

import struct
import sys

MAGIC = b"MEI\x0c\x0b\x0a\x0b\x0e"
COOKIE = struct.Struct("!8sIIII64s")      # magic, package length, TOC offset, TOC length, Python version, libpython name
ENTRY = struct.Struct("!IIIIBc")          # entry length, offset, compressed length, length, compressed?, type code


def main():
    if len(sys.argv) != 2:
        sys.exit("Usage: python pyi_list.py <program>")
    data = open(sys.argv[1], "rb").read()
    at = data.rfind(MAGIC)
    if at < 0:
        sys.exit("No PyInstaller cookie found: not a PyInstaller program (or a very old one).")
    magic, pkg_len, toc_off, toc_len, pyver, pylib = COOKIE.unpack_from(data, at)
    start = at + COOKIE.size - pkg_len               # the archive ends right after the cookie
    print(f"Cookie at 0x{at:x}; archive starts at 0x{start:x}, {pkg_len} bytes")
    libname = pylib.split(b"\0")[0].decode().strip()
    print(f"Python version: {pyver // 100}.{pyver % 100}   library: {libname}")
    print()
    print("    offset   stored     size  z  type  name")
    pos = start + toc_off
    end = pos + toc_len
    while pos < end:
        size, off, clen, ulen, flag, code = ENTRY.unpack_from(data, pos)
        name = data[pos + ENTRY.size:pos + size].rstrip(b"\0").decode("utf-8", "replace")
        print(f"{off:10d} {clen:8d} {ulen:8d}  {flag}  {code.decode():^4}  {name}")
        pos += size


if __name__ == "__main__":
    try:
        main()
    except BrokenPipeError:
        raise SystemExit(0)
