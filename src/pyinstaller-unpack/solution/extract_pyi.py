"""
extract_pyi.py: extract a PyInstaller one-file program, including the
modules inside its PYZ archive, and write the Python code out as .pyc files.

    python solution/extract_pyi.py bin/benchsync            # -> benchsync_extracted/

A minimal version of what pyinstxtractor does, for PyInstaller 6.x, so the
format is visible end to end. Reading the archive works on any Python 3;
the .pyc files it writes can only be loaded by the Python version that
built the program (3.13 here).
"""

import marshal
import os
import struct
import sys
import zlib

MAGIC = b"MEI\x0c\x0b\x0a\x0b\x0e"
COOKIE = struct.Struct("!8sIIII64s")
ENTRY = struct.Struct("!IIIIBc")
PYC_FLAGS = b"\0" * 12       # flags 0, then an mtime and size we don't know


def safe_path(root, name):
    path = os.path.normpath(os.path.join(root, name))
    if not path.startswith(os.path.abspath(root)):
        raise ValueError(f"refusing to write outside {root}: {name}")
    return path


def write(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)


def main():
    src = sys.argv[1]
    out = os.path.abspath(os.path.basename(src) + "_extracted")
    data = open(src, "rb").read()
    at = data.rfind(MAGIC)
    _, pkg_len, toc_off, toc_len, pyver, _ = COOKIE.unpack_from(data, at)
    start = at + COOKIE.size - pkg_len
    entries = []
    pos, end = start + toc_off, start + toc_off + toc_len
    while pos < end:
        size, off, clen, ulen, flag, code = ENTRY.unpack_from(data, pos)
        name = data[pos + ENTRY.size:pos + size].rstrip(b"\0").decode()
        blob = data[start + off:start + off + clen]
        entries.append((name, code.decode(), zlib.decompress(blob) if flag else blob))
        pos += size

    # The PYZ header holds the Python bytecode magic number: use it for every .pyc.
    pyz = next(blob for _, code, blob in entries if code == "z")
    assert pyz[:4] == b"PYZ\0"
    pyc_magic = pyz[4:8]
    print(f"Python {pyver // 100}.{pyver % 100}, bytecode magic {pyc_magic.hex()}; writing to {out}")

    for name, code, blob in entries:
        if code in "sm":                         # scripts and bootstrap modules: marshaled code objects
            write(safe_path(out, name + ".pyc"), pyc_magic + PYC_FLAGS + blob)
            print(f"  {code}  {name}.pyc")
        elif code in "bx":
            write(safe_path(out, name), blob)
        elif code == "z":
            write(safe_path(out, name), blob)
            (toc_pos,) = struct.unpack_from("!i", blob, 8)
            toc = marshal.loads(blob[toc_pos:])  # a list or dict of name -> (type, offset, length); readable by any Python 3
            items = toc.items() if isinstance(toc, dict) else toc
            n = 0
            for mod, (typ, offset, length) in items:
                body = zlib.decompress(blob[offset:offset + length])
                rel = mod.replace(".", os.sep) + (os.sep + "__init__" if typ == 1 else "") + ".pyc"
                write(safe_path(os.path.join(out, "PYZ.pyz_extracted"), rel), pyc_magic + PYC_FLAGS + body)
                n += 1
            print(f"  z  {name}: {n} modules -> PYZ.pyz_extracted/")


if __name__ == "__main__":
    main()
