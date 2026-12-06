# Solution and Instructor Notes

Spoilers for [the exercise](../README.md).

| File | Purpose |
| --- | --- |
| `src/` | The original source (`benchsync_cli.py`, the `benchsync` package, `defaults.ini`) and `build.sh` |
| `extract_pyi.py` | A minimal extractor for PyInstaller 6.x, CArchive and PYZ: `python solution/extract_pyi.py bin/benchsync` |
| `crack_pin.py` | Finds the maintenance PIN from its hash |

## Rebuilding the program

`src/build.sh` builds `../bin/benchsync` with PyInstaller 6.11.1 on Linux
(see the comment at its top). PyInstaller builds aren't byte-for-byte
reproducible, so the checksum will change; the contents won't.

## Answers

1. A 64-bit Linux ELF program (stripped). `_MEIPASS` (where PyInstaller
   unpacks itself at run time), the bootloader's error messages that
   mention "PyInstaller's embedded PKG archive", and `libpython3.13.so.1.0`
   give it away.
2. No. Everything after the loader is zlib-compressed, so none of
   BenchSync's own strings show up.
3. The Python interpreter: `libpython3.13.so.1.0` is about 7.9 MB of the
   10 MB (20 MB uncompressed), then the standard library (`PYZ-00.pyz`,
   1.6 MB, and `base_library.zip`). BenchSync's own code is a few KB.
4. At 0xe2d4 (58,068 bytes in), right after the bootloader. `pyi_list.py`
   searches backwards for the cookie's magic `MEI\x0c\x0b\x0a\x0b\x0e`
   (at 0x989121), reads the archive's length from it, and counts back from
   the cookie's end. The cookie also holds the TOC's offset and length, the
   Python version (313), and the library name.
5. `benchsync_cli` (type `s`) is the entry point. `pyiboot01_bootstrap`,
   `pyi_rth_inspect` (a runtime hook), `pyimod01`–`03`, and `struct` are
   PyInstaller's. `libpython3.13.so.1.0` is the interpreter.
6. `benchsync/defaults.ini`, the app's settings. Code finds it under
   `sys._MEIPASS`, where the one-file program unpacks itself at run time.
7. 129 modules in the PYZ; four are BenchSync's: `benchsync`
   (`__init__`), `benchsync.cli`, `benchsync.config`, `benchsync.maint`.
   The rest are the standard library modules the program imports.
8. A `[staging]` section with a staging URL and **token
   `bsy_stg_Hq3ZcY6uE1oA9sDf`**, and a comment saying it should have been
   removed before release and that it's the same account as production.
9. It only imports `benchsync.cli.main` and calls it with the command-line
   arguments. The real work is in the PYZ.
10. `https://api.benchsync.invalid/v1/readings`. The token is base64 of the
    reversed string: `base64.b64decode(blob).decode()[::-1]` gives
    **`bsy_prod_K8vT2mQ9xW4rL7nP`**. It's sent as a Bearer token.
11. `--maint PIN`, hidden with `help=argparse.SUPPRESS`: it's still
    parsed, just left out of the help. In `cli.pyc`, `'--maint'` is a
    constant and `SUPPRESS` is in `main`'s names.
12. It checks the PIN is six digits, then compares
    SHA-256(`"benchsync:" + pin`) with a stored hash. The hash and salt are
    both in `maint.pyc`, so finding the PIN is an offline search.
13. **472913**. `crack_pin.py` tries all 1,000,000 in under a second (about
    a third of a second to reach this one). The salt doesn't help: it's
    public, and the space is tiny.
14. A decompiler rebuilds the Python source (loops, `if`s, f-strings)
    instead of a stack machine listing. For 3.13 bytecode, expect gaps:
    many tools fail on new opcodes or produce code that doesn't match.
    PyLingual handles recent versions best; check its output against `dis`.
15. Nothing in the client is protected; anything the program uses, the
    program contains. Keep secrets on a server: per-user tokens issued after
    sign-in, a maintenance action authorized server-side (or by a signed
    command), and a release process that never bundles staging settings.
    Obfuscators (PyArmor, Nuitka compiling to C) raise the effort, not the bar.

## Teaching notes

- The version lock is the most common stumbling block: students run
  pyinstxtractor or `pyc_dis.py` with whatever Python they have and get
  errors. Having 3.13 installed beforehand saves time (and the error message
  is itself a lesson: bytecode isn't portable).
- `extract_pyi.py` is short enough to read in class; it shows that the
  whole format is a header, a table, and zlib.
- The staging token in `defaults.ini` is the "real world" finding: data
  files are easier to forget about than code.

## What was tested

| Check | Result |
| --- | --- |
| `src/build.sh` with PyInstaller 6.11.1, Python 3.13 | Builds `bin/benchsync` (10 MB) |
| `bin/benchsync` `--help`, `--version`, `--dry-run`, upload (fails, as intended), `--maint` right and wrong | Works on Ubuntu 24.04; the program needs glibc 2.17+ |
| `pyi_list.py` (Python 3.11 and 3.13) | Lists 13 entries; matches PyInstaller's own `pyi-archive_viewer` |
| `extract_pyi.py` (Python 3.11 and 3.13) | Extracts everything, 129 PYZ modules |
| `pyc_dis.py` with 3.13 (full and `--consts`), and with 3.12 (the version message) | Works |
| `crack_pin.py` | Finds 472913 |
| pyinstxtractor, PyLingual, pycdc | **Not run** in the build environment; check during testing |
| Windows, macOS (the reading steps) | Not run; the scripts have no OS-specific code |
